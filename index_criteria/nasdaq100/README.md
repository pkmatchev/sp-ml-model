# Nasdaq-100 Index (NDX / QQQ): point-in-time eligibility and selection rules, 2006 – Nov 2026

Compiled 2026-11-17. `rules.py` (stdlib only) encodes everything below. `rules_as_of(date)` returns the rules in force on a date. `check_eligibility(snapshot, date)` tests one security and skips any field that is missing.

`≈` marks a date that can only be bracketed between two archived documents. The bracket is given each time. In `rules.py`, those changes carry `certain=False` and a `bracket`.

## Sources read

**Nasdaq methodology PDFs** (`indexes.nasdaqomx.com/docs/methodology_NDX.pdf`, via Wayback `id_` captures). Every distinct edition was read:

| Wayback capture | Edition label / notes |
|---|---|
| 2012-03-09 | "January 2012" |
| 2013-10-31 | "May 2012" |
| 2016-03-15 | "December 2015" (new sectioned format) |
| 2017-03-01, 2017-06-09 | "January 2017" |
| 2018-08-23 | 2018 (pre-November) |
| 2018-12-03 | "November 2018" |
| 2019-07-02 | "December 2018" |
| 2020-11-11 | new "Index Methodology" format, ©2020. Page 1 is an image, rendered and read. |
| 2021-03-19 | ©2020, PDF created 2020-12-22 |
| 2021-08-30 → 2024-04 | ©2021 (unchanged digest until mid-2024) |
| 2024-11-27 | ©2024, includes change log |
| 2025-08-29 (first seen 2025-05-28) | ©2025 |
| 2026-10-17 (first seen 2026-05-16) | ©2026, "Effective May 1 2026" |

**Other Nasdaq documents:**
- `Methodology_Change_Log_NDX.pdf` (2026): entries dated 5/28/2021, 6/24/2024 and 5/1/2026.
- *Nasdaq-100 Index Consultation November 2023*.
- *NDX Consultation February 2026*, plus its *Summary of Responses and Conclusion*.
- *2026 NDX Changes FAQ* and *2026 May NDX Changes FAQ*.

**Invesco/PowerShares QQQ Trust filings on SEC EDGAR** (CIK 1067839):
- 485BPOS prospectuses for every year 2006–2025. Each contains "Initial/Continued Eligibility Criteria" and "Ranking Review".
- 497 supplements: 2014-10-17 (multi-class change), 2024-05, 2026-04-30 (May 2026 changes), and others.

**Press releases and coverage:**
- NASDAQ OMX index changes release, 2012-04-13/14 (Mondo Visione): the seasoning change.
- Special rebalances: 2011 (announced 2011-04-05, effective 2011-05-02) and 2023 (announced 2023-07-07, effective 2023-07-24), from Nasdaq and AP/CNBC coverage.

All downloads are in the session scratchpad (`.../scratchpad/ndx`, `ndx2`, `qqq`), not in the project.

## Year-by-year eligibility table (rules in force at each December reconstitution)

