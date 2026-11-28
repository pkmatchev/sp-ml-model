"""Point-in-time eligibility rules for the indexes underlying iShares IBB and ITB.

Stdlib only. See README.md in this directory for sources and caveats.
Dates marked approx=True in a ruleset are bracketed, not documented to the day.

Public API
    rules_as_of(date, etf)                   -> dict (the ruleset in force)
    check_eligibility(snapshot, date, etf)   -> (bool, [reasons])
    review_schedule(year, etf)               -> list of dicts (reference/effective dates)

`date` is the review's *reference* date (or any date inside the rule regime);
`etf` is "IBB" or "ITB". Snapshot fields that are missing or None are skipped
(and reported as "skipped: ..." in the reasons), never treated as failures.
"""
from __future__ import annotations

import datetime as _dt
from typing import Any

D = _dt.date

# ---------------------------------------------------------------------------
# Classification code helpers
# ---------------------------------------------------------------------------
# ICB Biotechnology / Pharmaceuticals subsectors. Legacy 4-digit ICB codes
# (4573 Biotechnology, 4577 Pharmaceuticals) and the 2019+ 8-digit ICB codes
# (20103010 Biotechnology, 20103015 Pharmaceuticals). Names also accepted.
NBI_ICB_OK = {"4573", "4577", "20103010", "20103015",
              "biotechnology", "pharmaceuticals"}

# DJ (S&P DJI proprietary, legacy-ICB-coded) sub-sectors used by ITB's index.
DJ_HOME_CONSTRUCTION = "3728"
DJ_BUILDING_MATERIALS = "2353"
DJ_FURNISHINGS = "3726"
DJ_HOME_IMPROVEMENT_RETAIL = "5375"
DJ_SUPPLEMENTAL = {DJ_BUILDING_MATERIALS, DJ_FURNISHINGS, DJ_HOME_IMPROVEMENT_RETAIL}

NASDAQ_GS_GM = {"NASDAQ_GS", "NASDAQ_GM", "NASDAQ_NM"}  # NM = National Market (pre-Jul-2006 name)
ICE_EXCHANGES = {"NYSE", "NYSE_AMERICAN", "CBOE_BZX", "NASDAQ_GS", "NASDAQ_GM"}

