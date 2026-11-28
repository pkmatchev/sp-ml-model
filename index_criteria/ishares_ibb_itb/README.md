# iShares IBB and ITB: point-in-time index eligibility rules (2006 to Nov 2026)

`rules.py` (stdlib only) encodes the tables below: `rules_as_of(date, etf)`,
`check_eligibility(snapshot, date, etf) -> (bool, reasons)` (missing fields are skipped) and
`review_schedule(year, etf)`. Run `python3 -I rules.py` for the smoke test.

`≈` means the date is bracketed by documents rather than stated to the day. Thresholds are
quoted from the sources and never inferred.

## 1. Index lineage

| ETF | Period | Underlying index | Provider | Evidence |
|---|---|---|---|---|
| IBB (iShares Nasdaq Biotechnology Index Fund, later ETF) | 2001-02 launch to 2021-06-20 | NASDAQ Biotechnology Index (NBI), base 200 on 1993-11-01 | Nasdaq | iShares SAIs 2004 to 2020 |
| IBB (renamed **iShares Biotechnology ETF**) | 2021-06-21 ("on or around") onward | **ICE Biotechnology Index** (back-tested base 2012-12-21 = 100) | ICE Data Indices | iShares 497 supplement dated 2021-04-22 |
| IBB | 2023-11-03 onward | Same index renamed **NYSE Biotechnology Index** (Bloomberg NYBIO). Name change only, rules unchanged | ICE Data Indices | iShares 497 dated 2023-11-03; Citi 424B2 dated 2026-02 |
| ITB (iShares Dow Jones U.S. Home Construction Index Fund, now iShares U.S. Home Construction ETF) | 2006-05-01 onward | **Dow Jones U.S. Select Home Construction Index**. It was announced as "DJ U.S. Select Home Builders Index" and renamed by a supplement dated 2006-05-08, before trading began. Index launched 2006-04-28. | Dow Jones Indexes, then S&P DJI from 2012-07 | iShares 497 2006-05-08; S&P DJI methodology |

ITB has never changed its index. The 2019 S&P DJI consultation proposed moving the Select
Sector Specialty indices from DJICS to GICS, with implementation planned for 2019-06-24.
**It was not adopted**: the 2022 and 2025 methodologies still use the DJ sub-sector codes 3728,
2353, 3726 and 5375, and the change log has no GICS entry.

## 2. NASDAQ Biotechnology Index (IBB until 2021-06-20)

### 2a. Year-by-year rule table

| Rule | ≤2006 to 2012-04-22 | 2012-04-23 to 2013-06-21 | 2013-06-21 to ≈2020 | ≈2020 to 2021-06-20 |
|---|---|---|---|---|
| Listing | U.S. listing exclusively on Nasdaq National Market, renamed Global Market / Global Select Market from 2006-07. Exception: dual listings held since before 2004-01-01 | same | same, naming Global Select / Global Market | Primary U.S. listing exclusively on Nasdaq GS or GM. The pre-2004 dual-listing exception is no longer in the text |
| Industry | ICB Biotechnology or Pharmaceuticals. The 2005 SAI says "FTSE Global Classification System" and the 2006-07 SAI says ICB. Before ≈2004 the test was "biomedical research" | same | same | ICB Biotechnology **Subsector** or Pharmaceuticals **Subsector** |
| Security types | common stock, ordinary shares, ADRs, shares of beneficial interest, LP interests; non-U.S. issuers allowed | same | same | same; all share classes eligible |
| Min. market cap (total shares × price, not float-adjusted) | $200M | $200M | $200M | $200M |
| Min. average daily volume | 100,000 shares (window not stated) | same | same | 100,000 shares, measured from Jan 1 to the reconstitution reference date (end-October) |
| Seasoning | ≥ 6 months on Nasdaq or another recognized market; for spin-offs the operating history counts | **≥ 3 full months** on Nasdaq/NYSE/NYSE Amex, excluding the month of initial listing (announced 2012-04-14, effective **2012-04-23**) | 3 full months; "as of the last trading day in October" (2017 text) | ≥ 3 full calendar months, excluding the listing month, on Nasdaq GS/GM/CM, NYSE, NYSE American or Cboe BZX, counted through the reference month. From **2021-05-28**, spin-offs added to the index are exempt |
| Other | not in bankruptcy; no definitive agreement that would make it ineligible; no withdrawn audit opinion | same | same | bankruptcy and imminent-deal tests only; the audit-opinion test is dropped |
| Review | **semi-annual**: May and November. Changes after the close of the 3rd Friday of May/Nov. Market data from end-March/end-September; TSO from SEC filings through end-April/end-October | semi-annual; the last one took effect 2013-05-20 (11 additions, 4 deletions) | **annual, December**, announced 2013-06-10. Data as of end-October, TSO through end-November, announced early December, effective after the close of the 3rd Friday of December. The first was Dec-2013 | same |
| Incumbent retention | **maintenance criteria**: $100M market cap and 50,000 ADV. An incumbent failing them is kept if it passed at the previous ranking and removed after **two consecutive** failures | same | none. Every security that meets the full criteria is included. The text also says a security that "no longer meets the Eligibility Criteria" at any time is removed (see notes) | none. Intra-year removal is only for fundamental changes: ineligible exchange, mergers, and from 2021-05-28 an ICB reclassification out of Biotech/Pharma |
| Weighting / capping (quarterly; reference prices from end of Feb/May/Aug/Nov) | Rebalance if the largest weight is >24% (scale it to 20%) or the sum of weights >4.5% is above 48% (scale to 40%). Documented 2005; ≈ in force until 2013-06 | same ≈ | max 8%, with no more than 5 securities at 8%; all others max 4%. Effective after the close of **2013-06-21** | same, two-stage: top 5 by mcap ≤8%, others ≤4% |
| Intra-quarter share changes | ≥5% applied promptly, otherwise quarterly | same | 10% threshold (2013 doc) | 10%. From 2024-03-19 no share adjustments outside corporate actions (after IBB had left the index) |

