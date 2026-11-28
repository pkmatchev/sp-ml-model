"""Point-in-time membership and weighting rules for the S&P Select Sector Indices
behind the 11 Select Sector SPDR ETFs (XLK XLF XLV XLE XLI XLY XLP XLU XLB XLRE XLC).

Stdlib only.  See README.md for sources and caveats.

Date convention
---------------
Every change below is "effective after the close" of the date given.
A rule dated D applies to any query date d > D. On d == D the old rule still applies,
because index membership is read at the close of d.

GICS inputs
-----------
Pass the GICS classification that S&P DJI was using **in its indices** on the query date.
That is not always the GICS Direct date:
  * Real Estate sector: GICS effective 2016-08-31, S&P indices 2016-09-16
  * Communication Services: GICS effective 2018-09-28, S&P indices 2018-09-21
Codes are integers: sector (2 digits), industry group (4 digits), sub-industry (8 digits).
"""
from __future__ import annotations

from datetime import date
from typing import Any, Iterable

ETFS = ("XLB", "XLC", "XLE", "XLF", "XLI", "XLK", "XLP", "XLRE", "XLU", "XLV", "XLY")

INDEX_NAME = {
    "XLB": "Materials Select Sector Index",
    "XLC": "Communication Services Select Sector Index",
    "XLE": "Energy Select Sector Index",
    "XLF": "Financial Select Sector Index",
    "XLI": "Industrial Select Sector Index",
    "XLK": "Technology Select Sector Index",
    "XLP": "Consumer Staples Select Sector Index",
    "XLRE": "Real Estate Select Sector Index",
    "XLU": "Utilities Select Sector Index",
    "XLV": "Health Care Select Sector Index",
    "XLY": "Consumer Discretionary Select Sector Index",
}

# Fund inception dates (first trading: the 9 originals 1998-12-22, XLRE 2015-10-08, XLC 2018-06-19).
ETF_INCEPTION = {
    **{t: date(1998, 12, 16) for t in ("XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY")},
    "XLRE": date(2015, 10, 7),
    "XLC": date(2018, 6, 18),
}
# Launch dates of the indices themselves. They were calculated before the ETFs existed, and
# XLC's index has back-calculated history.
INDEX_LAUNCH = {
    **{t: date(1998, 12, 16) for t in ("XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY")},
    "XLRE": date(2015, 8, 17),
    "XLC": date(2018, 4, 30),
}

# Plain sector-to-ETF mappings, used whenever no special rule applies.
_SIMPLE = {10: "XLE", 15: "XLB", 20: "XLI", 25: "XLY", 30: "XLP", 35: "XLV", 55: "XLU"}

# GICS codes needed by the special rules
OLD_RE_INDUSTRY_GROUP = 4040        # Real Estate IG inside Financials, before 2016-09-16
OLD_MORTGAGE_REIT_SUB = 40402030    # Mortgage REITs sub-industry, before 2016-09-16

# Dates of rule changes (effective after close)
D_RE_SECTOR = date(2016, 9, 16)     # Real Estate removed from XLF; XLRE switches to GICS 60
D_COMM_SVCS = date(2018, 9, 21)     # XLK limited to GICS 45; GICS 50 becomes XLC (S&P log: 09/24/2018 open)
D_GICS_2023 = date(2023, 3, 17)     # GICS 2023 restructuring (classification change only)


def _d(x: date | str) -> date:
    return x if isinstance(x, date) else date.fromisoformat(x)


