"""Point-in-time eligibility and selection rules for the Nasdaq-100 Index (NDX), tracked by QQQ.

Stdlib only.  See README.md for sources, brackets and caveats.

Date convention
---------------
A change with effective date D applies to any query date d >= D.
Several changes can only be bracketed between two archived editions of the methodology.
For those, ``effective`` is an assumed date (normally the earliest date the new text is
evidenced) and ``bracket`` gives (last date old text evidenced, first date new text evidenced).
``certain`` is False for them.  Use ``CHANGES`` directly if you want to test both sides of a bracket.

What ``check_eligibility`` tests
--------------------------------
It tests *security-level* eligibility for inclusion (the "Initial Eligibility Criteria" /
"Security Eligibility Criteria") as of ``date``.  It does not rank, so it cannot tell whether
the security would actually be selected - use ``rules_as_of(date)["selection"]`` for that.
Fields missing from ``snapshot`` (or set to None) are skipped, never failed.

Snapshot keys (all optional)
----------------------------
exchange                 one of "NASDAQ_NM" (National Market, pre-2006-07), "NASDAQ_GS", "NASDAQ_GM",
                         "NASDAQ_CM" (Capital/SmallCap), "NASDAQ_OTHER_AFFILIATE", "NYSE",
                         "NYSE_AMERICAN", "CBOE_BZX", "NYSE_ARCA", "OTC", ...  (primary US listing)
other_us_listing         bool, also listed on another (non-Nasdaq) US exchange
dual_listed_before_2004  bool, that other listing existed before 2004-01-01 and was kept continuously
security_type            "common", "ordinary", "adr", "nyrs", "tracking", "reit", "lp", "sbi", "llc",
                         "etf", "cef", "preferred", "warrant", "right", "unit", "convertible", "spac",
                         "when_issued"
is_financial             bool, classified Financials (ICB 8000 pre-2020 structure / ICB Industry 30 after)
icb_industry             alternative to is_financial: int code or str name ("Financials", "Real Estate", ...)
is_reit                  bool
is_spac                  bool (blank-cheque company before its business combination)
is_when_issued           bool
foreign_issuer           bool, issuer organised outside the US (for ADRs: the underlying issuer)
has_listed_options       bool, has US listed options or is eligible for them
in_bankruptcy            bool
pending_ineligibility    bool, definitive agreement / plan that would make it ineligible (merger, delisting...)
audit_opinion_withdrawn  bool
adv_shares_3m            float, average daily share volume over the 3-month liquidity window
advt_usd_3m              float, average daily traded value (USD) over the liquidity window
free_float               float in [0, 1]
listing_date             datetime.date of first trading on a seasoning exchange
                         (for an ex-SPAC: date of the business combination)
seasoning_months         int, full calendar months listed excluding the listing month (overrides listing_date)
is_spinoff_of_member     bool (spun off from a current constituent)
is_index_member          bool, already a constituent (seasoning exemption; continued-eligibility mode)
issuer_has_other_class_in_index  bool (pre-2014-12-19 one-security-per-issuer rule)
top25pct_6m              bool, would rank in top 25% of index by mcap for 6 prior month-ends (pre-2012 1-yr seasoning)
fast_entry_top40         bool, Full Market Cap ranks within top 40 of current constituents (2026-05-01+)
trading_days_listed      int, trading days on eligible exchange (fast entry needs >= 7)
"""
from __future__ import annotations

import copy
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Any

INDEX = "Nasdaq-100 Index (NDX)"
ETF = "QQQ (Invesco QQQ Trust, Series 1)"

