"""Long-form factor weights for the dashboard: results/backtest/charts/factor_weights.csv"""
import pandas as pd
from pathlib import Path
R = Path(__file__).resolve().parents[2] / "factor_weights"
L = pd.read_csv(R / "logit_coefs.csv").set_index("year").drop(columns="n_train_events")
G = pd.read_csv(R / "gbt_gain.csv").set_index("year")
# (feature, label, group, sign): rank features flipped so that + means "larger company favoured"
F = [
    ("log_rank_in_pool", "Size rank among all candidates", "Size", -1),
    ("log_rank_among_mid400", "Size rank within MidCap 400", "Size", -1),
    ("log_total_mcap_ratio", "Total market cap vs S&P minimum", "Size", 1),
    ("log_mcap_ratio", "Float market cap vs S&P minimum", "Size", 1),
    ("in_mid400", "MidCap 400 member", "Index membership", 1),
    ("log_q_in_mid400", "Time in MidCap 400", "Index membership", 1),
    ("in_sml600", "SmallCap 600 member", "Index membership", 1),
    ("was_in_sp500", "Former S&P 500 member", "Index membership", 1),
    ("log_years_above_cut", "Years above size cut, not added", "Index membership", 1),
    ("viability_fail", "Fails profitability rule", "Earnings", 1),
    ("n_pos_q8", "Profitable quarters (of last 8)", "Earnings", 1),
    ("ni_missing", "No earnings data", "Earnings", 1),
    ("earnings_yield", "Earnings yield", "Earnings", 1),
    ("growth_4q", "Market-cap growth, 4 quarters", "Growth", 1),
    ("growth_1q", "Market-cap growth, 1 quarter", "Growth", 1),
    ("multiclass_banned", "Multi-class shares (banned 2017-23)", "Rules", 1),
    ("sector_gap", "Sector underweight in S&P 500", "Sector", 1),
]
rows = []
for order, (f, lab, grp, s) in enumerate(F):
    for y in L.index:
        rows.append({"factor": lab, "group": grp, "order": order, "year": int(y),
                     "logit_coef": round(s * L.at[y, f], 4), "gbt_share": round(100 * G.at[y, f], 2)})
out = pd.DataFrame(rows)
out.to_csv(Path(__file__).parent / "factor_weights.csv", index=False)
print(out.groupby("year").gbt_share.sum().round(1).to_dict())
print(len(out))
