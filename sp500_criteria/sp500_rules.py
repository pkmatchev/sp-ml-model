"""
Point-in-time S&P 500 addition-eligibility rules, 2006-2026.

Source: S&P Dow Jones Indices "S&P U.S. Indices Methodology", archived editions
(Jan 2007, Jul 2008, Jan 2009, Dec 2010, Jan 2011, Oct 2012, Sep 2013, Oct 2014,
2025, Jan 2026, Nov 2026), including Appendix A (historical market-cap guidelines)
and Appendix C (methodology change log since 2015). See README.md for the details
and for which dates are exact vs. bracketed between two editions.

Usage:
    from sp500_rules import rules_as_of, check_addition_eligibility
    r = rules_as_of("2019-06-30")
    ok, failures = check_addition_eligibility(company_snapshot, "2019-06-30")

IMPORTANT: these are rules for ADDITION only. S&P does not remove a member just
because it falls below them. See README.md "Deletion rules".
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Any

# --------------------------------------------------------------------------
# 1. Minimum total company-level (unadjusted) market cap for S&P 500 addition.
#    Effective after the close on the date shown. Exact dates from Appendix A.
# --------------------------------------------------------------------------
MCAP_THRESHOLDS_USD_BN: list[tuple[date, float]] = [
    (date(2005, 1, 1), 4.0),    # in force before Jul 2007 (Jan 2007 methodology); start date approximate
    (date(2007, 7, 18), 5.0),
    (date(2008, 9, 25), 4.0),
    (date(2008, 12, 18), 3.0),
    (date(2009, 12, 9), 3.5),
    (date(2011, 2, 16), 4.0),
    (date(2013, 6, 19), 4.6),
    (date(2014, 7, 16), 5.3),
    (date(2017, 3, 10), 6.1),
    (date(2019, 2, 20), 8.2),
    (date(2020, 12, 8), 9.8),
    (date(2021, 3, 17), 11.8),
    (date(2021, 6, 3), 13.1),
    (date(2022, 3, 4), 14.6),
    (date(2023, 1, 4), 12.7),   # the only cut since 2008
    (date(2023, 7, 5), 14.5),
    (date(2024, 1, 2), 15.8),
    (date(2024, 4, 1), 18.0),
    (date(2025, 1, 2), 20.5),
    (date(2025, 7, 1), 22.7),   # still in force in the Nov 2026 methodology
]

# S&P MidCap 400 upper bound often differed from the S&P 500 floor before 2019
# (ranges overlapped). Kept for reference / for modelling MidCap->500 migrations.
MIDCAP400_RANGE_USD_BN: dict[date, tuple[float, float]] = {
    date(2007, 7, 18): (1.5, 5.5), date(2008, 9, 25): (1.0, 4.5),
    date(2008, 12, 18): (0.75, 3.3), date(2009, 12, 9): (0.85, 3.8),
    date(2011, 2, 16): (1.0, 4.4), date(2013, 6, 19): (1.2, 5.1),
    date(2014, 7, 16): (1.4, 5.9), date(2017, 3, 10): (1.6, 6.8),
    date(2019, 2, 20): (2.4, 8.2), date(2020, 12, 8): (3.2, 9.8),
    date(2021, 3, 17): (3.3, 11.8), date(2021, 6, 3): (3.6, 13.1),
    date(2022, 3, 4): (3.7, 14.6), date(2023, 1, 4): (4.6, 12.7),
    date(2023, 7, 5): (5.2, 14.5), date(2024, 1, 2): (5.8, 15.8),
    date(2024, 4, 1): (6.7, 18.0), date(2025, 1, 2): (7.4, 20.5),
    date(2025, 7, 1): (8.0, 22.7),
}


# --------------------------------------------------------------------------
# 2. Every other rule, as a list of (effective_from, value) steps.
#    `approx=True` means the change happened between two archived editions
#    and the date shown is the first edition that shows it.
# --------------------------------------------------------------------------
@dataclass(frozen=True)
class Step:
    start: date
    value: Any
    approx: bool = False
    note: str = ""


RULE_HISTORY: dict[str, list[Step]] = {
    # --- Float ---------------------------------------------------------
    "min_iwf": [  # investable weight factor = public float fraction
        Step(date(2005, 1, 1), 0.50, note="'Public float of at least 50%'"),
        Step(date(2019, 4, 30), 0.10),
    ],
    "min_float_mcap_frac_of_threshold": [  # security FMC >= x * company threshold
        Step(date(2005, 1, 1), None),
        Step(date(2019, 4, 30), 0.50),  # Appendix A footnote says effective May 1, 2019
    ],
    # --- Liquidity -----------------------------------------------------
    "liquidity_ratio_definition": [
        Step(date(2005, 1, 1), "annual $ value traded / UNADJUSTED market cap"),
        Step(date(2010, 12, 1), "annual $ value traded / FLOAT-ADJUSTED market cap (FALR)",
             approx=True, note="Jan 2009 edition: 0.3 vs unadjusted; Dec 2010 edition: 1.00 vs FMC"),
    ],
    "min_liquidity_ratio": [
        Step(date(2005, 1, 1), 0.30),
        Step(date(2010, 12, 1), 1.00, approx=True),
        Step(date(2023, 1, 4), 0.75),
    ],
    "min_monthly_share_volume_6m": [  # shares traded in EACH of the prior 6 months
        Step(date(2005, 1, 1), None),
        Step(date(2010, 12, 1), 250_000, approx=True),
    ],
    # --- Profitability -------------------------------------------------
    "financial_viability": [
        Step(date(2005, 1, 1), "four consecutive quarters of positive as-reported (GAAP) earnings "
             "(usual measure; balance-sheet leverage also considered)"),
        Step(date(2014, 10, 1), "sum of last 4 quarters' GAAP earnings > 0 AND most recent quarter > 0",
             approx=True, note="Sep 2013 edition: old wording; Oct 2014 edition: new wording"),
    ],
    # --- Seasoning -----------------------------------------------------
    "ipo_seasoning_months": [
        Step(date(2005, 1, 1), "6-12 (guideline)"),
        Step(date(2017, 3, 10), 12),
    ],
    "despac_seasoning_months": [
        Step(date(2005, 1, 1), None),
        Step(date(2022, 2, 4), 12),  # de-SPAC treated as an IPO
    ],
    "wait_after_removal_months": [
        Step(date(2005, 1, 1), None),
        Step(date(2017, 7, 31), 12),
    ],
    # --- Structure -----------------------------------------------------
    "multi_share_class_allowed": [
        Step(date(2005, 1, 1), True),
        Step(date(2017, 7, 31), False, note="existing members grandfathered"),
        Step(date(2023, 4, 17), True),
    ],
    "bdc_eligible": [
        Step(date(2005, 1, 1), True),
        Step(date(2014, 10, 1), False, approx=True, note="eligible in Sep 2013 edition, excluded in Oct 2014 edition"),
    ],
    "mortgage_reit_eligible": [
        Step(date(2005, 1, 1), False),
        Step(date(2013, 3, 15), True, approx=True, note="excluded in Oct 2012 edition; mortgage REITs added to TMI at Mar 2013 rebalance"),
    ],
    "us_governance_structure_required": [
        Step(date(2005, 1, 1), True),
        Step(date(2017, 7, 31), False),
    ],
    "eligible_exchanges": [
        Step(date(2005, 1, 1), ["NYSE", "AMEX", "NASDAQ National Market", "NASDAQ SmallCap"]),
        Step(date(2008, 7, 1), ["NYSE", "NYSE Arca", "AMEX", "NASDAQ"], approx=True),
        Step(date(2016, 6, 17), ["NYSE", "NYSE Arca", "NYSE MKT", "Nasdaq GS", "Nasdaq GM", "Nasdaq CM",
                                 "Bats BZX", "Bats BYX", "Bats EDGA", "Bats EDGX"]),
        Step(date(2017, 7, 31), ["NYSE", "NYSE Arca", "NYSE American", "Nasdaq GS", "Nasdaq GM", "Nasdaq CM",
                                 "Bats BZX", "Bats BYX", "Bats EDGA", "Bats EDGX", "IEX"]),
        Step(date(2025, 1, 1), ["NYSE", "NYSE Arca", "NYSE American", "Nasdaq GS", "Nasdaq GM", "Nasdaq CM",
                                "Cboe BZX", "Cboe BYX", "Cboe EDGA", "Cboe EDGX"], approx=True,
             note="IEX no longer listed in 2025 edition"),
        Step(date(2026, 7, 6), ["NYSE", "NYSE Arca", "NYSE American", "Nasdaq GS", "Nasdaq GM", "Nasdaq CM",
                                "Cboe BZX", "Cboe BYX", "Cboe EDGA", "Cboe EDGX", "Texas Stock Exchange"]),
    ],
    # --- Process -------------------------------------------------------
    "evaluation_date": [
        Step(date(2005, 1, 1), "not specified"),
        Step(date(2020, 12, 7), "day prior to announcement"),
        Step(date(2024, 7, 17), "open two business days prior to announcement"),
    ],
}

# Constant throughout 2006-2026
CONSTANT_RULES = {
    "domicile": "U.S. company for index purposes (10-K filer, U.S. HQ/plurality of revenue/assets, U.S. primary listing)",
    "ineligible_types": ["LPs", "MLPs", "LLCs", "closed-end funds", "ETFs", "ETNs", "royalty trusts",
                         "tracking stocks", "ADRs/ADSs", "preferred/convertible preferred", "unit trusts",
                         "warrants", "rights", "investment trusts", "OTC/pink-sheet issues", "SPACs (pre-merger)"],
    "eligible_types": "common stock of operating corporations, including equity REITs",
    "sector_balance": "considered (GICS sector weight in index vs. in the market for that size range)",
    "count": "fixed at 500 companies; additions are made to fill vacancies",
    "otc_rule": "a member moved to pink sheets / OTC bulletin board is removed",
}


def _value_at(steps: list[Step], d: date) -> Step:
    cur = steps[0]
    for s in steps:
        if s.start <= d:
            cur = s
        else:
            break
    return cur


def mcap_threshold_bn(d: date | str) -> float:
    d = date.fromisoformat(d) if isinstance(d, str) else d
    cur = MCAP_THRESHOLDS_USD_BN[0][1]
    for start, v in MCAP_THRESHOLDS_USD_BN:
        if start <= d:
            cur = v
    return cur


def rules_as_of(d: date | str) -> dict[str, Any]:
    """All S&P 500 addition rules in force at the close of date d."""
    d = date.fromisoformat(d) if isinstance(d, str) else d
    out: dict[str, Any] = {"as_of": d.isoformat(), "min_total_mcap_usd_bn": mcap_threshold_bn(d)}
    approx = []
    for k, steps in RULE_HISTORY.items():
        s = _value_at(steps, d)
        out[k] = s.value
        if s.approx:
            approx.append(k)
    out["approx_dated_rules"] = approx
    out.update(CONSTANT_RULES)
    return out


def check_addition_eligibility(c: dict[str, Any], d: date | str) -> tuple[bool, list[str]]:
    """
    Hard-filter a point-in-time company snapshot `c` against rules in force on `d`.
    Expected keys (missing keys are skipped, not failed):
      total_mcap_usd_bn, float_mcap_usd_bn, iwf, liquidity_ratio_fmc,
      liquidity_ratio_unadj, min_monthly_volume_6m, eps_ttm_gaap (or ni_ttm),
      ni_last_q, eps_q1..eps_q4 (oldest->newest) or ni_q1..ni_q4,
      months_since_ipo, months_since_despac, months_since_index_removal,
      multi_share_class, is_bdc, is_mortgage_reit, exchange, us_domiciled,
      security_type ('common', 'adr', 'lp', ...)
    Returns (passes, [reasons it failed]).
    """
    r = rules_as_of(d)
    fail: list[str] = []
    g = c.get

    if g("total_mcap_usd_bn") is not None and g("total_mcap_usd_bn") < r["min_total_mcap_usd_bn"]:
        fail.append(f"mcap {g('total_mcap_usd_bn'):.2f} < {r['min_total_mcap_usd_bn']}")
    f = r["min_float_mcap_frac_of_threshold"]
    if f and g("float_mcap_usd_bn") is not None and g("float_mcap_usd_bn") < f * r["min_total_mcap_usd_bn"]:
        fail.append("float mcap < 50% of threshold")
    if g("iwf") is not None and g("iwf") < r["min_iwf"]:
        fail.append(f"IWF {g('iwf'):.2f} < {r['min_iwf']}")

    liq_key = "liquidity_ratio_unadj" if "UNADJUSTED" in r["liquidity_ratio_definition"] else "liquidity_ratio_fmc"
    if g(liq_key) is not None and g(liq_key) < r["min_liquidity_ratio"]:
        fail.append(f"{liq_key} {g(liq_key):.2f} < {r['min_liquidity_ratio']}")
    v = r["min_monthly_share_volume_6m"]
    if v and g("min_monthly_volume_6m") is not None and g("min_monthly_volume_6m") < v:
        fail.append("monthly volume < 250k in one of last 6 months")

    qs = [g(f"ni_q{i}") for i in range(1, 5)]
    if all(q is not None for q in qs):
        if r["financial_viability"].startswith("four consecutive"):
            if any(q <= 0 for q in qs):
                fail.append("not 4 consecutive positive quarters")
        else:
            if sum(qs) <= 0 or qs[-1] <= 0:
                fail.append("TTM GAAP earnings or latest quarter not positive")

    seas = r["ipo_seasoning_months"]
    min_seas = 12 if seas == 12 else 6
    if g("months_since_ipo") is not None and g("months_since_ipo") < min_seas:
        fail.append(f"IPO seasoning < {min_seas} months")
    if r["despac_seasoning_months"] and g("months_since_despac") is not None and g("months_since_despac") < 12:
        fail.append("de-SPAC < 12 months")
    if r["wait_after_removal_months"] and g("months_since_index_removal") is not None \
            and g("months_since_index_removal") < 12:
        fail.append("removed from S&P 1500 < 12 months ago")

    if g("multi_share_class") and not r["multi_share_class_allowed"]:
        fail.append("multiple share classes (banned 2017-07-31 .. 2023-04-17)")
    if g("is_bdc") and not r["bdc_eligible"]:
        fail.append("BDC ineligible")
    if g("is_mortgage_reit") and not r["mortgage_reit_eligible"]:
        fail.append("mortgage REIT ineligible")
    if g("us_domiciled") is False:
        fail.append("not U.S. domiciled")
    if g("security_type") not in (None, "common", "reit"):
        fail.append(f"ineligible security type {g('security_type')}")
    return (not fail, fail)


if __name__ == "__main__":
    import csv
    import sys

    w = csv.writer(sys.stdout)
    w.writerow(["year", "min_mcap_bn_jan1", "min_mcap_bn_dec31", "mcap_changes_in_year",
                "min_iwf_dec31", "float_mcap_rule_dec31", "liq_ratio_dec31", "liq_basis_dec31",
                "min_monthly_vol_dec31", "financial_viability_dec31", "ipo_seasoning_dec31",
                "multi_class_allowed_dec31", "bdc_eligible_dec31", "mortgage_reit_eligible_dec31"])
    for y in range(2006, 2027):
        jan, dec = date(y, 1, 1), date(y, 12, 31)
        changes = [f"{s.isoformat()}->{v}" for s, v in MCAP_THRESHOLDS_USD_BN if s.year == y]
        r = rules_as_of(dec)
        w.writerow([y, mcap_threshold_bn(jan), mcap_threshold_bn(dec), "; ".join(changes),
                    r["min_iwf"], r["min_float_mcap_frac_of_threshold"], r["min_liquidity_ratio"],
                    "unadjusted" if "UNADJUSTED" in r["liquidity_ratio_definition"] else "float-adjusted",
                    r["min_monthly_share_volume_6m"], r["financial_viability"][:40], r["ipo_seasoning_months"],
                    r["multi_share_class_allowed"], r["bdc_eligible"], r["mortgage_reit_eligible"]])