# ---------------------------------------------------------------------------
# Base state: rules in force on 2006-01-01 (Jan-2006 QQQ prospectus text)
# ---------------------------------------------------------------------------
_BASE: dict[str, Any] = {
    # listing
    "eligible_exchanges": {"NASDAQ_NM"},
    "exclusive_us_listing": True,           # US listing must be exclusively on eligible Nasdaq tier(s)
    "grandfather_dual_listed_pre_2004": True,
    # security types
    "eligible_security_types": {"common", "ordinary", "adr", "tracking"},
    "excluded_security_types": {"cef", "convertible", "etf", "llc", "lp", "preferred", "right", "sbi",
                                "warrant", "unit", "derivative"},
    "reit_excluded_explicitly": False,      # pre-2020: REITs excluded implicitly via ICB 8000 (Real Estate 8600)
    "spac_excluded": False,
    "when_issued_excluded": False,
    "one_security_per_issuer": True,
    # sector
    "financial_definition": "non-financial company (definition not stated in 2006-2011 prospectuses; "
                            "ICB used for sector reporting since >=2005; ICB 8000 explicit in Jan-2012 methodology)",
    "real_estate_non_reit_eligible": False,  # Real Estate sat inside ICB 8000 Financials
    # domicile
    "foreign_allowed": True,
    "foreign_requires_us_options": True,
    # liquidity / size / float
    "min_adv_shares": 200_000,
    "min_advt_usd": None,
    "min_free_float": None,
    "min_market_cap": None,
    # seasoning
    "seasoning": {"kind": "years", "years": 2, "years_if_top25pct": 1,
                  "exchanges": "any recognized market", "members_exempt": True,
                  "spinoff_uses_history": True},
    # other
    "no_bankruptcy": True,
    "no_pending_ineligibility_agreement": True,
    "no_withdrawn_audit_opinion": True,
    "fast_entry": None,
    # ranking measure
    "ranking_unit": "security",
    "ranking_market_cap": "TSO x price of the single listed security; ADRs: depositary shares outstanding",
    # selection at the annual reconstitution
    "selection": {
        "frequency": "annual (December)",
        "auto_add_top": None,                 # top-N ranked are always selected
        "retain_members_top": 100,
        "buffer_band": (101, 125),
        "buffer_condition": "member ranked in top 100 at previous Ranking Review",
        "fill_rule": "remaining slots: largest eligible non-members",
        "quarterly_rank_review": None,
    },
    # intra-year deletion rules
    "deletion": {
        "weight_rule": {"min_weight": 0.0010, "consecutive_month_ends": 2,
                        "timing": "removed after close of 3rd Friday of following month",
                        "extra_condition": None},
        "other": ["no longer meets continued criteria (exchange, financial, bankruptcy, audit opinion)",
                  "merger/acquisition", "delisting / move to another exchange"],
        "replacement": "largest-mcap non-member meeting Initial Eligibility Criteria",
        "spinoffs_added": False,
    },
    # calendar
    "calendar": {
        "ranking_price_date": "last trading day of October",
        "shares_outstanding_date": "TSO from SEC filings through end of November",
        "liquidity_window": "3 months (stated explicitly from 2015 edition; Aug-Oct for Oct ranking)",
        "announcement": "early December (press release; in practice evening of 2nd Friday of December)",
        "effective": "after the close of the 3rd Friday of December",
        "quarterly_reviews": "share/weight rebalance after close 3rd Friday Mar/Jun/Sep/Dec",
    },
    "weighting_note": "modified market-cap; quarterly rebalance if top weight >24% or sum(>4.5%) >48%",
}


@dataclass(frozen=True)
class Change:
    effective: date
    description: str
    updates: dict = field(default_factory=dict)          # dotted keys -> new value
    certain: bool = True
    bracket: tuple[date, date] | None = None
    source: str = ""


