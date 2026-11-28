# Russell 2000 (IWM): point-in-time eligibility and selection rules, 2006 to Nov 2026

Files:
- `rules.py` uses only the standard library. It provides `rules_as_of(date)`, `check_eligibility(snapshot, date)`, `assign_r2000(companies, rank_day)` (ranking plus banding), `reconstitutions(year)` and `last_reconstitution_before(date)`. Run `python3 -I rules.py` for the smoke tests.
- `breakpoints.csv` lists the realised breakpoints for each reconstitution: rank day, Russell 1000/2000 breakpoint, smallest Russell 2000 company, banded extremes and the smallest Russell 3000E company.

Dates are effective dates. For rules applied at reconstitution, the date is the **rank day** of the first reconstitution that used the rule.
`≈` means the change can only be bracketed between two methodology editions. The bracket is given in each case.

## Sources read

FTSE Russell / Russell Investments, *Russell U.S. Equity Indexes Construction and Methodology*, 15 editions. Most were retrieved from the Wayback Machine:

| Edition | Retrieved from |
|---|---|
| Oct 2006 (doc dated 14 Nov 2005) | russell.com/indexes/PDF/Methodology.pdf @20061214 |
| Feb 2009 | russell.com/indexes/documents/Methodology.pdf @20090424 |
| Jul 2009 | same URL @20100215 |
| Mar 2011 | @20110409 |
| Aug 2012 | @20130124 |
| Dec 2015 | ftse.com/products/downloads/Russell-US-indexes.pdf @20160222 |
| Oct 2017 v2.9 | @20171023 |
| Aug 2018 v3.5 | @20181010 |
| Oct 2019 v4.1 | research.ftserussell.com/products/downloads/Russell-US-indexes.pdf @20191113 |
| Apr 2021 v5.1 | @20210607 |
| Jan 2023 v5.7 | @20230212 |
| Jan 2024 v6.0 | lseg.com/.../ground-rules/russell-us-indexes-construction-and-methodology.pdf @20240406 |
| May 2025 v6.6 | @20250519 |
| Aug 2025 v6.8 | @20260204 |
| Mar 2026 v6.9 | @20260428 |
| Aug 2026 v7.2 | @20260902 |
| **Nov 2026 v7.4 (current)** | downloaded directly from lseg.com |

Other sources:
- **FTSE Russell, *Russell US Equity Index Series: history of Ground Rule updates*** (May 2026). This is a dated changelog covering 1988 to 2026 and is the main source for effective dates.
- FTSE Russell, *Four Decades of Russell US Indexes Reconstitution* (Dec 2023). It gives the breakpoint for every year from 1984 to 2023 (Fig. 4) and a timeline of methodology changes.
- FTSE Russell reconstitution recaps:
  - 2023 final, 2024 final and 2025 final.
  - *December 2026 Russell US Indexes Reconstitution: Summary of preliminary changes* (13 Nov 2026). It also gives the June 2026 figures.
- CME Group articles quoting FTSE Russell data:
  - 2019 and 2020 reconstitution results (archived).
  - 2021 reconstitution results. Its Exhibit 2, "Historical Market Cap Thresholds", gives a FTSE Russell table for 2009 to 2021.
- LSEG press releases:
  - 16 Jan 2025: move to semi-annual reconstitution.
  - Nov 2025: technical notice moving the second reconstitution from November to December.
  - 26 May 2026: IPO fast entry.
  - 1 Sep 2026: December 2026 schedule.
  - 13 Nov 2026: December reconstitution begins.
- Web reports giving rank days for 2017 to 2022 (12 May 2017 confirmed by several sources). The 2018 to 2022 rank days are given in the FTSE Russell / CME recaps.

## Eligibility for the Russell US universe (Russell 3000E), year by year

All criteria are tested on **rank day**, using public information available that day.

