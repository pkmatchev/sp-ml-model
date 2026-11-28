"""Point-in-time eligibility and selection rules for the Russell 2000 Index (tracked by IWM).

Stdlib only.  See README.md for sources, brackets and caveats.

Date convention
---------------
A change with effective date D applies to any query date d >= D.  For reconstitution-driven
rules, D is the *rank day* of the first reconstitution that applied the rule (eligibility is
judged on rank day).  Changes that can only be bracketed between two archived methodology
editions have ``certain=False`` and a ``bracket`` (last date old text evidenced, first date new
text evidenced); ``effective`` is then our best estimate.

What ``check_eligibility`` tests
--------------------------------
Security-level eligibility for the Russell US universe (Russell 3000E) as of ``date``, i.e.
whether the stock would be *ranked* on rank day.  It does not rank.  Russell 2000 membership is
then mechanical: rank all eligible companies by TOTAL market cap (all share classes, incl.
unlisted, x primary-exchange close of the pricing vehicle on rank day); ranks 1001-3000 form the
Russell 2000, subject to banding at the 1000 breakpoint only (see ``assign_r2000``).
Fields missing from ``snapshot`` (or None) are skipped, never failed.

Snapshot keys (all optional)
----------------------------
country_assignment        "US" or other ISO-ish code - FTSE Russell's own assignment if known
                          (overrides the approximate country logic below)
incorporation_country     e.g. "US", "BM", "KY", "IE", "GB"   ("US" includes US territories)
hq_country                headquarters country
most_liquid_exchange_country  country of the exchange with highest 2y ADDTV
asset_country             primary location of assets (country), if reported
revenue_country           primary source of revenue (country), if reported
exchange                  primary listing: "NYSE", "NYSE_AMERICAN" (=AMEX/NYSE MKT), "NASDAQ",
                          "NYSE_ARCA", "CBOE" (=BATS/BZX), "IEX", "TXSE", "OTC", "PINK", ...
security_type             "common", "reit", "adr", "preferred", "warrant", "right", "unit",
                          "etf", "mutual_fund", "cef", "bdc", "lp", "llc", "royalty_trust",
                          "spac", "blank_check", "trust_receipt", "tokenized", "tracking"
close_price               primary-exchange close on rank day (USD)
avg_close_price           average close over the existing-member look-back window
                          (May average 2009-2016; 30 days before rank day 2017+)
is_index_member           bool, already in the Russell 3000E (for the $1 averaging exemption)
total_market_cap          USD, total shares (all common classes) x price on rank day
float_pct                 free float as a fraction of shares [0, 1] (FTSE Russell definition)
is_large_cap              bool - only used for the 2008-2009 tiered float rule
voting_rights_public_pct  fraction [0, 1] of total votes held by unrestricted holders
is_spac                   bool (blank cheque / SPAC before business combination)
is_bdc                    bool (business development company / reports AFFE)
is_n_share                bool (Chinese "N share": non-PRC incorporated, PRC HQ, PRC majority rev/assets)
is_berkshire              bool (Berkshire Hathaway - excluded until the 2010 reconstitution)
generates_ubti            bool (REIT/PTP generating UBTI and not blocked)
listed_on_rank_day        bool
"""
from __future__ import annotations

import copy
from datetime import date, timedelta

INDEX = "Russell 2000 Index (IWM)"

US = "US"
# Benefit-driven incorporation countries (list as of the Jan-2023 methodology, App. B).
# The 2007-2009 list (Feb-2009 edition) was: Anguilla, Antigua and Barbuda, Bahamas, Barbados,
# Belize, Bermuda, British Virgin Islands, Cayman Islands, Channel Islands, Cook Islands, Faroe
# Islands, Gibraltar, Isle of Man, Liberia, Marshall Islands, Netherlands Antilles, Panama,
# Turks and Caicos.  Codes below are informal; match whatever your data uses.
BDI_COUNTRIES = {
    "AI", "AG", "AW", "BS", "BB", "BZ", "BM", "BQ", "VG", "KY", "CHANNEL_ISLANDS", "CK", "CW",
    "FO", "GI", "GG", "IM", "JE", "LR", "LI", "MH", "MC", "PA", "SR", "SX", "TC", "AN",
    "SABA", "SINT_EUSTATIUS",
    "Anguilla", "Antigua and Barbuda", "Aruba", "Bahamas", "Barbados", "Belize", "Bermuda",
    "Bonaire", "British Virgin Islands", "Cayman Islands", "Channel Islands", "Cook Islands",
    "Curacao", "Faroe Islands", "Gibraltar", "Guernsey", "Isle of Man", "Jersey", "Liberia",
    "Liechtenstein", "Marshall Islands", "Monaco", "Panama", "Saba", "Sint Eustatius",
    "Sint Maarten", "Suriname", "Turks and Caicos Islands", "Netherlands Antilles",
}