# ---------------------------------------------------------------------------
# Rulesets (start inclusive, end exclusive). Boundaries are placed so that the
# REFERENCE date of the first review using a rule falls inside it (e.g. the
# Dec-2008 ITB expansion has reference date 2008-11-28 -> start 2008-11-01).
# Effective dates of each change are in `effective` and the README.
# ---------------------------------------------------------------------------
RULESETS: list[dict[str, Any]] = [
    # ---------------- IBB: Nasdaq Biotechnology Index (NBI) ----------------
    dict(etf="IBB", index="NASDAQ Biotechnology Index (NBI)", id="NBI-2006", effective="<=2006 (ICB wording in iShares SAI from 2006-07)",
         start=D(2006, 1, 1), end=D(2012, 3, 1), approx=True,
         classification="ICB Biotechnology or Pharmaceuticals",
         exchanges=NASDAQ_GS_GM, dual_listing_grandfather=True,
         min_mcap=200e6, min_adv=100_000, seasoning_months=6,
         seasoning_note="'seasoned' >= 6 months on Nasdaq or another recognized market; spin-off may use parent history",
         audit_opinion_rule=True,
         review="semi-annual", review_months=(5, 11),
         maint_mcap=100e6, maint_adv=50_000, maint_consecutive_fails=2,
         cap_rule="quarterly: if top weight >24% scale to 20%; if sum of >4.5% weights >48% scale to 40% (approx; documented 2005)"),
    dict(etf="IBB", index="NASDAQ Biotechnology Index (NBI)", id="NBI-2012", effective="2012-04-23 (seasoning 6->3 months; first used May-2012 ranking)",
         start=D(2012, 3, 1), end=D(2013, 6, 22), approx=True,
         classification="ICB Biotechnology or Pharmaceuticals",
         exchanges=NASDAQ_GS_GM, dual_listing_grandfather=True,
         min_mcap=200e6, min_adv=100_000, seasoning_months=3,
         seasoning_note=">= 3 full calendar months on Nasdaq/NYSE/NYSE Amex, excluding the month of initial listing",
         audit_opinion_rule=True,
         review="semi-annual", review_months=(5, 11),
         maint_mcap=100e6, maint_adv=50_000, maint_consecutive_fails=2,
         cap_rule="as NBI-2006 (approx)"),
    dict(etf="IBB", index="NASDAQ Biotechnology Index (NBI)", id="NBI-2013", effective="2013-06-21 after close (weights); first annual recon Dec-2013",
         start=D(2013, 6, 22), end=D(2020, 10, 1), approx=False,
         classification="ICB Biotechnology or Pharmaceuticals",
         exchanges=NASDAQ_GS_GM, dual_listing_grandfather=True,
         min_mcap=200e6, min_adv=100_000, seasoning_months=3,
         seasoning_note=">= 3 full months excl. listing month (as of last trading day of October from the 2017 text)",
         audit_opinion_rule=True,
         review="annual", review_months=(12,),
         maint_mcap=None, maint_adv=None, maint_consecutive_fails=None,
         cap_rule="quarterly: max 8% for top 5, others max 4%"),
    dict(etf="IBB", index="NASDAQ Biotechnology Index (NBI)", id="NBI-2020", effective="approx 2020 (new-format methodology; between Feb-2020 and Dec-2020 snapshots); 2021-05-28 spin-off tweaks",
         start=D(2020, 10, 1), end=D(2021, 6, 21), approx=True,
         classification="ICB Biotechnology or Pharmaceuticals subsector",
         exchanges=NASDAQ_GS_GM, dual_listing_grandfather=False,
         min_mcap=200e6, min_adv=100_000, adv_window="Jan 1 to end-October of the review year",
         seasoning_months=3,
         seasoning_note=">= 3 full calendar months excl. listing month on Nasdaq GS/GM/CM, NYSE, NYSE American or Cboe BZX, through end-October",
         audit_opinion_rule=False,
         review="annual", review_months=(12,),
         maint_mcap=None, maint_adv=None, maint_consecutive_fails=None,
         cap_rule="quarterly: max 8% for top 5, others max 4%"),
    # ---------------- IBB: ICE / NYSE Biotechnology Index ----------------
    dict(etf="IBB", index="ICE Biotechnology Index (renamed NYSE Biotechnology Index 2023-11-03)",
         id="ICEBIO-2021", effective="2021-06-21 (IBB switches index, on or around)", start=D(2021, 6, 21), end=D(9999, 1, 1), approx=False,
         classification="ICE Uniform Sector Classification: Biotechnology sub-industry group",
         exchanges=ICE_EXCHANGES, min_mcap=200e6, mcap_basis="security-level, NOT float-adjusted",
         min_free_float=0.05, min_adv=100_000, adv_window="10 months preceding the end-October reference date",
         seasoning_months=3,
         seasoning_note=">= 3 full calendar months past listing, excl. listing month, incl. October reference month",
         review="annual", review_months=(12,),
         cap_rule="quarterly: 8% all; non-top-5 capped 4%; ADRs in aggregate <= 10%"),
    # ---------------- ITB: Dow Jones U.S. Select Home Construction Index ----------------
    dict(etf="ITB", index="Dow Jones U.S. Select Home Construction Index", id="DJHC-2006", effective="2006-04-28 index launch; ITB launched 2006-05-01",
         start=D(2006, 4, 28), end=D(2008, 11, 1), approx=True,
         universe="Dow Jones U.S. Total Market Index (DJ U.S. Household Goods subset)",
         subsectors={DJ_HOME_CONSTRUCTION}, supplemental_rule=None,
         entry_fmc=500e6, retention_fmc=100e6, entry_retention_approx=True,
         min_count=None, review="quarterly", review_months=(3, 6, 9, 12),
         cap_rule="25% single; sum of >5% weights <=45%; top-5 <=65%"),
    dict(etf="ITB", index="Dow Jones U.S. Select Home Construction Index", id="DJHC-2008", effective="approx 2008-12-22 (between 2008-10-31 and 2009-01-31 holdings)",
         start=D(2008, 11, 1), end=D(2014, 11, 1), approx=True,
         universe="Dow Jones U.S. Broad Stock Market Index",
         subsectors={DJ_HOME_CONSTRUCTION} | DJ_SUPPLEMENTAL,
         supplemental_rule="exclude_office_furniture",
         entry_fmc=500e6, retention_fmc=100e6, entry_retention_approx=False,
         min_count=None, review="quarterly", review_months=(3, 6, 9, 12),
         supplemental_cap=0.40,
         cap_rule="25% single; sum of >=5% <=45%; top-5 <=65%; supplemental subsectors <=40% aggregate"),
    dict(etf="ITB", index="Dow Jones U.S. Select Home Construction Index", id="DJHC-2015", effective="approx 2014-12-22 (between Sep-2014 and Jun-2015 documents)",
         start=D(2014, 11, 1), end=D(2018, 2, 1), approx=True,
         universe="Dow Jones U.S. Broad Stock Market Index",
         subsectors={DJ_HOME_CONSTRUCTION} | DJ_SUPPLEMENTAL,
         supplemental_rule="majority_revenue_residential",
         entry_fmc=500e6, retention_fmc=100e6, entry_retention_approx=False,
         min_count=None, review="quarterly", review_months=(3, 6, 9, 12),
         supplemental_cap=0.35,
         cap_rule="25% single; sum of >=5% <=45%; top-5 <=65%; supplemental <=35% aggregate"),
    dict(etf="ITB", index="Dow Jones U.S. Select Home Construction Index", id="DJHC-2018", effective="2018-03-16 after close (min 22 constituents)",
         start=D(2018, 2, 1), end=D(2019, 2, 1), approx=False,
         universe="Dow Jones U.S. Broad Stock Market Index",
         subsectors={DJ_HOME_CONSTRUCTION} | DJ_SUPPLEMENTAL,
         supplemental_rule="majority_revenue_residential",
         entry_fmc=500e6, retention_fmc=100e6, entry_retention_approx=False,
         min_count=22, review="quarterly", review_months=(3, 6, 9, 12),
         supplemental_cap=0.35,
         cap_rule="25% single; sum of >=5% <=45%; top-5 <=65%; supplemental <=35% aggregate"),
    dict(etf="ITB", index="Dow Jones U.S. Select Home Construction Index", id="DJHC-2019", effective="2019-03-15 after close (new capping)",
         start=D(2019, 2, 1), end=D(9999, 1, 1), approx=False,
         universe="Dow Jones U.S. Broad Stock Market Index",
         subsectors={DJ_HOME_CONSTRUCTION} | DJ_SUPPLEMENTAL,
         supplemental_rule="majority_revenue_residential",
         entry_fmc=500e6, retention_fmc=100e6, entry_retention_approx=False,
         min_count=22, review="quarterly", review_months=(3, 6, 9, 12),
         supplemental_cap=0.35,
         cap_rule="home construction <=65% aggregate, 22.5% single; supplemental <=35% aggregate, 4.5% single; then 22.5% single and sum of >4.5% <=45%"),
]