| Effective (rank day) | Change | Source / certainty |
|---|---|---|
| ≤2006 | **US-incorporated companies only**, including US territories. Foreign-incorporated stocks such as Carnival, Schlumberger and Tyco are excluded.<br>Must trade on a major US exchange; OTC, bulletin board and pink sheets are ineligible.<br>**Close ≥ $1.00 on 31 May** on the primary exchange. Stocks falling below $1 during the year are not removed until the next reconstitution.<br>**No minimum market cap and no float minimum.**<br>Excluded structures: royalty trusts, LLCs, closed-end funds and LPs. **BDCs are eligible.**<br>Excluded share types: preferred, convertible preferred, redeemable, warrants, rights and trust receipts. ADRs are ineligible.<br>**Berkshire Hathaway is excluded** (special exception). | Oct-2006 edition |
| 2007-05-31 (June 2007 recon) | **Benefit-driven incorporation (BDI) companies become eligible.** The 2009 list of BDI countries: Anguilla, Antigua, Bahamas, Barbados, Belize, Bermuda, BVI, Cayman, Channel Islands, Cook Islands, Faroe Islands, Gibraltar, Isle of Man, Liberia, Marshall Islands, Netherlands Antilles, Panama and Turks & Caicos. A BDI company qualifies if either:<br>(a) its HQ is in the US, or<br>(b) its HQ is in a BDI country and its most-liquid exchange is in the US.<br>A BDI company headquartered elsewhere (for example the UK) is ineligible. | History doc; Feb-2009 edition |
| 2008 Q1 | **SPACs and blank-cheque companies ineligible.** Existing members were grandfathered until the 2008 reconstitution. | History doc; Feb-2009 edition |
| 2008-05-30 | **First float minimum:** large caps with float ≤1% and small caps with float ≤5% are ineligible. | History doc; Feb-2009 edition |
| 2009-05-29 | **$30M minimum total market cap.**<br>**Existing members** below $1 on rank day stay eligible if their **May average close ≥ $1**.<br>If the primary exchange did not trade, the lowest price at or above $1 on another US exchange is allowed. | History doc (June 2009); Feb-2009 edition |
| 2010-05-28 | **New country assignment using home-country indicators (HCIs):**<br>1. If incorporation, HQ and most-liquid exchange (2-year ADDTV) are all in one country, the company is assigned there.<br>2. Otherwise, the primary location of assets is used if it matches one of the HCIs; failing that, the primary location of revenue (2-year average from 2011).<br>3. Failing that, the HQ country, unless the HQ is in a BDI country, in which case the most-liquid exchange decides.<br>Effect: some Bermuda/Swiss-incorporated firms with US operations were added, for example Tyco, ACE and Ingersoll-Rand.<br>**Float rule becomes uniform:** "5% or less" float is ineligible regardless of size.<br>**Berkshire Hathaway becomes eligible** and was added to the Russell 1000 at the 2010 reconstitution. | History doc (June 2010); Mar-2011 edition |
| 2012-05-31 | **UBTI screen.** REITs and publicly traded partnerships that generate unrelated business taxable income (UBTI) and have not blocked it are ineligible. | History doc |
| 2014-05-30 | **BDCs ineligible.** This covers BDCs and any company that must report acquired fund fees and expenses. | History doc; Dec-2015 edition |
| 2015 | Each additional share class is reviewed independently: it needs total market cap > $30M, ADDTV above the global median and float > 5%.<br>Ranking still uses the total market cap of all classes combined. | History doc |
| 2016 | Share classes that do not qualify independently are no longer counted in available shares. | Oct-2017 edition |
| 2017-05-12 (2017 recon) | **Rank day moves** from 31 May to a May date set each spring, to align with FTSE GEIS. Rank days were 12 May 2017, 11 May 2018, 10 May 2019, 8 May 2020, 7 May 2021 and 6 May 2022.<br>The existing-member $1 averaging window becomes the **30 days before rank day**. (Confirmed only between the Dec-2015 and Oct-2017 editions; assumed to start in 2017.)<br>**BATS (later CBOE) and IEX become eligible exchanges** (March 2017 notice). NYSE Arca was already listed in the Dec-2015 edition.<br>**China N-shares are not US** under the China nationality rule from June 2017. Explicit text was added in Feb 2022. | History doc; Four Decades |
| ≈2017-09 | **Minimum voting rights: more than 5% of total votes must be in unrestricted hands.** Votes are aggregated across all equity classes, including unlisted ones.<br>Applies to new constituents from the Sept 2017 review (FTSE notice of 25 Aug 2017). Existing members were grandfathered for 5 years: first until the Sept 2022 review, later extended to the June 2023 reconstitution. | Oct-2017 and Jan-2023 editions; Four Decades. Bracket: Jul–Oct 2017 |
| 2019-05-10 | Float rule changes from "≤5% ineligible" to "**<5% ineligible**", so exactly 5% is now eligible (March 2019 notice). | History doc; Oct-2019 edition |
| ≈2019-10 | Eligible exchanges become CBOE, NYSE, NYSE American, Nasdaq and Arca. IEX is no longer listed. | History doc (Oct 2019). Bracket: Aug-2018 to Oct-2019 editions |
| 2023-04-28 | **Rank day = last business day of April.**<br>Reconstitution moves to the **fourth Friday of June**.<br>Preliminary lists are published on the fifth Friday before reconstitution, which falls in May.<br>**All grandfathered members with <5% voting rights are removed at the June 2023 reconstitution.** | Jan-2023 notice; history doc |
| ≈2023/2024 | Voting-rights wording changes from ">5%" to "**≥5%**". | Bracket: Jan-2023 to Jan-2024 editions |
| 2025 (June recon) | **De-SPACs** are considered only after the longest stated lock-up expires (March 2025 notice). | History doc; current Rule 4.3.4 |
| 2025-09 | Australian CDI rule: CDI shares are treated as restricted when they make up ≥40% of float for new additions, or ≥50% for existing members. | History doc |
| 2026-04-30 | **Semi-annual reconstitution** (see below). | 16 Jan 2025 announcement |
| 2026-05-26 | **IPO fast entry**, covering IPOs above the market-adjusted Russell Top 500 breakpoint.<br>Fast-entry IPOs may have <5% float or voting rights if lock-up expiries will lift them above 5% within 12 months.<br>These IPOs always go to the Russell 1000, so they **never affect the Russell 2000** directly. | 26 May 2026 notice |
| ≈2026-10 | **Texas Stock Exchange (TXSE)** becomes an eligible exchange once primary listings start (October 2026).<br>**Tokenized shares** are explicitly excluded. | Aug-2026 edition. Bracket: Mar-2026 to Aug-2026 editions |