def sector_index_for(gics_sector_code: int, gics_industry_group_code: int | None, d: date | str,
                     *, gics_sub_industry_code: int | None = None,
                     proforma_sector_code: int | None = None,
                     include_prelaunch_index: bool = False) -> list[str]:
    """Return the Select Sector ETF(s) whose index held an S&P 500 member with this GICS
    classification on date d.

    Normally the list has one entry. It has two when an index overlapped another:
      * 2015-10-07 .. 2016-09-16: equity REITs and RE companies (old IG 4040, not mortgage
        REITs) were in XLF and in XLRE.
      * 2018-06-18 .. 2018-09-21: XLC held the S&P 500 names that would become GICS 50
        under the new structure. Until the Sept 21 rebalance those names were also in XLK
        (old telecom 50, Alphabet/Facebook/EA/Activision...) or XLY (media).
        For a stock outside old sector 50, pass `proforma_sector_code` (its post-2018 sector)
        to detect XLC membership. Old sector-50 (telecom) stocks count as XLC automatically.
    The caller must check S&P 500 membership; this function assumes the stock is a member.
    If include_prelaunch_index is False, an ETF is returned only once its fund has launched.
    If it is True, the cutoff is the index launch date instead.
    """
    d = _d(d)
    s, ig, sub = gics_sector_code, gics_industry_group_code, gics_sub_industry_code
    out: list[str] = []

    if s in _SIMPLE:
        out.append(_SIMPLE[s])
    elif s == 40:  # Financials
        out.append("XLF")  # before 2016-09-16 this includes REITs and RE companies (old IG 4040)
        if d <= D_RE_SECTOR and ig == OLD_RE_INDUSTRY_GROUP and sub != OLD_MORTGAGE_REIT_SUB:
            out.append("XLRE")  # Real Estate Select Sector: old RE IG excluding mortgage REITs
    elif s == 60:  # Real Estate sector. S&P DJI indices classify by it only after 2016-09-16
        out.append("XLRE" if d > D_RE_SECTOR else "XLF")
    elif s == 45:  # Information Technology
        out.append("XLK")
    elif s == 50:  # Telecom Services (before 2018-09-22) / Communication Services
        if d <= D_COMM_SVCS:
            out.append("XLK")  # Technology Select Sector = GICS 45 + 50
            out.append("XLC")  # telecom names are in the pro-forma GICS 50 (if XLC was live)
        else:
            out.append("XLC")
    else:
        raise ValueError(f"unknown GICS sector {s}")

    # Pro-forma XLC membership of IT / Consumer Discretionary names before the 2018 switch
    if d <= D_COMM_SVCS and s in (25, 45) and proforma_sector_code == 50:
        out.append("XLC")

    cutoff = INDEX_LAUNCH if include_prelaunch_index else ETF_INCEPTION
    out = [t for t in dict.fromkeys(out) if d >= cutoff[t]]
    return out


# --------------------------------------------------------------------------------------
# Weighting and capping rules.  Capping does not affect eligibility, only weights.
# --------------------------------------------------------------------------------------
_CAPPING = [
    # (effective after close, dict)
    (date(1998, 12, 16), dict(
        version="original (ICA Merrill Lynch; calc AMEX/NYSE ISG until 2011-01-28, then S&P DJI)",
        single_trigger=0.24, single_cap=0.23,
        agg_threshold=0.048, agg_limit=0.50,
        agg_method="rank desc; first company causing the >50% breach is reduced to 4.6%; iterate",
        redistribution="equal",
        rebalance_effective="after close on the 2nd-to-last business day of Mar/Jun/Sep/Dec",
        reference_date="2 business days before the last business day of the quarter month",
        capping_only_if_breach=True)),
    (date(2018, 3, 8), dict(
        version="2018 schedule change",
        single_trigger=0.24, single_cap=0.23,
        agg_threshold=0.048, agg_limit=0.50,
        agg_method="rank desc; first company causing the >50% breach is reduced to 4.5%; iterate",
        redistribution="proportional",
        rebalance_effective="after close on the 3rd Friday of Mar/Jun/Sep/Dec",
        reference_date="2nd Friday of the quarter month",
        capping_only_if_breach=False)),
    (date(2024, 9, 20), dict(
        version="2024 proportional capping (after the June 2024 XLK NVDA/AAPL episode)",
        single_trigger=0.24, single_cap=0.23,
        agg_threshold=0.048, agg_limit=0.50,
        agg_method="if breached: every company >4.8% -> max(45% * Wi/sum(Wi over >4.8% group), 4.5%)",
        redistribution="proportional to companies with initial weight <4.8%, each bounded at 4.5%",
        rebalance_effective="after close on the 3rd Friday of Mar/Jun/Sep/Dec",
        reference_date="2nd Friday of the quarter month",
        capping_only_if_breach=False)),
    (date(2024, 12, 21), dict(
        version="2024-12 reference-date change",
        single_trigger=0.24, single_cap=0.23,
        agg_threshold=0.048, agg_limit=0.50,
        agg_method="if breached: every company >4.8% -> max(45% * Wi/sum(Wi over >4.8% group), 4.5%)",
        redistribution="proportional to companies with initial weight <4.8%, each bounded at 4.5%",
        rebalance_effective="after close on the 3rd Friday of Mar/Jun/Sep/Dec",
        reference_date="Wednesday before the 2nd Friday of the quarter month",
        capping_only_if_breach=False)),
]