| Recon | Exchange / listing | Security types | Sector test | Foreign issuers | Liquidity | Float | Seasoning (initial inclusion) | Multi-class | Other |
|---|---|---|---|---|---|---|---|---|---|
| 2006 | Exclusively on Nasdaq Global Select or Global Market. Before 2006-07-01 the tier was the National Market. Dual US listings allowed only if held since before 2004-01-01. | Common, ordinary, ADR, tracking. Excluded: CEF, ETF, LP, LLC, SBI, preferred, warrants, rights, units, convertibles. | "Non-financial". ICB already used in QQQ sector reporting. | Allowed. Must have US-listed options or be options-eligible. | ADV ≥ 200,000 shares | none | ≥ 2 years on a recognized market. 1 year if it would rank in the top 25% of the index for 6 prior month-ends. Spin-offs: parent history counts. | One class per issuer | Not in bankruptcy; no pending deal that makes it ineligible; audit opinion not withdrawn |
| 2007–2011 | same (NGS/NGM) | same | same | same | same | none | same | One security per issuer | same |
| 2012–2013 | same | Same, but the May-2012 text omits tracking stocks (treated as editorial; Liberty tracking stocks stayed in) | Explicitly ICB Industry ≠ 8000 (Financials incl. 8600 Real Estate, so REITs are out) | same | same | none | **From 2012-04-23:** 3 full calendar months on NASDAQ/NYSE/NYSE Amex, excluding the listing month | One security per issuer | same |
| 2014 | same | same | same | same | same | none | 3 months | **Multiple classes eligible after close 2014-12-19.** Ranking by issuer (combined market cap). | same |
| 2015–2017 | same; grandfather kept only for initial eligibility in the text | Common, ordinary, ADR, tracking | ICB ≠ 8000 | same | 200k ADV over the previous 3 months | none | 3 months | yes | same |
| 2018–2019 | same | same | same | same | same | none | 3 months on Nasdaq, NYSE or CBOE | yes | Pending-deal test applies only when "highly probable" |
| 2020 | Exclusively NGS/NGM; grandfather dropped (≈, see below) | ≈Nov-2020 edition lists ADR, common, ordinary, tracking, **SBI, LP interests**. ≈Dec-2020: REITs excluded, SBI/LP dropped. | ICB 8000 → ≈Dec-2020 "Financials Industry" | same | 200k ADV, 3 calendar months ending with the October reference month | none | 3 full months on Nasdaq GS/GM/CM, NYSE, NYSE American or Cboe BZX, counted to the reference month inclusive | yes | Audit-opinion criterion dropped (≈) |
| 2021–2023 | same | Common, ordinary, ADR, tracking; REITs out | ICB Financials Industry out; non-REIT Real Estate in | same | same | none | same. Spin-offs of members exempt from 2021-05-28. | yes | — |
| 2024–2025 | same | Common, tracking, ADR incl. NY Registry Shares. Not eligible: REIT, SPAC, when-issued. | same | **Allowed with no options requirement (from 2024-06-24)** | **3-month ADVT ≥ $5M** | **≥ 10%** | 3 full months; listed by the last business day of August for the December recon. SPAC pre-merger history doesn't count. Members exempt. | yes; unlisted classes ignored | — |
| 2026 (from 2026-05-01) | **Primarily listed on a US Nasdaq-affiliated exchange** (Capital Market excluded); "exclusively" dropped | same | same | allowed | $5M ADVT (fast entry: since first trade) | **none** (weight capped at 3 × free-float shares) | 3 months. **Fast Entry** (top 40 of constituents) waives it after 7 trading days. | yes; ranking uses Full Market Cap incl. unlisted shares | — |

**Never a criterion:** a minimum market capitalization. The index is a ranking.

**Domicile:** foreign issuers, direct listings and ADRs have been eligible throughout. A US-only universe is therefore wrong. Until the options test was dropped on 2024-06-24, non-US issuers also needed US listed options or options-eligibility, checked annually at the Ranking Review.

## Dated change list

| Effective | Change | Certainty / source |
|---|---|---|
| 2006-07-01 | National Market tier renamed: eligible tiers become Global Select + Global Market | Exchange tier change; Jan-2007 prospectus |
| ≈2006-02 → 2007-01 | Buffer extended: members ranked 101–125 are also retained if added since the previous review | Bracket: Jan-2006 vs Jan-2007 prospectuses |
| ≈ ≤ 2012-01 | Financials defined explicitly as ICB Industry 8000 (ICB already used by 2005) | First seen Jan-2012 methodology. Earlier wording just said "non-financial". |
| 2012-04-23 | Seasoning: 2 years (1 year for top-25%) → 3 full months on NASDAQ/NYSE/NYSE Amex | Press release 2012-04-13. Widely tied to the Facebook IPO. |
| ≈2012-01 → 2012-05 | Tracking stocks dropped from the type list; back by the Dec-2015 edition | Likely editorial only |
| 2014-12-19 (after close) | Multiple share classes allowed; ranking by issuer | QQQ 497, 2014-10-17 |
| ≈2015-12 | Methodology restructured (issuer-level text); continued-eligibility listing test loses the pre-2004 grandfather | Dec-2015 edition |
| ≈2018-11 (bracket 2018-08-23 → 2018-12-03) | **Top-75 rule**: an eligible non-member ranked ≤ 75 is added | "November 2018" edition. Probably first used at the Dec-2018 recon. |
| ≈2018-11 | Seasoning exchanges: Nasdaq, NYSE, CBOE | same edition |
| ≈2018-12 | Annual cap: top-5 weights sum ≤ 40% → 38.5%; others ≤ 4.5% | "December 2018" edition (weighting only) |
| ≈2020 (bracket 2019-07-02 → 2020-11-11) | New-format methodology: pre-2004 grandfather and audit-opinion test dropped; seasoning counted to the reference month inclusive and Capital Market/NYSE American/Cboe BZX history counts; selection restated as 4 ordered steps; SBI/LP listed as eligible | Wayback captures |
| ≈2020-12 (bracket 2020-11-11 → 2020-12-22) | REITs explicitly excluded; financial test = ICB "Financials" Industry under the new ICB structure, so non-REIT Real Estate companies become eligible; SBI/LP removed | Captures plus PDF creation date; Jan-2021 prospectus |
| 2021-05-28 | Spin-offs of members are added to the index. They are removed if under 0.10% weight after day 2, are seasoning-exempt and count for the 101–125 buffer. | Change log |
| 2023-07-24 | Special rebalance (weights only; 2011-05-02 was the previous one) | Nasdaq press release |
| 2024-06-24 | $5M ADVT replaces 200k shares; 10% min float; foreign options test dropped; SPAC and when-issued excluded; primary-listing ADRs ranked on global market cap; single reference date = last trading day of November; new announce/effective timing; 0.10% removal only if a bigger replacement exists | Change log; Nov-2023 consultation |
| ≈2025-05 (bracket 2025-05-07 → 2025-05-28) | 0.10% rule: removal only if the member is also ranked outside the top 100 at the latest month-end | Wayback digest change. MongoDB was removed on 2025-05-19, per secondary coverage. |
| 2026-05-01 | Fast Entry (top 40); float minimum removed and 3× float weight cap added; Full Market Cap incl. unlisted shares for ranking; "primarily listed on Nasdaq-affiliated exchange"; 0.10% rule ended. Quarterly removal of members ranked outside the top 125 started at the June-22-2026 review. Count can temporarily exceed 100. | Change log, May-2026 FAQ, QQQ 497 2026-04-30 |

