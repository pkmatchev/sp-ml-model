"""Point-in-time eligibility / selection rules for the indexes underlying VanEck GDX, GDXJ, SMH, OIH.

Stdlib only. See README.md for sources and caveats. Dates flagged approx=True are bracketed
(see README "≈" marks) and should not be treated as exact.

Public API
----------
rules_as_of(date, etf)                      -> dict (rule set in force; raises if none)
check_eligibility(snapshot, date, etf)      -> (bool, [reasons])   missing fields are SKIPPED
review_calendar(etf, year)                  -> list of review dicts (cut-off / effective dates)
select_constituents(candidates, date, etf)  -> list of selected ids (applies selection + buffers)

Snapshot fields (all optional; any missing field is skipped and reported as "SKIP ..."):
  is_member               bool   currently an index constituent (selects current-member thresholds)
  us_listed               bool   has a US exchange listing (the line being evaluated)
  exchange                str    e.g. "NYSE", "NASDAQ", "AMEX", "NYSE ARCA", "TSX", "ASX", "LSE AIM"
  listing_country         str    ISO-2 country code of the listing evaluated, e.g. "US", "CA", "AU", "RU"
  security_type           str    "common" | "adr" | "gdr" | "dr" | "lp" | "other"
  full_mcap_usd           float  full (not float-adjusted) market cap, USD
  free_float              float  free-float factor 0..1
  revenue_share           float  share 0..1 of revenue from the index industry
                                 (gold+silver mining/royalties/streaming; semis incl. equipment;
                                 upstream oil services/equipment/drilling)
  mineral_resource_share  float  share 0..1 of mineral resources in gold/silver (gold indexes, 2025+)
  project_potential_50pct bool   has mining projects that could give >=50% gold/silver revenue
  primarily_invests_gold  bool   (GDXJ 2009-2012 route iii)
  adv_shares_3m           float  3-month average daily volume, shares
  adv_shares_6m           float  6-month average daily volume, shares
  adtv_usd_3m             float  3-month average daily traded value, USD (current snapshot)
  adtv_usd_3m_hist        list   [current, prev quarter, prev-2 quarter] 3m ADTV, USD
  min_monthly_shares_6m   float  minimum monthly share volume over last 6 months
  avg_monthly_shares_6m   float  average monthly share volume over last 6 months
  avg_monthly_shares_6m_hist list [current, prev, prev-2] of avg_monthly_shares_6m
  trading_days            int    trading days since listing (IPO seasoning)
"""
from __future__ import annotations

import datetime as _dt
from typing import Any

D = _dt.date

# --------------------------------------------------------------------------------------
# Common building blocks
# --------------------------------------------------------------------------------------
MV_EXCLUDED_COUNTRIES_2024 = {"BH", "CN", "IN", "KW", "OM", "QA", "RU", "SA", "AE", "VN"}
MV_EXCLUDED_COUNTRIES_2025 = MV_EXCLUDED_COUNTRIES_2024 | {"LU"}  # Luxembourg added 2024-11-29 (GDXJ guide)
MV_EXCLUDED_SEGMENTS = {"PARIS EURONEXT AUCTION", "HAMBURG", "HAMBURGER BOERSE", "BERLIN", "BOERSE BERLIN",
                        "OSLO EURONEXT GROWTH", "LSE AIM", "AIM", "AIMI", "ASQ1", "ASQ2", "ASX1", "ASXN",
                        "SFM2", "SFM3", "SSQ3", "SSX3", "SSX4", "EQS"}

# MarketVector standard investability (documented in Global Equity Index Guide v6.59, 03.2024, and all
# individual guides 2024-2026). Start date for MVIS indexes before 2024 is approximate (see README).
MV_INVESTABILITY = {
    "new": {"free_float": 0.10, "mcap": 150e6, "adtv": 1.0e6, "adtv_quarters_all": 3,
            "monthly_shares": 250_000, "monthly_shares_quarters_all": 3},
    "current": {"free_float": 0.05, "mcap": 75e6, "adtv_floor": 0.2e6, "adtv_floor_k_of_3": 2,
                "adtv_or": 0.6e6, "monthly_shares_or": 200_000},
}

# Pre-2024 MVIS prospectus-level investability (2009-2014 prospectus text)
MVIS_EARLY_INVESTABILITY = {
    "new": {"mcap": 150e6, "adtv": 1.0e6, "monthly_shares_each_month": 250_000},
    "current": {"mcap": 75e6},  # "falls below $75 million ... no longer eligible"
}

# --------------------------------------------------------------------------------------
# Rule periods. 'start' inclusive (first trading day the index state applies), 'end' inclusive.
# --------------------------------------------------------------------------------------
_FAR = D(2099, 12, 31)

