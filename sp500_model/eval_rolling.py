"""
Rolling (walk-forward) evaluation: for each test year Y, train only on additions before
Jan 1 of Y and predict the additions in Y. Pools all test years for a more stable estimate
than a single split.

Models: conditional logit, XGBoost pairwise ranker (fixed settings from model_gbt's
validation: depth 2, eta 0.05, 80 rounds; softmax temperature fitted on the two most
recent training years with a model trained on the years before them), and their average.

Run:  python eval_rolling.py [first_test_year]
Outputs results/rolling_metrics.csv, results/rolling_by_year.csv, results/rolling_predictions.csv.gz
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb

from model_clogit import fit, make_features, metrics, predict
from model_gbt import dmatrix, fit_temperature, softmax_by

ROOT = Path(__file__).resolve().parent
DATA, RES = ROOT / "data", ROOT / "results"
GBT_PARAMS = {"objective": "rank:pairwise", "max_depth": 2, "min_child_weight": 1, "eta": 0.05,
              "subsample": 0.8, "colsample_bytree": 0.8, "reg_lambda": 1.0, "seed": 0}
GBT_ROUNDS = int(__import__("os").environ.get("GBT_ROUNDS", "80"))
GBT_PARAMS["max_depth"] = int(__import__("os").environ.get("GBT_DEPTH", "2"))
GBT_PARAMS["eta"] = float(__import__("os").environ.get("GBT_ETA", "0.05"))


HALF_LIFE = float(__import__("os").environ.get("HALF_LIFE", "3"))   # years; 0 = no decay


def event_weights(g, dates, train, year):
    """Exponential time-decay weight per training event (recent events count more)."""
    if HALF_LIFE <= 0:
        return None
    d = pd.Series(pd.to_datetime(dates[train]), index=g[train]).groupby(level=0).first()
    age = (pd.Timestamp(f"{year}-01-01") - d).dt.days / 365.25
    return (0.5 ** (age / HALF_LIFE)).to_dict()


def clogit_probs(F, y, g, train, test, w=None):
    mu, sd = F[train].mean(), F[train].std().replace(0, 1)
    X = ((F - mu) / sd).values
    beta = fit(X[train], y[train], g[train], w)
    return predict(X[test], beta, g[test]).values


def gbt_probs(F, y, g, dates, train, test, year):
    inner_tr = train & (dates < pd.Timestamp(f"{year - 2}-01-01"))
    inner_va = train & ~inner_tr
    T = 1.0
    if inner_tr.sum() and inner_va.sum():
        b0 = xgb.train(GBT_PARAMS, dmatrix(F[inner_tr], y[inner_tr], g[inner_tr]), GBT_ROUNDS)
        s = b0.predict(xgb.DMatrix(F[inner_va].values, feature_names=list(F.columns)), output_margin=True)
        T = fit_temperature(s, g[inner_va], y[inner_va])
    dtr = dmatrix(F[train], y[train], g[train])
    w = event_weights(g, dates, train, year)
    if w is not None:
        codes = pd.unique(g[train])
        dtr.set_weight(np.array([w[c] for c in codes]))
    b = xgb.train(GBT_PARAMS, dtr, GBT_ROUNDS)
    s = b.predict(xgb.DMatrix(F[test].values, feature_names=list(F.columns)), output_margin=True)
    return softmax_by(s, g[test], T).values


def main() -> None:
    first = int(sys.argv[1]) if len(sys.argv) > 1 else 2014
    last = int(sys.argv[2]) if len(sys.argv) > 2 else 2100
    tag = sys.argv[3] if len(sys.argv) > 3 else "rolling"
    df = pd.read_csv(DATA / "choice_rows_enriched.csv.gz", parse_dates=["event_date"], low_memory=False)
    df = df[~df.event_id.astype(str).str.startswith("PENDING")]
    df = df.sort_values(["event_date", "event_id"], kind="stable").reset_index(drop=True)
    F, cols = make_features(df)
    y, g, dates = df.chosen.values, df.event_id.values, df.event_date
    preds = []
    for year in range(first, min(last, df.event_date.dt.year.max()) + 1):
        train = (dates < pd.Timestamp(f"{year}-01-01")).values
        test = (dates.dt.year == year).values
        if not test.sum() or train.sum() == 0:
            continue
        keep = [c for c in ("event_id", "event_date", "name", "chosen", "derived") if c in df]
        sub = df.loc[test, keep].copy()
        w = event_weights(g, dates.values, train, year)
        sub["p_logit"] = clogit_probs(F, y, g, train, test, w)
        sub["p_gbt"] = gbt_probs(F, y, g, dates.values, train, test, year)
        sub["p_avg"] = (sub.p_logit + sub.p_gbt) / 2
        sub["test_year"] = year
        preds.append(sub)
    P = pd.concat(preds, ignore_index=True)
    P.to_csv(RES / f"{tag}_predictions.csv.gz", index=False)

    rows, by_year = [], []
    for col in ("p_logit", "p_gbt", "p_avg"):
        m = metrics(P, P[col], col)
        r = P.assign(r=P.groupby("event_id")[col].rank(ascending=False, method="first"))
        w = r[r.chosen == 1]
        m["top5"] = (w.r <= 5).mean()
        rows.append(m)
        for yv, gy in P.groupby("test_year"):
            mm = metrics(gy.reset_index(drop=True), gy[col].reset_index(drop=True), col)
            by_year.append({"year": yv, **mm})
    M = pd.DataFrame(rows)
    print(M[["model", "events", "top1", "top3", "top5", "top10", "median_rank", "log_loss",
             "uniform_log_loss"]].round(3).to_string(index=False))
    M.to_csv(RES / f"{tag}_metrics.csv", index=False)
    Y = pd.DataFrame(by_year)
    Y.to_csv(RES / f"{tag}_by_year.csv", index=False)
    print(Y[Y.model == "p_avg"][["year", "events", "top1", "top3", "top10", "log_loss"]].round(2).to_string(index=False))


if __name__ == "__main__":
    main()