def _to_date(d) -> _dt.date:
    if isinstance(d, _dt.datetime):
        return d.date()
    if isinstance(d, _dt.date):
        return d
    return _dt.date.fromisoformat(str(d)[:10])


def rules_as_of(date, etf: str) -> dict:
    """Return the ruleset in force for `etf` on `date` (raises if none)."""
    d = _to_date(date)
    etf = etf.upper()
    for r in RULESETS:
        if r["etf"] == etf and r["start"] <= d < r["end"]:
            return dict(r)
    raise ValueError(f"no ruleset for {etf} on {d}")


def _third_friday(y: int, m: int) -> _dt.date:
    d = _dt.date(y, m, 1)
    d += _dt.timedelta(days=(4 - d.weekday()) % 7)
    return d + _dt.timedelta(days=14)


def _last_weekday(y: int, m: int) -> _dt.date:
    d = (_dt.date(y + (m == 12), m % 12 + 1, 1) - _dt.timedelta(days=1))
    while d.weekday() >= 5:
        d -= _dt.timedelta(days=1)
    return d  # holidays not handled


def review_schedule(year: int, etf: str) -> list[dict]:
    """Membership-changing reviews in `year` (holidays ignored)."""
    out = []
    etf = etf.upper()
    for m in (3, 5, 6, 9, 11, 12):
        eff = _third_friday(year, m)
        try:
            r = rules_as_of(eff, etf)
        except ValueError:
            continue
        if m not in r["review_months"]:
            continue
        if r["id"].startswith("NBI") and r["review"] == "semi-annual":
            ref = _last_weekday(year, m - 2)          # end-March / end-September market data
            note = "TSO from SEC filings through end-April/October"
        elif r["id"].startswith(("NBI", "ICEBIO")):
            ref = _last_weekday(year, 10)             # end-October eligibility data
            note = "weights/TSO as of end-November"
        else:
            ref = _last_weekday(year, m - 1)          # last trading day of prior month
            note = "classification as of effective date; prices 7 business days before"
        out.append(dict(ruleset=r["id"], reference_date=ref,
                        effective_after_close=eff, note=note))
    return out


def _get(s: dict, k: str):
    v = s.get(k)
    return None if v is None else v