RULES: dict[str, list[dict[str, Any]]] = {
    "GDX": [
        {
            "id": "GDM_v1", "start": D(2006, 5, 16), "end": D(2013, 9, 20), "approx": False,
            "index": "Amex Gold Miners Index (GDM) / NYSE Arca Gold Miners Index (renamed ~2008-09)",
            "provider": "AMEX -> NYSE Euronext",
            "universe": "US", "allowed_exchanges": {"NYSE", "AMEX", "NYSE AMEX", "NYSE ARCA", "NASDAQ"},
            "security_types": {"common", "adr"},
            "industry": "gold_silver", "rev_min_new": None, "rev_min_current": None,
            "industry_note": "'involved primarily in mining for gold' - no numeric threshold published",
            "mcap_min_new": 100e6, "mcap_min_current": 100e6,
            "adv_shares_6m_min": 50_000,
            "selection": {"method": "all_eligible"},
            "weighting": "single<=20%; aggregate of >4.5% names <=50%; large/small split at 5%",
            "review": {"recon": "quarterly", "months": (3, 6, 9, 12), "cutoff": None,
                       "effective": "after close 3rd Friday"},
        },
        {
            "id": "GDM_v2", "start": D(2013, 9, 23), "end": D(2025, 9, 19), "approx": False,
            "index": "NYSE Arca Gold Miners Index (enhanced methodology)",
            "provider": "NYSE Euronext -> NYSE -> ICE Data Indices",
            "universe": "GLOBAL", "security_types": {"common", "adr", "gdr"},
            "industry": "gold_silver", "rev_min_new": None, "rev_min_current": None,
            "industry_note": "'involved primarily in mining for gold and silver'; silver-exposed names <=20% aggregate",
            "mcap_min_new": 750e6, "mcap_min_current": 450e6,
            "adv_shares_3m_min_new": 50_000, "adtv_min_new": 1.0e6,
            # deletion: ADV<30k shares AND ADTV<$600k (2014+ prospectus wording; 2013 supplement said "or")
            "deletion_liquidity": {"adv_shares_3m": 30_000, "adtv": 600_000, "logic": "and"},
            "selection": {"method": "all_eligible"},
            "weighting": "single<=20%; large group (>=5% start wt)=45%, small=55%; >4.5% names <=45%; silver<=20%",
            "review": {"recon": "quarterly", "months": (3, 6, 9, 12), "cutoff": None,
                       "effective": "open of first trading day after 3rd Friday"},
        },
        {
            "id": "MVGDX_q", "start": D(2025, 9, 22), "end": D(2026, 12, 20), "approx": False,
            "index": "MarketVector Global Gold Miners Index (MVGDX) - quarterly reconstitution",
            "provider": "MarketVector Indexes GmbH",
            "universe": "GLOBAL", "excluded_countries": MV_EXCLUDED_COUNTRIES_2025,
            "excluded_segments": MV_EXCLUDED_SEGMENTS, "security_types_excluded": {"lp"},
            "industry": "gold_silver", "rev_min_new": 0.50, "rev_min_current": 0.25,
            "allow_mineral_resource_route": True,
            "investability": MV_INVESTABILITY,
            "selection": {"method": "coverage", "core": 0.85, "buffer_upper": 0.98, "target": 0.90,
                          "min_count": 25, "rank_by": "ff_mcap"},
            "weighting": "large(>50% gold, >4.5%, top5..top9/10) capped 45%, each 5-20%; small <=4.5%; <50%-gold names <=20%",
            "review": {"recon": "quarterly", "months": (3, 6, 9, 12), "cutoff": "last business day of prior month",
                       "effective": "after close 3rd Friday"},
        },
        {
            "id": "MVGDX_sa", "start": D(2026, 12, 21), "end": _FAR, "approx": True,
            "index": "MarketVector Global Gold Miners Index (MVGDX) - semi-annual reconstitution (from Dec-2026 review)",
            "provider": "MarketVector Indexes GmbH",
            "universe": "GLOBAL", "excluded_countries": MV_EXCLUDED_COUNTRIES_2025,
            "excluded_segments": MV_EXCLUDED_SEGMENTS, "security_types_excluded": {"lp"},
            "industry": "gold_silver", "rev_min_new": 0.50, "rev_min_current": 0.25,
            "allow_mineral_resource_route": True,
            "investability": MV_INVESTABILITY,
            "selection": {"method": "coverage", "core": 0.85, "buffer_upper": 0.98, "target": 0.90,
                          "min_count": 25, "rank_by": "ff_mcap"},
            "weighting": "as MVGDX_q",
            "review": {"recon": "semi-annual", "months": (3, 9), "rebalance_months": (3, 6, 9, 12),
                       "cutoff": "last business day of Feb/Aug", "effective": "after close 3rd Friday",
                       "note": "497 of 2026-11-09: 'effective with the scheduled December 2026 review' - "
                               "exact first semi-annual cycle per MarketVector notice (approx)"},
        },
    ],
    "GDXJ": [
        {
            "id": "MVGDXJ_2009", "start": D(2009, 11, 10), "end": D(2013, 3, 15), "approx": True,
            "index": "Market Vectors Junior Gold Miners Index (4asset; MVIS from 2011-11-30)",
            "provider": "4asset-management -> MVIS (2011-11-30)",
            "universe": "GLOBAL", "security_types": {"common", "adr", "gdr", "dr"},
            "industry": "gold_silver", "rev_min_new": 0.50, "rev_min_current": 0.50,
            "allow_project_potential_route": True, "allow_primarily_invests_route": True,
            "investability_early": MVIS_EARLY_INVESTABILITY, "monthly_shares_mode": "each_month",
            "ipo_min_trading_days": 10,
            "selection": {"method": "unknown_small_mid", "note": "junior size band not disclosed (approx)"},
            "review": {"recon": "quarterly", "months": (3, 6, 9, 12), "effective": "close 3rd Friday"},
        },
        {
            "id": "MVGDXJ_80_98", "start": D(2013, 3, 18), "end": D(2017, 6, 16), "approx": True,
            "index": "Market Vectors Global Junior Gold Miners Index (renamed 2013-01-23)",
            "provider": "MVIS",
            "universe": "GLOBAL", "security_types": {"common", "adr", "gdr", "dr"},
            "industry": "gold_silver", "rev_min_new": 0.50, "rev_min_current": 0.50,
            "allow_project_potential_route": True,
            "investability_early": MVIS_EARLY_INVESTABILITY, "monthly_shares_mode": "average",
            "ipo_min_trading_days": 30,
            "selection": {"method": "junior_band", "lower": 0.80, "upper": 0.98,
                          "member_lower": 0.75, "member_upper": 0.99, "min_count": 25, "rank_by": "full_mcap"},
            "review": {"recon": "quarterly", "months": (3, 6, 9, 12), "cutoff": "end of month prior",
                       "effective": "close 3rd Friday"},
            "note": "start bracketed between May-2012 and Apr-2013 prospectuses; 80/98 band known from 2017 text",
        },
        {
            "id": "MVGDXJ_60_98", "start": D(2017, 6, 17), "end": D(2023, 6, 16), "approx": False,
            "index": "MVIS Global Junior Gold Miners Index",
            "provider": "MVIS / MarketVector (~2022)",
            "universe": "GLOBAL", "security_types": {"common", "adr", "gdr", "dr"},
            "industry": "gold_silver", "rev_min_new": 0.50, "rev_min_current": 0.50,
            "allow_project_potential_route": True,
            "investability_early": MVIS_EARLY_INVESTABILITY, "monthly_shares_mode": "average",
            "selection": {"method": "junior_band", "lower": 0.60, "upper": 0.98,
                          "member_lower": 0.55, "member_upper": 0.99, "min_count": 25, "rank_by": "full_mcap"},
            "review": {"recon": "quarterly", "months": (3, 6, 9, 12), "cutoff": "end of month prior",
                       "effective": "close 3rd Friday"},
            "note": "25%-for-members / MV standard investability may already apply in part of this period (approx)",
        },
        {
            "id": "MVGDXJ_sa", "start": D(2023, 6, 17), "end": D(2025, 6, 20), "approx": True,
            "index": "MVIS Global Junior Gold Miners Index",
            "provider": "MarketVector",
            "universe": "GLOBAL", "excluded_countries": MV_EXCLUDED_COUNTRIES_2024, "security_types_excluded": {"lp"},
            "universe_min_mcap": 50e6,
            "industry": "gold_silver", "rev_min_new": 0.50, "rev_min_current": 0.25,
            "allow_project_potential_route": True,
            "investability": MV_INVESTABILITY,
            "selection": {"method": "junior_band", "lower": 0.60, "upper": 0.98,
                          "member_lower": 0.55, "member_upper": 0.99, "min_count": 25, "rank_by": "full_mcap"},
            "weighting": "top5 fixed 7/6.5/6/5.5/5%, rest <=4.5%; silver <=4.5% each, <=20% total",
            "review": {"recon": "semi-annual", "months": (3, 9), "rebalance_months": (3, 6, 9, 12),
                       "cutoff": "last business day of Feb/Aug", "effective": "after close 3rd Friday"},
        },
        {
            "id": "MVGDXJ_2025", "start": D(2025, 6, 21), "end": _FAR, "approx": True,
            "index": "MVIS Global Junior Gold Miners Index (guide v1.02+)",
            "provider": "MarketVector",
            "universe": "GLOBAL", "excluded_countries": MV_EXCLUDED_COUNTRIES_2025,
            "excluded_segments": MV_EXCLUDED_SEGMENTS, "security_types_excluded": {"lp"},
            "universe_min_mcap": 50e6,
            "industry": "gold_silver", "rev_min_new": 0.50, "rev_min_current": 0.25,
            "allow_mineral_resource_route": True,
            "investability": MV_INVESTABILITY,
            "selection": {"method": "junior_band", "lower": 0.60, "upper": 0.98,
                          "member_lower": 0.55, "member_upper": 0.99, "min_count": 25, "rank_by": "full_mcap"},
            "weighting": "top5 fixed 7/6.5/6/5.5/5%, rest <=4.5%; <50%-gold names <=4.5% each, <=20% total",
            "review": {"recon": "semi-annual", "months": (3, 9), "rebalance_months": (3, 6, 9, 12),
                       "cutoff": "last business day of Feb/Aug", "effective": "after close 3rd Friday"},
        },
    ],
}