Rules that applied for the whole period:
- **Excluded share types:** preferred, convertible preferred, redeemable shares, participating preferred, warrants, rights, depositary receipts (ADRs/GDRs), instalment receipts and trust receipts.
- **Excluded structures:** royalty trusts, US LLCs, closed-end funds, LPs, and (from the dates above) SPACs and BDCs. ETFs and mutual funds are explicitly excluded in the Dec-2015 and later editions; earlier editions did not mention them.
- **Exchanges:** OTC, bulletin board, pink sheets and FINRA ADF quotes are never eligible.
- **Deadline:** the stock must be listed on rank day, and supporting documents must be available that day.
- **Multiple share classes:** for **ranking**, all common classes (including unlisted ones) and non-restricted exchangeable shares are combined and valued at the pricing vehicle's price. Tracking stocks are ranked separately.
- **Pricing vehicle:**
  - Before 2010: a matrix of volume, price and float.
  - From June 2010: the class with the highest 2-year volume. If volumes are within 20% of each other, the class with more available shares is used.
- **Holding companies whose only asset is LLC or LP units**, such as Up-C structures, are valued at 100% of the units (from June 2009).

Points of ambiguity:
- The rules exclude "limited partnerships", yet the UBTI rule screens publicly traded partnerships (PTPs), and a Dec 2022 note calls PTPs an eligible structure. In practice, treat **MLPs/LPs as ineligible** and corporate-taxed PTPs as eligible case by case.
- `check_eligibility` uses an approximation of the nationality algorithm. If you have FTSE Russell's actual country assignment, pass it as `country_assignment="US"`.

