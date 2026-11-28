"""
Portfolio backtest of the S&P 500 addition model (walk-forward predictions, 2014-2026).

Two views:

A. Event study (per opening). For each addition, buy the model's top-k candidates
   ENTRY trading days before the effective date and sell at the close the day before it
   (when index funds buy). Returns are reported raw and in excess of MDY (S&P MidCap 400 ETF)
   and SPY. This answers "how much does a top-k basket gain around one opening?", but it
   assumes you know an opening is coming ~1 month ahead, which is often not true.

B. Always-invested portfolio (investable). Rebalance into the top-k of each new prediction
   ENTRY trading days before each effective date, hold until the next rebalance (buy and hold
   between rebalances; stocks that stop trading are held as cash at their last price).
   Compared with MDY and SPY over the same days, after COST bps per side on turnover.

Weights: equal ("eq") or proportional to the model's probability ("prob"). Candidates without a
Yahoo price are dropped and the remaining weights rescaled; coverage is reported.

Run:  python backtest/run_backtest.py   -> results/backtest/*.csv and a printed summary
"""
from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA, RES = ROOT / "data" / "backtest", ROOT / "results" / "backtest"
RES.mkdir(parents=True, exist_ok=True)
KS = [1, 2, 3, 5, 7, 10, 15, 20]
# (label, best rank, worst rank): top-k baskets, a placebo band, and the whole priced pool
SELS = [(f"top{k}", 1, k) for k in KS] + [("rank21-50", 21, 50), ("pool", 1, 10**9)]
ENTRY = int(os.environ.get("ENTRY", "20"))      # trading days before the effective date (ENTRY_MODE=fixed)
# "snapshot" (default): buy on the first trading day after the holdings snapshot the model used,
# so no price move the model saw happens after the purchase
ENTRY_MODE = os.environ.get("ENTRY_MODE", "snapshot")
COST = float(os.environ.get("COST_BPS", "10")) / 1e4
START = os.environ.get("START", "2014-01-01")


def load():
    tm = pd.read_csv(DATA / "ticker_map.csv", parse_dates=["event_date"])
    tm = tm[tm.event_date >= START]
    d = pd.read_csv(ROOT / "data/choice_rows_enriched.csv.gz", low_memory=False,
                    usecols=["event_id", "name", "est_float_mcap", "growth_4q", "growth_1q"])
    tm = tm.merge(d.drop_duplicates(["event_id", "name"]), on=["event_id", "name"], how="left")
    rank_by = os.environ.get("RANK_BY", "model")
    if rank_by != "model":
        # simple baselines: rank the same pool by size or by past growth instead of the model
        col = {"size": "est_float_mcap", "growth4q": "growth_4q", "growth1q": "growth_1q"}[rank_by]
        tm["rank"] = tm.groupby("event_id")[col].rank(ascending=False, method="first", na_option="bottom")
        tm["p_avg"] = 1.0 / tm["rank"]              # schedule() re-ranks by p_avg
    px = pd.read_csv(DATA / "prices.csv.gz", index_col=0, parse_dates=True).sort_index()
    px = px[px.index >= "2013-06-01"]
    if os.environ.get("FILL"):
        # robustness: price Yahoo-missing names from Vanguard's reported holdings prices
        import sys
        sys.path.insert(0, str(ROOT))
        from build_panel import name_key
        h = pd.read_csv(DATA / "holdings_prices.csv.gz", index_col=0, parse_dates=True)
        cal = px.index
        h.index = cal[cal.searchsorted(h.index).clip(0, len(cal) - 1)]
        h = h[~h.index.duplicated(keep="last")].reindex(cal).ffill()
        px = px.join(h)
        miss = tm.ticker.isna()
        tm.loc[miss, "ticker"] = "H:" + tm.loc[miss, "name"].map(name_key)
        tm.loc[~tm.ticker.isin(px.columns), "ticker"] = np.nan
    return tm, px


def day_index(cal: pd.DatetimeIndex, d) -> int:
    """Position of the first trading day on or after d."""
    return int(cal.searchsorted(pd.Timestamp(d)))


def entry_index(cal: pd.DatetimeIndex, g: pd.DataFrame, e: int) -> int:
    if ENTRY_MODE == "fixed":
        return e - ENTRY
    snap = pd.to_datetime(g.period_end).max()
    i = int(cal.searchsorted(snap, side="right"))       # first trading day after the snapshot
    return min(max(i, e - 60), e - 2)


def weights(sub: pd.DataFrame, scheme: str) -> pd.Series:
    """eq = equal; prob = model probability; mcap = float market cap at the snapshot."""
    val = {"eq": np.ones(len(sub)), "prob": sub.p_avg.values, "mcap": sub.est_float_mcap.values}[scheme]
    w = pd.Series(val, index=sub.ticker).fillna(0)
    w = w.groupby(level=0).sum()
    return w / w.sum()