def _us25(etf: str, industry: str, name: str) -> list[dict[str, Any]]:
    holdrs_start = D(2000, 5, 1) if etf == "SMH" else D(2001, 2, 1)
    common_sel = {"method": "rank_sum_25", "top_n_universe": 50, "count": 25, "auto_rank": 10, "buffer_rank": 40}
    return [
        {"id": f"{etf}_HOLDRS", "start": holdrs_start, "end": D(2011, 12, 19), "approx": True,
         "index": f"Merrill Lynch {'Semiconductor' if etf == 'SMH' else 'Oil Service'} HOLDRS (fixed basket)",
         "universe": "FIXED_BASKET", "selection": {"method": "fixed_basket"},
         "note": "no eligibility/selection rules; basket changes only via corporate actions"},
        {"id": f"{etf}_MV25_2011", "start": D(2011, 12, 20), "end": D(2015, 3, 20), "approx": True,
         "index": f"Market Vectors US Listed {name} 25 Index", "provider": "MVIS",
         "universe": "US", "security_types": {"common", "adr", "dr"},
         "industry": industry, "rev_min_new": 0.50, "rev_min_current": 0.50,
         "industry_note": "2011 text: 'derive most of their revenues'; 2013+: 'at least 50%'",
         "investability_early": MVIS_EARLY_INVESTABILITY, "monthly_shares_mode": "each_month",
         "ipo_min_trading_days": 30, "selection": dict(common_sel, buffer_note="buffer start date approx"),
         "review": {"recon": "semi-annual", "months": (3, 9), "rebalance_months": (3, 6, 9, 12),
                    "cutoff": "last business day of Feb/Aug", "effective": "close 3rd Friday"}},
        {"id": f"{etf}_MV25_2015", "start": D(2015, 3, 21), "end": D(2024, 3, 15), "approx": True,
         "index": f"MVIS US Listed {name} 25 Index", "provider": "MVIS -> MarketVector (~2022)",
         "universe": "US", "security_types": {"common", "adr", "dr"},
         "industry": industry, "rev_min_new": 0.50, "rev_min_current": 0.50,
         "investability_early": MVIS_EARLY_INVESTABILITY, "monthly_shares_mode": "each_month",
         "selection": common_sel,
         "review": {"recon": "semi-annual", "months": (3, 9), "rebalance_months": (3, 6, 9, 12),
                    "cutoff": "last business day of Feb/Aug", "effective": "after close 3rd Friday"},
         "note": "25%-for-members and MV standard investability documented by Mar-2024; may start earlier (approx)"},
        {"id": f"{etf}_MV25_2024", "start": D(2024, 3, 16), "end": _FAR, "approx": True,
         "index": f"MVIS US Listed {name} 25 Index", "provider": "MarketVector",
         "universe": "US", "security_types_excluded": {"lp"},
         "industry": industry, "rev_min_new": 0.50, "rev_min_current": 0.25,
         "investability": MV_INVESTABILITY, "selection": common_sel,
         "weighting": "4.5/20/50: large group capped 50%, each 5-20%; small <=4.5%; "
                      "from 2025-05-30 <50%-exposure names <=20% aggregate",
         "review": {"recon": "semi-annual", "months": (3, 9), "rebalance_months": (3, 6, 9, 12),
                    "cutoff": "last business day of Feb/Aug", "effective": "after close 3rd Friday"}},
    ]