ALWAYS_EXCLUDED_TYPES = {
    "preferred", "convertible_preferred", "redeemable", "warrant", "right", "trust_receipt",
    "installment_receipt", "adr", "ads", "gdr", "depositary_receipt", "royalty_trust", "llc",
    "cef", "closed_end_fund", "lp", "etf", "mutual_fund", "otc",
}

# ---------------------------------------------------------------------------------------------
# Change log.  Each entry: effective date, dotted key into the rules dict, new value, note,
# certain flag, optional bracket.
# ---------------------------------------------------------------------------------------------
BASE_RULES = {
    "universe": {
        "country_rule": "us_incorporated_only",      # -> "us_or_bdi" (2007) -> "hci" (2010)
        "eligible_exchanges": {"NYSE", "NYSE_AMERICAN", "NASDAQ"},
        "min_price": 1.00,
        "existing_member_price_avg": None,           # "may_average" (2009) -> "30d_before_rank" (2017)
        "min_total_market_cap": None,                # 30e6 from 2009
        "min_float": None,                            # see changes
        "min_float_inclusive_5pct": False,            # True from 2019: exactly 5% is eligible
        "min_voting_rights": None,                    # 0.05 from 2017-09 (new adds)
        "voting_rights_grandfather_end": None,
        "spac_excluded": False,
        "bdc_excluded": False,
        "berkshire_excluded": True,
        "n_share_excluded": False,
        "ubti_screen": False,
        "always_excluded_types": ALWAYS_EXCLUDED_TYPES,
        "tokenized_excluded": False,
    },
    "selection": {
        "universe_size": 4000,                        # Russell 3000E = top 4000 eligible (or all)
        "r1000_ranks": (1, 1000),
        "r2000_ranks": (1001, 3000),
        "rank_metric": "total market cap (all common share classes incl. unlisted) x primary close on rank day",
        "band_r1000_r2000": None,                     # +/-0.025 cumulative mcap percentile from 2007
        "band_at_3000": None,                         # never banded
        "reconstitutions_per_year": 1,
        "replace_deletions": False,
    },
    "schedule": {
        "rank_day_rule": "May 31 (last trading day in May)",
        "recon_rule": "last Friday in June",
        "ipo_rule": "quarterly (since Sep 2004): IPOs priced Jun1-Aug31 / Sep1-Nov30 / Dec1-Feb end; "
                    "rank Aug31/Nov30/Feb end; added Sep30 / 3rd Fri Dec / Mar31; Mar-May IPOs at June recon",
        "ipo_min_size": "total mcap > market-adjusted smallest Russell 3000E company of latest June recon",
        "fast_entry": None,
    },
}