## Selection / reconstitution and deletion rules

**Annual Ranking Review / Reconstitution (December):**
- Eligible securities are ranked by market capitalization. Ranking is by issuer from 2014-12-19, combining its eligible classes.
- **2006 → ≈2018:**
  - Members ranked in the top 100 are retained.
  - Members ranked 101–125 are retained if they were in the top 100 at the previous review. From ≈2007, members added since the previous review also qualify.
  - All other members are replaced by the largest eligible non-members.
- **≈Nov 2018 → now:** four ordered steps, stopping at 100 names:
  1. The top 75 are always selected.
  2. Remaining members in the top 100 are selected.
  3. Members ranked 101–125 are selected, in rank order, if they were top-100 at the previous recon or were added since. From 2021-05-28 "added since" explicitly includes replacements and spin-offs.
  4. The remaining slots go to non-members ranked in the top 100, in rank order.
- The buffer was 101–125 in every document read (2006–2026). No 101–150 band was found.

**Intra-year deletions (all years):**
- Removal for: delisting or a move to an ineligible exchange, merger or acquisition, bankruptcy, and reclassification as Financial. From ≈Dec-2020, reorganising as a REIT also triggers removal.
- **0.10% weight rule** (present in the Jan-2006 prospectus, so it predates 2006):
  - A member with adjusted market cap below 0.10% of the index at two consecutive month-ends is removed.
  - Timing: after the close of the 3rd Friday of the following month until ≈2020, then "as soon as practicable".
  - 2024-06-24: only if a larger replacement is available.
  - ≈2025-05: only if the member is also ranked outside the top 100.
  - **Abolished 2026-05-01**, replaced by the quarterly top-125 rank review.

**Replacement:**
- The largest-market-cap eligible non-member at the prior month-end replaces the removed member. Before ≈2020 the text was "meeting the Initial Eligibility Criteria".
- Exceptions:
  - A security removed while another share class of the same issuer stays in the index is not replaced.
  - Since 2021-05-28: spin-off adds are not replaced until after their first recon.
  - Since 2026-05-01: replacement only if the count falls below 100.

**Quarterly reviews (Mar/Jun/Sep), from 2026-05-01:**
- Members ranked outside the top 125 by Full Market Cap are removed, lowest first. Each is replaced only if the count drops below 100.
- Any non-member ranking in the top 40 of constituents is added (Fast Entry).
- IPOs and exchange switches are evaluated on their 7th trading day and added after 15 trading days.