RULES["SMH"] = _us25("SMH", "semiconductors", "Semiconductor")
RULES["OIH"] = _us25("OIH", "oil_services", "Oil Services")


# --------------------------------------------------------------------------------------
# API
# --------------------------------------------------------------------------------------
def _to_date(d) -> D:
    if isinstance(d, _dt.datetime):
        return d.date()
    if isinstance(d, D):
        return d
    return D.fromisoformat(str(d)[:10])


def rules_as_of(date, etf: str) -> dict[str, Any]:
    """Return the rule set in force for `etf` on `date` (ISO string or date).

    Periods are keyed to the trading days on which the resulting index composition applies.
    For a review, pass its EFFECTIVE date (first trading day after the 3rd Friday), not the cut-off.
    """
    d = _to_date(date)
    etf = etf.upper()
    if etf not in RULES:
        raise KeyError(f"unknown etf {etf}; choose from {sorted(RULES)}")
    for r in RULES[etf]:
        if r["start"] <= d <= r["end"]:
            return r
    raise ValueError(f"{etf} has no index/rules on {d} (fund not yet launched?)")


def _get(s: dict, k: str):
    v = s.get(k)
    return None if v is None else v


def check_eligibility(snapshot: dict, date, etf: str) -> tuple[bool, list[str]]:
    """Check a single security against the rules in force. Returns (eligible, reasons).

    reasons contain 'FAIL ...' for failed tests, 'SKIP ...' for tests not evaluated because the
    field is missing, and 'NOTE ...' for informational items. eligible is False iff any FAIL.
    """
    r = rules_as_of(date, etf)
    s = snapshot
    fails: list[str] = []
    out: list[str] = []
    member = bool(s.get("is_member", False))
    if "is_member" not in s:
        out.append("SKIP is_member missing -> treated as non-member (new-entry thresholds)")

    def need(field):
        v = _get(s, field)
        if v is None:
            out.append(f"SKIP {field} missing")
        return v

    out.append(f"NOTE rule set {r['id']}{' (approx dates)' if r.get('approx') else ''}: {r['index']}")
    if r["universe"] == "FIXED_BASKET":
        out.append("NOTE HOLDRS fixed basket: no eligibility rules - use actual basket")
        return True, out

    # ---- universe / listing
    st = need("security_type")
    if st is not None:
        st = st.lower()
        if "security_types" in r and st not in r["security_types"]:
            fails.append(f"FAIL security_type {st} not in {sorted(r['security_types'])}")
        if st in r.get("security_types_excluded", set()):
            fails.append(f"FAIL security_type {st} excluded")
    if r["universe"] == "US":
        us = need("us_listed")
        if us is not None and not us:
            fails.append("FAIL not US-listed (US-listed-only index)")
        if "allowed_exchanges" in r:
            ex = need("exchange")
            if ex is not None and ex.upper() not in r["allowed_exchanges"]:
                fails.append(f"FAIL exchange {ex} not in {sorted(r['allowed_exchanges'])}")
    else:
        cc = need("listing_country")
        if cc is not None and cc.upper() in r.get("excluded_countries", set()):
            fails.append(f"FAIL listing country {cc} excluded")
        ex = _get(s, "exchange")
        if ex is not None and ex.upper() in r.get("excluded_segments", set()):
            fails.append(f"FAIL exchange segment {ex} excluded")

    # ---- industry
    thr = r.get("rev_min_current" if member else "rev_min_new")
    rs = _get(s, "revenue_share")
    if thr is None:
        if rs is None:
            out.append("SKIP revenue_share missing")
        else:
            out.append(f"NOTE {r.get('industry_note', 'no numeric threshold')}; using 0.50 proxy")
            if rs < 0.50:
                fails.append(f"FAIL revenue_share {rs:.2f} < 0.50 proxy (non-numeric 'primarily' rule)")
    else:
        routes_ok = []
        routes_known = False
        if rs is not None:
            routes_known = True
            routes_ok.append(rs >= thr)
        if r.get("allow_mineral_resource_route"):
            mr = _get(s, "mineral_resource_share")
            if mr is not None:
                routes_known = True
                routes_ok.append(mr >= thr)
        if r.get("allow_project_potential_route"):
            pp = _get(s, "project_potential_50pct")
            if pp is not None:
                routes_known = True
                routes_ok.append(bool(pp))
        if r.get("allow_primarily_invests_route"):
            pi = _get(s, "primarily_invests_gold")
            if pi is not None:
                routes_known = True
                routes_ok.append(bool(pi))
        if not routes_known:
            out.append("SKIP industry exposure fields missing (revenue_share etc.)")
        elif not any(routes_ok):
            fails.append(f"FAIL industry exposure below {thr:.0%} on all allowed routes "
                         f"({'member' if member else 'new'} threshold)")

    mc = _get(s, "full_mcap_usd")

    # ---- universe floor (MarketVector junior)
    if "universe_min_mcap" in r and mc is not None and mc <= r["universe_min_mcap"]:
        fails.append(f"FAIL full_mcap {mc:,.0f} <= universe floor {r['universe_min_mcap']:,.0f}")

    # ---- GDM style size/liquidity
    if "mcap_min_new" in r:
        lim = r["mcap_min_current" if member else "mcap_min_new"]
        if need("full_mcap_usd") is not None and mc <= lim:
            fails.append(f"FAIL full_mcap {mc:,.0f} <= {lim:,.0f} ({'deletion floor' if member else 'entry'})")
    if "adv_shares_6m_min" in r:
        v = need("adv_shares_6m")
        if v is not None and v < r["adv_shares_6m_min"]:
            fails.append(f"FAIL 6m ADV {v:,.0f} < {r['adv_shares_6m_min']:,} shares")
    if r.get("adv_shares_3m_min_new") is not None:
        adv = _get(s, "adv_shares_3m")
        adtv = _get(s, "adtv_usd_3m")
        if not member:
            if adv is None:
                out.append("SKIP adv_shares_3m missing")
            elif adv < r["adv_shares_3m_min_new"]:
                fails.append(f"FAIL 3m ADV {adv:,.0f} < {r['adv_shares_3m_min_new']:,}")
            if adtv is None:
                out.append("SKIP adtv_usd_3m missing")
            elif adtv < r["adtv_min_new"]:
                fails.append(f"FAIL 3m ADTV {adtv:,.0f} < {r['adtv_min_new']:,.0f}")
        else:
            dl = r["deletion_liquidity"]
            if adv is None or adtv is None:
                out.append("SKIP member deletion liquidity test needs adv_shares_3m and adtv_usd_3m")
            elif adv < dl["adv_shares_3m"] and adtv < dl["adtv"]:
                fails.append("FAIL member deletion: ADV<30k shares and ADTV<$600k")

    # ---- MVIS early (2009 - ~2024) investability
    if "investability_early" in r:
        inv = r["investability_early"]
        if need("full_mcap_usd") is not None:
            lim = inv["current"]["mcap"] if member else inv["new"]["mcap"]
            if mc <= lim:
                fails.append(f"FAIL full_mcap {mc:,.0f} <= {lim:,.0f}")
        if not member:  # prospectus text applies liquidity to eligibility; members only face the $75M floor
            adtv = need("adtv_usd_3m")
            if adtv is not None and adtv < inv["new"]["adtv"]:
                fails.append(f"FAIL 3m ADTV {adtv:,.0f} < {inv['new']['adtv']:,.0f}")
            mode = r.get("monthly_shares_mode", "each_month")
            key = "min_monthly_shares_6m" if mode == "each_month" else "avg_monthly_shares_6m"
            v = _get(s, key)
            if v is None:
                alt = "avg_monthly_shares_6m" if key == "min_monthly_shares_6m" else "min_monthly_shares_6m"
                v = _get(s, alt)
                if v is not None:
                    out.append(f"NOTE {key} missing; used {alt}")
            if v is None:
                out.append(f"SKIP {key} missing")
            elif v < inv["new"]["monthly_shares_each_month"]:
                fails.append(f"FAIL monthly shares {v:,.0f} < 250,000")
        if "ipo_min_trading_days" in r and not member:
            td = _get(s, "trading_days")
            if td is not None and td <= r["ipo_min_trading_days"]:
                fails.append(f"FAIL trading_days {td} <= {r['ipo_min_trading_days']} (IPO seasoning)")

    # ---- MarketVector standard investability (2024+, approx earlier)
    if "investability" in r:
        inv = r["investability"]
        ff = need("free_float")
        hist = _get(s, "adtv_usd_3m_hist")
        if hist is None and _get(s, "adtv_usd_3m") is not None:
            hist = [s["adtv_usd_3m"]]
            out.append("NOTE adtv_usd_3m_hist missing; using current quarter only")
        shist = _get(s, "avg_monthly_shares_6m_hist")
        if shist is None and _get(s, "avg_monthly_shares_6m") is not None:
            shist = [s["avg_monthly_shares_6m"]]
            out.append("NOTE avg_monthly_shares_6m_hist missing; using current quarter only")
        if not member:
            n = inv["new"]
            if ff is not None and ff < n["free_float"]:
                fails.append(f"FAIL free_float {ff:.2f} < {n['free_float']}")
            if need("full_mcap_usd") is not None and mc <= n["mcap"]:
                fails.append(f"FAIL full_mcap {mc:,.0f} <= {n['mcap']:,.0f}")
            if hist is None:
                out.append("SKIP ADTV history missing")
            elif min(hist[:3]) < n["adtv"]:
                fails.append(f"FAIL 3m ADTV below {n['adtv']:,.0f} in current/prev-2 quarters: {hist[:3]}")
            if shist is None:
                out.append("SKIP monthly share volume missing")
            elif min(shist[:3]) < n["monthly_shares"]:
                fails.append(f"FAIL monthly shares below {n['monthly_shares']:,} in current/prev-2 quarters")
        else:
            c = inv["current"]
            if ff is not None and ff < c["free_float"]:
                fails.append(f"FAIL free_float {ff:.2f} < {c['free_float']} (member)")
            if need("full_mcap_usd") is not None and mc <= c["mcap"]:
                fails.append(f"FAIL full_mcap {mc:,.0f} <= {c['mcap']:,.0f} (member)")
            if hist is None:
                out.append("SKIP ADTV history missing")
            else:
                k = sum(1 for x in hist[:3] if x >= c["adtv_floor"])
                need_k = min(c["adtv_floor_k_of_3"], len(hist[:3]))
                if k < need_k:
                    fails.append(f"FAIL member ADTV >= {c['adtv_floor']:,.0f} in only {k} of {len(hist[:3])} quarters")
                or1 = any(x >= c["adtv_or"] for x in hist[:3])
                or2 = shist is not None and any(x >= c["monthly_shares_or"] for x in shist[:3])
                if not (or1 or or2):
                    fails.append("FAIL member needs ADTV>=0.6M or >=200k shares/month in one of last 3 quarters")

    return (len(fails) == 0), fails + out


