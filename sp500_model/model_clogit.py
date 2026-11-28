"""
Conditional logistic regression ("choice model") for S&P 500 additions.

For each addition event, P(candidate i is chosen) = softmax over the event's pool of
x_i . beta. Trained on events before SPLIT_DATE, evaluated on events after.

Run:  python model_clogit.py            -> prints coefficients and test metrics,
                                            writes results/clogit_*.csv
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize

ROOT = Path(__file__).resolve().parent
DATA, RES = ROOT / "data", ROOT / "results"
RES.mkdir(exist_ok=True)
SPLIT_DATE = pd.Timestamp(__import__("os").environ.get("SPLIT_DATE", "2021-01-01"))
L2 = float(__import__("os").environ.get("L2", "1"))
EXTRA = set(__import__("os").environ.get("FEATS", "").split(","))


def make_features(df: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    f = pd.DataFrame(index=df.index)
    f["log_mcap_ratio"] = np.log(df.est_float_mcap / df.threshold)
    f["log_rank_in_pool"] = np.log(df.groupby("event_id").est_float_mcap.rank(ascending=False))
    for c in ("growth_1q", "growth_4q"):
        f[c] = df[c].clip(-1.5, 1.5).fillna(0.0)
        f[c + "_missing"] = df[c].isna().astype(float)
    f["in_mid400"] = df.in_mid400.astype(float).fillna(0)
    f["mid400_unknown"] = df.in_mid400.isna().astype(float)
    f["log_q_in_mid400"] = np.log1p(df.q_in_mid400.fillna(0))
    f["in_sml600"] = df.in_sml600.fillna(0).astype(float)
    f["was_in_sp500"] = df.was_in_sp500.fillna(0).astype(float)
    f["seasoned_4q"] = (df.quarters_listed >= 4).astype(float)
    if "years_above_cut" in df:
        f["log_years_above_cut"] = np.log1p(df.years_above_cut.fillna(0))
    mid = df.in_mid400.astype(float).fillna(0) == 1
    mid_rank = df.est_float_mcap.where(mid).groupby(df.event_id).rank(ascending=False)
    f["log_rank_among_mid400"] = np.log(mid_rank).fillna(np.log(400.0))
    if "viability_ok" in df:
        f["ni_missing"] = df.ni_missing.astype(float)
        f["viability_fail"] = ((~df.ni_missing.astype(bool)) & (~df.viability_ok.astype(bool))).astype(float)
        f["n_pos_q8"] = df.n_pos_q8.fillna(df.n_pos_q8.median())
        ey = (df.ni_ttm / df.total_mcap).clip(-0.2, 0.2)
        f["earnings_yield"] = ey.fillna(0.0)
        f["log_total_mcap_ratio"] = np.log(df.total_mcap / df.threshold)
    if "n_lines" in df and "rules" not in {x.lstrip("-") for x in EXTRA if x.startswith("-")}:
        d = pd.to_datetime(df.event_date)
        ban = (d >= "2017-07-31") & (d < "2023-04-17")
        f["multiclass_banned"] = ((df.n_lines.fillna(1) > 1) & ban).astype(float)
        if "total_mcap" in df:
            iwf = (df.est_float_mcap / df.total_mcap).clip(0, 1)
            need = np.where(d < "2019-04-30", 0.5, 0.1)
            f["float_rule_fail"] = (iwf < need * 0.9).fillna(False).astype(float)
    if "inter" in EXTRA:
        f["mid400_x_mcap"] = f["in_mid400"] * f["log_mcap_ratio"]
        f["log_mcap_ratio_sq"] = f["log_mcap_ratio"].clip(-2, 3) ** 2
    if "relsize" in EXTRA:
        # size relative to the largest non-member candidates in the same event
        top = df.groupby("event_id").est_float_mcap.transform(lambda s: s.nlargest(5).mean())
        f["log_size_vs_top5"] = np.log(df.est_float_mcap / top)
        f["is_top_mid400"] = (f["log_rank_among_mid400"] <= np.log(3)).astype(float)
    if "sector_gap" in df:
        f["sector_gap"] = df.sector_gap.fillna(0)
        f["same_sector_as_removed"] = df.same_sector_as_removed.fillna(0).astype(float)
    drop = [c for c in EXTRA if c.startswith("-")]
    f = f.drop(columns=[c[1:] for c in drop if c[1:] in f])
    return f, list(f.columns)


def nll(beta, X, y, gidx, n_groups, w=None):
    """Negative log-likelihood of a conditional logit; w = optional weight per group."""
    w = np.ones(n_groups) if w is None else w
    u = X @ beta
    # log-sum-exp per group
    m = np.full(n_groups, -np.inf)
    np.maximum.at(m, gidx, u)
    s = np.zeros(n_groups)
    np.add.at(s, gidx, np.exp(u - m[gidx]))
    lse = m + np.log(s)
    win = y == 1
    ll = (w[gidx[win]] * u[win]).sum() - (w * lse).sum()
    p = np.exp(u - lse[gidx])
    grad = (w[gidx[win]][:, None] * X[win]).sum(0)
    gx = np.zeros((n_groups, X.shape[1]))
    np.add.at(gx, gidx, p[:, None] * X)
    grad = grad - (w[:, None] * gx).sum(0)
    return -ll + L2 * beta @ beta, -grad + 2 * L2 * beta


def fit(X, y, g, group_weight: dict | None = None):
    codes, gidx = np.unique(g, return_inverse=True)
    w = None if group_weight is None else np.array([group_weight[c] for c in codes])
    r = minimize(nll, np.zeros(X.shape[1]), args=(X, y, gidx, len(codes), w), jac=True, method="L-BFGS-B")
    # standard errors from the numerical Hessian of the unpenalised objective
    return r.x


def predict(X, beta, g):
    u = pd.Series(X @ beta)
    return np.exp(u - u.groupby(g).transform("max")) / np.exp(u - u.groupby(g).transform("max")).groupby(g).transform("sum")


def metrics(df: pd.DataFrame, p: pd.Series, label: str) -> dict:
    d = df.assign(p=p.values)
    d["rank"] = d.groupby("event_id").p.rank(ascending=False, method="first")
    w = d[d.chosen == 1]
    n = d.groupby("event_id").size()
    return {
        "model": label, "events": len(w),
        "top1": (w["rank"] <= 1).mean(), "top3": (w["rank"] <= 3).mean(),
        "top10": (w["rank"] <= 10).mean(), "median_rank": w["rank"].median(),
        "mean_p_winner": w.p.mean(), "log_loss": -np.log(w.p.clip(1e-12)).mean(),
        "uniform_log_loss": np.log(n).mean(), "median_pool": n.median(),
    }


def main() -> None:
    src = DATA / "choice_rows_enriched.csv.gz"
    src = src if src.exists() else DATA / "choice_rows.csv.gz"
    df = pd.read_csv(src, parse_dates=["event_date"], low_memory=False)
    df = df[~df.event_id.astype(str).str.startswith("PENDING")].reset_index(drop=True)
    F, cols = make_features(df)
    train = (df.event_date < SPLIT_DATE).values
    mu, sd = F[train].mean(), F[train].std().replace(0, 1)
    X = ((F - mu) / sd).values
    y = df.chosen.values
    g = df.event_id.values

    beta = fit(X[train], y[train], g[train])
    coef = pd.DataFrame({"feature": cols, "beta_std": beta, "beta_raw": beta / sd.values}) \
        .sort_values("beta_std", key=np.abs, ascending=False)
    print(coef.to_string(index=False))
    coef.to_csv(RES / "clogit_coefficients.csv", index=False)

    p_all = predict(X, beta, g)
    rows = []
    for split, mask in (("train", train), ("test", ~train)):
        sub = df[mask].reset_index(drop=True)
        rows.append({**metrics(sub, p_all[mask].reset_index(drop=True), "clogit"), "split": split})
        # baselines
        big = -sub.groupby("event_id").est_float_mcap.rank(ascending=False)
        pb = np.exp(big * 5) / np.exp(big * 5).groupby(sub.event_id).transform("sum")
        rows.append({**metrics(sub, pb, "largest_cap"), "split": split})
        mid = sub.in_mid400.astype(float).fillna(0) * 1000 - sub.groupby("event_id").est_float_mcap.rank(ascending=False)
        pm = np.exp((mid - mid.groupby(sub.event_id).transform("max")))
        pm = pm / pm.groupby(sub.event_id).transform("sum")
        rows.append({**metrics(sub, pm, "largest_mid400_first"), "split": split})
    m = pd.DataFrame(rows)
    print(m.to_string(index=False))
    m.to_csv(RES / "clogit_metrics.csv", index=False)
    df.assign(p=p_all.values)[["event_id", "event_date", "name", "chosen", "p", "est_float_mcap",
                               "in_mid400"]].to_csv(RES / "clogit_predictions.csv.gz", index=False)
    json.dump({"split_date": str(SPLIT_DATE.date()), "l2": L2, "features": cols},
              open(RES / "clogit_config.json", "w"), indent=1)


if __name__ == "__main__":
    main()