CHANGES = [
    # (effective, key, value, note, certain, bracket)
    (date(2007, 5, 31), "universe.country_rule", "us_or_bdi",
     "BDI-incorporated companies eligible if HQ in US, or HQ in BDI and most-liquid exchange is US "
     "(June 2007 recon; history doc).", True, None),
    (date(2007, 5, 31), "selection.band_r1000_r2000", 0.025,
     "Banding introduced June 2007: existing R3000 members within +/-2.5% cumulative mcap percentile "
     "of the #1000 breakpoint stay in their index.", True, None),
    (date(2007, 5, 31), "schedule.recon_rule",
     "last Friday in June; if it is the 28th/29th/30th, the preceding Friday", "June 2007.", True, None),
    (date(2008, 1, 1), "universe.spac_excluded", True,
     "Blank-cheque companies/SPACs ineligible from Q1 2008 (existing members grandfathered to 2008 recon).",
     True, None),
    (date(2008, 5, 30), "universe.min_float", {"large": 0.01, "small": 0.05},
     "June 2008: large caps with <=1% float and small caps with <=5% float ineligible.", True, None),
    (date(2009, 5, 29), "universe.min_total_market_cap", 30e6, "June 2009 recon: $30M minimum.", True, None),
    (date(2009, 5, 29), "universe.existing_member_price_avg", "may_average",
     "June 2009: existing members < $1 on rank day stay eligible if May average close >= $1; "
     "secondary-exchange price allowed if primary did not trade.", True, None),
    (date(2010, 5, 28), "universe.country_rule", "hci",
     "June 2010 recon: home-country indicators (incorporation, HQ, most liquid exchange) + "
     "assets/revenue location; BDI HQ -> most liquid exchange.", True, None),
    (date(2010, 5, 28), "universe.min_float", 0.05,
     "June 2010: >5% available shares required regardless of size ('5% or less' removed).", True, None),
    (date(2010, 5, 28), "universe.berkshire_excluded", False,
     "June 2010: Berkshire Hathaway eligible (added to R1000 at 2010 recon).", True, None),
    (date(2012, 5, 31), "universe.ubti_screen", True,
     "June 2012: REITs/PTPs generating UBTI (not blocked) ineligible.", True, None),
    (date(2013, 5, 31), "schedule.recon_rule",
     "last Friday in June; if it is the 29th/30th, the preceding Friday", "2013.", True, None),
    (date(2014, 5, 30), "universe.bdc_excluded", True,
     "June 2014 recon: BDCs / companies reporting acquired fund fees & expenses ineligible.", True, None),
    (date(2017, 3, 1), "universe.eligible_exchanges", {"NYSE", "NYSE_AMERICAN", "NASDAQ", "NYSE_ARCA", "CBOE", "IEX"},
     "March 2017 notice: new exchanges (BATS, IEX) eligible from 2017 recon. ARCA was already listed "
     "in the Dec-2015 edition (date ARCA was added not established; between Aug-2012 and Dec-2015 editions).",
     True, None),
    (date(2017, 5, 12), "schedule.rank_day_rule", "a Friday in early/mid May set each spring (2017-2022)",
     "2017: rank day moved from May 31 to an earlier May date to align with FTSE GEIS.", True, None),
    (date(2017, 5, 12), "universe.existing_member_price_avg", "30d_before_rank",
     "With the 2017 rank-day move the $1 averaging window became the 30 days before rank day.",
     False, (date(2016, 2, 22), date(2017, 10, 23))),
    (date(2017, 5, 12), "universe.n_share_excluded", True,
     "China nationality rule effective June 2017 (N-shares not US); explicit rule text added Feb 2022.",
     True, None),
    (date(2017, 6, 24), "schedule.ipo_rule",
     "quarterly; IPO rank date ~3rd Wednesday (later: 5 weeks prior) of month before effective; "
     "added after close of 3rd Friday of Sep/Dec/Mar; Q2 IPOs at June recon",
     "May 2017 notice defined new IPO calendar (first cycle Q3 2017).", True, None),
    (date(2017, 9, 1), "universe.min_voting_rights", 0.05,
     "Minimum voting rights (>5% of votes in unrestricted hands) for NEW constituents from the "
     "Sept 2017 review (FTSE notice 25 Aug 2017); existing members grandfathered 5 years.",
     False, (date(2017, 7, 1), date(2017, 10, 23))),
    (date(2019, 5, 10), "universe.min_float_inclusive_5pct", True,
     "March 2019 notice: ineligible only if float < 5% (exactly 5% now eligible).", True, None),
    (date(2019, 10, 1), "universe.eligible_exchanges", {"NYSE", "NYSE_AMERICAN", "NASDAQ", "NYSE_ARCA", "CBOE"},
     "Oct 2019: eligible exchanges CBOE, NYSE, NYSE American, NASDAQ, ARCA (IEX no longer listed).",
     False, (date(2018, 10, 10), date(2019, 11, 13))),
    (date(2023, 4, 28), "schedule.rank_day_rule", "last business day of April",
     "Jan 2023 notice: rank day = last business day of April from 2023; prelim lists 5th Friday prior.",
     True, None),
    (date(2023, 4, 28), "schedule.recon_rule", "fourth Friday in June", "From 2023.", True, None),
    (date(2023, 4, 28), "universe.voting_rights_grandfather_end", date(2023, 6, 23),
     "All grandfathered members with <5% voting rights removed at June 2023 recon.", True, None),
    (date(2023, 6, 1), "schedule.ipo_rule",
     "quarterly; IPO rank date = last business day of Jan/Apr/Jul/Oct; announced 4 weeks prior; "
     "added after close of 3rd Friday of Mar/Sep/Dec; April-window IPOs at June recon",
     "Aligned cut-offs (Jan 2023 notice), Rule 6.9 clarified June 2023.", True, None),
    (date(2024, 1, 1), "universe.min_voting_rights", 0.05,
     "Wording changed from '>5%' to '5% or greater' (Jan-2023 vs Jan-2024 editions).",
     False, (date(2023, 1, 31), date(2024, 1, 31))),
    (date(2026, 4, 30), "selection.reconstitutions_per_year", 2,
     "Semi-annual reconstitution from 2026 (announced 16 Jan 2025): 4th Friday of June and 2nd Friday "
     "of December (Dec date changed from Nov in Nov 2025 notice).", True, None),
    (date(2026, 4, 30), "schedule.rank_day_rule",
     "last business day of April (June recon) and last business day of October (December recon)", "2026.",
     True, None),
    (date(2026, 4, 30), "schedule.recon_rule", "fourth Friday in June and second Friday in December",
     "2026.", True, None),
    (date(2026, 4, 30), "schedule.ipo_rule",
     "quarterly; IPO rank date = last business day of Jan/Apr/Jul/Oct; Mar & Sep additions after close "
     "of 3rd Friday; Jun & Dec additions with the semi-annual recon", "2026.", True, None),
    (date(2026, 5, 26), "schedule.fast_entry",
     "IPO with investable mcap > market-adjusted Russell Top 500 breakpoint added after 5th trading day "
     "(goes to R1000, never R2000)", "Fast-entry rule, 26 May 2026 notice.", True, None),
    (date(2026, 10, 1), "universe.eligible_exchanges",
     {"NYSE", "NYSE_AMERICAN", "NASDAQ", "NYSE_ARCA", "CBOE", "TXSE"},
     "Texas Stock Exchange eligible once primary listings start (Oct 2026); in Aug-2026 v7.2 edition.",
     False, (date(2026, 3, 31), date(2026, 8, 31))),
    (date(2026, 8, 1), "universe.tokenized_excluded", True,
     "Tokenized shares explicitly excluded (first seen Aug-2026 v7.2 edition).",
     False, (date(2026, 3, 31), date(2026, 8, 31))),
]