# --------------------------------------------------------------------------------------
# Calendar helpers (weekday-only; exchange holidays are ignored)
# --------------------------------------------------------------------------------------
def third_friday(year: int, month: int) -> D:
    d = D(year, month, 15)
    return d + _dt.timedelta(days=(4 - d.weekday()) % 7)


def last_business_day(year: int, month: int) -> D:
    d = (D(year + (month == 12), month % 12 + 1, 1)) - _dt.timedelta(days=1)
    while d.weekday() >= 5:
        d -= _dt.timedelta(days=1)
    return d


def _next_weekday(d: D) -> D:
    d += _dt.timedelta(days=1)
    while d.weekday() >= 5:
        d += _dt.timedelta(days=1)
    return d


def review_calendar(etf: str, year: int) -> list[dict[str, Any]]:
    """Review events in `year` for `etf`. The rule set is looked up on each review's EFFECTIVE date
    (first weekday after the 3rd Friday), so e.g. the Sep-2013 GDX review uses GDM v2 and the
    Sep-2025 GDX review uses MVGDX (the composition GDX adopted at its index switch)."""
    out = []
    for m in (3, 6, 9, 12):
        tf = third_friday(year, m)
        try:
            r = rules_as_of(_next_weekday(tf), etf)
        except ValueError:
            continue
        if r["universe"] == "FIXED_BASKET":
            continue
        rv = r["review"]
        recon_months = rv["months"]
        reb = rv.get("rebalance_months", rv["months"])
        if m not in reb:
            continue
        cm = m - 1
        wed = tf - _dt.timedelta(days=9)  # Wednesday before 2nd Friday
        out.append({
            "etf": etf, "rule_id": r["id"], "month": m,
            "type": "reconstitution" if m in recon_months else "rebalance_only",
            "selection_cutoff": last_business_day(year, cm) if rv.get("cutoff") else None,
            "weights_data_date": wed,
            "announce": tf - _dt.timedelta(days=7),
            "implementation_close": tf,
            "effective": _next_weekday(tf),
        })
    return out


