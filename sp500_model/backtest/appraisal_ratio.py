"""Appraisal ratio (alpha / residual volatility) vs the market, and the Treynor-Black
mix of the strategy with the market. Uses the same factor files as factor_regression.py.
Run: python backtest/appraisal_ratio.py -> results/factor_regression/appraisal.csv"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import statsmodels.api as sm
sys.path.insert(0, str(Path(__file__).resolve().parent))
from factor_regression import factors, ROOT, OUT  # noqa: E402

c = pd.read_csv(ROOT / "results/backtest/portfolio_curves.csv.gz", parse_dates=["Date"]).set_index("Date")
PORTS = ["top5_eq", "top7_eq", "top10_eq", "top20_eq", "top7_mcap", "top10_mcap", "top10_prob"]
rows = []
for freq, ann, lags in (("daily", 252, 5), ("monthly", 12, 3)):
    lvl = c if freq == "daily" else c.resample("ME").last()
    r = lvl.pct_change().dropna(how="all")
    F = factors(freq == "monthly")
    d = r.join(F, how="inner").dropna(subset=["SPY"])
    mkt = d["Mkt-RF"]
    s_m = mkt.mean() / mkt.std() * np.sqrt(ann)
    for p in PORTS:
        y = d[p] - d.RF
        for model, cols in (("CAPM", ["Mkt-RF"]), ("FF5+MOM", ["Mkt-RF", "SMB", "HML", "RMW", "CMA", "MOM"])):
            fit = sm.OLS(y, sm.add_constant(d[cols])).fit(cov_type="HAC", cov_kwds={"maxlags": lags})
            a = fit.params["const"] * ann
            te = fit.resid.std() * np.sqrt(ann)
            ar = a / te
            row = {"freq": freq, "portfolio": p, "model": model, "alpha_pct": 100 * a, "resid_vol_pct": 100 * te,
                   "appraisal_ratio": ar, "alpha_t": fit.tvalues["const"], "beta": fit.params["Mkt-RF"],
                   "market_sharpe": s_m, "combined_sharpe": np.sqrt(s_m ** 2 + ar ** 2)}
            if model == "CAPM":   # Treynor-Black: weight on the active portfolio
                b = fit.params["Mkt-RF"]
                em, vm = mkt.mean() * ann, mkt.var() * ann
                w0 = (a / te ** 2) / (em / vm)
                row["tb_weight_active"] = w0 / (1 + (1 - b) * w0)
            rows.append(row)
out = pd.DataFrame(rows)
out.to_csv(OUT / "appraisal.csv", index=False)
print(out.round(2).to_string(index=False))
print("sample ends", d.index.max().date())