**Weighting (eligibility-irrelevant):**
- Modified market cap. Quarterly trigger: one weight > 24%, or the sum of weights > 4.5% exceeding 48% (then capped to 20% and 40%).
- Annual security-level caps since ≈Dec-2018: 15%/14% per security; top-5 sum 40% → 38.5%; other securities at most 4.4%.
- Special rebalances: 1998, 2011-05-02, 2023-07-24.
- Since 2026: TSO capped at 3× free float.

## Reconstitution calendar

| Period | Ranking (price) reference | Shares reference | Liquidity window | Announcement | Effective |
|---|---|---|---|---|---|
| 2006–2023 | Last trading day of October (explicit in prospectuses from 2010; in the methodology through 2023) | TSO from SEC filings through end of November | ADV over prior 3 months (Aug–Oct) | "Early December" press release, typically evening of the 2nd Friday | After the close of the 3rd Friday of December |
| 2024–2025 | Last trading day of November | same date | Sep–Nov | After the close on the 2nd Friday of December | Open of the first trading day after the 3rd Friday of December |
| 2026– | Last trading day of November | same | Sep–Nov | After the close on the 6th trading day before the effective date | same |

**Seasoning cut-off for the December recon:**
- Pre-2012: listed at least 2 years before the review.
- 2012–2023: first trade on or before the end of July (Aug–Oct are the 3 full months).
- 2024+: on or before the last business day of August.

**Intra-year replacements:** must be seasoned by the end of the month before the event.

`reconstitution_dates(year)` in `rules.py` gives approximate dates (no holiday calendar).

## Notes for modelling

1. **Universe = Nasdaq-listed only, including foreign issuers.**
   - Primary listing on Nasdaq Global Select or Global Market; Capital Market (SmallCap) was never eligible. Before 2006-07-01 the tier was the National Market.
   - NYSE-listed stocks become eligible only by switching listing. Switchers get Fast Entry evaluation from May 2026.
   - Foreign companies (ADRs and direct listings, e.g. ASML, AZN, PDD, ARM, CCEP) are eligible throughout. A US-domiciled-only universe will miss real adds.
   - Until 2024-06-24, check US options availability for foreign issuers.
2. **Financials exclusion via ICB, not GICS.**
   - Use ICB point-in-time: old 8000 until ≈Dec-2020, then the new Financials industry (30).
   - Before ≈Dec-2020 all Real Estate including REITs was excluded (ICB 8600 sat in 8000). After that, non-REIT real estate is eligible and REITs are still excluded.
   - Mapping GICS to ICB is imperfect: payments companies, exchanges and insurance brokers are edge cases. Note that Nasdaq itself (NDAQ) is Financials, so it is excluded.
3. **No minimum market cap; the decision is a ranking.**
   - Model it as rank by market cap among eligible issuers, then apply the buffer: top 75 / top 100 / 101–125 incumbency.
   - Ranking cap is **full (not float-adjusted) market cap** with total shares outstanding. ADRs use depositary shares outstanding, except primary-listing ADRs from 2024-06-24.
   - 2014-12-19 onward: sum all eligible listed classes per issuer. From June 2026 also add unlisted classes.
4. **Incumbency matters.** The buffer depends on last year's rank and whether a name was added mid-year. Keep a membership history; replacements and spin-offs since the last recon are protected in the 101–125 band.
5. **Liquidity flips in 2024**, from 200k shares to $5M ADVT. High-priced stocks were the ones failing the share test, low-priced ones the dollar test. The 10% float test applies only from Dec-2024 to Apr-2026.
6. **Seasoning flips in 2012**, from 2 years to 3 months. Before Apr 2012, recent IPOs (≤ 2 years) cannot be added, or ≤ 1 year if they would rank in the top 25%.
7. **Deletions between recons** are mostly corporate events plus the 0.10% rule. The 0.10% weight is about rank ~100+. Model it as the bottom-weight members at two consecutive month-ends, with the 2024/2025 extra conditions. From June 2026 use the top-125 quarterly rank test.
8. **Discretion exists.** Nasdaq reserves discretion, and pending M&A names are excluded ("highly probable" or "imminent"), so expect some unexplained misses.
9. **Uncertain dates to treat with care.**
   - ≈2007 buffer wording.
   - ≈Nov 2018 top-75 rule.
   - ≈2020 format rewrite: grandfather, audit-opinion and seasoning-exchange changes.
   - ≈Dec 2020 REIT/ICB wording.
   - ≈May 2025 top-100 condition on the 0.10% rule.
   - The Nov-2020 edition's listing of SBI/LP interests as eligible was very likely transient or editorial.