# --------------------------------------------------------------------------------------
# Selection (apply to candidates that already passed check_eligibility)
# --------------------------------------------------------------------------------------
def select_constituents(candidates: list[dict], date, etf: str) -> list:
    """candidates: dicts with 'id', 'is_member', 'ff_mcap_usd', 'full_mcap_usd', 'adtv_usd_3m',
    optional 'company_id' (grouping lines for GDXJ) and optional 'universe_full_mcap_usd' for GDXJ
    (the full cap of every gold/silver company in the universe incl. non-investable ones is needed
    for the cumulative band; if absent, candidates are used as the universe)."""
    r = rules_as_of(date, etf)
    sel = r["selection"]
    meth = sel["method"]
    if meth in ("all_eligible", "unknown_small_mid", "fixed_basket"):
        return [c["id"] for c in candidates]
    if meth == "rank_sum_25":
        top = sorted(candidates, key=lambda c: -c["full_mcap_usd"])[: sel["top_n_universe"]]
        rf = {c["id"]: i + 1 for i, c in enumerate(sorted(top, key=lambda c: -c["ff_mcap_usd"]))}
        rl = {c["id"]: i + 1 for i, c in enumerate(sorted(top, key=lambda c: -c["adtv_usd_3m"]))}
        ranked = sorted(top, key=lambda c: (rf[c["id"]] + rl[c["id"]], -c["full_mcap_usd"]))
        chosen = [c["id"] for c in ranked[: sel["auto_rank"]]]
        for c in ranked[sel["auto_rank"]: sel["buffer_rank"]]:
            if len(chosen) >= sel["count"]:
                break
            if c.get("is_member"):
                chosen.append(c["id"])
        for c in ranked:
            if len(chosen) >= sel["count"]:
                break
            if c["id"] not in chosen:
                chosen.append(c["id"])
        return chosen
    if meth == "coverage":
        srt = sorted(candidates, key=lambda c: -c["ff_mcap_usd"])
        tot = sum(c["ff_mcap_usd"] for c in srt) or 1.0
        chosen, cum = [], 0.0
        for c in srt:
            start_share = cum / tot
            cum += c["ff_mcap_usd"]
            if start_share < sel["core"] or (c.get("is_member") and start_share < sel["buffer_upper"]):
                chosen.append(c["id"])
        cov = sum(c["ff_mcap_usd"] for c in srt if c["id"] in chosen) / tot
        for c in srt:
            if cov >= sel["target"] and len(chosen) >= sel["min_count"]:
                break
            if c["id"] not in chosen:
                chosen.append(c["id"])
                cov += c["ff_mcap_usd"] / tot
        return chosen
    if meth == "junior_band":
        comp: dict[Any, float] = {}
        for c in candidates:
            k = c.get("company_id", c["id"])
            comp[k] = max(comp.get(k, 0.0), c.get("universe_full_mcap_usd", c["full_mcap_usd"]))
        order = sorted(comp, key=lambda k: -comp[k])
        tot = sum(comp.values()) or 1.0
        pos, cum = {}, 0.0
        for k in order:
            pos[k] = (cum / tot, (cum + comp[k]) / tot)  # [start, end) cumulative share
            cum += comp[k]
        chosen = []
        for c in candidates:
            lo, hi = pos[c.get("company_id", c["id"])]
            mid_lo = lo  # company "ranks between x% and y%": use start of its cumulative slice
            if sel["lower"] <= mid_lo < sel["upper"] or (
                    c.get("is_member") and (sel["member_lower"] <= mid_lo < sel["lower"]
                                            or sel["upper"] <= mid_lo < sel["member_upper"])):
                chosen.append(c["id"])
        return chosen
    raise ValueError(meth)


