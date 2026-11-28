"""Point-in-time eligibility / selection rules for the S&P Select Industry Indices behind
ten SPDR ETFs: XBI KRE XME XOP XRT XHB XSD XPH XAR XSW.

Stdlib only.  See README.md for sources, brackets and caveats.

Date convention
---------------
All changes are "effective after the close" of the date given (normally the third Friday of
Mar/Jun/Sep/Dec, the quarterly rebalancing). A rule dated D applies to query dates d > D;
on d == D the old rule still applies (membership read at the close of D).
Dates marked APPROX below are bracketed estimates (see README), not documented dates.

Snapshot fields (all optional except where noted; missing fields are skipped with a note)
------------------------------------------------------------------------------------------
  in_tmi                 bool   member of the S&P Total Market Index at the reference date
  us_domiciled           bool
  gics_sub_industry      int    8-digit GICS code AS USED IN S&P INDICES at the rebalancing
                                effective date (2016+ methodology: GICS read at effective date)
  float_mcap_usd         float  float-adjusted market cap at the reference date
                                (close of the last trading day of the month before the rebalance)
  falr                   float  2011+: 12-month dollar value traded / float_mcap_usd at ref date
                                (1.0 == 100%).  For IPOs/spin-offs: annualised.
  liq_ratio_avg_mcap     float  pre-2011: 12-month dollar value traded / average 12-month mcap.
                                If absent, falr is used as a proxy (noted).
  cum_fmc_share          float  pre-2011 only: cumulative share of the sub-industry FMC of this
                                stock and all larger stocks in its sub-industry (0..1)
  is_current_constituent bool   in the index before this rebalancing (2011+ retention rules)
  is_primary_listing     bool   2015-12-18+: only the primary (most liquid) share line counts
"""
from __future__ import annotations

from datetime import date, timedelta
from typing import Any, Iterable

ETFS = ("XAR", "XBI", "XHB", "XME", "XOP", "XPH", "XRT", "XSD", "XSW", "KRE")

INDEX_NAME = {
    "XAR": "S&P Aerospace & Defense Select Industry Index",
    "XBI": "S&P Biotechnology Select Industry Index",
    "XHB": "S&P Homebuilders Select Industry Index",
    "XME": "S&P Metals & Mining Select Industry Index",
    "XOP": "S&P Oil & Gas Exploration & Production Select Industry Index",
    "XPH": "S&P Pharmaceuticals Select Industry Index",
    "XRT": "S&P Retail Select Industry Index",
    "XSD": "S&P Semiconductors Select Industry Index",   # "Semiconductor" (singular) in 2006-2011 docs
    "XSW": "S&P Software & Services Select Industry Index",
    "KRE": "S&P Regional Banks Select Industry Index",
}

# Fund inception (prospectus "since inception" dates).
ETF_INCEPTION = {
    "XBI": date(2006, 1, 31), "XHB": date(2006, 1, 31), "XSD": date(2006, 1, 31),
    "XME": date(2006, 6, 19), "XOP": date(2006, 6, 19), "XPH": date(2006, 6, 19),
    "XRT": date(2006, 6, 19), "KRE": date(2006, 6, 19),
    "XAR": date(2011, 9, 28), "XSW": date(2011, 9, 28),
}
# Index launch dates (methodology base-date tables; history back-calculated to 1999 / 2003).
INDEX_LAUNCH = {
    "XBI": date(2006, 1, 27), "XHB": date(2006, 1, 27), "XSD": date(2006, 1, 27),
    "XAR": date(2006, 6, 19), "XME": date(2006, 6, 19), "XOP": date(2006, 6, 19),
    "XPH": date(2006, 6, 19), "XRT": date(2006, 6, 19),
    "KRE": date(2011, 9, 9),    # SPDR prospectus gives index inception 2011-09-12
    "XSW": date(2011, 9, 19),
}
# KRE tracked the KBW Regional Banking Index until this date (switch effective 2011-10-24).
ETF_TRACKS_SELECT_INDUSTRY_FROM = {**{t: ETF_INCEPTION[t] for t in ETFS}, "KRE": date(2011, 10, 24)}

