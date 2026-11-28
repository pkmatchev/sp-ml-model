"""
Gradient-boosted trees (XGBoost) for S&P 500 additions, compared with the
conditional logit on the same data and test window.

  train   events before VALID_START          (2010-2018)
  valid   VALID_START <= events < SPLIT_DATE  (2019-2020): choose settings, early stopping,
                                              and a softmax temperature for calibration
  final   refit on train+valid with the chosen settings, test on events >= SPLIT_DATE

Scores are turned into probabilities with a per-event softmax: p_i = exp(s_i/T) / sum_j exp(s_j/T).

On macOS without Homebrew's libomp, run with
  DYLD_FALLBACK_LIBRARY_PATH=<venv>/lib/python3.x/site-packages/sklearn/.dylibs
"""
from __future__ import annotations

import itertools
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from scipy.optimize import minimize_scalar

from model_clogit import make_features, metrics

ROOT = Path(__file__).resolve().parent
DATA, RES = ROOT / "data", ROOT / "results"
SPLIT_DATE = pd.Timestamp(os.environ.get("SPLIT_DATE", "2021-01-01"))
VALID_START = pd.Timestamp(os.environ.get("VALID_START", "2019-01-01"))
SEED = 0


def dmatrix(F: pd.DataFrame, y: np.ndarray, g: np.ndarray) -> xgb.DMatrix:
    d = xgb.DMatrix(F.values, label=y, feature_names=list(F.columns))
    _, sizes = np.unique(g, return_counts=True)        # rows must be grouped contiguously
    d.set_group(sizes)
    return d


def softmax_by(scores: np.ndarray, g: np.ndarray, T: float) -> pd.Series:
    s = pd.Series(scores / T)
    s = s - s.groupby(g).transform("max")
    e = np.exp(s)
    return e / e.groupby(g).transform("sum")


def winner_logloss(p: pd.Series, y: np.ndarray) -> float:
    return float(-np.log(p[y == 1].clip(1e-12)).mean())


def fit_temperature(scores, g, y) -> float:
    r = minimize_scalar(lambda lt: winner_logloss(softmax_by(scores, g, np.exp(lt)), y),
                        bounds=(-4, 4), method="bounded")
    return float(np.exp(r.x))


def main() -> None:
    src = DATA / "choice_rows_enriched.csv.gz"
    df = pd.read_csv(src, parse_dates=["event_date"], low_memory=False)
    df = df[~df.event_id.astype(str).str.startswith("PENDING")]
    df = df.sort_values(["event_date", "event_id"], kind="stable").reset_index(drop=True)
    F, cols = make_features(df)
    y, g = df.chosen.values, df.event_id.values
    tr = (df.event_date < VALID_START).values
    va = ((df.event_date >= VALID_START) & (df.event_date < SPLIT_DATE)).values
    te = (df.event_date >= SPLIT_DATE).values
    print(f"events: train {len(set(g[tr]))}, valid {len(set(g[va]))}, test {len(set(g[te]))}")

    dtr, dva = dmatrix(F[tr], y[tr], g[tr]), dmatrix(F[va], y[va], g[va])
    grid = {"objective": ["rank:pairwise", "rank:ndcg", "binary:logistic"],
            "max_depth": [2, 3, 4], "min_child_weight": [1, 5], "eta": [0.05]}
    best = None
    for vals in itertools.product(*grid.values()):
        params = dict(zip(grid.keys(), vals), subsample=0.8, colsample_bytree=0.8,
                      reg_lambda=1.0, seed=SEED, eval_metric="ndcg@10" if vals[0] != "binary:logistic" else "logloss")
        bst = xgb.train(params, dtr, num_boost_round=1000, evals=[(dva, "valid")],
                        early_stopping_rounds=50, verbose_eval=False)
        s = bst.predict(dva, iteration_range=(0, bst.best_iteration + 1), output_margin=True)
        T = fit_temperature(s, g[va], y[va])
        ll = winner_logloss(softmax_by(s, g[va], T), y[va])
        if best is None or ll < best["valid_logloss"]:
            best = {"params": params, "rounds": bst.best_iteration + 1, "T": T, "valid_logloss": ll}
    print("best settings:", json.dumps({k: v for k, v in best.items() if k != "params"}),
          {k: best["params"][k] for k in grid})

    # refit on train + valid, same settings and number of rounds
    trva = tr | va
    final = xgb.train(best["params"], dmatrix(F[trva], y[trva], g[trva]), num_boost_round=best["rounds"])
    s_all = final.predict(xgb.DMatrix(F.values, feature_names=cols), output_margin=True)
    p_all = softmax_by(s_all, g, best["T"])

    rows = []
    for split, mask in (("train+valid", trva), ("test", te)):
        sub = df[mask].reset_index(drop=True)
        rows.append({**metrics(sub, p_all[mask].reset_index(drop=True), "gbt"), "split": split})
    m = pd.DataFrame(rows)
    clog = pd.read_csv(RES / "clogit_metrics.csv")
    print(pd.concat([m, clog[clog.model == "clogit"]]).to_string(index=False))
    m.to_csv(RES / "gbt_metrics.csv", index=False)

    imp = pd.Series(final.get_score(importance_type="gain")).reindex(cols).fillna(0).sort_values(ascending=False)
    print("\nfeature importance (gain):\n" + (imp / imp.sum()).round(3).to_string())
    (imp / imp.sum()).rename("gain_share").to_csv(RES / "gbt_importance.csv")
    df.assign(p=p_all.values)[["event_id", "event_date", "name", "chosen", "p", "est_float_mcap",
                               "in_mid400"]].to_csv(RES / "gbt_predictions.csv.gz", index=False)
    final.save_model(RES / "gbt_model.json")
    json.dump({**{k: v for k, v in best.items() if k != "params"}, "params": best["params"],
               "split_date": str(SPLIT_DATE.date()), "valid_start": str(VALID_START.date())},
              open(RES / "gbt_config.json", "w"), indent=1)


if __name__ == "__main__":
    main()