def check_eligibility(snapshot: dict, date, etf: str) -> tuple[bool, list[str]]:
    """Apply the point-in-time screen. Missing fields are skipped.

    Common snapshot keys
      NBI : exchange, dual_listed_pre2004, icb_subsector, market_cap_usd, adv_shares,
            months_seasoned, is_spinoff, in_bankruptcy, pending_deal,
            audit_opinion_withdrawn, is_constituent, failed_maint_last_review
      ICE : exchange, ice_biotech (bool), market_cap_usd, free_float_pct (0-1),
            adv_shares, months_seasoned, security_type
      DJHC: in_dj_universe (bool), dj_subsector, float_mcap_usd, is_constituent,
            is_limited_partnership, majority_rev_residential, majority_rev_office_furniture
    """
    r = rules_as_of(date, etf)
    s = snapshot
    reasons: list[str] = []
    ok = True

    def fail(msg):
        nonlocal ok
        ok = False
        reasons.append("FAIL: " + msg)

    def skip(field):
        reasons.append(f"skipped: {field} missing")

    rid = r["id"]
    if rid.startswith("NBI"):
        ex = _get(s, "exchange")
        if ex is None:
            skip("exchange")
        elif ex not in r["exchanges"]:
            if not (r.get("dual_listing_grandfather") and s.get("dual_listed_pre2004")):
                fail(f"exchange {ex} not Nasdaq Global Select/Global Market")
        icb = _get(s, "icb_subsector")
        if icb is None:
            skip("icb_subsector")
        elif str(icb).strip().lower() not in NBI_ICB_OK:
            fail(f"ICB {icb} not Biotechnology/Pharmaceuticals")
        for k, msg in (("in_bankruptcy", "in bankruptcy"), ("pending_deal", "definitive agreement pending")):
            v = _get(s, k)
            if v is None:
                skip(k)
            elif v:
                fail(msg)
        if r.get("audit_opinion_rule"):
            v = _get(s, "audit_opinion_withdrawn")
            if v:
                fail("audit opinion withdrawn")
        is_c = bool(s.get("is_constituent"))
        semi = r["review"] == "semi-annual"
        mc, adv = _get(s, "market_cap_usd"), _get(s, "adv_shares")
        if semi and is_c:
            # Maintenance test: removal only after failing two consecutive rankings.
            if mc is None or adv is None:
                skip("market_cap_usd/adv_shares")
            elif mc < r["maint_mcap"] or adv < r["maint_adv"]:
                if s.get("failed_maint_last_review"):
                    fail("failed maintenance criteria ($100M / 50k ADV) for 2 consecutive rankings")
                elif s.get("failed_maint_last_review") is None:
                    reasons.append("WARN: fails maintenance now; prior-review status unknown (retained if it passed last time)")
                else:
                    reasons.append("note: fails maintenance once; retained this review")
        else:
            if mc is None:
                skip("market_cap_usd")
            elif mc < r["min_mcap"]:
                fail(f"market cap {mc:,.0f} < {r['min_mcap']:,.0f}")
            if adv is None:
                skip("adv_shares")
            elif adv < r["min_adv"]:
                fail(f"ADV {adv:,.0f} < {r['min_adv']:,}")
        if not is_c:
            ms = _get(s, "months_seasoned")
            if s.get("is_spinoff") and rid == "NBI-2006":
                reasons.append("note: spin-off; parent operating history may count for seasoning")
            elif ms is None:
                skip("months_seasoned")
            elif ms < r["seasoning_months"]:
                fail(f"seasoning {ms} < {r['seasoning_months']} months")

    elif rid.startswith("ICEBIO"):
        ex = _get(s, "exchange")
        if ex is None:
            skip("exchange")
        elif ex not in r["exchanges"]:
            fail(f"exchange {ex} not eligible")
        v = _get(s, "ice_biotech")
        if v is None:
            skip("ice_biotech")
        elif not v:
            fail("not ICE Biotechnology sub-industry group")
        for k, thr, lab in (("market_cap_usd", r["min_mcap"], "market cap"),
                            ("free_float_pct", r["min_free_float"], "free float"),
                            ("adv_shares", r["min_adv"], "10-month ADV")):
            v = _get(s, k)
            if v is None:
                skip(k)
            elif v < thr:
                fail(f"{lab} {v:,} < {thr:,}")
        ms = _get(s, "months_seasoned")
        if ms is None:
            skip("months_seasoned")
        elif ms < r["seasoning_months"]:
            fail(f"seasoning {ms} < {r['seasoning_months']} months")
        st = _get(s, "security_type")
        if st is not None and st.lower() not in {"common", "ordinary", "adr", "sbi", "lp"}:
            fail(f"security type {st} not eligible")

    else:  # DJ U.S. Select Home Construction
        v = _get(s, "in_dj_universe")
        if v is None:
            skip("in_dj_universe")
        elif not v:
            fail(f"not in {r['universe']}")
        sub = _get(s, "dj_subsector")
        if sub is None:
            skip("dj_subsector")
        else:
            sub = str(sub)
            if sub not in r["subsectors"]:
                fail(f"DJ sub-sector {sub} not eligible in {rid}")
            elif sub in DJ_SUPPLEMENTAL:
                if r["supplemental_rule"] == "exclude_office_furniture":
                    of = _get(s, "majority_rev_office_furniture")
                    if of is None:
                        skip("majority_rev_office_furniture")
                    elif of:
                        fail("majority revenue from office furniture")
                elif r["supplemental_rule"] == "majority_revenue_residential":
                    rr = _get(s, "majority_rev_residential")
                    if rr is None:
                        skip("majority_rev_residential")
                    elif not rr:
                        fail("supplemental sub-sector without majority residential revenue")
        if s.get("is_limited_partnership"):
            fail("limited partnership")
        fmc = _get(s, "float_mcap_usd")
        thr = r["retention_fmc"] if s.get("is_constituent") else r["entry_fmc"]
        if fmc is None:
            skip("float_mcap_usd")
        elif fmc < thr:
            fail(f"float mcap {fmc:,.0f} < {thr:,.0f} ({'retention' if s.get('is_constituent') else 'entry'})")
        if r.get("entry_retention_approx"):
            reasons.append("note: pre-Dec-2008 Home Construction thresholds not documented; $500M/$100M assumed")
        if r.get("min_count"):
            reasons.append(f"note: if < {r['min_count']} eligible, largest non-constituents are added regardless of the $500M entry floor")

    if r.get("approx"):
        reasons.append(f"note: ruleset {rid} boundaries are approximate")
    return ok, reasons