# --------------------------------------------------------------------------------------
# Dates of rule changes (effective after close)
# --------------------------------------------------------------------------------------
D_LIQ60 = date(2007, 12, 21)        # APPROX: liquidity 30% -> 60% (bracket 2007-10-15 .. 2008-01-24)
D_MIN25 = date(2009, 6, 19)         # APPROX: target 21 -> 25, floor 22 (bracket 2009-02-02 .. 2009-08-18)
D_2011 = date(2011, 3, 18)          # new size/liquidity criteria (SPDR 497 of 2011-01-26)
D_GICS2014 = date(2014, 3, 21)      # GICS 2014 implemented at March 2014 rebalance (Silver)
D_2015 = date(2015, 12, 18)         # supplementary buffer, primary line only, median DVT / TPV
D_XSW_2016 = date(2016, 6, 17)      # XSW drops Internet Software & Services
D_GICS2016 = date(2016, 9, 16)      # GICS 2016 (S&P indices: effective prior to open 2016-09-19)
D_GEQ = date(2018, 3, 16)           # APPROX: ">" wording becomes ">=" (methodology Apr-2016 says
                                    # "above", May-2019 says ">="; SPDR prospectus 2017-10 ">",
                                    # 2018-10 ">="). Not in the S&P change log -> wording only.
D_GICS2018 = date(2018, 9, 21)      # GICS 2018 (S&P change log: XSW 09/21/2018)
D_GICS2023 = date(2023, 3, 17)      # GICS 2023
D_2024 = date(2024, 6, 21)          # weighting / TPV / secondary reweighting (change log 06/21/2024)
D_2024_12 = date(2024, 12, 20)      # weight-setting prices: Wednesday before 2nd Friday
                                    # (change log prints 12/21/2024; Dec-2024 rebalance was 12-20)

# --------------------------------------------------------------------------------------
# GICS sub-industries per index: list of (effective_after_close, primary, supplementary)
# The first entry covers everything before the second entry.
# --------------------------------------------------------------------------------------
_RETAIL_2006 = {25502010, 25502020, 25503010, 25503020, 25504010, 25504020, 25504040,
                25504050, 30101010, 30101030, 30101040}
_METALS_2006 = {15104010, 10102050, 15104020, 15104030, 15104040, 15104050}
_SW_2011 = {45103010, 45102020, 45103030, 45101010, 45102010, 45103020}

SUB_INDUSTRIES: dict[str, list[tuple[date, frozenset, frozenset]]] = {
    "XAR": [(date(1999, 1, 1), frozenset({20101010}), frozenset())],
    "XBI": [(date(1999, 1, 1), frozenset({35201010}), frozenset({35203010}))],
    "XHB": [(date(1999, 1, 1), frozenset({25201030}),
             frozenset({20102010, 25201020, 25504030, 25504060, 25201040}))],
    "XME": [(date(1999, 1, 1), frozenset(_METALS_2006), frozenset()),
            (D_GICS2014, frozenset(_METALS_2006 | {15104045}), frozenset()),             # + Silver
            (D_GICS2016, frozenset(_METALS_2006 | {15104045, 15104025}), frozenset())],  # + Copper
    "XOP": [(date(1999, 1, 1), frozenset({10102010, 10102020, 10102030}), frozenset())],
    "XPH": [(date(1999, 1, 1), frozenset({35202010}), frozenset())],
    "XRT": [(date(1999, 1, 1), frozenset(_RETAIL_2006), frozenset()),
            # Catalog Retail discontinued (merged into Internet & Direct Marketing Retail 25502020)
            (D_GICS2016, frozenset(_RETAIL_2006 - {25502010}), frozenset()),
            # Internet & DM Retail, Department Stores, General Merchandise discontinued ->
            # Broadline Retail 25503030; 25504040 renamed Other Specialty Retail;
            # 30101040 renamed Consumer Staples Merchandise Retail
            (D_GICS2023, frozenset({25503030, 25504010, 25504020, 25504040, 25504050,
                                    30101010, 30101030, 30101040}), frozenset())],
    "XSD": [(date(1999, 1, 1), frozenset({45301020}), frozenset({45301010}))],
    "XSW": [(date(2003, 6, 20), frozenset(_SW_2011), frozenset()),
            (D_XSW_2016, frozenset(_SW_2011 - {45101010}), frozenset()),
            # Home Entertainment Software 45103030 -> Interactive Home Entertainment 50202020
            (D_GICS2018, frozenset({45103010, 45103020, 45102010, 45102020, 50202020}), frozenset()),
            # Data Processing & Outsourced Services 45102020 discontinued (moved to 20202030 /
            # 40201060); not added to XSW
            (D_GICS2023, frozenset({45103010, 45103020, 45102010, 50202020}), frozenset())],
    "KRE": [(date(2003, 6, 20), frozenset({40101015}), frozenset())],
}