Earlier history, for reference only: the 2004 SAI had caps of 25%/5%/50% and a $7.50 price test in the maintenance criteria.

### 2b. Notes

- Under the 2013 to 2019 text, a security that "no longer meets the Eligibility Criteria" at any time could be removed mid-year. In practice this was used for listing switches, M&A and bankruptcies, not for falling below $200M. Treat mid-year removals as event-driven.
- The 2020+ change log lists only the 2021-05-28 changes, so the move to the new template is ≈2020. That template brought the Jan-to-Oct ADV window, the extra seasoning venues, dropped the pre-2004 grandfather and the audit test, and allowed all share classes. A July-2019 version was live on 2020-02-20 and the new one by 2020-12-08, so the Dec-2020 reconstitution is the first that certainly used it.

## 3. ICE / NYSE Biotechnology Index (IBB from 2021-06-21)

The rules are the same in every source from 2021 to 2026: the GS 424B2 of 2021-05, iShares SAIs from 2021 to 2025, and the Citi 424B2 of 2026-02.

| Rule | Value |
|---|---|
| Security types | common stock, ordinary shares, ADRs, shares of beneficial interest, LP interests |
| Exchanges | NYSE, NYSE American, Cboe BZX, Nasdaq Global Select, Nasdaq Global Market. **NYSE listings are now eligible; Nasdaq Capital Market is not** |
| Industry | ICE Uniform Sector Classification, **Biotechnology sub-industry group**. This covers therapeutics R&D companies "not focused on the commercialization and mass production of pharmaceutical drugs" plus biotech tools/systems makers. Big pharma is out and some tools companies are in |
| Size | ≥ $200M security-level market cap, **not float-adjusted** |
| Float | ≥ 5% security-level free float |
| Liquidity | ≥ 100,000 shares U.S. consolidated ADV over the **ten months before the reference date** (≈ Jan to Oct) |
| Seasoning | ≥ 3 full calendar months since listing, excluding the listing month and including the October reference month |
| Share classes | all qualifying classes included |
| Weighting | float-adjusted mcap. Every constituent ≤8%; constituents outside the initial top 5 ≤4%; all ADRs combined ≤10% |
| Reconstitution | annual, after the close of the 3rd Friday of December. Eligibility reference is the last trading day of October; weight reference is the last trading day of November; announced at the close of the first Friday of December |
| Quarterly rebalance | after the close of the 3rd Friday of Mar/Jun/Sep, weights only, with no adds or drops. Reference is the last trading day of Feb/May/Aug |
| Deletions | only when a deal and delisting are confirmed or imminent, or for suspensions. No intra-year replacements. Spin-cos are added at a $0 price and deleted after their first day of trading |

## 4. Dow Jones U.S. Select Home Construction Index (ITB)

### 4a. Year-by-year rule table