CHANGES: list[Change] = [
    Change(date(2006, 7, 1),
           "Nasdaq National Market split into Nasdaq Global Select Market and Nasdaq Global Market; "
           "eligible tiers become NGS + NGM (Capital Market never eligible).",
           {"eligible_exchanges": {"NASDAQ_GS", "NASDAQ_GM"}},
           source="Jan-2007 QQQ prospectus; Nasdaq tier change 2006-07-01"),
    Change(date(2007, 1, 31),
           "Buffer: members ranked 101-125 also retained if added to the index since the previous Ranking Review.",
           {"selection.buffer_condition": "member ranked in top 100 at previous Ranking Review "
                                          "OR added to index since previous Ranking Review"},
           certain=False, bracket=(date(2006, 1, 31), date(2007, 1, 31)),
           source="QQQ prospectuses Jan-2006 vs Jan-2007"),
    Change(date(2012, 4, 23),
           "Seasoning cut from 2 years (1 year if top-25%) to 3 full calendar months (excluding month of "
           "initial listing) on NASDAQ, NYSE or NYSE Amex. Announced 2012-04-13/14.",
           {"seasoning": {"kind": "months", "months": 3, "exclude_listing_month": True,
                          "exchanges": {"NASDAQ_GS", "NASDAQ_GM", "NASDAQ_CM", "NASDAQ_NM", "NYSE", "NYSE_AMERICAN"},
                          "members_exempt": True, "ref_month_counts": True}},
           source="NASDAQ OMX press release 2012-04-13 (Mondo Visione); May-2012 methodology"),
    Change(date(2012, 1, 1),
           "Non-financial defined explicitly as any ICB Industry except 8000 Financials "
           "(first edition read: Jan-2012; may be older).",
           {"financial_definition": "ICB Industry code != 8000 (Financials incl. Real Estate/REITs 8600)"},
           certain=False, bracket=(date(2006, 1, 31), date(2012, 3, 9)),
           source="Methodology Jan-2012"),
    Change(date(2014, 12, 19),
           "Multiple share classes of one issuer allowed; ranking by issuer (combined market cap of its eligible classes).",
           {"one_security_per_issuer": False, "ranking_unit": "issuer",
            "ranking_market_cap": "combined mcap of issuer's listed eligible classes; ADRs: depositary shares"},
           source="QQQ 497 supplement 2014-10-17 (effective after close 2014-12-19)"),
    Change(date(2018, 11, 1),
           "Top-75 rule: any eligible non-member ranked in top 75 at the annual review is added "
           "(smallest member removed).",
           {"selection.auto_add_top": 75},
           certain=False, bracket=(date(2018, 8, 23), date(2018, 12, 3)),
           source="Methodology 'November 2018' (captured 2018-12-03) vs Aug-2018 capture"),
    Change(date(2018, 11, 1),
           "Seasoning exchanges listed as Nasdaq, NYSE or CBOE; pending-agreement exclusion limited to "
           "'highly probable' transactions.",
           {"seasoning.exchanges": {"NASDAQ_GS", "NASDAQ_GM", "NASDAQ_CM", "NASDAQ_NM", "NYSE", "NYSE_AMERICAN", "CBOE_BZX"}},
           certain=False, bracket=(date(2018, 8, 23), date(2018, 12, 3)),
           source="Methodology November 2018"),
    Change(date(2020, 11, 11),
           "Methodology rewritten (new format): dual-listing grandfather and audit-opinion criterion dropped; "
           "seasoning exchanges = Nasdaq GS/GM/CM, NYSE, NYSE American, Cboe BZX, counted to the reference "
           "month inclusive; liquidity window = 3 calendar months ending with the reference month; "
           "selection written as ordered steps; 0.10% removals 'as soon as practicable'. "
           "This edition also listed SBIs and LP interests as eligible types (reversed by Dec-2020).",
           {"grandfather_dual_listed_pre_2004": False,
            "no_withdrawn_audit_opinion": False,
            "seasoning.exchanges": {"NASDAQ_GS", "NASDAQ_GM", "NASDAQ_CM", "NYSE", "NYSE_AMERICAN", "CBOE_BZX"},
            "eligible_security_types": {"common", "ordinary", "adr", "tracking", "sbi", "lp"},
            "excluded_security_types": {"cef", "convertible", "etf", "llc", "preferred", "right", "warrant",
                                        "unit", "derivative"},
            "deletion.weight_rule.timing": "removed as soon as practicable",
            "calendar.liquidity_window": "3 calendar months ending with reference month (Aug-Oct)"},
           certain=False, bracket=(date(2019, 7, 2), date(2020, 11, 11)),
           source="Methodology captures 2019-07-02 (Dec-2018 text) vs 2020-11-11 (new format)"),
    Change(date(2020, 12, 22),
           "REITs explicitly ineligible; financial = ICB 'Financials' Industry (new ICB structure in which "
           "Real Estate is its own Industry); SBI/LP removed from eligible types again. "
           "Non-REIT Real Estate companies become eligible.",
           {"reit_excluded_explicitly": True,
            "real_estate_non_reit_eligible": True,
            "financial_definition": "ICB Industry 'Financials' (30); Real Estate (35) eligible unless REIT",
            "eligible_security_types": {"common", "ordinary", "adr", "tracking"},
            "excluded_security_types": {"cef", "convertible", "etf", "llc", "lp", "preferred", "right", "sbi",
                                        "warrant", "unit", "derivative", "reit"}},
           certain=False, bracket=(date(2020, 11, 11), date(2020, 12, 22)),
           source="Methodology captured 2020-11-11 vs edition created 2020-12-22 (captured 2021-03-19); "
                  "Jan-2021 QQQ prospectus"),
    Change(date(2021, 5, 28),
           "Spin-offs of members are added to the index (removed if <0.10% weight after 2nd day); "
           "spin-off adds exempt from seasoning, count as 'added since previous reconstitution' for the "
           "101-125 buffer, and are not replaced when removed.",
           {"deletion.spinoffs_added": True,
            "selection.buffer_condition": "member ranked in top 100 at previous reconstitution OR added "
                                          "since (as replacement or spin-off)"},
           source="Methodology change log (effective 5/28/2021); NDX_methodology_redline_2021_05_28"),
    Change(date(2024, 6, 24),
           "Consultation (Nov-2023) outcome: $5M 3-month ADVT replaces 200k-share ADV; 10% minimum free float; "
           "foreign-issuer listed-options requirement removed; SPACs and when-issued ineligible (SPAC pre-merger "
           "history does not count for seasoning); NY Registry Shares eligible; primary-listing ADRs ranked on full "
           "global mcap; single reference date = last trading day of November; announcement after close 2nd "
           "Friday of December; effective at open after 3rd Friday; members explicitly exempt from seasoning; "
           "0.10% removal only if a larger replacement exists.",
           {"min_adv_shares": None, "min_advt_usd": 5_000_000, "min_free_float": 0.10,
            "foreign_requires_us_options": False, "spac_excluded": True, "when_issued_excluded": True,
            "eligible_security_types": {"common", "ordinary", "adr", "nyrs", "tracking"},
            "ranking_market_cap": "combined mcap of listed eligible classes (unlisted excluded); non-primary ADRs "
                                  "on depositary shares; primary-listing ADRs on full global mcap",
            "deletion.weight_rule.extra_condition": "only if a replacement with larger mcap is available",
            "calendar": {
                "ranking_price_date": "last trading day of November",
                "shares_outstanding_date": "last trading day of November",
                "liquidity_window": "3 calendar months ending with November (Sep-Nov)",
                "announcement": "after the close on the 2nd Friday of December",
                "effective": "market open on the first trading day after the 3rd Friday of December",
                "quarterly_reviews": "reference = last trading day Feb/May/Aug/Nov; announced after close 2nd "
                                     "Friday; effective open after 3rd Friday of Mar/Jun/Sep/Dec",
            }},
           source="Methodology change log (effective 6/24/2024); Nov-2023 consultation"),
    Change(date(2025, 5, 28),
           "0.10% weight rule narrowed: removal only if ALSO ranked outside top 100 eligible companies at the "
           "most recent month-end.",
           {"deletion.weight_rule.extra_condition": "only if also ranked outside top 100 eligible companies "
                                                    "by mcap at the latest month-end"},
           certain=False, bracket=(date(2025, 5, 7), date(2025, 5, 28)),
           source="Methodology digest change between Wayback captures 2025-05-07 and 2025-05-28"),
    Change(date(2026, 5, 1),
           "Feb-2026 consultation outcome: listing = primarily listed on a US Nasdaq-affiliated exchange "
           "(excl. Capital Market; exclusivity dropped); 10% float minimum removed (weights cap TSO at 3x free "
           "float); ranking on Full Market Cap incl. unlisted classes (applied from June-2026 review); Fast Entry "
           "for IPOs/switches/risers ranking in top 40 of constituents (seasoning waived, ADVT >= $5M since "
           "listing, >= 7 trading days); 0.10% rule replaced by quarterly removal of members ranked outside "
           "top 125 (first applied at the June-22-2026 review); intra-quarter TSO updates stopped; index can "
           "temporarily exceed 100 names; spin-offs removed if not top-125 after 2nd day; announcements on the "
           "6th trading day before the effective date.",
           {"eligible_exchanges": {"NASDAQ_GS", "NASDAQ_GM", "NASDAQ_OTHER_AFFILIATE"},
            "exclusive_us_listing": False,
            "min_free_float": None,
            "fast_entry": {"rank_within_constituents": 40, "min_trading_days": 7,
                           "advt_window": "since first trading day", "add_after_trading_days": 15},
            "seasoning.exchanges": {"NASDAQ_GS", "NASDAQ_GM", "NASDAQ_CM", "NASDAQ_OTHER_AFFILIATE", "NYSE",
                                    "NYSE_AMERICAN", "CBOE_BZX"},
            "ranking_market_cap": "Full Market Cap: listed + unlisted classes (direct listings, primary ADRs); "
                                  "non-primary ADRs: depositary shares only",
            "deletion.weight_rule": None,
            "selection.quarterly_rank_review": {"months": ("Mar", "Jun", "Sep"), "remove_outside_rank": 125,
                                                "replace_if_count_below": 100, "fast_entry_top": 40},
            "calendar.announcement": "after the close on the 6th trading day before the effective date",
            "calendar.quarterly_reviews": "Mar/Jun/Sep: rank review (outside top 125 removed) + fast entry; "
                                          "reference last trading day of prior month"},
           source="Methodology_NDX (effective May 1 2026); Methodology change log; 2026 May FAQ; QQQ 497 2026-04-30"),
]
CHANGES.sort(key=lambda c: c.effective)


