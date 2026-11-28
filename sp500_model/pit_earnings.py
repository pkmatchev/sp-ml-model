"""
Point-in-time quarterly net income from SEC XBRL facts (data/xbrl_ni_facts.csv.gz).

For a company and a cut-off date:
  1. keep facts filed before the cut-off;
  2. for each (start, end) keep the value as FIRST reported (earliest filing);
     concept priority NetIncomeLoss > ProfitLoss > ...AvailableToCommonStockholdersBasic;
  3. quarters = 3-month facts, plus quarters derived from year-to-date facts
     (e.g. Q4 = fiscal year - first nine months) when not reported directly.
Returns a Series of quarterly net income indexed by quarter end date.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

PRIORITY = {"NetIncomeLoss": 0, "ProfitLoss": 1, "NetIncomeLossAvailableToCommonStockholdersBasic": 2}


def load_facts(path) -> dict[int, pd.DataFrame]:
    f = pd.read_csv(path, parse_dates=["start", "end", "filed"])
    f["prio"] = f.concept.map(PRIORITY)
    f["days"] = (f.end - f.start).dt.days
    f = f[f.days.between(80, 380)]
    return {c: g.sort_values(["filed", "prio"]) for c, g in f.groupby("cik")}


def quarters_asof(g: pd.DataFrame, cutoff: pd.Timestamp) -> pd.Series:
    g = g[g.filed < cutoff]
    if g.empty:
        return pd.Series(dtype=float)
    # first-reported value per period; among same filing, preferred concept
    g = g.sort_values(["filed", "prio"]).drop_duplicates(["start", "end"], keep="first")
    q = {r.end: r.val for r in g[g.days.between(80, 100)].itertuples()}
    starts = {}
    for r in g.itertuples():
        starts.setdefault(r.start, []).append((r.end, r.val, r.days))
    # derive a quarter = longer YTD fact minus the YTD fact one quarter shorter (same start)
    for s, lst in starts.items():
        lst.sort()
        for (e1, v1, d1), (e2, v2, d2) in zip(lst[:-1], lst[1:]):
            if 80 <= (e2 - e1).days <= 100 and e2 not in q:
                q[e2] = v2 - v1
    return pd.Series(q).sort_index()


def ttm_features(g: pd.DataFrame | None, cutoff: pd.Timestamp) -> dict:
    out = {"ni_ttm": np.nan, "ni_last_q": np.nan, "n_pos_q8": np.nan, "ni_last_q_end": pd.NaT}
    if g is None:
        return out
    q = quarters_asof(g, cutoff)
    if q.empty:
        return out
    q.index = pd.to_datetime(q.index)
    q = q[q.index > cutoff - pd.Timedelta(days=800)]
    if q.empty:
        return out
    last8 = q.tail(8)
    last4 = q.tail(4)
    if len(last4) == 4 and (last4.index[-1] - last4.index[0]).days < 300:
        out["ni_ttm"] = float(last4.sum())
    out["ni_last_q"] = float(q.iloc[-1])
    out["ni_last_q_end"] = q.index[-1]
    out["n_pos_q8"] = int((last8 > 0).sum())
    return out