# Theoretical portfolio values for liquidity caps, from 2015-12-18 (reviewed annually).
TPV_2015 = {"XAR": 5e8, "XBI": 2e9, "XHB": 2e9, "XME": 1e9, "XOP": 2e9, "XPH": 1e9,
            "XRT": 1e9, "XSD": 5e8, "XSW": 5e8, "KRE": 2e9}

# --------------------------------------------------------------------------------------
# Common selection regimes
# --------------------------------------------------------------------------------------
_REGIMES: list[tuple[date, dict[str, Any]]] = [
    (date(1999, 1, 1), dict(
        regime="R0 coverage-90/liq-30 (launch .. ~2007-12-21)",
        method="coverage", coverage=0.90, liq_measure="liq_ratio_avg_mcap", liq_min=0.30,
        liq_strict=True, fallback_mcap=5e8, target=21, floor=None,
        note=("Top stocks to 90% cumulative FMC of the sub-industry(ies), liquidity ratio > 30%. "
              "If < 21: add stocks below the 90% line with FMC > fallback (US$500M per S&P-derived "
              "note texts Oct-2006..Oct-2007; SPDR 2006 prospectuses say US$1B) by FMC until 21; "
              "then supplementary sub-industries by FMC until 21; mcap may be relaxed."))),
    (D_LIQ60, dict(
        regime="R1 coverage-90/liq-60 (~2007-12-21 .. ~2009-06-19)",
        method="coverage", coverage=0.90, liq_measure="liq_ratio_avg_mcap", liq_min=0.60,
        liq_strict=True, fallback_mcap=5e8, target=21, floor=None,
        note="As R0 but liquidity ratio > 60%; US domicile stated explicitly.")),
    (D_MIN25, dict(
        regime="R2 coverage-90/$500M/target-25/floor-22 (~2009-06-19 .. 2011-03-18)",
        method="coverage", coverage=0.90, liq_measure="liq_ratio_avg_mcap", liq_min=0.60,
        liq_strict=True, fallback_mcap=5e8, min_mcap=5e8, target=25, floor=22,
        note=("Stocks with FMC > US$500M added by FMC until cumulative 90% of sub-industry FMC "
              "(90% rule may be relaxed). If < 25: supplementary by FMC to 25. Mcap minimum "
              "may be relaxed to reach 22."))),
    (D_2011, dict(
        regime="R3 all-qualifying (2011-03-18 .. )",
        method="threshold", liq_measure="falr",
        add_tiers=((5e8, 0.90), (4e8, 1.50)), keep=(3e8, 0.50), strict=True,
        target=35, floor=22, supp_buffer=None,
        note=("All stocks with FMC > US$500M & FALR > 90%, or FMC > US$400M & FALR > 150% "
              "(100% coverage). Current constituents kept unless FMC < US$300M or FALR < 50%. "
              "If < 35 primary: supplementary by FMC to 35. Mcap may be relaxed to reach 22."))),
    (D_2015, dict(
        regime="R4 + supplementary 1.2x buffer, primary share line only (2015-12-18 .. )",
        method="threshold", liq_measure="falr",
        add_tiers=((5e8, 0.90), (4e8, 1.50)), keep=(3e8, 0.50), strict=True,
        target=35, floor=22, supp_buffer=1.2, primary_line_only=True,
        note=("As R3. Supplementary: if >= 35 eligible primary, all supplementary dropped; else "
              "add by FMC to 35 with a 1.2x FMC buffer vs the incumbent supplementary stock "
              "it would replace (largest outsider vs smallest incumbent, etc.)."))),
    (D_GEQ, dict(
        regime="R5 same thresholds, '>=' wording (~2018 .. )",
        method="threshold", liq_measure="falr",
        add_tiers=((5e8, 0.90), (4e8, 1.50)), keep=(3e8, 0.50), strict=False,
        target=35, floor=22, supp_buffer=1.2, primary_line_only=True,
        note="As R4; prospectus/methodology text uses 'greater than or equal to'.")),
]