def _set(d: dict, dotted: str, value: Any) -> None:
    keys = dotted.split(".")
    for k in keys[:-1]:
        if d.get(k) is None:
            d[k] = {}
        d = d[k]
    d[keys[-1]] = copy.deepcopy(value)


def rules_as_of(d: date) -> dict:
    """Rules in force on date ``d`` (changes with effective <= d applied)."""
    r = copy.deepcopy(_BASE)
    applied, uncertain = [], []
    for c in CHANGES:
        if c.effective <= d:
            for k, v in c.updates.items():
                _set(r, k, v)
            applied.append((c.effective.isoformat(), c.description))
        if c.bracket and c.bracket[0] <= d < c.bracket[1]:
            uncertain.append((c.effective.isoformat(), c.bracket, c.description))
    r["as_of"] = d.isoformat()
    r["applied_changes"] = applied
    r["inside_uncertainty_bracket"] = uncertain
    return r


def _months_seasoned(listing: date, ref: date) -> int:
    """Full calendar months after the listing month up to and including ref's month."""
    return (ref.year * 12 + ref.month) - (listing.year * 12 + listing.month)


def _is_financial(s: dict, r: dict) -> bool | None:
    if s.get("is_financial") is not None:
        return bool(s["is_financial"])
    ind = s.get("icb_industry")
    if ind is None:
        return None
    if isinstance(ind, str):
        name = ind.strip().lower()
        if name == "financials":
            return True
        if name == "real estate":
            return not r["real_estate_non_reit_eligible"] if not s.get("is_reit") else True
        return False
    # Integer codes: old (pre-2019) ICB 4-digit industry/supersector codes 8000-8999 (8600-8699 = Real Estate),
    # or new-structure 2-digit industry codes 30 (Financials) / 35 (Real Estate). Other codes = non-financial.
    # (New 4-digit supersector codes such as 3010 clash with old 3000 Consumer Goods; pass 2-digit industry.)
    code = int(ind)
    if 8600 <= code < 8700 or code == 35:
        return not r["real_estate_non_reit_eligible"] if not s.get("is_reit") else True
    return 8000 <= code < 9000 or code == 30