## Selection and banding

- **Ranking:** on rank day, all eligible companies are ranked by **total** market cap: total shares outstanding (all classes) × primary-exchange close. Float is used only for weighting, not for ranking.
- **Index tiers:**
  - Russell 3000E: the top 4,000, or every eligible company if there are fewer.
  - Russell 3000: ranks 1–3,000.
  - Russell 1000: ranks 1–1,000.
  - **Russell 2000: ranks 1,001–3,000.**
- **Banding:**
  - **Before June 2007 there was no banding.** Breakpoints were hard cutoffs.
  - **From June 2007**, existing Russell 3000 members (R1000 or R2000) whose cumulative market-cap percentile falls within **±2.5 percentage points** of the percentile of company #1,000 stay in their current index. This is a 5% band in total. It has not changed since; the 2025 and 2026 recaps still describe the ±2.5% band.
  - New entrants and Russell Microcap (ex-R2000) members get no banding.
  - **There is no band at #3,000.** The bottom of the Russell 2000 is a strict rank-3,000 cutoff by total market cap among eligible companies.
  - The Microcap index is banded at #2,000, but that does not affect Russell 2000 membership.
- **Index count:** the Russell 2000 count at reconstitution is close to, but not exactly, 2,000. Banding moves names across the #1,000 line, and corporate actions between rank day and lock-down trigger re-ranking.
- **Market-adjusted breakpoints:** between reconstitutions, breakpoints are rolled forward using Russell 3000E returns. They are used to assign IPOs and spin-offs.

### Realised breakpoints (`breakpoints.csv`)

Values are as of rank day. Sources round to $0.1B or $0.1M.

| Recon | Rank day | R1000/R2000 breakpoint | Smallest R2000 | Largest R2000 (banded) | Smallest R1000 (banded) |
|---|---|---|---|---|---|
| 2006 | 31 May 2006 | $2.0B | n/a | n/a | n/a |
| 2007 | 31 May 2007 | $2.5B | n/a | n/a | n/a |
| 2008 | 30 May 2008 | $2.0B | n/a | n/a | n/a |
| 2009 | 29 May 2009 | $1.2B | $78.3M | $1.7B | $829.2M |
| 2010 | 28 May 2010 | $1.7B | $111.9M | $2.3B | $1.3B |
| 2011 | 31 May 2011 | $2.2B | $130.3M | $3.0B | $1.6B |
| 2012 | 31 May 2012 | $2.0B | $100.7M | $2.6B | $1.4B |
| 2013 | 31 May 2013 | $2.6B | $128.9M | $3.3B | $1.8B |
| 2014 | 30 May 2014 | $3.1B | $168.7M | $4.1B | $2.2B |
| 2015 | 29 May 2015 | $3.4B | $176.7M | $4.3B | $2.4B |
| 2016 | 31 May 2016 | $2.9B | $132.9M | $3.9B | $2.0B |
| 2017 | 12 May 2017 | $3.4B | $143.6M | $4.4B | $2.4B |
| 2018 | 11 May 2018 | $3.7B | $159.2M | $5.0B | $2.5B |
| 2019 | 10 May 2019 | $3.6B | $152.3M | $5.0B | $2.4B |
| 2020 | 8 May 2020 | $3.0B | $94.8M | $4.4B | $1.8B |
| 2021 | 7 May 2021 | $5.2B | $257.1M | $7.3B | $3.6B |
| 2022 | 6 May 2022 | $4.6B | $240.1M | $6.4B | $2.9B |
| 2023 | 28 Apr 2023 | $4.2B | $159.5M | $6.0B | $2.4B |
| 2024 | 30 Apr 2024 | $4.6B | $150.4M | $7.1B | $2.4B |
| 2025 | 30 Apr 2025 | $4.6B | $119.4M | $7.4B | $2.0B |
| Jun 2026 | 30 Apr 2026 | $5.7B | $146.4M | $9.6B | $2.7B |
| Dec 2026 (prelim) | 30 Oct 2026 | $5.8B | $144.0M | $9.8B | $2.5B |

