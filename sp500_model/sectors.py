"""
Sector features for the choice rows.

Sector of each company (as of the event's snapshot): the latest GICS sector heading
under which Vanguard's S&P funds (500 / MidCap 400 / SmallCap 600) listed it; falling
back to the Total Stock Market fund's heading (ICB-style 2013-2020, mapped), then SEC
SIC code (mapped). Labels are collapsed to 11 GICS-like sectors.

Features added to data/choice_rows_enriched.csv.gz (in place):
  sector, sector_gap         = sector weight in the S&P 1500 minus weight in the S&P 500
                               (positive -> sector under-represented in the S&P 500)
  same_sector_as_removed     = candidate's sector equals the removed company's sector
  sector_n_candidates        = number of pool candidates in the same sector
"""
from __future__ import annotations

import difflib
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from build_panel import name_key

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"

NORM = {
    "information technology": "IT", "technology": "IT",
    "financials": "Financials", "health care": "Health Care", "industrials": "Industrials",
    "consumer discretionary": "Cons Disc", "consumer services": "Cons Disc",
    "consumer staples": "Cons Staples", "consumer goods": "Cons Staples",
    "energy": "Energy", "oil & gas": "Energy", "utilities": "Utilities",
    "materials": "Materials", "basic materials": "Materials", "real estate": "Real Estate",
    "telecommunication services": "Comm Services", "telecommunications": "Comm Services",
    "communication services": "Comm Services",
}


def sic_sector(sic) -> str | None:
    try:
        s = int(sic)
    except (TypeError, ValueError):
        return None
    if 1000 <= s < 1500 or 2800 <= s < 2830 or 2840 <= s < 2900 or 3300 <= s < 3400 or 2600 <= s < 2700:
        return "Materials"
    if 1300 <= s < 1400 or 2900 <= s < 3000 or s in (4610, 4612, 4613, 4922, 4923):
        return "Energy"
    if 2830 <= s < 2840 or 3840 <= s < 3860 or 8000 <= s < 8100 or s == 8731:
        return "Health Care"
    if 3570 <= s < 3580 or 3600 <= s < 3700 or 7370 <= s < 7380 or 3820 <= s < 3830:
        return "IT"
    if 4800 <= s < 4900 or 2700 <= s < 2800 or 7810 <= s < 7820:
        return "Comm Services"
    if 4900 <= s < 5000:
        return "Utilities"
    if 6500 <= s < 6600 or s == 6798:
        return "Real Estate"
    if 6000 <= s < 6800:
        return "Financials"
    if 2000 <= s < 2200 or 5400 <= s < 5500 or s in (5912, 5331):
        return "Cons Staples"
    if 5000 <= s < 6000 or 2300 <= s < 2400 or 3700 <= s < 3720 or 7000 <= s < 8000 or 2500 <= s < 2600:
        return "Cons Disc"
    return "Industrials"


def main() -> None:
    rows = pd.read_csv(DATA / "choice_rows_enriched.csv.gz", parse_dates=["event_date", "period_end"],
                       low_memory=False)
    h = pd.read_csv(DATA / "vanguard_html_holdings.csv.gz", parse_dates=["period_end"], low_memory=False)
    h["key"] = h["name"].fillna("").map(name_key)
    h["sec"] = h["sector"].str.strip().str.lower().map(NORM)
    gics = h[h.fund.isin(["VFIAX500", "MID400", "SML600"]) & h.sec.notna()]
    tsm = h[(h.fund == "TSM") & h.sec.notna()]

    def latest_sector(src: pd.DataFrame) -> dict:
        s = src.sort_values("period_end")
        return {k: g[["period_end", "sec"]].values for k, g in s.groupby("key")}

    gl, tl = latest_sector(gics), latest_sector(tsm)
    sic = pd.read_csv(DATA / "cik_sic.csv")
    sic_map = dict(zip(sic.cik, sic.sic.map(sic_sector)))

    def sector_for(key, snap, cik):
        for table in (gl, tl):
            arr = table.get(key)
            if arr is not None:
                prior = arr[arr[:, 0] <= snap + pd.Timedelta(days=95)]
                use = prior if len(prior) else arr
                return use[-1, 1]
        if cik == cik and cik in sic_map:
            return sic_map[cik]
        return None

    rows["sector"] = [sector_for(k, s, c) for k, s, c in zip(rows.key, rows.period_end, rows.cik)]

    # sector weights: S&P 500 vs S&P 1500, from the latest GICS-labelled fund reports <= snapshot
    w_cache = {}

    def weights(snap):
        if snap in w_cache:
            return w_cache[snap]
        out = {}
        for fund in ("VFIAX500", "MID400", "SML600"):
            f = gics[(gics.fund == fund) & (gics.period_end <= snap + pd.Timedelta(days=95))]
            if not len(f):
                continue
            last = f[f.period_end == f.period_end.max()]
            # scale each fund's holdings to index market value via its weights
            out[fund] = last.groupby("sec").value_usd.sum() / last.value_usd.sum()
        w_cache[snap] = out
        return out

    gap, removed_sec = [], {}
    for eid, g in rows.groupby("event_id"):
        snap = g.period_end.iloc[0]
        w = weights(snap)
        if "VFIAX500" in w:
            sp = w["VFIAX500"]
            # S&P 1500 weights: approximate index caps by 500 : 400 : 600 ~ 82 : 12 : 6 (typical shares)
            mix = sp * 0.82
            if "MID400" in w:
                mix = mix.add(w["MID400"] * 0.12, fill_value=0)
            if "SML600" in w:
                mix = mix.add(w["SML600"] * 0.06, fill_value=0)
            mix = mix / mix.sum()
            gap.append(g.sector.map(lambda s: mix.get(s, np.nan) - sp.get(s, 0.0) if s else np.nan))
        else:
            gap.append(pd.Series(np.nan, index=g.index))
        rn = g.removed_name.iloc[0] if "removed_name" in g else None
        rk = name_key(rn) if isinstance(rn, str) else ""
        sec = None
        if rk:
            s5 = gics[(gics.fund == "VFIAX500") & (gics.period_end <= snap + pd.Timedelta(days=95))]
            cand = s5.drop_duplicates("key", keep="last")
            sc = cand.key.map(lambda x: difflib.SequenceMatcher(None, rk, x).ratio())
            if len(sc) and sc.max() >= 0.8:
                sec = cand.loc[sc.idxmax(), "sec"]
        removed_sec[eid] = sec
    rows["sector_gap"] = pd.concat(gap)
    rows["removed_sector"] = rows.event_id.map(removed_sec)
    rows["same_sector_as_removed"] = (rows.sector == rows.removed_sector) & rows.sector.notna()
    rows["sector_n_candidates"] = rows.groupby(["event_id", "sector"]).event_id.transform("size")
    rows.to_csv(DATA / "choice_rows_enriched.csv.gz", index=False)
    w = rows[rows.chosen == 1]
    print(f"sector known: rows {rows.sector.notna().mean():.1%}, winners {w.sector.notna().mean():.1%}; "
          f"removed sector known: {w.removed_sector.notna().mean():.1%}; "
          f"winner same sector as removed: {w.same_sector_as_removed.mean():.1%} "
          f"(pool avg {rows.same_sector_as_removed.mean():.1%})", file=sys.stderr)


if __name__ == "__main__":
    main()