| Rule | 2006-04-28 to ≈2008-12 | ≈2008-12-22 to ≈2014-12 | ≈2014-12 to 2018-03-15 | 2018-03-16 to 2019-03-14 | 2019-03-15 onward |
|---|---|---|---|---|---|
| Universe | DJ U.S. Total Market Index. The 2006 SAI calls it a "subset of the DJ U.S. Household Goods Index" | **DJ U.S. Broad Stock Market Index** (named in SAIs from 2009) | same | same | same |
| Sub-sectors (DJ/ICB codes) | **Home Construction (3728) only**: residential homebuilders plus mobile and prefab homes. Holdings on 2008-04-30 and 2008-10-31 were 100% homebuilders | **+ Furnishings (3726), Home Improvement Retailers (5375), Building Materials & Fixtures (2353)**. Companies earning most of their revenue from office furniture are excluded. First seen in holdings on 2009-01-31 (HD, LOW, Mohawk, Leggett, Ethan Allen, Beacon) | Supplemental sub-sectors must pass a **revenue screen**: most revenue from residential home construction and remodelling. This replaces the office-furniture test | same | same |
| Entry | not documented for this index; iShares SAIs say "Other than the Home Construction Index" of the $500M/$250M rule. `rules.py` assumes $500M ≈ | float-adjusted mcap ≥ **$500M**, measured on the last business day of the month before the review (documented 2013) | same | same | same |
| Retention | not documented; ≈ $100M assumed | float-adjusted mcap ≥ **$100M**. Other Select Sector indices use $250M | same | same | same |
| Minimum count | none | none | none | **22**. If fewer qualify, the largest non-constituents are added even below $500M (effective 2018-03-16) | 22 |
| Other | float-adjusted mcap weighting; LPs not eligible | same | same | same | same; all share classes eligible |
| Capping | single name ≤25%; sum of weights >5% ≤45%; top-5 ≤65% | same, plus **supplemental sub-sectors ≤40% combined** | same, but supplemental ≤**35%** combined | same | Homebuilders ≤65% combined with each ≤22.5%. Supplemental ≤35% combined with each ≤4.5% (the 4.5% wording appears in the 2025 text; the 2022 text gives only the 35%). Then single name ≤22.5% and the sum of weights >4.5% ≤45% |
| Review | quarterly. Composition and caps are set after the close of the 2nd Friday (or the Wednesday before) and effective after the close of the 3rd Friday of Mar/Jun/Sep/Dec, that is at the open on the following Monday. Reference is the last business day of the month before the review | same | same. From **2016-07-25** the reference is the close of the last trading day of the month before the rebalance (it used to be a "forward-looking universe basket") | same | same. Sub-sector classification is taken as of the effective date; index shares use prices from 7 business days before |

### 4b. Deletions between reviews

Deletions between reviews happen only for corporate events: mergers, acquisitions, delistings and bankruptcies. Deleted names are not replaced. Spin-offs are added at a zero price and kept until the next rebalance. A sub-sector reclassification to an ineligible sub-sector takes effect at the next rebalance.

### 4c. Evidence for the ≈ dates

- **Dec-2008 expansion.** ITB holdings were homebuilders only on 2008-10-31 (N-CSRS) and included HD, LOW, MHK, LEG, ETH and BECN on 2009-01-31 (N-Q). The only rebalance in between was 2008-12-19/22. No announcement was found.
- **40%→35% cap and the revenue screen.** The DJ methodology of Sep-2014 (archived 2015-04) still says 40% and the office-furniture exclusion. A Direxion prospectus from 2015-08 already says 35%. The S&P DJI change log ("changes since Jan 1 2015") does not list it, which suggests an effective date at or before Dec-2014. Treat it as ≈2014-12-22, possible range Sep-2014 to Jun-2015. iShares SAIs kept the stale "40%" text until about 2018.

## 5. Review calendars (membership changes)

| Index | Period | Reference (eligibility data) | Effective |
|---|---|---|---|
| NBI | to May-2013 | last trading day of March / September; TSO through end-April / October | after the close of the 3rd Friday of May / Nov |
| NBI | Dec-2013 to Dec-2020 | end-October (TSO through end-November) | after the close of the 3rd Friday of December |
| ICE/NYSE Biotech | Dec-2021 onward | last trading day of October (weights: November) | after the close of the 3rd Friday of December |
| DJ Select Home Construction | 2006 onward | last trading day of Feb / May / Aug / Nov | after the close of the 3rd Friday of Mar / Jun / Sep / Dec |

IBB was not reconstituted at the NBI→ICE switch on ≈2021-06-21. The fund simply adopted ICE's
existing constituents, whose last annual selection was Dec-2020. **The first ICE reconstitution
while IBB tracked it was Dec-2021.**

## 6. Notes for modelling

