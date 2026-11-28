"""
Factor weights over the walk-forward training: refits, for each test year Y, exactly the
models eval_rolling.py uses (trained on additions before Jan 1 of Y, 3-year half-life) and
records
  - conditional logit standardized coefficients (effect of +1 s.d. of the input on log-odds),
  - XGBoost total gain per input, as a share of that year's total.

Run:  python factor_weights.py   -> results/factor_weights/{logit_coefs,gbt_gain,check}.csv
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb

from eval_rolling import GBT_PARAMS, GBT_ROUNDS, event_weights
from model_clogit import fit, make_features, predict
from model_gbt import dmatrix

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "results/factor_weights"
OUT.mkdir(parents=True, exist_ok=True)


def main() -> None:
    df = pd.read_csv(ROOT / "data/choice_rows_enriched.csv.gz", parse_dates=["event_date"], low_memory=False)
    df = df[~df.event_id.astype(str).str.startswith("PENDING")]
    df = df.sort_values(["event_date", "event_id"], kind="stable").reset_index(drop=True)
    F, cols = make_features(df)
    y, g, dates = df.chosen.values, df.event_id.values, df.event_date
    ref = pd.read_csv(ROOT / "results/rolling_v2_predictions.csv.gz")
    coefs, gains, check = [], [], []
    for year in range(2014, dates.dt.year.max() + 1):
        train = (dates < pd.Timestamp(f"{year}-01-01")).values
        test = (dates.dt.year == year).values
        if not test.sum():
            continue
        w = event_weights(g, dates.values, train, year)
        mu, sd = F[train].mean(), F[train].std().replace(0, 1)
        X = ((F - mu) / sd).values
        beta = fit(X[train], y[train], g[train], w)
        coefs.append({"year": year, "n_train_events": len(pd.unique(g[train])), **dict(zip(cols, beta))})
        p = predict(X[test], beta, g[test]).values
        r = ref[ref.test_year == year].p_logit.values
        check.append({"year": year, "max_abs_diff_p_logit": float(np.abs(p - r).max()) if len(r) == len(p) else np.nan})
        dtr = dmatrix(F[train], y[train], g[train])
        codes = pd.unique(g[train])
        dtr.set_weight(np.array([w[c] for c in codes]))
        b = xgb.train(GBT_PARAMS, dtr, GBT_ROUNDS)
        gn = b.get_score(importance_type="total_gain")
        tot = sum(gn.values())
        gains.append({"year": year, **{c: gn.get(c, 0.0) / tot for c in cols}})
    pd.DataFrame(coefs).to_csv(OUT / "logit_coefs.csv", index=False)
    pd.DataFrame(gains).to_csv(OUT / "gbt_gain.csv", index=False)
    pd.DataFrame(check).to_csv(OUT / "check.csv", index=False)
    print(pd.DataFrame(check).to_string(index=False))
    print(pd.DataFrame(coefs).set_index("year").T.round(2).to_string())
    print(pd.DataFrame(gains).set_index("year").T.round(2).to_string())


if __name__ == "__main__":
    main()