# Actual rank days / effective (after-close) recon dates.  See README for sources.
RECON_CALENDAR = {
    # year: [(label, rank_day, recon_effective_after_close)]
    2006: [("June", date(2006, 5, 31), date(2006, 6, 30))],
    2007: [("June", date(2007, 5, 31), date(2007, 6, 22))],
    2008: [("June", date(2008, 5, 30), date(2008, 6, 27))],
    2009: [("June", date(2009, 5, 29), date(2009, 6, 26))],
    2010: [("June", date(2010, 5, 28), date(2010, 6, 25))],
    2011: [("June", date(2011, 5, 31), date(2011, 6, 24))],
    2012: [("June", date(2012, 5, 31), date(2012, 6, 22))],
    2013: [("June", date(2013, 5, 31), date(2013, 6, 28))],
    2014: [("June", date(2014, 5, 30), date(2014, 6, 27))],
    2015: [("June", date(2015, 5, 29), date(2015, 6, 26))],
    2016: [("June", date(2016, 5, 31), date(2016, 6, 24))],
    2017: [("June", date(2017, 5, 12), date(2017, 6, 23))],
    2018: [("June", date(2018, 5, 11), date(2018, 6, 22))],
    2019: [("June", date(2019, 5, 10), date(2019, 6, 28))],
    2020: [("June", date(2020, 5, 8), date(2020, 6, 26))],
    2021: [("June", date(2021, 5, 7), date(2021, 6, 25))],
    2022: [("June", date(2022, 5, 6), date(2022, 6, 24))],
    2023: [("June", date(2023, 4, 28), date(2023, 6, 23))],
    2024: [("June", date(2024, 4, 30), date(2024, 6, 28))],
    2025: [("June", date(2025, 4, 30), date(2025, 6, 27))],
    2026: [("June", date(2026, 4, 30), date(2026, 6, 26)),
           ("December", date(2026, 10, 30), date(2026, 12, 11))],
}


def _set(d: dict, dotted: str, value) -> None:
    keys = dotted.split(".")
    for k in keys[:-1]:
        d = d[k]
    d[keys[-1]] = value