_WEIGHTING: list[tuple[date, str]] = [
    (date(1999, 1, 1), "equal weight, reset quarterly (prices of 2nd Friday of rebalance month)"),
    (D_2011, ("modified equal weight (APPROX start: bracket 2008-10-03 .. 2011-05-20): cap each "
              "weight at 3-month AVERAGE daily value traded / US$500M, redistribute, then 4.5% "
              "single-stock cap; exactly 22 stocks -> pure equal weight")),
    (D_2015, ("modified equal weight: liquidity cap = 3-month MEDIAN daily value traded / "
              "index theoretical portfolio value (TPV_2015, reviewed annually); 4.5% cap")),
    (D_2024, ("modified equal weight: max weight = min(4.5%, 3 x 3-month median daily value "
              "traded / TPV, 4.5% x FMC / TPV) (MDVT & price as of last business day of Feb/May/"
              "Aug/Nov); excess redistributed iteratively to uncapped names; if infeasible relax "
              "liquidity multiplier (-0.1), then single-stock cap (+0.1%, max 4.8%), then TPV "
              "(-US$100M). TPV reviewed each September = max aggregate index-linked ETP AUM over "
              "the past year (Sep/Dec/Mar/Jun + latest month-end), rounded up to US$1B, +20%, "
              "rounded up to US$1B (US$2B if no ETP). Secondary reweighting: if on the third-to-"
              "last business day of Mar/Jun/Sep/Dec the sum of weights > 4.8% exceeds 50%, reset "
              "to the quarter's weights after close of the month's last business day. 22 stocks "
              "exactly -> pure equal weight")),
]


def _d(x: date | str) -> date:
    return x if isinstance(x, date) else date.fromisoformat(x)


def _step(steps: Iterable[tuple[date, Any]], d: date) -> Any:
    val = None
    for eff, v in steps:
        if val is None or d > eff:
            val = v
    return val


def sub_industries_as_of(d: date | str, etf: str) -> tuple[frozenset, frozenset]:
    d = _d(d)
    val = None
    for eff, prim, supp in SUB_INDUSTRIES[etf.upper()]:
        if val is None or d > eff:
            val = (prim, supp)
    return val


def third_friday(y: int, m: int) -> date:
    d = date(y, m, 15)
    return d + timedelta(days=(4 - d.weekday()) % 7)


def rebalance_calendar(year: int) -> list[dict[str, str]]:
    """Quarterly rebalances (effective after close of 3rd Friday of Mar/Jun/Sep/Dec).
    reference_date = last weekday of the prior month (exchange holidays NOT handled)."""
    out = []
    for m in (3, 6, 9, 12):
        eff = third_friday(year, m)
        ref = date(year, m, 1) - timedelta(days=1)
        while ref.weekday() >= 5:
            ref -= timedelta(days=1)
        # 2nd Friday until 2024-12-20 exclusive; from Dec-2024: Wednesday before 2nd Friday
        wpd = eff - timedelta(days=9) if eff >= D_2024_12 else eff - timedelta(days=7)
        out.append(dict(effective_after_close=eff.isoformat(), reference_date=ref.isoformat(),
                        weight_price_date=wpd.isoformat()))
    return out