Notes on the table:
- **Smallest Russell 2000 company, 2006–2008:** not found. The 2021 CME/FTSE note says the 2021 threshold of $257M was "the highest since 2007", which implies the 2007 value was higher than $257M. The 2020 note says 2009 was the last year below $100M.
- **Smallest Russell 3000E company:** $30.0–30.3M in 2022–2026. That is the $30M floor, so **fewer than 4,000 companies were eligible** and the whole eligible universe was in the 3000E.

## Reconstitution calendar

| Years | Rank day | Preliminary lists | Effective (after close) |
|---|---|---|---|
| 2006 | 31 May | ≈ mid-June (not verified) | last Friday of June: 30 Jun 2006 |
| 2007–2012 | last trading day of May (31 May, or the prior trading day) | ≈ mid-June | last Friday of June, or the prior Friday if it falls on the 28th–30th: 22 Jun 2007, 27 Jun 2008, 26 Jun 2009, 25 Jun 2010, 24 Jun 2011, 22 Jun 2012 |
| 2013–2016 | last trading day of May | ≈ mid-June | same rule, but only for the 29th/30th: 28 Jun 2013, 27 Jun 2014, 26 Jun 2015, 24 Jun 2016 |
| 2017–2022 | a Friday in May: 12 May 2017, 11 May 2018, 10 May 2019, 8 May 2020, 7 May 2021, 6 May 2022 | in June (e.g. 9 Jun 2017, 8 Jun 2018, 7 Jun 2019); 2020 ≈ late May (not verified) | 23 Jun 2017, 22 Jun 2018, 28 Jun 2019, 26 Jun 2020, 25 Jun 2021, 24 Jun 2022 |
| 2023–2025 | last business day of April: 28 Apr 2023, 30 Apr 2024, 30 Apr 2025 | fifth Friday before reconstitution: 19 May 2023, 24 May 2024, 23 May 2025 | fourth Friday of June: 23 Jun 2023, 28 Jun 2024, 27 Jun 2025 |
| **2026 onwards (semi-annual)** | **June:** last business day of April (30 Apr 2026)<br>**December:** last business day of October (30 Oct 2026) | June: fifth Friday before, then a 2-week query period and 3-week lock-down (22 May 2026)<br>December: **fourth Friday before**, then a 2-week query period and 2-week lock-down (13 Nov 2026) | **4th Friday of June** (26 Jun 2026)<br>**2nd Friday of December** (**11 Dec 2026**, the first December reconstitution in more than 30 years) |

History of the semi-annual switch:
- 16 Jan 2025: announced, with a November second reconstitution.
- November 2025: a parallel run was carried out, using a 30 Sep rank date.
- Nov 2025 notice: the second reconstitution moved to the second Friday of December, keeping the October cut-off.

How the **December reconstitution** differs from June (Appendix E of the current methodology):
- **The same as June:** a full re-rank by total market cap, membership moves (including into and out of the Russell 2000), new adds, country re-assignment and the UBTI screen.
- **Free float:** updated only with the 3% buffer (1% for float ≤15%).
- **Shares outstanding:** carry a 1% buffer in the data files.
- **Voting rights:** **not re-researched for existing members**; only potential new adds are reviewed.
- **Style:** recomputed only for new adds and for members that change index.

## IPO additions (between reconstitutions)

An IPO is added only if all of the following hold:
- It meets every eligibility rule.
- It closes ≥ $1 on the last day of the eligibility window.
- On the IPO rank date, its total market cap is **larger than the market-adjusted smallest Russell 3000E company** from the latest reconstitution. The text says "latest June reconstitution".
- Its index (R1000 or R2000) follows the market-adjusted breakpoints.