def check_eligibility(snapshot: dict, d: date) -> tuple[bool, list[str]]:
    """Security-level eligibility for inclusion as of ``d``. Returns (eligible, reasons_failed)."""
    r = rules_as_of(d)
    s = {k: v for k, v in snapshot.items() if v is not None}
    fails: list[str] = []
    member = bool(s.get("is_index_member", False))

    # listing
    ex = s.get("exchange")
    if ex is not None and ex not in r["eligible_exchanges"]:
        fails.append(f"exchange {ex} not in {sorted(r['eligible_exchanges'])}")
    if r["exclusive_us_listing"] and s.get("other_us_listing"):
        grand = r["grandfather_dual_listed_pre_2004"] and s.get("dual_listed_before_2004")
        if not grand:
            fails.append("US listing not exclusive to eligible Nasdaq tiers")

    # security type
    st = s.get("security_type")
    if st is not None:
        if st in r["excluded_security_types"] or st not in r["eligible_security_types"] | {"reit", "spac"}:
            if st not in ("reit", "spac"):
                fails.append(f"security type {st} not eligible")
    if s.get("is_reit") or st == "reit":
        if r["reit_excluded_explicitly"]:
            fails.append("REIT")
        elif s.get("icb_industry") is None and s.get("is_financial") is None:
            fails.append("REIT (ICB 8000 Financials/Real Estate before Dec-2020)")
    if r["spac_excluded"] and (s.get("is_spac") or st == "spac"):
        fails.append("SPAC")
    if r["when_issued_excluded"] and (s.get("is_when_issued") or st == "when_issued"):
        fails.append("when-issued security")
    if r["one_security_per_issuer"] and s.get("issuer_has_other_class_in_index") and not member:
        fails.append("issuer already has a security in the index (one security per issuer)")

    # sector
    fin = _is_financial(s, r)
    if fin:
        fails.append("financial company")

    # domicile
    if r["foreign_requires_us_options"] and s.get("foreign_issuer") and s.get("has_listed_options") is False:
        fails.append("foreign issuer without (eligibility for) US listed options")

    # other
    if s.get("in_bankruptcy"):
        fails.append("in bankruptcy")
    if s.get("pending_ineligibility") and not member:
        fails.append("pending agreement that would make it ineligible")
    if r["no_withdrawn_audit_opinion"] and s.get("audit_opinion_withdrawn"):
        fails.append("audit opinion withdrawn")

    # liquidity
    fast = r["fast_entry"] and s.get("fast_entry_top40") and not member
    if r["min_adv_shares"] and s.get("adv_shares_3m") is not None and s["adv_shares_3m"] < r["min_adv_shares"]:
        fails.append(f"ADV {s['adv_shares_3m']:.0f} < {r['min_adv_shares']} shares")
    if r["min_advt_usd"] and s.get("advt_usd_3m") is not None and s["advt_usd_3m"] < r["min_advt_usd"]:
        fails.append(f"ADVT ${s['advt_usd_3m']:,.0f} < ${r['min_advt_usd']:,}")

    # float
    if r["min_free_float"] and s.get("free_float") is not None and s["free_float"] < r["min_free_float"]:
        fails.append(f"free float {s['free_float']:.1%} < {r['min_free_float']:.0%}")

    # seasoning (initial inclusion only)
    sea = r["seasoning"]
    exempt = member and sea.get("members_exempt", True)
    if r["deletion"]["spinoffs_added"] and s.get("is_spinoff_of_member"):
        exempt = True
    if fast:
        exempt = True
        if s.get("trading_days_listed") is not None and s["trading_days_listed"] < r["fast_entry"]["min_trading_days"]:
            fails.append("fast entry needs >= 7 trading days")
    if not exempt:
        if sea["kind"] == "years":
            if s.get("listing_date") is not None:
                yrs = sea["years_if_top25pct"] if s.get("top25pct_6m") else sea["years"]
                if (d - s["listing_date"]).days < int(365.25 * yrs):
                    fails.append(f"seasoning < {yrs} year(s)")
            elif s.get("seasoning_months") is not None:
                yrs = sea["years_if_top25pct"] if s.get("top25pct_6m") else sea["years"]
                if s["seasoning_months"] < 12 * yrs:
                    fails.append(f"seasoning < {yrs} year(s)")
        else:
            m = s.get("seasoning_months")
            if m is None and s.get("listing_date") is not None:
                m = _months_seasoned(s["listing_date"], d)
            if m is not None and m < sea["months"]:
                fails.append(f"seasoning {m} < {sea['months']} full months")

    return (not fails, fails)


