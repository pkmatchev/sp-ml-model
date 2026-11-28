"""
Live forecast: train both models on every past addition (3-year half-life weighting, same
settings as eval_rolling.py) and score the PENDING candidate pool built by build_events.py
(the pool as of PENDING_DATE, using the latest holdings snapshot).

Output: results/next_addition_candidates.csv  (rank, name, probabilities, key inputs)
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

from eval_rolling import clogit_probs, event_weights, gbt_probs
from model_clogit import make_features

ROOT = Path(__file__).resolve().parent
DATA, RES = ROOT / "data", ROOT / "results"


def main() -> None:
    df = pd.read_csv(DATA / "choice_rows_enriched.csv.gz", parse_dates=["event_date", "period_end"],
                     low_memory=False)
    df = df.sort_values(["event_date", "event_id"], kind="stable").reset_index(drop=True)
    pend = df.event_id.astype(str).str.startswith("PENDING").values
    if not pend.any():
        sys.exit("no PENDING pool in choice rows; rerun build_events.py")
    F, cols = make_features(df)
    y, g, dates = df.chosen.values, df.event_id.values, df.event_date
    train = ~pend
    year = df.event_date[pend].iloc[0].year + 1          # weights relative to the pending date
    w = event_weights(g, dates.values, train, year)
    out = df.loc[pend, ["name", "period_end", "est_float_mcap", "total_mcap", "threshold", "in_mid400",
                        "sector", "viability_ok", "ni_missing", "years_listed", "no_us_gaap", "cik"]].copy()
    out["p_logit"] = clogit_probs(F, y, g, train, pend, w)
    out["p_gbt"] = gbt_probs(F, y, g, dates.values, train, pend, year)
    out["p_avg"] = (out.p_logit + out.p_gbt) / 2
    out = out.sort_values("p_avg", ascending=False)
    out.insert(0, "rank", np.arange(1, len(out) + 1))
    out["total_mcap_bn"] = (out.total_mcap / 1e9).round(1)
    out["x_minimum"] = (out.total_mcap / out.threshold).round(2)
    flags = []
    for r in out.itertuples():
        f = []
        if r.years_listed < 1:
            f.append("listed<12m (S&P needs 12m)")
        if bool(r.no_us_gaap) or (r.ni_missing and pd.isna(r.cik)):
            f.append("no US 10-K earnings found (foreign filer?)")
        elif r.viability_ok is False or (not r.ni_missing and not r.viability_ok):
            f.append("fails profitability rule")
        flags.append("; ".join(f))
    out["rule_flags"] = flags
    keep = ["rank", "name", "p_avg", "p_logit", "p_gbt", "total_mcap_bn", "x_minimum", "in_mid400", "sector",
            "viability_ok", "ni_missing", "years_listed", "rule_flags", "period_end"]
    out[keep].to_csv(RES / "next_addition_candidates.csv", index=False)
    show = out[keep].head(15).copy()
    for c in ("p_avg", "p_logit", "p_gbt"):
        show[c] = (show[c] * 100).round(1)
    print(f"pending pool: {pend.sum()} candidates, snapshot {out.period_end.iloc[0]}")
    print(show[["rank", "name", "p_avg", "p_logit", "p_gbt", "total_mcap_bn", "x_minimum", "in_mid400",
                "rule_flags"]].to_string(index=False))
    print(f"top-5 total probability: {out.p_avg.head(5).sum():.1%}, top-10: {out.p_avg.head(10).sum():.1%}")


if __name__ == "__main__":
    main()
