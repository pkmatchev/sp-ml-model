"""Slide-ready factor charts (values printed on, no hover needed).
Reads factor_weights.csv; writes slide_factors_change.png and slide_factors_importance.png."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

HERE = Path(__file__).parent
d = pd.read_csv(HERE / "factor_weights.csv")
INK, INK2, GRID, BG = "#0b0b0b", "#52514e", "#e4e3df", "#ffffff"
BLUE, ORANGE, AQUA, YELLOW, GRAY = "#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#a8a7a1"
plt.rcParams.update({"font.family": ["Helvetica Neue", "DejaVu Sans"], "font.size": 13, "text.color": INK,
                     "axes.edgecolor": GRID, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK})

def title(fig, t, sub):
    fig.text(0.035, 0.945, t, fontsize=21, fontweight="bold", va="top")
    fig.text(0.035, 0.885, sub, fontsize=13.5, color=INK2, va="top")

# ---- 1. Dumbbell: choice-model weight, 2014 model vs 2026 model
SHOW = ["Size rank among all candidates", "Size rank within MidCap 400", "Total market cap vs S&P minimum",
        "Years above size cut, not added", "Market-cap growth, 4 quarters", "Former S&P 500 member",
        "Profitable quarters (of last 8)", "Multi-class shares (banned 2017-23)", "Time in MidCap 400",
        "Fails profitability rule"]
NICE = {"Size rank among all candidates": "Larger than other candidates",
        "Size rank within MidCap 400": "Larger than other MidCap 400 members",
        "Total market cap vs S&P minimum": "Total market cap vs S&P minimum*",
        "Years above size cut, not added": "Years big enough but not yet added",
        "Market-cap growth, 4 quarters": "Market-cap growth, past year",
        "Former S&P 500 member": "Former S&P 500 member",
        "Profitable quarters (of last 8)": "Profitable quarters (of last 8)",
        "Multi-class shares (banned 2017-23)": "Multi-class shares (banned 2017–23)",
        "Time in MidCap 400": "Years already in MidCap 400",
        "Fails profitability rule": "Fails S&P profitability rule"}
w = d.pivot(index="factor", columns="year", values="logit_coef").loc[SHOW]
w = w.assign(_s=w[2026]).sort_values("_s")
fig, ax = plt.subplots(figsize=(13.33, 7.5), dpi=200, facecolor=BG)
fig.subplots_adjust(left=0.30, right=0.95, top=0.72, bottom=0.18)
title(fig, "Size relative to rivals drives the model; failing the profitability rule now weighs heavily",
      "How much each input moves a company's chance of being added (choice model), 2014 model vs 2026 model")
ys = range(len(w))
ax.axvline(0, color=INK2, lw=1)
for y, (f, r) in zip(ys, w.iterrows()):
    a, b = r[2014], r[2026]
    hollow = f == "Total market cap vs S&P minimum"
    if abs(b - a) > 0.06:
        ax.annotate("", xy=(b, y), xytext=(a, y), arrowprops=dict(arrowstyle="-|>", color=GRAY, lw=1.8, shrinkA=6, shrinkB=7, mutation_scale=13))
    ax.scatter([a], [y], s=90, color=BG if hollow else GRAY, zorder=3, edgecolor=GRAY, lw=1.8)
    ax.scatter([b], [y], s=120, color=BLUE if b >= 0 else ORANGE, zorder=4, edgecolor=BG, lw=1.5)
    if abs(b - a) <= 0.06:   # barely moved: one label
        x0 = max(a, b) + 0.05
        ax.text(x0, y, f"{b:+.2f}", ha="left", va="center", fontsize=12, fontweight="bold")
        ax.text(x0 + 0.13, y, f"(2014: {a:+.2f})", ha="left", va="center", fontsize=11, color=INK2)
        continue
    for v, is26 in ((a, False), (b, True)):
        other = b if not is26 else a
        side = 1 if v > other else -1
        ax.text(v + side * 0.05, y, f"{v:+.2f}", ha="left" if side > 0 else "right", va="center", fontsize=12,
                color=INK if is26 else INK2, fontweight="bold" if is26 else "normal", bbox=dict(fc=BG, ec="none", pad=1), zorder=5)
ax.set_yticks(list(ys)); ax.set_yticklabels([NICE[f] for f in w.index], fontsize=13.5)
ax.set_xlim(-0.95, 1.35); ax.set_ylim(-0.7, len(w) + 0.1)
ax.tick_params(axis="y", length=0); ax.tick_params(axis="x", labelsize=11.5)
for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
ax.grid(axis="x", color=GRID, lw=0.8); ax.set_axisbelow(True)
ax.text(-0.03, len(w) - 0.35, "← lowers chance of being added", ha="right", va="bottom", color=ORANGE, fontsize=12.5, fontweight="bold")
ax.text(0.03, len(w) - 0.35, "raises chance of being added →", ha="left", va="bottom", color=BLUE, fontsize=12.5, fontweight="bold")
ax.set_xlabel("Change in log-odds of being added for a 1-standard-deviation increase in the input")
fig.legend(handles=[plt.Line2D([], [], marker="o", ls="", color=GRAY, ms=9, label="2014 model (trained on 204 additions, 2000–2013)", markeredgecolor=GRAY),
                    plt.Line2D([], [], marker="o", ls="", color=BLUE, ms=9, label="2026 model (trained on 398 additions, 2000–2025)")],
           loc="upper left", bbox_to_anchor=(0.29, 0.845), ncol=2, frameon=False, fontsize=12)
fig.text(0.035, 0.025, "*Total market cap could not be measured separately from float before 2019, so its 2014 value (hollow dot) is not meaningful.\n"
         "MidCap 400 membership itself is not shown: it acts jointly with rank within the MidCap 400.\n"
         "Each year's model is trained only on additions before that year, recent years weighted more (3-year half-life). Source: SEC filings, walk-forward refit.",
         fontsize=10, color=INK2, va="bottom")
fig.savefig(HERE / "slide_factors_change.png", facecolor=BG); plt.close(fig)

# ---- 2. Tree-model importance share over training years (lines, values printed at ends)
g = d.pivot(index="year", columns="factor", values="gbt_share")
groups = {"Larger than other MidCap 400 members": (["Size rank within MidCap 400"], BLUE),
          "Larger than other candidates": (["Size rank among all candidates"], ORANGE),
          "Total market cap vs S&P minimum*": (["Total market cap vs S&P minimum"], AQUA),
          "Float market cap vs S&P minimum": (["Float market cap vs S&P minimum"], YELLOW)}
used = sum((v[0] for v in groups.values()), [])
series = {k: g[v[0]].sum(axis=1) for k, v in groups.items()}
series["All 19 other inputs"] = 100 - sum(series.values())
cols = {**{k: v[1] for k, v in groups.items()}, "All 19 other inputs": GRAY}
fig, ax = plt.subplots(figsize=(13.33, 7.5), dpi=200, facecolor=BG)
fig.subplots_adjust(left=0.07, right=0.62, top=0.80, bottom=0.18)
title(fig, "Four size measures make up ~90% of the tree model's decisions",
      "Share of the tree model's (XGBoost) importance by input, for the model used in each year (%)")
yrs = g.index.values
ends = []
for k, s in series.items():
    ax.plot(yrs, s.values, color=cols[k], lw=2.6, marker="o", ms=6, markeredgecolor=BG, zorder=3)
    ends.append([s.iloc[-1], k, s.iloc[0]])
ends.sort()
pos = [e[0] for e in ends]
for i in range(1, len(pos)):
    pos[i] = max(pos[i], pos[i - 1] + 3.6)
for (v, k, v0), p in zip(ends, pos):
    ax.text(yrs[-1] + 0.3, p, f"{v:.0f}%", ha="left", va="center", fontsize=13, color=INK, fontweight="bold")
    ax.text(yrs[-1] + 1.05, p, f"{k}  (2014: {v0:.0f}%)", ha="left", va="center", fontsize=13, color=INK)
    ax.plot([yrs[-1], yrs[-1] + 0.25], [v, p], color=cols[k], lw=1)
ax.set_xlim(yrs[0] - 0.4, yrs[-1] + 0.2); ax.set_ylim(0, 55)
ax.set_xticks(yrs); ax.set_xticklabels([str(y) for y in yrs], fontsize=11.5)
ax.set_yticks([0, 10, 20, 30, 40, 50]); ax.set_yticklabels([f"{t}%" for t in [0, 10, 20, 30, 40, 50]], fontsize=11.5, color=INK2)
for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
ax.tick_params(length=0); ax.grid(axis="y", color=GRID, lw=0.8); ax.set_axisbelow(True)
ax.set_xlabel("Model used to pick candidates in this year (trained on additions before it)")
fig.text(0.035, 0.025, "*Total market cap becomes a separate input from 2020; before 2019 it could not be measured apart from float.  "
         "Importance = share of total gain in the tree model.\nRecent years weighted more in training (3-year half-life). Source: SEC filings, walk-forward refit.",
         fontsize=10, color=INK2, va="bottom")
fig.savefig(HERE / "slide_factors_importance.png", facecolor=BG); plt.close(fig)
print("ok")