# ---------------------------------------------------------------- A. event study
def event_study(tm, px) -> pd.DataFrame:
    cal = px["SPY"].dropna().index
    rows = []
    for eid, g in tm.groupby("event_id"):
        e = day_index(cal, g.event_date.iloc[0])
        i0 = entry_index(cal, g, e)
        if i0 < 0 or e >= len(cal):
            continue
        t0, t1 = cal[i0], cal[e - 1]
        ret = px.loc[t1] / px.loc[t0] - 1
        bench = {b: ret.get(b, np.nan) for b in ("MDY", "SPY")}
        win = g[g.chosen == 1]
        win_t = win.ticker.iloc[0] if len(win) and isinstance(win.ticker.iloc[0], str) else None
        for k, lo, hi in SELS:
            top = g[g["rank"].between(lo, hi)]
            have = top[top.ticker.map(lambda t: isinstance(t, str) and pd.notna(ret.get(t, np.nan)))]
            if have.empty:
                continue
            for scheme in ("eq", "prob", "mcap"):
                w = weights(have, scheme)
                r = float((w * ret[w.index]).sum())
                rows.append({"event_id": eid, "event_date": g.event_date.iloc[0], "year": g.event_date.iloc[0].year,
                             "k": k, "w": scheme, "ret": r, "mdy": bench["MDY"], "spy": bench["SPY"],
                             "coverage": len(have) / len(top),
                             "winner_in_topk": bool((top.chosen == 1).any()),
                             "winner_priced": win_t is not None and pd.notna(ret.get(win_t, np.nan)),
                             "winner_ret": ret.get(win_t, np.nan) if win_t else np.nan})
    ev = pd.DataFrame(rows)
    ev["xs_mdy"], ev["xs_spy"] = ev.ret - ev.mdy, ev.ret - ev.spy
    pool = ev[(ev.k == "pool") & (ev.w == "eq")].set_index("event_id").ret
    ev["xs_pool"] = ev.ret - ev.event_id.map(pool)
    return ev


def summarize_events(ev: pd.DataFrame) -> pd.DataFrame:
    def f(d):
        x = d.xs_mdy
        return pd.Series({"events": len(d), "mean_ret": d.ret.mean(), "mean_xs_mdy": x.mean(),
                          "median_xs_mdy": x.median(), "t_stat": x.mean() / x.std(ddof=1) * np.sqrt(len(x)),
                          "pct_beat_mdy": (x > 0).mean(), "mean_xs_spy": d.xs_spy.mean(),
                          "mean_xs_pool": d.xs_pool.mean(),
                          "t_xs_pool": d.xs_pool.mean() / d.xs_pool.std(ddof=1) * np.sqrt(len(d)),
                          "xs_mdy_when_hit": x[d.winner_in_topk].mean(), "xs_mdy_when_miss": x[~d.winner_in_topk].mean(),
                          "hit_rate": d.winner_in_topk.mean(), "coverage": d.coverage.mean()})
    order = {lab: i for i, (lab, _, _) in enumerate(SELS)}
    out = ev.groupby(["w", "k"]).apply(f, include_groups=False).reset_index()
    return out.sort_values(["w", "k"], key=lambda c: c.map(order) if c.name == "k" else c)


# ---------------------------------------------------------------- B. always invested
def schedule(tm, cal) -> list[tuple[pd.Timestamp, pd.DataFrame]]:
    """Rebalance dates and the ranked candidates to hold from each date."""
    out = []
    for d, g in tm.groupby("event_date"):
        e = day_index(cal, d)
        i0 = entry_index(cal, g, e)
        if i0 < 0 or e >= len(cal):
            continue
        r = cal[i0]
        # several openings on one date: average the probabilities, re-rank
        agg = g.groupby("name").agg(p_avg=("p_avg", "mean"), ticker=("ticker", "first"),
                                    est_float_mcap=("est_float_mcap", "mean")).reset_index()
        agg["rank"] = agg.p_avg.rank(ascending=False, method="first")
        out.append((r, agg.sort_values("rank")))
    out.sort(key=lambda x: x[0])
    dedup = []
    for r, g in out:                     # later prediction on the same rebalance day wins
        if dedup and dedup[-1][0] == r:
            dedup[-1] = (r, g)
        else:
            dedup.append((r, g))
    return dedup


