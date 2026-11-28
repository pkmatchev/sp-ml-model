"""
Factor regressions of the backtest portfolios on the Fama-French factors plus momentum
(Ken French data library, free).

  r_p - rf = alpha + b1 (Mkt-RF) + b2 SMB + b3 HML + b4 RMW + b5 CMA + b6 MOM + e

Models: CAPM, Carhart 4-factor (FF3 + MOM), FF5 + MOM. Daily returns with Newey-West
(5-lag) standard errors; monthly returns as a check. Factor data run to the end of the
latest CRSP update, so the sample ends there (not Nov 2026).

Run:  python backtest/factor_regression.py  -> results/factor_regression/*.csv
"""
from __future__ import annotations

import io
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm

ROOT = Path(__file__).resolve().parents[1]
FR = ROOT / "data/raw/french"
OUT = ROOT / "results/factor_regression"
OUT.mkdir(parents=True, exist_ok=True)
PORTS = ["top3_eq", "top5_eq", "top7_eq", "top10_eq", "top20_eq", "top7_mcap", "top10_mcap", "top10_prob",
         "rank21-50_eq", "pool_eq", "MDY", "SPY"]
MODELS = {"CAPM": ["Mkt-RF"], "Carhart4": ["Mkt-RF", "SMB", "HML", "MOM"],
          "FF5+MOM": ["Mkt-RF", "SMB", "HML", "RMW", "CMA", "MOM"]}


def read_french(name: str, monthly: bool) -> pd.DataFrame:
    lines = (FR / name).read_text(errors="ignore").splitlines()
    start = next(i for i, l in enumerate(lines) if l.startswith(","))
    body = [lines[start]]
    for l in lines[start + 1:]:
        k = l.split(",")[0].strip()
        if not k.isdigit() or (monthly and len(k) != 6):
            break
        body.append(l)
    d = pd.read_csv(io.StringIO("\n".join(body)))
    d = d.rename(columns={d.columns[0]: "date"}).rename(columns=lambda c: c.strip())
    d["date"] = pd.to_datetime(d.date.astype(str), format="%Y%m" if monthly else "%Y%m%d")
    if monthly:
        d["date"] = d.date + pd.offsets.MonthEnd(0)
    d = d.set_index("date").astype(float) / 100
    return d.rename(columns={"Mom": "MOM"})


def factors(monthly: bool) -> pd.DataFrame:
    sfx = "" if monthly else "_daily"
    f = read_french(f"F-F_Research_Data_5_Factors_2x3{sfx}.csv", monthly)
    m = read_french(f"F-F_Momentum_Factor{sfx}.csv", monthly)
    return f.join(m, how="inner")


def regress(R: pd.DataFrame, F: pd.DataFrame, freq: str, lags: int, ann: int) -> pd.DataFrame:
    d = R.join(F, how="inner").dropna()
    rows = []
    for p in PORTS:
        y = d[p] if p.endswith("-pool") else d[p] - d.RF
        for mname, cols in MODELS.items():
            X = sm.add_constant(d[cols])
            r = sm.OLS(y, X).fit(cov_type="HAC", cov_kwds={"maxlags": lags})
            row = {"freq": freq, "portfolio": p, "model": mname, "n": int(r.nobs),
                   "start": d.index.min().date(), "end": d.index.max().date(),
                   "alpha_ann_pct": 100 * r.params["const"] * ann, "alpha_t": r.tvalues["const"],
                   "r2": r.rsquared}
            for c in cols:
                row[c] = r.params[c]
                row[c + "_t"] = r.tvalues[c]
            rows.append(row)
    return pd.DataFrame(rows)


def main() -> None:
    c = pd.read_csv(ROOT / "results/backtest/portfolio_curves.csv.gz", parse_dates=["Date"]).set_index("Date")
    lvl = c[PORTS]                                           # file holds growth of $1
    daily = lvl.pct_change().dropna(how="all")
    print("check SPY growth of $1:", round(float(lvl.SPY.iloc[-1]), 2))
    for k in ("top7_eq", "top10_eq"):                         # long top-k, short all candidates
        daily[f"{k}-pool"] = daily[k] - daily["pool_eq"]
        PORTS.append(f"{k}-pool")
    monthly = (1 + daily).resample("ME").prod() - 1
    for k in ("top7_eq", "top10_eq"):
        monthly[f"{k}-pool"] = monthly[k] - monthly["pool_eq"]
    out = pd.concat([regress(daily, factors(False), "daily", 5, 252),
                     regress(monthly, factors(True), "monthly", 3, 12)], ignore_index=True)
    out.to_csv(OUT / "factor_regressions.csv", index=False)
    show = out[out.model == "FF5+MOM"]
    cols = ["freq", "portfolio", "alpha_ann_pct", "alpha_t", "Mkt-RF", "SMB", "HML", "RMW", "CMA", "MOM", "r2"]
    print(show[cols].round(2).to_string(index=False))
    print(out[out.model != "FF5+MOM"][["freq", "portfolio", "model", "alpha_ann_pct", "alpha_t", "Mkt-RF", "r2"]].round(2).to_string(index=False))
    print("sample:", out.start.iloc[0], "to", out.end.iloc[0])


if __name__ == "__main__":
    main()