# --------------------------------------------------------------------------------------
# Smoke test
# --------------------------------------------------------------------------------------
if __name__ == "__main__":
    for etf, d in [("GDX", "2010-01-04"), ("GDX", "2013-09-23"), ("GDX", "2025-09-22"), ("GDX", "2026-12-21"), ("GDX", "2027-01-04"),
                   ("GDXJ", "2010-06-01"), ("GDXJ", "2017-06-19"), ("GDXJ", "2026-11-17"),
                   ("SMH", "2005-01-03"), ("SMH", "2012-01-03"), ("OIH", "2026-11-17")]:
        print(f"{etf} {d}: {rules_as_of(d, etf)['id']}")
    try:
        rules_as_of("2005-01-01", "GDX")
    except ValueError as e:
        print("expected:", e)

    tsx_miner = {"is_member": False, "listing_country": "CA", "exchange": "TSX", "security_type": "common",
                 "us_listed": False, "full_mcap_usd": 900e6, "free_float": 0.9, "revenue_share": 0.95,
                 "adv_shares_3m": 400_000, "adtv_usd_3m": 3e6, "adtv_usd_3m_hist": [3e6, 2.5e6, 2e6],
                 "avg_monthly_shares_6m": 8e6, "avg_monthly_shares_6m_hist": [8e6, 7e6, 6e6]}
    ok, why = check_eligibility(tsx_miner, "2012-06-15", "GDX")
    assert not ok and any("not US-listed" in w for w in why), why
    ok, why = check_eligibility(tsx_miner, "2015-06-22", "GDX")
    assert ok, why
    ok, why = check_eligibility(tsx_miner, "2026-03-20", "GDX")
    assert ok, why
    ok, why = check_eligibility(dict(tsx_miner, revenue_share=0.30), "2026-03-20", "GDX")
    assert not ok
    ok, why = check_eligibility(dict(tsx_miner, revenue_share=0.30, is_member=True), "2026-03-20", "GDX")
    assert ok, why  # 25% retention threshold for members
    ok, why = check_eligibility({"full_mcap_usd": 120e6}, "2016-03-18", "GDXJ")
    assert not ok and any("150,000,000" in w for w in why), why
    ok, why = check_eligibility({"full_mcap_usd": 120e6, "is_member": True}, "2016-03-18", "GDXJ")
    assert ok, why  # member only needs > $75M
    ok, why = check_eligibility({"listing_country": "RU", "full_mcap_usd": 1e9}, "2025-03-21", "GDXJ")
    assert not ok
    ok, why = check_eligibility({"us_listed": True, "security_type": "adr", "revenue_share": 0.9,
                                 "full_mcap_usd": 500e9, "free_float": 0.99,
                                 "adtv_usd_3m_hist": [3e9] * 3, "avg_monthly_shares_6m_hist": [3e8] * 3},
                                "2026-09-18", "SMH")
    assert ok, why  # TSM-like ADR allowed
    ok, why = check_eligibility({}, "2026-09-18", "OIH")
    assert ok and all(not w.startswith("FAIL") for w in why)  # everything skipped
    ok, why = check_eligibility({}, "2008-01-02", "SMH")
    assert ok and "HOLDRS" in why[-1]

    # selection checks
    cands = [{"id": f"S{i}", "is_member": i in (12, 30), "ff_mcap_usd": 1000 - i * 10,
              "full_mcap_usd": 1000 - i * 10, "adtv_usd_3m": 1000 - i * 10} for i in range(60)]
    s = select_constituents(cands, "2026-09-18", "SMH")
    assert len(s) == 25 and "S30" in s and "S12" in s, s
    gold = [{"id": f"G{i}", "is_member": False, "ff_mcap_usd": 2 ** (20 - i / 2), "full_mcap_usd": 2 ** (20 - i / 2)}
            for i in range(80)]
    sx = select_constituents(gold, "2026-03-20", "GDX")
    sj = select_constituents(gold, "2026-03-20", "GDXJ")
    assert len(sx) >= 25 and not set(sj) & set(sx[:3]), (sx, sj)
    print("GDX picks", len(sx), "GDXJ picks", len(sj))
    for ev in review_calendar("GDX", 2013)[-2:] + review_calendar("GDX", 2025)[-2:] + review_calendar("GDXJ", 2023) + review_calendar("GDX", 2026)[-2:]:
        print(ev["etf"], ev["rule_id"], ev["month"], ev["type"], ev["selection_cutoff"], "->", ev["effective"])
    print("smoke test OK")