if __name__ == "__main__":  # smoke test
    # IBB / NBI, Nov-2011 semi-annual: incumbent failing maintenance twice -> out
    print(check_eligibility(dict(exchange="NASDAQ_GM", icb_subsector="4573", market_cap_usd=80e6,
                                 adv_shares=40_000, is_constituent=True, failed_maint_last_review=True,
                                 in_bankruptcy=False, pending_deal=False), "2011-09-30", "IBB"))
    # IBB / NBI, Dec-2015 annual: newcomer with 4 months seasoning passes; NYSE listing fails
    print(check_eligibility(dict(exchange="NASDAQ_GS", icb_subsector="Biotechnology", market_cap_usd=450e6,
                                 adv_shares=250_000, months_seasoned=4), "2015-10-30", "IBB"))
    print(check_eligibility(dict(exchange="NYSE", icb_subsector="4577", market_cap_usd=5e9,
                                 adv_shares=1e6, months_seasoned=60), "2015-10-30", "IBB"))
    # IBB / ICE, Dec-2023: NYSE biotech eligible; thin float fails
    print(check_eligibility(dict(exchange="NYSE", ice_biotech=True, market_cap_usd=900e6, free_float_pct=0.03,
                                 adv_shares=300_000, months_seasoned=24), "2023-10-31", "IBB"))
    # ITB 2007: building materials company not yet eligible; homebuilder passes
    print(check_eligibility(dict(in_dj_universe=True, dj_subsector="2353", float_mcap_usd=3e9), "2007-08-31", "ITB"))
    print(check_eligibility(dict(in_dj_universe=True, dj_subsector="3728", float_mcap_usd=700e6), "2007-08-31", "ITB"))
    # ITB 2024: incumbent homebuilder at $150M stays; retailer without residential majority fails
    print(check_eligibility(dict(in_dj_universe=True, dj_subsector="3728", float_mcap_usd=150e6,
                                 is_constituent=True), "2024-02-29", "ITB"))
    print(check_eligibility(dict(in_dj_universe=True, dj_subsector="5375", float_mcap_usd=50e9,
                                 majority_rev_residential=False), "2024-02-29", "ITB"))
    for e in ("IBB", "ITB"):
        for y in (2012, 2013, 2021):
            print(e, y, [(x["ruleset"], str(x["reference_date"]), str(x["effective_after_close"]))
                         for x in review_schedule(y, e)])
    # every date 2006-2026 resolves to exactly one ruleset per ETF
    d = D(2006, 5, 1)
    while d <= D(2026, 11, 17):
        for e in ("IBB", "ITB"):
            assert sum(r["etf"] == e and r["start"] <= d < r["end"] for r in RULESETS) == 1, (e, d)
        d += _dt.timedelta(days=7)
    print("smoke test OK")