| Period | IPO window, rank date and addition date |
|---|---|
| Sep 2004–early 2017 | IPOs priced 1 Jun–31 Aug, 1 Sep–30 Nov and 1 Dec–end Feb. Rank dates 31 Aug, 30 Nov and end Feb. Added 30 Sep, the 3rd Friday of Dec and 31 Mar. IPOs priced Mar–May wait for the June reconstitution. A stock that previously traded publicly, even OTC or abroad, does not count as an IPO. |
| Q3 2017–mid-2023 | Added after the close on the **3rd Friday of Sep, Dec and Mar**. The rank date was the 3rd Wednesday of the month before (from the Aug 2019 calendar: 5 weeks before). |
| From June 2023 | IPO rank date = **last business day of Jan, Apr, Jul and Oct**; announced 4 weeks before.<br>Added on the **3rd Friday of Mar, Sep and Dec** (Dec moved into the reconstitution from 2026). April-window IPOs join at the June reconstitution.<br>Variable, best-efforts and direct-listing IPOs need a post-IPO disclosure of the shareholder structure (from 2018). |
| From 2026 | March and September additions on the 3rd Friday. June and December additions are made with the semi-annual reconstitutions. Fast entry applies only to Top-500-sized IPOs. |

## Deletions between reconstitutions

- **No replacement rule:** a member that leaves for any reason (merger, acquisition, delisting, bankruptcy-driven delisting, reincorporation abroad) **is not replaced**. The Russell 2000 shrinks between reconstitutions and was typically ≈1,950–1,990 (not verified) before the next June reconstitution.
- **Mergers:**
  - Between members: the target is removed and the acquirer's shares are adjusted.
  - Member acquired by a non-member: the target is deleted.
- **Delisting to OTC or pink sheets:** the stock is removed.
- **Price or size falls:** a member that falls below $1 or $30M during the year is **not** removed until the next reconstitution.
- **Bankruptcy:** a company emerging from bankruptcy is reconsidered at the next reconstitution (no 12-month exclusion).
- **Spin-offs from members** are added at the time of the spin, into the index implied by their size.
- **Corporate actions between rank day and lock-down** cause the affected companies to be re-ranked. Non-members found ineligible on rank day are not re-evaluated.

## Notes for modelling

1. **The process is mechanical.** Unlike S&P's committee, Russell 2000 membership is almost fully determined by (a) the eligibility screen on rank day and (b) the rank by **total** market cap. You can reproduce it to within a few names. The main sources of error are FTSE Russell's float and voting-rights research, nationality assignment, and corporate actions between rank day and lock-down.
2. **The universe is essentially all US-listed common stocks above $30M** that pass the price, float, voting and structure screens.
   - From about 2022 the $30M floor is binding (smallest Russell 3000E company about $30M). So ranks 1–3,000 are all inside the eligible set, and the Russell 2000 bottom cutoff is the market cap of eligible company #3,000, about $95–260M (see the CSV).
   - **Additions at the bottom** are names whose total market cap rises above the rank-3,000 cutoff. **Deletions at the bottom** are names that fall below it; there is no buffer at 3,000.
   - **At the top**, moves to the Russell 1000 need the cumulative-percentile band to be crossed (since 2007). Use `assign_r2000`.
3. **Rank on total market cap, not float market cap.** This includes unlisted share classes (for example Up-C units and class B shares). Float matters only for the 5% minimum and for weights.
4. **Point-in-time traps:**
   - Rank day moved from end-May (≤2016), to early/mid-May (2017–2022), to end-April (2023+). From 2026 there is also an end-October rank day.
   - Use the **rank-day** price. There was no $30M floor before 2009 and no float minimum before 2008.
   - BDCs were eligible until 2014 and SPACs until 2008. BDI and foreign-incorporated US companies were excluded before 2007/2010.
   - Low-voting-rights dual-class names: new adds were blocked from about Sept 2017, and grandfathered names were removed in June 2023 (e.g. Snap-like structures).
5. **2026 doubles the event count.** Train with a recon id (`June`/`December`) rather than one event per year. December uses buffered float and leaves existing members' voting rights unreviewed.
6. **Leakage caution:** breakpoints in the CSV are realised outcomes on rank day. As features for predicting membership they are fine only if computed from your own rank-day data. Do not use the published value before its publication date (the recap is published around the preliminary-list date).
