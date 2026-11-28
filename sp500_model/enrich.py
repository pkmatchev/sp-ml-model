"""
Add fundamentals from SEC XBRL frames to the choice rows.

Linking: XBRL filers are matched to holdings by normalised company name
(build_panel.name_key). Frames carry the filer's *current* name, so companies that
were renamed may not link; those rows get NaN fundamentals (and a missing flag).

Point-in-time rule: only quarters that ended at least 60 days before the event
date are used (approximate 10-Q / 10-K filing lag).

Adds to data/choice_rows_enriched.csv.gz:
  ni_ttm, ni_last_q, n_pos_q8, viability_ok (TTM>0 and last quarter>0), ni_missing,
  shares_out, total_mcap (max of price*shares and float estimate)
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

from build_panel import name_key
from pit_earnings import load_facts, ttm_features

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
LAG_DAYS = 60
DROP_NON_GAAP = __import__("os").environ.get("DROP_NON_GAAP", "0") == "1"


def quarterly_ni() -> pd.DataFrame:
    ni = pd.read_csv(DATA / "xbrl_net_income.csv")
    q = ni[ni.kind == "Q"].copy()
    q["year"] = q.period.str[:4].astype(int)
    q["qn"] = q.period.str[-1].astype(int)
    fy = ni[ni.kind == "FY"].copy()
    fy["year"] = fy.period.astype(int)
    # derive Q4 = FY - (Q1+Q2+Q3) where Q4 itself is missing
    have = q.pivot_table(index=["cik", "year"], columns="qn", values="val", aggfunc="first")
    fyv = fy.set_index(["cik", "year"]).val
    j = have.join(fyv.rename("fy"), how="inner")
    need = j[j.get(4).isna() & j[[1, 2, 3]].notna().all(1)] if 4 in j else j[j[[1, 2, 3]].notna().all(1)]
    q4 = (need.fy - need[[1, 2, 3]].sum(1)).rename("val").reset_index()
    q4["qn"] = 4
    ends = fy.set_index(["cik", "year"]).end
    q4["end"] = [ends.get((c, y)) for c, y in zip(q4.cik, q4.year)]
    out = pd.concat([q[["cik", "year", "qn", "end", "val"]], q4[["cik", "year", "qn", "end", "val"]]])
    out["end"] = pd.to_datetime(out.end)
    return out.sort_values(["cik", "end"])


def name_to_cik() -> dict[str, int]:
    ni = pd.read_csv(DATA / "xbrl_net_income.csv", usecols=["cik", "entity"])
    sh = pd.read_csv(DATA / "xbrl_shares.csv", usecols=["cik", "entity"])
    e = pd.concat([ni, sh]).drop_duplicates()
    e["key"] = e.entity.fillna("").map(name_key)
    e = e[e.key != ""]
    counts = e.groupby("key").cik.nunique()
    e = e[e.key.isin(counts[counts == 1].index)]          # drop ambiguous names
    return dict(zip(e.key, e.cik))


def unique_map(keys: pd.Series, ciks: pd.Series) -> dict:
    d = pd.DataFrame({"k": keys, "c": ciks}).dropna().drop_duplicates()
    d = d[d.k != ""]
    n = d.groupby("k").c.nunique()
    d = d[d.k.isin(n[n == 1].index)]
    return dict(zip(d.k, d.c.astype(int)))


def link_ciks(rows: pd.DataFrame) -> pd.Series:
    """CIK for each row: (1) CUSIP via the free CIK-CUSIP map, (2) name key seen with a
    linked CUSIP in N-PORT holdings (carries links back to the name-only HTML era),
    (3) current or former SEC filer names, (4) XBRL frame entity names."""
    cmap = pd.read_csv(DATA / "raw" / "github" / "cik_cusip.csv", dtype=str).dropna(subset=["cik", "cusip6"])
    cmap["cik"] = cmap.cik.astype(float).astype(int)
    c6 = cmap.groupby("cusip6").cik.agg(lambda s: s.value_counts().index[0]).to_dict()
    cik = rows.get("cusip", pd.Series(index=rows.index, dtype=str)).astype(str).str[:6].map(c6)
    src = pd.Series(np.where(cik.notna(), "cusip", None), index=rows.index)

    npt = pd.read_csv(DATA / "nport_holdings.csv.gz", usecols=["name", "cusip"], dtype=str).dropna()
    npt["key"] = npt.name.map(name_key)
    npt["cik"] = npt.cusip.str[:6].map(c6)
    k_np = unique_map(npt.key, npt.cik)
    fill = cik.isna() & rows.key.isin(k_np)
    cik[fill] = rows.key[fill].map(k_np)
    src[fill] = "nport_name"

    fn = DATA / "filer_names.csv"
    if fn.exists():
        names = pd.read_csv(fn)
        names["key"] = names.name.fillna("").map(name_key)
        k_fn = unique_map(names.key, names.cik)
        fill = cik.isna() & rows.key.isin(k_fn)
        cik[fill] = rows.key[fill].map(k_fn)
        src[fill] = "sec_names"
    k_fr = name_to_cik()
    fill = cik.isna() & rows.key.isin(k_fr)
    cik[fill] = rows.key[fill].map(k_fr)
    src[fill] = "frame_names"
    print("CIK link source (rows):\n" + src.value_counts(dropna=False).to_string(), file=sys.stderr)
    return cik.astype(float)


def main() -> None:
    rows = pd.read_csv(DATA / "choice_rows.csv.gz", parse_dates=["event_date", "period_end"], low_memory=False,
                       dtype={"cusip": str})
    rows["event_date"] = pd.to_datetime(rows.event_date, format="mixed")
    rows["cik"] = link_ciks(rows)
    print(f"linked to XBRL filer: {rows.cik.notna().mean():.1%} of rows, "
          f"{rows[rows.chosen == 1].cik.notna().mean():.1%} of winners", file=sys.stderr)

    q = quarterly_ni()
    qs = {c: g for c, g in q.groupby("cik")}
    sh = pd.read_csv(DATA / "xbrl_shares.csv", parse_dates=["end"])
    shs = {c: g.sort_values("end") for c, g in sh.groupby("cik")}

    facts_path = DATA / "xbrl_ni_facts.csv.gz"
    facts = load_facts(facts_path) if facts_path.exists() else {}
    feats = []
    for cik, ed, pe in zip(rows.cik, rows.event_date, rows.period_end):
        r = {"ni_ttm": np.nan, "ni_last_q": np.nan, "n_pos_q8": np.nan, "shares_out": np.nan,
             "ni_source": None}
        if not np.isnan(cik) and int(cik) in facts:
            # point-in-time, as first reported, filed at least a week before the effective date
            t = ttm_features(facts[int(cik)], ed - pd.Timedelta(days=7))
            r.update({k: t[k] for k in ("ni_ttm", "ni_last_q", "n_pos_q8")})
            r["ni_source"] = "pit_facts"
        if not np.isnan(cik) and np.isnan(r["ni_ttm"]) and np.isnan(r["ni_last_q"]):
            g = qs.get(int(cik))
            r["ni_source"] = "frames" if g is not None else r["ni_source"]
            if g is not None:
                g = g[g.end <= ed - pd.Timedelta(days=LAG_DAYS)].drop_duplicates("end").tail(8)
                last4 = g.tail(4)
                if len(last4) == 4 and (last4.end.iloc[-1] - last4.end.iloc[0]).days < 300:
                    r["ni_ttm"] = last4.val.sum()
                if len(g):
                    r["ni_last_q"] = g.val.iloc[-1]
                    r["n_pos_q8"] = (g.val > 0).sum()
        if not np.isnan(cik):
            s = shs.get(int(cik))
            if s is not None:
                s = s[(s.end - pe).abs() <= pd.Timedelta(days=100)]
                if len(s):
                    r["shares_out"] = s.iloc[(s.end - pe).abs().argmin()].val
        feats.append(r)
    f = pd.DataFrame(feats, index=rows.index)
    rows = pd.concat([rows, f], axis=1)
    # Foreign private issuers (20-F, IFRS) file no us-gaap net income; S&P requires 10-K filers.
    gaap = set(facts) | set(qs)
    rows["no_us_gaap"] = rows.cik.notna() & ~rows.cik.fillna(-1).astype(int).isin(gaap)
    w0 = rows[rows.chosen == 1]
    print(f"no us-gaap filings: {rows.no_us_gaap.mean():.1%} of rows, {w0.no_us_gaap.mean():.1%} of winners "
          f"({int(w0.no_us_gaap.sum())})", file=sys.stderr)
    if DROP_NON_GAAP:
        rows = rows[~rows.no_us_gaap]
    rows["ni_missing"] = rows.ni_ttm.isna() | rows.ni_last_q.isna()
    rows["viability_ok"] = (rows.ni_ttm > 0) & (rows.ni_last_q > 0)
    rows["total_mcap"] = np.fmax(rows.est_float_mcap, rows.price * rows.shares_out)
    rows.to_csv(DATA / "choice_rows_enriched.csv.gz", index=False)
    w = rows[rows.chosen == 1]
    print(f"winners with NI data: {(~w.ni_missing).mean():.1%}; of those passing viability: "
          f"{w[~w.ni_missing].viability_ok.mean():.1%}; "
          f"pool rows passing viability (with data): {rows[~rows.ni_missing].viability_ok.mean():.1%}",
          file=sys.stderr)


if __name__ == "__main__":
    main()