def third_friday(year: int, month: int) -> date:
    d0 = date(year, month, 1)
    return d0 + timedelta(days=(4 - d0.weekday()) % 7 + 14)


def reconstitution_dates(year: int) -> dict:
    """Approximate December reconstitution calendar for ``year`` (holidays ignored)."""
    tf = third_friday(year, 12)
    second_friday = tf - timedelta(days=7)
    if year < 2024:
        ref = date(year, 10, 31)
        while ref.weekday() > 4:
            ref -= timedelta(days=1)
        return {"ranking_reference": ref, "shares_reference": date(year, 11, 30),
                "announcement": f"early Dec (typically {second_friday} after close)",
                "effective": f"after close {tf} (first day in new index: next trading day)"}
    ref = date(year, 11, 30)
    while ref.weekday() > 4:
        ref -= timedelta(days=1)
    ann = second_friday if year < 2026 else "6th trading day before effective date"
    return {"ranking_reference": ref, "shares_reference": ref,
            "announcement": f"{ann} after close",
            "effective": f"market open on first trading day after {tf}"}


if __name__ == "__main__":
    # smoke test
    for y in (2006, 2010, 2013, 2016, 2019, 2021, 2023, 2025, 2026):
        r = rules_as_of(date(y, 12, 1))
        print(y, "exch", sorted(r["eligible_exchanges"]), "adv", r["min_adv_shares"], "advt", r["min_advt_usd"],
              "float", r["min_free_float"], "seas", r["seasoning"].get("months") or f"{r['seasoning'].get('years')}y",
              "top75", r["selection"]["auto_add_top"], "multi-class", not r["one_security_per_issuer"])
    ipo = {"exchange": "NASDAQ_GS", "security_type": "common", "icb_industry": "Technology",
           "adv_shares_3m": 3e6, "advt_usd_3m": 2e8, "free_float": 0.08, "listing_date": date(2012, 5, 18)}
    print("FB-like IPO 2012-10-31:", check_eligibility(ipo, date(2012, 10, 31)))
    print("FB-like IPO 2012-03-31 (old 2y rule):", check_eligibility({**ipo, "listing_date": date(2011, 5, 18)}, date(2012, 3, 31)))
    print("low-float 2024-11-29:", check_eligibility({**ipo, "listing_date": date(2020, 1, 2)}, date(2024, 11, 29)))
    print("low-float 2026-11-30:", check_eligibility({**ipo, "listing_date": date(2020, 1, 2)}, date(2026, 11, 30)))
    reit = {"exchange": "NASDAQ_GS", "security_type": "common", "icb_industry": "Real Estate", "is_reit": True}
    print("REIT 2021:", check_eligibility(reit, date(2021, 10, 29)))
    print("non-REIT real estate 2021:", check_eligibility({**reit, "is_reit": False}, date(2021, 10, 29)))
    adr = {"exchange": "NASDAQ_GS", "security_type": "adr", "foreign_issuer": True, "has_listed_options": False,
           "icb_industry": "Consumer Discretionary"}
    print("ADR no options 2019:", check_eligibility(adr, date(2019, 10, 31)))
    print("ADR no options 2025:", check_eligibility(adr, date(2025, 11, 28)))
    print("NYSE-listed 2025:", check_eligibility({"exchange": "NYSE"}, date(2025, 11, 28)))
    print("Capital Market 2026:", check_eligibility({"exchange": "NASDAQ_CM"}, date(2026, 11, 30)))
    print("missing fields:", check_eligibility({}, date(2010, 1, 1)))
    print("NGS before tier split 2006-03-01:", check_eligibility({"exchange": "NASDAQ_GS"}, date(2006, 3, 1)))
    print("ICB 8600 real estate 2015:", check_eligibility({"icb_industry": 8600}, date(2015, 10, 30)))
    print("second class 2013 / 2015:", check_eligibility({"issuer_has_other_class_in_index": True}, date(2013, 10, 31)),
          check_eligibility({"issuer_has_other_class_in_index": True}, date(2015, 10, 30)))
    print("fast entry IPO 2026-06-10:", check_eligibility({"exchange": "NASDAQ_GS", "listing_date": date(2026, 6, 1),
                                                         "fast_entry_top40": True, "trading_days_listed": 7},
                                                        date(2026, 6, 10)))
    print("uncertain on 2020-12-01:", [u[0] for u in rules_as_of(date(2020, 12, 1))["inside_uncertainty_bracket"]])
    print(reconstitution_dates(2015))
    print(reconstitution_dates(2025))
