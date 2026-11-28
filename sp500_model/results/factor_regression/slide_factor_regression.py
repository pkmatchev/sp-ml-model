"""Slide chart: Fama-French 5 + momentum loadings (daily) for Top 7, all candidates and the S&P 500."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

HERE = Path(__file__).parent
d = pd.read_csv(HERE / "factor_regressions.csv")
d = d[(d.freq == "daily") & (d.model == "FF5+MOM")].set_index("portfolio")
INK, INK2, GRID, BG = "#0b0b0b", "#52514e", "#e4e3df", "#ffffff"
BLUE, ORANGE, GRAY = "#2a78d6", "#eb6834", "#a8a7a1"
plt.rcParams.update({"font.family": ["Helvetica Neue", "DejaVu Sans"], "font.size": 13, "text.color": INK})
F = [("Mkt-RF", "Market (beta)", "moves with the stock market"),
     ("MOM", "Momentum", "recent winners"),
     ("SMB", "Size", "+ small caps / − large caps"),
     ("HML", "Value", "+ cheap / − expensive stocks"),
     ("RMW", "Profitability", "+ robust / − weak profits"),
     ("CMA", "Investment", "+ conservative / − aggressive growers")]
P = [("top7_eq", "Top 7 candidates", BLUE), ("pool_eq", "All candidates", ORANGE), ("SPY", "S&P 500", GRAY)]
fig, ax = plt.subplots(figsize=(13.33, 7.5), dpi=200, facecolor=BG)
fig.subplots_adjust(left=0.27, right=0.70, top=0.76, bottom=0.17)
fig.text(0.035, 0.945, "After adjusting for six factors, Top 7 still beats all candidates by about 8.5% a year", fontsize=21, fontweight="bold", va="top")
fig.text(0.035, 0.885, "Factor loadings from a Fama-French 5-factor + momentum regression of daily returns, Jan 2014 – Sep 2026",
         fontsize=13.5, color=INK2, va="top")
h = 0.26
for i, (f, lab, sub) in enumerate(F):
    for j, (p, plab, c) in enumerate(P):
        v, t = d.at[p, f], d.at[p, f + "_t"]
        y = i + (j - 1) * h
        ax.barh(y, v, height=h * 0.86, color=c, zorder=3)
        txt = f"{v:+.2f}" + ("" if abs(t) >= 2 else " (n.s.)")
        ax.text(v + (0.03 if v >= 0 else -0.03), y, txt, ha="left" if v >= 0 else "right", va="center",
                fontsize=11, color=INK if p == "top7_eq" else INK2, fontweight="bold" if p == "top7_eq" else "normal")
ax.set_yticks(range(len(F)))
ax.set_yticklabels([""] * len(F))
for i, (f, lab, sub) in enumerate(F):
    ax.text(-0.83, i - 0.08, lab, ha="right", va="center", fontsize=14, fontweight="bold")
    ax.text(-0.83, i + 0.22, sub, ha="right", va="center", fontsize=11, color=INK2)
ax.invert_yaxis(); ax.set_xlim(-0.75, 1.35)
ax.axvline(0, color=INK2, lw=1, zorder=4)
for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
ax.tick_params(length=0); ax.grid(axis="x", color=GRID, lw=0.8); ax.set_axisbelow(True)
ax.set_xlabel("Loading (exposure to the factor)", color=INK2)
fig.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=c) for _, _, c in P], labels=[l for _, l, _ in P],
           loc="upper left", bbox_to_anchor=(0.27, 0.84), ncol=3, frameon=False, fontsize=12.5)
# alpha panel
x0 = 0.735
fig.text(x0, 0.74, "Return not explained by factors\n(alpha, % a year)", fontsize=14, fontweight="bold", va="top")
rows = [("Top 7 candidates", "top7_eq", BLUE), ("Top 10 candidates", "top10_eq", BLUE), ("All candidates", "pool_eq", ORANGE),
        ("S&P 500", "SPY", GRAY), ("Top 7 minus all candidates", "top7_eq-pool", BLUE), ("Top 10 minus all candidates", "top10_eq-pool", BLUE)]
for k, (lab, p, c) in enumerate(rows):
    y = 0.62 - k * 0.075 - (0.03 if k >= 4 else 0)
    a, t = d.at[p, "alpha_ann_pct"], d.at[p, "alpha_t"]
    fig.text(x0, y, lab, fontsize=12.5, va="center")
    fig.text(0.965, y, f"{a:+.1f}%", fontsize=14, fontweight="bold", ha="right", va="center", color=INK)
    fig.text(0.965, y - 0.03, f"t = {t:.1f}", fontsize=10.5, ha="right", va="center", color=INK2)
fig.text(x0, 0.175, "t ≥ 2 ≈ statistically significant at 5%", fontsize=10.5, color=INK2)
fig.text(0.035, 0.025, "Factors: Kenneth French data library (Mkt-RF, SMB, HML, RMW, CMA, momentum). Newey-West standard errors (5 lags); "
         "(n.s.) = |t| < 2. Monthly returns give the same picture.\n"
         "Backtest: model's top candidates, equal weight, rebalanced at each prediction, 10 bp per trade side; prices from Yahoo Finance (survivorship flatters all-candidates by ~1%/yr).",
         fontsize=10, color=INK2, va="bottom")
fig.savefig(HERE / "slide_factor_regression.png", facecolor=BG)
print("ok")