def rules_as_of(d: date) -> dict:
    """Return the rule set in force on date ``d`` (plus the list of changes applied)."""
    r = copy.deepcopy(BASE_RULES)
    applied = []
    for eff, key, val, note, certain, bracket in sorted(CHANGES, key=lambda c: c[0]):
        if eff <= d:
            _set(r, key, copy.deepcopy(val))
            applied.append({"effective": eff, "key": key, "note": note, "certain": certain,
                            "bracket": bracket})
    if r["universe"]["min_voting_rights"] is not None and d < date(2024, 1, 1):
        r["universe"]["voting_rights_inclusive"] = False   # ">5%"
    else:
        r["universe"]["voting_rights_inclusive"] = True    # ">=5%"
    r["as_of"] = d
    r["changes_applied"] = applied
    return r


# ---------------------------------------------------------------------------------------------
# Calendar helpers
# ---------------------------------------------------------------------------------------------
def _last_weekday(y: int, m: int, weekday: int) -> date:
    d = date(y + (m == 12), m % 12 + 1, 1) - timedelta(days=1)
    while d.weekday() != weekday:
        d -= timedelta(days=1)
    return d


def _nth_weekday(y: int, m: int, weekday: int, n: int) -> date:
    d = date(y, m, 1)
    while d.weekday() != weekday:
        d += timedelta(days=1)
    return d + timedelta(weeks=n - 1)


def _last_business_day(y: int, m: int) -> date:
    """Last Mon-Fri of the month, skipping Memorial Day (no other holidays handled)."""
    d = date(y + (m == 12), m % 12 + 1, 1) - timedelta(days=1)
    memorial = _last_weekday(y, 5, 0)
    while d.weekday() > 4 or d == memorial:
        d -= timedelta(days=1)
    return d


def reconstitutions(year: int) -> list[tuple[str, date, date]]:
    """[(label, rank_day, effective_after_close)] - actual dates where known, else rule-derived."""
    if year in RECON_CALENDAR:
        return RECON_CALENDAR[year]
    if year >= 2027:
        return [("June", _last_business_day(year, 4), _nth_weekday(year, 6, 4, 4)),
                ("December", _last_business_day(year, 10), _nth_weekday(year, 12, 4, 2))]
    raise ValueError("year outside 2006+ coverage")


def last_reconstitution_before(d: date) -> tuple[str, date, date] | None:
    """Most recent reconstitution whose effective date is < d (membership in force on d)."""
    best = None
    for y in range(2006, d.year + 1):
        for rec in reconstitutions(y):
            if rec[2] < d:
                best = rec
    return best


# ---------------------------------------------------------------------------------------------
# Eligibility
# ---------------------------------------------------------------------------------------------
def _get(s: dict, k: str):
    v = s.get(k)
    return None if v is None else v


def _country_is_us(s: dict, rule: str):
    """True/False, or None if not determinable from the snapshot."""
    ca = _get(s, "country_assignment")
    if ca is not None:
        return ca == US
    inc, hq, exc = (_get(s, "incorporation_country"), _get(s, "hq_country"),
                    _get(s, "most_liquid_exchange_country"))
    if rule == "us_incorporated_only":
        return None if inc is None else inc == US
    if rule == "us_or_bdi":
        if inc is None:
            return None
        if inc == US:
            return True
        if inc not in BDI_COUNTRIES:
            return False
        if hq is None:
            return None
        if hq == US:
            return True
        if hq in BDI_COUNTRIES:
            return None if exc is None else exc == US
        return False
    # "hci" (2010+), simplified FTSE Russell nationality algorithm
    hcis = [x for x in (inc, hq, exc) if x is not None]
    if not hcis:
        return None
    if len(hcis) == 3 and inc == hq == exc:
        return inc == US
    for loc_key in ("asset_country", "revenue_country"):
        loc = _get(s, loc_key)
        if loc is not None and loc in hcis:
            return loc == US
    if hq is None:
        return None
    if hq in BDI_COUNTRIES:
        return None if exc is None else exc == US
    return hq == US