_SECONDARY = [
    (date(1998, 12, 16), "reweighting may be run more than once before the close of the last "
                         "business day of the quarter, to meet RIC diversification"),
    (date(2019, 4, 30), "if on the 3rd-to-last business day a company >24% or sum(>4.8%) >50%: "
                        "secondary rebalance effective at the open of the last business day"),
    (date(2020, 8, 31), "if on the 2nd-to-last business day a company >24% or sum(>4.8%) >50%: "
                        "secondary rebalance effective after the close of the last business day"),
    (date(2024, 9, 20), "same trigger (2nd-to-last bday); secondary uses capped weights and current "
                        "AWFs; effective after close of last business day"),
]


def _step(steps: Iterable[tuple[date, Any]], d: date) -> Any:
    val = None
    for eff, v in steps:
        # a rule dated eff applies to d > eff (after-close convention); the first entry
        # covers everything before the second entry's date
        if val is None or d > eff:
            val = v
    return val


def definitions_as_of(d: date | str) -> dict[str, str]:
    """Each live index's composition rule, in words."""
    d = _d(d)
    defs = {t: f"S&P 500 members in GICS sector {c}" for c, t in _SIMPLE.items()}
    if d <= D_RE_SECTOR:
        defs["XLF"] = "S&P 500 GICS 40 Financials (incl. REITs and Real Estate IG 4040)"
        defs["XLRE"] = "S&P 500 GICS IG 4040 Real Estate excl. Mortgage REITs (also in XLF)"
    else:
        defs["XLF"] = "S&P 500 GICS 40 Financials (incl. Mortgage REITs)"
        defs["XLRE"] = "S&P 500 GICS 60 Real Estate"
    if d <= D_COMM_SVCS:
        defs["XLK"] = "S&P 500 GICS 45 Information Technology + GICS 50 Telecommunication Services"
        defs["XLC"] = ("S&P 500 members pro-forma classified in the new GICS 50 Communication "
                       "Services (overlaps XLK/XLY until the 2018-09-21 rebalance)")
    else:
        defs["XLK"] = "S&P 500 GICS 45 Information Technology"
        defs["XLC"] = "S&P 500 GICS 50 Communication Services"
    return {t: defs[t] for t in sorted(defs) if d >= ETF_INCEPTION[t]}


def rules_as_of(d: date | str) -> dict[str, Any]:
    d = _d(d)
    return dict(
        date=d.isoformat(),
        live_etfs=[t for t in ETFS if d >= ETF_INCEPTION[t]],
        definitions=definitions_as_of(d),
        index_calculator="S&P DJI" if d >= date(2011, 1, 28) else "NYSE/AMEX Index Services Group",
        # ≈ switch date: S&P methodology says "GICS" from the 2012 edition on; prospectuses
        # say "sales and earnings composition" through 2012 and "in alignment with GICS" by Oct 2015
        assignment_basis=("GICS (ICA 'in alignment with GICS')" if d >= date(2012, 1, 1)
                          else "ICA (Merrill Lynch) after consulting S&P: sales/earnings mix and "
                               "price sensitivity; in practice matched GICS (≈)"),
        membership_changes=("simultaneous with S&P 500 adds/drops and with GICS reclassifications "
                            "as implemented in S&P DJI indices; intra-quarter adds enter with AWF=1"),
        capping=_step(_CAPPING, d),
        secondary_check=_step(_SECONDARY, d),
        multiple_share_classes="capping at company level; weight split across lines pro rata FMC",
    )


