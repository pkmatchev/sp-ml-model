"""
Build a quarter-end panel of U.S. stocks from Vanguard holdings:
  one row per (period_end, company) with estimated float market cap, price,
  membership flags (in S&P 500 / MidCap 400 / SmallCap 600 funds) and sector.

Inputs
  data/nport_holdings.csv.gz            (2019+, has CUSIP)
  data/vanguard_html_holdings.csv.gz    (pre-2019 and N-CSR sector headings; names only)
  data/anchor_shares.csv                (to scale fund positions to company size)
Output
  data/panel.csv.gz

Company identity: CUSIP-6 (issuer) where available, otherwise a normalised name
key. Names are also used to link the two eras.
"""
from __future__ import annotations

import html
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"

_SUFFIX = re.compile(
    r"\b(incorporated|inc|corporation|corp|company|co|ltd|limited|plc|holdings?|group|the|"
    r"class [a-c]|cl [a-c]|new|lp|l p|n v|nv|sa|s a|ag|se|trust|reit|shares|common|stock|com)\b")


def name_key(s: str) -> str:
    s = html.unescape(html.unescape(s or "")).lower()
    s = re.sub(r"\((?:\d{1,2}|[a-z])\)", " ", s).replace("&", " and ")   # footnote markers "(1)", "(a)"
    s = re.sub(r"/[a-z]{2,3}$", "", s)          # "Carlyle Group Inc/The", "/DE"
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    s = _SUFFIX.sub(" ", s)
    return re.sub(r"\s+", " ", s).strip()


def load_nport() -> pd.DataFrame:
    df = pd.read_csv(DATA / "nport_holdings.csv.gz", dtype={"cusip": str})
    df = df[(df.asset_cat == "EC") & (df.units == "NS")]
    df["source"] = "nport"
    return df


def load_html() -> pd.DataFrame | None:
    p = DATA / "vanguard_html_holdings.csv.gz"
    if not p.exists():
        return None
    df = pd.read_csv(p)
    df["source"] = "html"
    return df


def fraction_held(tsm: pd.DataFrame) -> pd.Series:
    """Per period: fund shares held / company shares outstanding, median over anchors."""
    anc = pd.read_csv(DATA / "anchor_shares.csv", parse_dates=["as_of"])
    anc = anc[anc.shares_out > 1e7]
    out = {}
    for period, g in tsm.groupby("period_end"):
        pe = pd.Timestamp(period)
        fr = []
        for nm, a in anc.groupby("name"):
            # nearest share count reported within +-100 days of the period end
            a = a.assign(gap=(a.as_of - pe).abs()).sort_values("gap")
            if a.gap.iloc[0] > pd.Timedelta(days=100):
                continue
            hit = g[g["key"].str.startswith(name_key(nm))]
            if len(hit) == 0:
                continue
            fr.append(hit.shares.max() / a.shares_out.iloc[0])
        if fr:
            fr = np.array(fr)
            med = np.median(fr)
            fr = fr[np.abs(np.log(fr / med)) < 0.3]      # drop misparsed anchors
            out[period] = float(np.median(fr))
    return pd.Series(out, name="frac_held")


def main() -> None:
    parts = [load_nport()]
    html_rows = load_html()
    if html_rows is not None:
        have = set(zip(parts[0].fund, parts[0].period_end))
        parts.append(html_rows[[(f, p) not in have for f, p in zip(html_rows.fund, html_rows.period_end)]])
    h = pd.concat(parts, ignore_index=True)
    for c in ("sector", "cusip", "inv_country"):
        if c not in h:
            h[c] = np.nan
    h["name"] = h["name"].fillna("").map(lambda x: html.unescape(html.unescape(x)))
    h["key"] = h["name"].map(name_key)
    h["cusip6"] = h.get("cusip", pd.Series(index=h.index, dtype=str)).str[:6]

    # Universe snapshots: Total Stock Market (Mar/Jun/Sep/Dec) plus Russell 3000 fund
    # (different fiscal calendar) where TSM has no report for that date.
    uni = []
    tsm_periods = set(h.period_end[h.fund == "TSM"])
    for fund in ("TSM", "R3000"):
        u = h[h.fund == fund].copy()
        if fund != "TSM":
            u = u[~u.period_end.isin(tsm_periods)]
        if not len(u):
            continue
        fr = fraction_held(u)
        print(f"fraction of float held by {fund} fund:\n", fr.describe().round(4).to_string(), file=sys.stderr)
        u = u.merge(fr, left_on="period_end", right_index=True, how="inner")
        u["universe_fund"] = fund
        uni.append(u)
    tsm = pd.concat(uni, ignore_index=True)
    # Aggregate share classes of one issuer (same cusip6 or same name key).
    tsm["issuer"] = tsm["cusip6"].where(tsm["cusip6"].notna() & (tsm["cusip6"] != ""), "nm:" + tsm["key"])
    agg = (tsm.groupby(["period_end", "issuer"])
              .agg(name=("name", "first"), key=("key", "first"), cusip=("cusip", "first"),
                   value_usd=("value_usd", "sum"), price=("price", "first"),
                   inv_country=("inv_country", "first"), sector=("sector", "first"),
                   frac_held=("frac_held", "first"), n_lines=("name", "size"),
                   universe_fund=("universe_fund", "first"))
              .reset_index())
    agg["est_float_mcap"] = agg["value_usd"] / agg["frac_held"]

    # Membership flags from the index funds (match by cusip6, then by name key).
    # Funds report on different fiscal calendars, so each panel period uses the fund's
    # latest report on or before it (at most 95 days old).
    # Sources in priority order (Vanguard first; iShares S&P 400/600 funds fill 2004-2010).
    SOURCES = [("in_sp500", ["VFIAX500"]), ("in_mid400", ["MID400", "MID400_ISH"]),
               ("in_sml600", ["SML600", "SML600_ISH"])]
    for col, funds in SOURCES:
        amap, src = {}, {}
        for fund in funds:
            f = h[h.fund == fund]
            if not len(f):
                continue
            fper = np.array(sorted(pd.to_datetime(f.period_end.unique())))
            for p in agg.period_end.unique():
                if p in amap:
                    continue
                pt = pd.Timestamp(p)
                prior = fper[fper <= pt]
                if len(prior) and (pt - prior[-1]).days <= 95:
                    amap[p] = str(pd.Timestamp(prior[-1]).date())
                    src[p] = fund
        sel = h[h.fund.isin(funds)]
        fc = sel[sel.cusip6.notna() & (sel.cusip6 != "")]
        by_c = set(zip(fc.fund, fc.period_end, fc.cusip6))
        by_k = set(zip(sel.fund, sel.period_end, sel.key))
        agg[col] = [(((src[p], amap[p], c) in by_c) or ((src[p], amap[p], k) in by_k)) if p in amap
                    else np.nan
                    for p, c, k in zip(agg.period_end, agg.cusip.fillna("").str[:6], agg.key)]
        agg[col + "_asof"] = agg.period_end.map(amap)
        agg[col + "_src"] = agg.period_end.map(src)

    agg.sort_values(["period_end", "est_float_mcap"], ascending=[True, False]).to_csv(
        DATA / "panel.csv.gz", index=False)
    print(agg.groupby("period_end").agg(n=("issuer", "size"), sp500=("in_sp500", "sum"),
                                        mid400=("in_mid400", "sum")).to_string(), file=sys.stderr)


if __name__ == "__main__":
    main()