def check_eligibility(snapshot: dict, d: date) -> tuple[bool, list[str]]:
    """Would this security be eligible for the Russell US universe on rank day ``d``?

    Returns (eligible, reasons_for_failure).  Missing fields are skipped.
    """
    R = rules_as_of(d)
    u = R["universe"]
    s = snapshot
    fails: list[str] = []

    # Country
    us = _country_is_us(s, u["country_rule"])
    if us is False:
        fails.append(f"not assigned to US (rule={u['country_rule']})")

    # Exchange
    exch = _get(s, "exchange")
    if exch is not None and exch not in u["eligible_exchanges"]:
        fails.append(f"exchange {exch} not eligible")

    # Security / company structure
    st = _get(s, "security_type")
    if st is not None:
        if st in u["always_excluded_types"]:
            fails.append(f"security type {st} excluded")
        if st in ("spac", "blank_check") and u["spac_excluded"]:
            fails.append("SPAC/blank-cheque excluded (since Q1 2008)")
        if st == "bdc" and u["bdc_excluded"]:
            fails.append("BDC excluded (since June 2014)")
        if st == "tokenized" and u["tokenized_excluded"]:
            fails.append("tokenized shares excluded")
    if s.get("is_spac") and u["spac_excluded"]:
        fails.append("SPAC/blank-cheque excluded (since Q1 2008)")
    if s.get("is_bdc") and u["bdc_excluded"]:
        fails.append("BDC excluded (since June 2014)")
    if s.get("is_n_share") and u["n_share_excluded"]:
        fails.append("Chinese N-share (not US)")
    if s.get("is_berkshire") and u["berkshire_excluded"]:
        fails.append("Berkshire Hathaway excluded before 2010 recon")
    if s.get("generates_ubti") and u["ubti_screen"]:
        fails.append("generates UBTI (REIT/PTP screen, since 2012)")
    if s.get("listed_on_rank_day") is False:
        fails.append("not listed on rank day")

    # Price
    px = _get(s, "close_price")
    if px is not None and px < u["min_price"]:
        avg = _get(s, "avg_close_price")
        rescued = (s.get("is_index_member") and u["existing_member_price_avg"] is not None
                   and avg is not None and avg >= u["min_price"])
        if not rescued:
            fails.append(f"close {px:.2f} < $1.00")

    # Total market cap
    mc = _get(s, "total_market_cap")
    if mc is not None and u["min_total_market_cap"] is not None and mc < u["min_total_market_cap"]:
        fails.append(f"total market cap {mc:,.0f} < $30M")

    # Float
    fl = _get(s, "float_pct")
    mf = u["min_float"]
    if fl is not None and mf is not None:
        if isinstance(mf, dict):           # 2008-2009 tiered rule: "<= x%" ineligible
            large = s.get("is_large_cap")
            thr = mf["large"] if large else mf["small"]
            if large is None:
                thr = mf["small"]  # conservative; large caps had a 1% floor
            if fl <= thr:
                fails.append(f"float {fl:.2%} <= {thr:.0%}")
        elif u["min_float_inclusive_5pct"]:
            if fl < mf:
                fails.append(f"float {fl:.2%} < 5%")
        elif fl <= mf:
            fails.append(f"float {fl:.2%} <= 5%")

    # Voting rights
    vr = _get(s, "voting_rights_public_pct")
    mv = u["min_voting_rights"]
    if vr is not None and mv is not None:
        bad = vr < mv if R["universe"]["voting_rights_inclusive"] else vr <= mv
        if bad:
            grandfathered = (s.get("is_index_member") and u["voting_rights_grandfather_end"] is None)
            if not grandfathered:
                fails.append(f"public voting rights {vr:.2%} below 5%")

    return (not fails, fails)


# ---------------------------------------------------------------------------------------------
# Selection (mechanical ranking + banding)
# ---------------------------------------------------------------------------------------------
def assign_r2000(companies: list[dict], d: date) -> dict:
    """Assign R1000 / R2000 / other for a reconstitution with rank day ``d``.

    ``companies``: list of {"id", "total_market_cap", "current": "R1000"|"R2000"|None}
    (only ELIGIBLE companies; "current" = membership before this recon; Microcap-only members
    count as None because banding applies only to Russell 3000 members).
    Returns {id: "R1000"|"R2000"|"OUT"}.
    """
    R = rules_as_of(d)
    band = R["selection"]["band_r1000_r2000"]
    ranked = sorted(companies, key=lambda c: -c["total_market_cap"])[: R["selection"]["universe_size"]]
    total = sum(c["total_market_cap"] for c in ranked)
    out, cum = {}, 0.0
    pct = {}
    for c in ranked:
        cum += c["total_market_cap"]
        pct[c["id"]] = cum / total if total else 0.0
    bp_pct = pct[ranked[999]["id"]] if len(ranked) >= 1000 else 1.0
    for i, c in enumerate(ranked, start=1):
        if i > 3000:
            out[c["id"]] = "OUT"          # Microcap ex-R2000 / R3000E only; no band at 3000
            continue
        new = "R1000" if i <= 1000 else "R2000"
        cur = c.get("current")
        if band is not None and cur in ("R1000", "R2000") and cur != new:
            if abs(pct[c["id"]] - bp_pct) <= band:
                new = cur                 # stays inside the cumulative band
        out[c["id"]] = new
    for c in companies:
        out.setdefault(c["id"], "OUT")
    return out