def rules_as_of(d: date | str, etf: str) -> dict[str, Any]:
    d = _d(d)
    t = etf.upper()
    if t not in ETFS:
        raise ValueError(f"unknown ETF {etf}")
    prim, supp = sub_industries_as_of(d, t)
    reg = dict(_step(_REGIMES, d))
    if t == "KRE":
        reg["note"] += " KRE: no supplementary sub-industries."
    return dict(
        date=d.isoformat(), etf=t, index=INDEX_NAME[t],
        etf_live=d >= ETF_INCEPTION[t],
        etf_tracks_this_index=d >= ETF_TRACKS_SELECT_INDUSTRY_FROM[t],
        index_live=d >= INDEX_LAUNCH[t],
        universe=("S&P Total Market Index constituents (US-domiciled common stocks on NYSE, "
                  "NYSE Arca, NYSE American/MKT/Amex, Nasdaq GS/GM/CM, Cboe BZX/BYX/EDGA/EDGX, IEX)"),
        primary_sub_industries=sorted(prim), supplementary_sub_industries=sorted(supp),
        **reg,
        theoretical_portfolio_value=(TPV_2015[t] if D_2024 >= d > D_2015 else
                                     5e8 if d <= D_2015 else
                                     "AUM-based, reviewed each September (see weighting)"),
        weighting=_step(_WEIGHTING, d),
        rebalance=("quarterly, effective after close of 3rd Friday of Mar/Jun/Sep/Dec; size & "
                   "liquidity data as of close of last trading day of prior month; GICS as of "
                   "the rebalance effective date; no separate annual reconstitution"),
        between_rebalances=("TMI deletions are deleted; no replacement unless count would fall "
                            "below 22 (then 1-for-1 at deleted weight). Spin-offs follow TMI, "
                            "both kept until next rebalance. GICS change to ineligible "
                            "sub-industry: removed at next rebalance. Merger of two members: "
                            "survivor stays if eligible."),
    )


def _ge(x: float, thr: float, strict: bool) -> bool:
    return x > thr if strict else x >= thr


def check_eligibility(snapshot: dict[str, Any], d: date | str, etf: str) -> tuple[bool, list[str]]:
    """Does a stock pass the index's per-stock eligibility screen at the rebalance on/after d?

    True means 'eligible as a primary stock' or 'eligible as a supplementary candidate' (a note
    says which; supplementary stocks enter only if the primary count is below target) or
    'retained as current constituent'. Count-based steps (target / floor relaxation, 1.2x
    buffer, pre-2011 below-90% fill) are in select_constituents(). Missing fields are skipped
    and reported as notes.
    """
    d = _d(d)
    t = etf.upper()
    r = rules_as_of(d, t)
    reasons: list[str] = []
    notes: list[str] = []
    if not r["index_live"]:
        notes.append(f"note: index launched {INDEX_LAUNCH[t]} (values before are back-tested)")
    if not r["etf_tracks_this_index"]:
        notes.append(f"note: {t} did not track this index until {ETF_TRACKS_SELECT_INDUSTRY_FROM[t]}")

    def need(k):
        if k not in snapshot or snapshot[k] is None:
            notes.append(f"note: {k} missing, check skipped")
            return False
        return True

    if need("in_tmi") and not snapshot["in_tmi"]:
        reasons.append("not in S&P TMI")
    if need("us_domiciled") and not snapshot["us_domiciled"]:
        reasons.append("not US-domiciled")
    if r.get("primary_line_only") and snapshot.get("is_primary_listing") is False:
        reasons.append("not the company's primary share line (2015-12-18+)")
    role = None
    if need("gics_sub_industry"):
        g = int(snapshot["gics_sub_industry"])
        if g in r["primary_sub_industries"]:
            role = "primary"
        elif g in r["supplementary_sub_industries"]:
            role = "supplementary"
            notes.append("note: supplementary sub-industry; enters only if primary count < target")
        else:
            reasons.append(f"GICS {g} not eligible for {t} on {d}")

    cur = bool(snapshot.get("is_current_constituent"))
    mc = snapshot.get("float_mcap_usd")
    if r["method"] == "threshold":
        liq = snapshot.get("falr")
        if mc is None or liq is None:
            notes.append("note: float_mcap_usd/falr missing, size-liquidity check skipped")
        else:
            add_ok = any(_ge(mc, m, r["strict"]) and _ge(liq, l, r["strict"]) for m, l in r["add_tiers"])
            km, kl = r["keep"]
            keep_ok = mc >= km and liq >= kl
            if cur and role == "primary":
                if not keep_ok:
                    reasons.append(f"current member below retention (FMC {mc:,.0f} < {km:,.0f} "
                                   f"or FALR {liq:.2f} < {kl})")
            elif not add_ok:
                if cur and keep_ok:   # supplementary incumbents: retention thresholds
                    notes.append("note: supplementary incumbent passes retention thresholds only")
                else:
                    reasons.append(f"fails addition tiers {r['add_tiers']} (FMC {mc:,.0f}, FALR {liq:.2f})")
    else:  # pre-2011 coverage regimes
        liq = snapshot.get("liq_ratio_avg_mcap")
        if liq is None and snapshot.get("falr") is not None:
            liq = snapshot["falr"]
            notes.append("note: liq_ratio_avg_mcap missing; falr used as proxy")
        if liq is None:
            notes.append("note: liquidity missing, check skipped")
        elif not (liq > r["liq_min"]):
            reasons.append(f"liquidity ratio {liq:.2f} <= {r['liq_min']}")
        if r.get("min_mcap") and mc is not None and not mc > r["min_mcap"]:
            notes.append(f"note: FMC {mc:,.0f} <= {r['min_mcap']:,.0f}; only via relaxation to floor")
        cs = snapshot.get("cum_fmc_share")
        if role == "primary" and cs is not None and cs > r["coverage"]:
            notes.append("note: outside 90% coverage; eligible only as count filler (FMC > "
                         f"{r['fallback_mcap']:,.0f}) if count < {r['target']}")
    ok = not reasons
    return ok, reasons + notes