1. **Point-in-time classification is the hard part.** NBI uses ICB subsector; the legacy codes are 4573 Biotechnology and 4577 Pharmaceuticals, and the ICB 2019+ codes are 20103010 and 20103015 (≈ FTSE migrated in 2019 to 2021). ICE uses its own ICE Uniform Sector Classification, which has no public history; you will have to proxy it. ITB uses S&P DJI's DJICS sub-sector codes. Reclassifications are a major driver of adds and drops, so avoid applying today's labels retroactively.
2. **NBI is Nasdaq-only.** NYSE-listed pharma and biotech is never eligible, and from ≈2020 a company with its primary listing on NYSE is out. A switch to NYSE triggers a mid-year deletion. ICE (from 2021) adds NYSE names and drops non-biotech pharma: expect a big composition jump at 2021-06-21.
3. **The NBI size test uses total shares outstanding × price, with no float adjustment.** ICE uses non-float market cap for the screen and float-adjusted weights. The DJ index uses float-adjusted market cap.
4. **Before 2013 the NBI had a buffer.** Incumbents needed only $100M / 50k ADV and were removed after two consecutive failed rankings. `check_eligibility` needs `is_constituent` and `failed_maint_last_review` to apply this; otherwise it warns. From Dec-2013 every constituent must pass the full criteria each year.
5. **The NBI ADV window is unspecified before ≈2020.** From ≈2020 it runs from Jan 1 to end-October; ICE uses the 10 months before end-October. Supply the ADV the user's data allows and record the window.
6. **ITB eligibility has no explicit liquidity screen.** Liquidity is inherited through the DJ U.S. Broad Stock Market Index universe; for history, model membership of that universe or proxy it with a broad-market screen. The $500M entry and $100M retention buffer is important: incumbents linger.
7. **The ITB revenue screen is judgment-based.** It requires most revenue to come from residential construction or remodelling, so you need segment data or a manual list. For 2008 to 2014 apply only the office-furniture exclusion.
8. **ITB never moved to GICS.** The 2019 GICS consultation was not adopted. Keep DJ sub-sector codes for the whole period.
9. **Capping does not change membership,** except for the DJ minimum of 22 names from 2018-03.
10. Holidays are ignored in `review_schedule`. Shift dates when the 3rd Friday or a month-end is a market holiday.
11. **Open uncertainties.**
    - The exact HC entry and retention thresholds before Dec-2008.
    - The exact 40→35% and revenue-screen date (≈Dec-2014).
    - The exact date of the new-template NBI changes (≈2020).
    - Whether the 24%/48% NBI capping lasted unchanged until June 2013.
    - When the 4.5% single cap on the supplemental group really started (the change log attributes it to 2019-03-15).

## 7. Sources (all fetched 2026-11-17; local copies in the session scratchpad)

**Nasdaq NBI methodology** (indexes.nasdaqomx.com/docs/methodology_NBI.pdf), Wayback snapshots:
- 2014-08-27 (doc dated June 2013)
- 2017-07-27 (July 2017)
- 2020-02-20 (July 2019)
- 2020-12-08 (©2020 template)
- 2023-09-30 (©2021, with the 2021-05-28 change log)
- 2026-10-12 (©2024, with the 2024-03-19 change log)

**Nasdaq announcements** (Mondo Visione / GlobeNewswire):
- 2012-04-14 seasoning change, effective 2012-04-23
- 2013-05-13 semi-annual changes, effective 2013-05-20
- 2013-06-10 move to annual December evaluation and 8%/4% capping, effective after the close of 2013-06-21

**SEC EDGAR, iShares Trust (CIK 1100663):**
- 497 of 2004-01-06 (NBI 2003 rules)
- 497 of 2005-08-01 (NBI rules: FTSE GCS, 24/48 caps, maintenance criteria)
- 485BPOS of 2006-07-28 (ICB wording; DJ subsector rules)
- 497 of 2006-05-08 (Home Builders → Home Construction rename)
- N-CSR 2008-07-07, N-Q 2008-09-26, N-CSRS 2009-01-08, N-Q 2009-04-01 and N-CSR 2009-07-08 (ITB holdings bracketing the expansion)
- 485BPOS of 2009-08-27 (expanded HC definition, 40% cap)
- 497 of 2014-06-17 (40% still in the SAI)
- 497 of 2021-04-22 and 497 of 2021-05-03 (IBB → ICE Biotechnology Index)
- 497 of 2023-11-03 (rename to NYSE Biotechnology Index)
- 485BPOS of 2024-07-19

**Other EDGAR filings:**
- Morgan Stanley 424B2s, 2007-08-24 and 2011-11-21 (NBI semi-annual and maintenance rules)
- Goldman Sachs 424B2, 2021-05-25 (ICE thresholds)
- Citigroup 424B2, 2026-02-25 (NYSE Biotechnology Index full rules)
- Direxion 485BPOS, 2010-07-13 and 2015-08-14 (HC 40% then 35%)

**S&P DJI / Dow Jones:**
- DJ U.S. Select Home Construction Index Methodology (djindexes.com, archived 2013-03)
- DJ U.S. Select Sector Specialty Indices Methodology, July 2013, June 2014, Sep 2014, Mar 2017, July 2021 (archived 2022-01) and July 2025 (archived 2026-01)
- Consultations of 2018-01-08 (minimum count of 22; refers to the existing 35% cap and revenue screen) and 2019-01-04 (GICS switch, not adopted)