if __name__ == "__main__":
    # Smoke tests
    ok, why = check_eligibility({"incorporation_country": "BM", "hq_country": "US",
                                 "exchange": "NYSE", "close_price": 12.0,
                                 "total_market_cap": 500e6}, date(2006, 5, 31))
    assert not ok and "not assigned to US" in why[0], why
    ok, why = check_eligibility({"incorporation_country": "BM", "hq_country": "US",
                                 "exchange": "NYSE", "close_price": 12.0,
                                 "total_market_cap": 500e6}, date(2008, 5, 30))
    assert ok, why
    ok, why = check_eligibility({"total_market_cap": 25e6, "close_price": 2.0}, date(2008, 5, 30))
    assert ok, why                                           # no $30M floor before 2009
    ok, why = check_eligibility({"total_market_cap": 25e6, "close_price": 2.0}, date(2009, 5, 29))
    assert not ok, why
    ok, why = check_eligibility({"close_price": 0.8, "avg_close_price": 1.1, "is_index_member": True},
                                date(2009, 5, 29))
    assert ok, why
    ok, why = check_eligibility({"close_price": 0.8, "avg_close_price": 1.1, "is_index_member": False},
                                date(2009, 5, 29))
    assert not ok
    ok, why = check_eligibility({"security_type": "bdc"}, date(2013, 5, 31))
    assert ok, why
    ok, why = check_eligibility({"security_type": "bdc"}, date(2014, 5, 30))
    assert not ok
    ok, why = check_eligibility({"float_pct": 0.05}, date(2018, 5, 11))
    assert not ok                                            # "5% or less" removed
    ok, why = check_eligibility({"float_pct": 0.05}, date(2019, 5, 10))
    assert ok, why                                           # "< 5%" removed
    ok, why = check_eligibility({"voting_rights_public_pct": 0.03, "is_index_member": True},
                                date(2020, 5, 8))
    assert ok, why                                           # grandfathered
    ok, why = check_eligibility({"voting_rights_public_pct": 0.03, "is_index_member": True},
                                date(2023, 4, 28))
    assert not ok
    ok, why = check_eligibility({"is_berkshire": True}, date(2009, 5, 29))
    assert not ok
    ok, why = check_eligibility({"exchange": "TXSE"}, date(2026, 10, 30))
    assert ok, why
    ok, why = check_eligibility({"exchange": "OTC", "security_type": "adr"}, date(2026, 10, 30))
    assert not ok and len(why) == 2
    ok, why = check_eligibility({}, date(2015, 5, 29))
    assert ok and why == []
    assert len(reconstitutions(2026)) == 2
    assert reconstitutions(2027)[0][1] == date(2027, 4, 30)
    assert reconstitutions(2027)[1][2] == date(2027, 12, 10)
    assert last_reconstitution_before(date(2026, 11, 17))[0] == "June"
    assert rules_as_of(date(2006, 6, 1))["selection"]["band_r1000_r2000"] is None
    assert rules_as_of(date(2007, 6, 1))["selection"]["band_r1000_r2000"] == 0.025

    # banding toy example: 3,200 companies, a current R2000 name at rank 999 stays R2000
    comps = [{"id": i, "total_market_cap": 1e12 / (i ** 1.2), "current": None} for i in range(1, 3201)]
    comps[998]["current"] = "R2000"   # rank 999
    comps[1001]["current"] = "R1000"  # rank 1002
    a = assign_r2000(comps, date(2024, 4, 30))
    assert a[999] == "R2000" and a[1002] == "R1000" and a[1001] == "R2000" and a[3001] == "OUT"
    a = assign_r2000(comps, date(2006, 5, 31))
    assert a[999] == "R1000" and a[1002] == "R2000"
    print("all smoke tests passed")