def select_constituents(universe: list[dict[str, Any]], d: date | str, etf: str) -> list[str]:
    """Approximate constituent list for the rebalance on/after d. Each universe row is a
    snapshot dict plus 'id'. Pre-2011 coverage and 2011+ threshold regimes; mcap relaxation
    to the floor adds the largest remaining liquid primary (then supplementary) stocks."""
    d = _d(d)
    r = rules_as_of(d, etf)
    rows = [u for u in universe if u.get("in_tmi", True) and u.get("us_domiciled", True)
            and not (r.get("primary_line_only") and u.get("is_primary_listing") is False)]
    prim = [u for u in rows if u.get("gics_sub_industry") in r["primary_sub_industries"]]
    supp = [u for u in rows if u.get("gics_sub_industry") in r["supplementary_sub_industries"]]
    fmc = lambda u: u.get("float_mcap_usd") or 0.0
    passes = lambda u: check_eligibility(u, d, etf)[0]
    chosen: list[dict] = []
    if r["method"] == "coverage":
        prim.sort(key=fmc, reverse=True)
        tot = sum(fmc(u) for u in prim) or 1.0
        cum = 0.0
        liquid = [u for u in prim if passes(u)]
        for u in prim:
            cum += fmc(u)
            if u in liquid and cum / tot <= r["coverage"] + 1e-12 and fmc(u) > r.get("min_mcap", 0):
                chosen.append(u)
        for u in liquid:   # below-90% fill
            if len(chosen) >= r["target"]:
                break
            if u not in chosen and fmc(u) > r["fallback_mcap"]:
                chosen.append(u)
    else:
        chosen = [u for u in prim if passes(u)]
    if len(chosen) < r["target"] and supp:
        cands = sorted([u for u in supp if passes(u)], key=fmc, reverse=True)
        need_n = r["target"] - len(chosen)
        if r.get("supp_buffer"):
            inc = sorted([u for u in cands if u.get("is_current_constituent")], key=fmc)
            out = [u for u in cands if not u.get("is_current_constituent")]
            keep = sorted(inc, key=fmc, reverse=True)[:need_n]
            keep_sorted = sorted(keep, key=fmc)
            i = 0
            for o in out:   # largest outsider vs smallest kept incumbent
                if len(keep) < need_n:
                    keep.append(o); continue
                if i < len(keep_sorted) and fmc(o) > r["supp_buffer"] * fmc(keep_sorted[i]):
                    keep.remove(keep_sorted[i]); keep.append(o); i += 1
            chosen += keep
        else:
            chosen += cands[:need_n]
    floor = r.get("floor")
    if floor and len(chosen) < floor:   # relax market-cap minimum
        rest = sorted([u for u in prim + supp if u not in chosen], key=fmc, reverse=True)
        chosen += rest[:floor - len(chosen)]
    return [u["id"] for u in chosen]