def run_portfolio(sched, px, lo, hi, scheme) -> tuple[pd.Series, float, float]:
    """Daily returns of the strategy; also average coverage and turnover per rebalance."""
    cal = px["SPY"].dropna().index
    pxf = px.ffill(limit=None)
    daily, cov, turns = [], [], []
    prev_w = pd.Series(dtype=float)
    for i, (r, g) in enumerate(sched):
        end = sched[i + 1][0] if i + 1 < len(sched) else cal[-1]
        days = cal[(cal >= r) & (cal <= end)]
        if len(days) < 2:
            continue
        top = g[g["rank"].between(lo, hi)]
        ok = top[top.ticker.map(lambda t: isinstance(t, str) and t in px and pd.notna(px.at[r, t]))]
        cov.append(len(ok) / max(len(top), 1))
        if ok.empty:
            w = pd.Series({"MDY": 1.0})              # nothing priced: park in the benchmark
        else:
            w = weights(ok, scheme)
        turn = w.subtract(prev_w, fill_value=0).abs().sum() / 2
        turns.append(turn)
        p = pxf.loc[days, w.index]
        value = (p / p.iloc[0]).mul(w, axis=1).sum(axis=1)
        rets = value.pct_change().iloc[1:]
        rets.iloc[0] -= 2 * turn * COST          # buy + sell legs of the turnover
        daily.append(rets)
        last = p.iloc[-1] / p.iloc[0] * w
        prev_w = last / last.sum()
    s = pd.concat(daily)
    s = s[~s.index.duplicated()]
    return s, float(np.mean(cov)), float(np.mean(turns))


def stats(r: pd.Series) -> dict:
    v = (1 + r).cumprod()
    yrs = (r.index[-1] - r.index[0]).days / 365.25
    dd = (v / v.cummax() - 1).min()
    return {"total_return": v.iloc[-1] - 1, "cagr": v.iloc[-1] ** (1 / yrs) - 1,
            "vol": r.std() * np.sqrt(252), "sharpe": r.mean() / r.std() * np.sqrt(252), "max_drawdown": dd}


def main() -> None:
    tm, px = load()
    ev = event_study(tm, px)
    ev.to_csv(RES / "event_returns.csv", index=False)
    se = summarize_events(ev)
    se.to_csv(RES / "event_summary.csv", index=False)
    pd.set_option("display.width", 200)
    ev.assign(days=1).groupby("event_id").first()
    print(f"A. EVENT STUDY (entry={ENTRY_MODE}): buy top-k, sell the day before the addition")
    print(se.round(4).to_string(index=False))

    cal = px["SPY"].dropna().index
    sched = schedule(tm, cal)
    first, last = sched[0][0], cal[-1]
    bench = px.loc[(px.index >= first) & (px.index <= last), ["MDY", "SPY", "RSP"]].pct_change().iloc[1:]
    rows, yearly, curves = [], {}, {}
    for b in bench:
        rows.append({"strategy": b, "k": None, "w": None, **stats(bench[b])})
        yearly[b] = bench[b].groupby(bench.index.year).apply(lambda x: (1 + x).prod() - 1)
        curves[b] = (1 + bench[b]).cumprod()
    pool, _, _ = run_portfolio(sched, px, 1, 10**9, "eq")
    pool = pool[pool.index > first]
    for scheme in ("eq", "prob", "mcap"):
        for k, lo, hi in SELS:
            if scheme != "eq" and not k.startswith("top"):
                continue
            r, cov, turn = run_portfolio(sched, px, lo, hi, scheme)
            r = r[r.index > first]
            xs = r - bench.MDY.reindex(r.index)
            xp = r - pool.reindex(r.index)
            name = f"{k}_{scheme}"
            rows.append({"strategy": name, "k": k, "w": scheme, **stats(r),
                         "xs_vs_mdy_ann": xs.mean() * 252, "info_ratio": xs.mean() / xs.std() * np.sqrt(252),
                         "xs_vs_pool_ann": xp.mean() * 252, "ir_vs_pool": xp.mean() / xp.std() * np.sqrt(252),
                         "coverage": cov, "turnover_per_rebal": turn})
            yearly[name] = r.groupby(r.index.year).apply(lambda x: (1 + x).prod() - 1)
            curves[name] = (1 + r).cumprod()
    pf = pd.DataFrame(rows)
    pf.to_csv(RES / "portfolio_summary.csv", index=False)
    pd.DataFrame(yearly).to_csv(RES / "portfolio_by_year.csv")
    pd.DataFrame(curves).to_csv(RES / "portfolio_curves.csv.gz")
    print(f"\nB. ALWAYS INVESTED: {len(sched)} rebalances {first.date()} -> {last.date()}, cost {COST*1e4:.0f} bps/side")
    print(pf.round(3).to_string(index=False))
    print("\nby year:\n" + pd.DataFrame(yearly).round(3).to_string())


if __name__ == "__main__":
    main()