def check_eligibility(snapshot: dict[str, Any], d: date | str, ticker_etf: str) -> tuple[bool, list[str]]:
    """Was a stock a member of the index behind `ticker_etf` on date d?

    snapshot keys:
      in_sp500 (bool, required): S&P 500 member at the close of d
      gics_sector (int, required), gics_industry_group (int, optional),
      gics_sub_industry (int, optional), proforma_gics_sector (int, optional, for XLC
      in Jun-Sep 2018)
    Returns (is_member, reasons).
    """
    d = _d(d)
    t = ticker_etf.upper()
    if t not in ETFS:
        raise ValueError(f"unknown ETF {ticker_etf}")
    reasons: list[str] = []
    if d < ETF_INCEPTION[t]:
        reasons.append(f"{t} not launched until {ETF_INCEPTION[t]}")
    if not snapshot.get("in_sp500"):
        reasons.append("not an S&P 500 constituent")
    if "gics_sector" not in snapshot:
        reasons.append("missing gics_sector")
        return False, reasons
    idx = sector_index_for(snapshot["gics_sector"], snapshot.get("gics_industry_group"), d,
                           gics_sub_industry_code=snapshot.get("gics_sub_industry"),
                           proforma_sector_code=snapshot.get("proforma_gics_sector"),
                           include_prelaunch_index=True)
    if t not in idx:
        reasons.append(f"GICS {snapshot['gics_sector']}/{snapshot.get('gics_industry_group')} "
                       f"maps to {idx or 'none'} on {d}, not {t}")
    if (t == "XLC" and D_COMM_SVCS >= d >= ETF_INCEPTION["XLC"]
            and snapshot["gics_sector"] in (25, 45) and "proforma_gics_sector" not in snapshot):
        reasons.append("XLC pre-2018-09-22: supply proforma_gics_sector to decide")
    if (t == "XLRE" and d <= D_RE_SECTOR and snapshot["gics_sector"] == 40
            and snapshot.get("gics_industry_group") == OLD_RE_INDUSTRY_GROUP
            and snapshot.get("gics_sub_industry") is None):
        reasons.append("note: gics_sub_industry missing, so mortgage-REIT exclusion was not checked")
    ok = not [r for r in reasons if not r.startswith("note:")]
    return ok, reasons


if __name__ == "__main__":  # smoke test
    # (sector, IG, date, kwargs, expected)
    cases = [
        (45, 4520, "2010-06-30", {}, ["XLK"]),
        (50, 5010, "2010-06-30", {}, ["XLK"]),                      # Verizon pre-2018 -> XLK
        (50, 5010, "2018-07-02", {}, ["XLK", "XLC"]),               # overlap window
        (45, 4510, "2018-07-02", {"proforma_sector_code": 50}, ["XLK", "XLC"]),  # Alphabet
        (25, 2540, "2018-07-02", {"proforma_sector_code": 50}, ["XLY", "XLC"]),  # Disney
        (45, 4510, "2018-09-21", {"proforma_sector_code": 50}, ["XLK", "XLC"]),  # last day of overlap
        (50, 5020, "2018-09-24", {}, ["XLC"]),                       # Alphabet after the switch
        (40, 4040, "2014-06-30", {"gics_sub_industry_code": 40402070}, ["XLF"]),  # REIT pre-XLRE
        (40, 4040, "2016-03-31", {"gics_sub_industry_code": 40402070}, ["XLF", "XLRE"]),
        (40, 4040, "2016-03-31", {"gics_sub_industry_code": 40402030}, ["XLF"]),  # mortgage REIT
        (60, 6010, "2016-09-19", {}, ["XLRE"]),
        (45, 4520, "2023-03-17", {}, ["XLK"]),                       # Visa on its last IT day
        (40, 4020, "2023-03-20", {}, ["XLF"]),                       # Visa in Financials
        (10, 1010, "2026-11-17", {}, ["XLE"]),
    ]
    for s, ig, dt, kw, exp in cases:
        got = sector_index_for(s, ig, dt, **kw)
        assert got == exp, (s, ig, dt, kw, got, exp)
    ok, why = check_eligibility({"in_sp500": True, "gics_sector": 50}, "2017-01-03", "XLK")
    assert ok, why
    ok, why = check_eligibility({"in_sp500": True, "gics_sector": 50}, "2017-01-03", "XLC")
    assert not ok and any("not launched" in r for r in why)
    ok, why = check_eligibility({"in_sp500": False, "gics_sector": 45}, "2020-01-02", "XLK")
    assert not ok
    assert rules_as_of("2018-03-08")["capping"]["redistribution"] == "equal"
    assert rules_as_of("2018-03-09")["capping"]["redistribution"] == "proportional"
    assert "max(45%" in rules_as_of("2024-09-23")["capping"]["agg_method"]
    assert rules_as_of("2025-01-02")["capping"]["reference_date"].startswith("Wednesday")
    assert rules_as_of("2015-01-02")["live_etfs"] == [t for t in ETFS if t not in ("XLC", "XLRE")]
    assert len(rules_as_of("2026-11-17")["live_etfs"]) == 11
    print("smoke test OK")
    import json
    for dt in ("2008-06-30", "2016-06-30", "2018-07-02", "2026-11-17"):
        r = rules_as_of(dt)
        print(dt, json.dumps({k: r[k] for k in ("live_etfs", "definitions")}, indent=1)[:900])