if __name__ == "__main__":  # smoke test
    p, s = sub_industries_as_of("2010-01-04", "XME")
    assert 15104045 not in p and 15104025 not in p
    assert 15104045 in sub_industries_as_of("2014-03-24", "XME")[0]
    assert 15104045 not in sub_industries_as_of("2014-03-21", "XME")[0]   # after-close convention
    assert 15104025 in sub_industries_as_of("2016-09-19", "XME")[0]
    assert 45101010 in sub_industries_as_of("2016-06-17", "XSW")[0]
    assert 45101010 not in sub_industries_as_of("2016-06-20", "XSW")[0]
    assert 50202020 in sub_industries_as_of("2019-01-02", "XSW")[0]
    assert 45102020 not in sub_industries_as_of("2023-03-20", "XSW")[0]
    assert 25503030 in sub_industries_as_of("2023-03-20", "XRT")[0]
    assert 25502010 not in sub_industries_as_of("2017-01-03", "XRT")[0]
    assert rules_as_of("2007-06-29", "XBI")["liq_min"] == 0.30
    assert rules_as_of("2008-06-30", "XBI")["liq_min"] == 0.60
    assert rules_as_of("2010-06-30", "XBI")["target"] == 25
    assert rules_as_of("2011-03-18", "XBI")["method"] == "coverage"
    assert rules_as_of("2011-03-21", "XBI")["target"] == 35
    assert not rules_as_of("2010-06-30", "KRE")["etf_tracks_this_index"]
    assert rules_as_of("2011-10-25", "KRE")["etf_tracks_this_index"]
    assert rules_as_of("2020-01-02", "XBI")["theoretical_portfolio_value"] == 2e9
    assert isinstance(rules_as_of("2025-01-02", "XBI")["theoretical_portfolio_value"], str)
    assert rebalance_calendar(2024)[3]["weight_price_date"] == "2024-12-11"
    assert rebalance_calendar(2024)[2]["weight_price_date"] == "2024-09-13"

    base = dict(in_tmi=True, us_domiciled=True, gics_sub_industry=35201010)
    ok, why = check_eligibility({**base, "float_mcap_usd": 6e8, "falr": 1.0}, "2020-01-02", "XBI")
    assert ok, why
    ok, why = check_eligibility({**base, "float_mcap_usd": 4.5e8, "falr": 1.0}, "2020-01-02", "XBI")
    assert not ok                                              # needs 150% at $400-500M
    ok, why = check_eligibility({**base, "float_mcap_usd": 4.5e8, "falr": 1.6}, "2020-01-02", "XBI")
    assert ok, why
    ok, why = check_eligibility({**base, "float_mcap_usd": 3.5e8, "falr": 0.6,
                                 "is_current_constituent": True}, "2020-01-02", "XBI")
    assert ok, why                                             # retention buffer
    ok, why = check_eligibility({**base, "float_mcap_usd": 2.5e8, "falr": 0.6,
                                 "is_current_constituent": True}, "2020-01-02", "XBI")
    assert not ok
    ok, why = check_eligibility({**base, "gics_sub_industry": 35203010, "float_mcap_usd": 9e9,
                                 "falr": 1.0}, "2020-01-02", "XBI")
    assert ok and any("supplementary" in w for w in why)
    ok, why = check_eligibility({**base, "liq_ratio_avg_mcap": 0.45}, "2007-06-29", "XBI")
    assert ok, why
    ok, why = check_eligibility({**base, "liq_ratio_avg_mcap": 0.45}, "2008-06-30", "XBI")
    assert not ok
    ok, why = check_eligibility({"gics_sub_industry": 40101015}, "2015-01-02", "KRE")
    assert ok and any("missing" in w for w in why)

    uni = [dict(id=f"HB{i}", in_tmi=True, us_domiciled=True, gics_sub_industry=25201030,
                float_mcap_usd=(20 - i) * 1e9, falr=1.2) for i in range(15)]
    uni += [dict(id=f"SP{i}", in_tmi=True, us_domiciled=True, gics_sub_industry=20102010,
                 float_mcap_usd=(40 - i) * 1e9, falr=1.0) for i in range(30)]
    sel = select_constituents(uni, "2020-01-02", "XHB")
    assert len(sel) == 35 and sum(x.startswith("HB") for x in sel) == 15, sel
    print("smoke test OK")
    for y in (2006, 2026):
        print(y, rebalance_calendar(y)[0])
    import json
    print(json.dumps(rules_as_of("2026-11-17", "XSW"), indent=1)[:1500])
