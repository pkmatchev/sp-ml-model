# VanEck GDX / GDXJ / SMH / OIH: underlying-index eligibility and selection rules (2006 to Nov 2026)

Compiled 2026-11-17. Every rule below is taken from a primary document listed under **Sources**.
`≈` marks a date that is bracketed (known only to lie between two documents) or inferred from the
effective-date conventions. Nothing marked `≈` should be treated as exact.

Machine-readable version: [`rules.py`](rules.py) (`rules_as_of`, `check_eligibility`, `review_calendar`,
`select_constituents`). Run `python3 rules.py` for the smoke test.

---

## 1. Fund and index lineage (verified)

| ETF | Period (index in force) | Underlying index | Index owner / administrator |
|---|---|---|---|
| **GDX** | 2006-05-16 (launch) to 2013-09-20 close | **Amex Gold Miners Index (GDM)**, renamed **NYSE Arca Gold Miners Index** ≈2008-2009 after NYSE Euronext bought the Amex. The name changes between the Apr-2008 and Apr-2009/2010 prospectuses. | American Stock Exchange, then NYSE Euronext |
| GDX | 2013-09-23 open to 2025-09-19 close | **NYSE Arca Gold Miners Index, "enhanced" methodology**: global listings, US$750M floor | NYSE Euronext, then NYSE, then **ICE Data Indices** (≈2017-2018) |
| GDX | after the close of 2025-09-19 (first day 2025-09-22) onward | **MarketVector Global Gold Miners Index (MVGDX)**. Launched 2025-06-03, backfilled to 2006-04-30. | MarketVector Indexes GmbH, calculated by Solactive |
| **GDXJ** | 2009-11-10 (launch) onward | **Market Vectors Junior Gold Miners Index** (launched 2009-08-31). Renamed **Market Vectors Global Junior Gold Miners Index** on 2013-01-23 (name only). Later branded **MVIS Global Junior Gold Miners Index (MVGDXJ)**. | 4asset-management GmbH, calculated by Structured Solutions; then **MVIS (Market Vectors Index Solutions)** from 2011-11-30; renamed MarketVector Indexes ≈2022 |
| **SMH** | ≈May 2000 to 2011-12-20 | **Semiconductor HOLDRS Trust** (Merrill Lynch) | No index |
| SMH | 2011-12-20 (VanEck ETF commenced) onward | **Market Vectors US Listed Semiconductor 25 Index**, later **MVIS US Listed Semiconductor 25 Index (MVSMH)** | MVIS, then MarketVector |
| **OIH** | ≈Feb 2001 to 2011-12-20 | **Oil Service HOLDRS Trust** (Merrill Lynch) | No index |
| OIH | 2011-12-20 onward | **Market Vectors US Listed Oil Services 25 Index**, later **MVIS US Listed Oil Services 25 Index (MVOIH)** | MVIS, then MarketVector |

Corrections to the brief's starting assumptions:
* **GDX did not switch to an MVIS index in Dec 2013.** It tracked NYSE Arca GDM until **2025-09-19**. What happened in 2013 was a GDM methodology overhaul, effective at the open on **2013-09-23**: non-US listings became eligible and the market-cap floor rose to $750M. The switch to MarketVector (MVGDX) was approved by the Trust board on 2025-06-03 (497 supplement, 2025-06-04) and took effect after the close of 2025-09-19.
* **GDXJ never had "Canadian holding limits" in its index rules.** The 2017 change came from fund-level regulatory ownership thresholds (press coverage, Apr-Jun 2017). The rule change itself widened the selection band from 80-98% to **60-98%** of cumulative full market cap, effective with the June 2017 review (prospectus: "Effective June 17, 2017").
* The brief's "22.5% cap for SMH" was **not found** in any document. The documented scheme is 20% / 4.5% with a 50% aggregate (section 5).

**HOLDRS era (SMH and OIH before 2011-12-20).** HOLDRS were grantor trusts holding a **fixed basket** of shares set at issuance. There was no index, no eligibility screen, no periodic review and no additions; the basket changed only through corporate actions (mergers, spin-offs, delistings). Holders could exchange their HOLDRS one-for-one into the new Market Vectors ETFs under an exchange offer due to expire on 2011-12-20, and the ETFs kept the SMH and OIH tickers. For a selection model, the eligibility history of SMH and OIH starts on **2011-12-20**. The HOLDRS inception dates (≈2000/2001) were not verified from primary documents.

---

## 2. GDX

### 2a. Amex / NYSE Arca Gold Miners Index (GDM), version 1: 2006-05-16 to 2013-09-20

Source: VanEck (Market Vectors) prospectuses, Oct 2006 to Apr 2013. Text was unchanged except that the 2006 wording "gold and silver" became "gold" in 2008.

| Item | Rule |
|---|---|
| Universe | Common stocks **or ADRs** listed on the **NYSE, Amex/NYSE Arca or NASDAQ** (US listings only) |
| Industry | "Publicly traded companies involved primarily in the mining for gold" (2006: "gold and silver"). No numeric revenue threshold was disclosed. |
| Size | Market cap **> US$100M** |
| Liquidity | Average daily volume **≥ 50,000 shares over the past 6 months** |
| Count | No target count; all qualifying companies are included (29-44 names over 2006-2013) |
| Buffers | None disclosed |
| Weighting | Modified market cap. Single stock ≤ 20%. Stocks weighing > 4.5% may total ≤ 50%. Large/small split at 5%. |
| Review | **Quarterly**. Changes effective after the close of the **3rd Friday of Mar/Jun/Sep/Dec**. The Exchange may add or delete names at its discretion. |

### 2b. NYSE Arca GDM "enhanced", version 2: 2013-09-23 to 2025-09-19

Sources: 497 supplement dated 2013-09-23, which replaced the index section; prospectuses 2014-2025 (unchanged); ICE/NYSE Euronext press release of 2013-09-16 (effective "Monday, September 23, 2013, before the market open").

| Item | Rule |
|---|---|
| Universe | Common stocks, **ADRs and GDRs** "listed for trading and electronically quoted on a **major stock market accessible by foreign investors**". The universe is **global**: Toronto, ASX, JSE, London and others. For foreign issuers the press release says US cross-listings, ADRs and GDRs are prioritised. |
| Industry | Companies involved primarily in **gold and silver** mining. Companies "more significantly exposed to silver" are capped at **20% in aggregate** at each rebalance. No numeric revenue threshold was disclosed. |
| Size, new names | Market cap **> US$750M** (full, not float-adjusted) |
| Liquidity, new names | 3-month ADV **≥ 50,000 shares** and 3-month average daily value traded (ADVT) **≥ US$1M** |
| Deletion buffer | Removed if market cap **< US$450M**, or if 3-month ADV < 30,000 shares **and** 3-month ADVT < US$600k. The 2013 supplement words the second test as "or ... or"; 2014 and later prospectuses use "or ... and". `rules.py` uses the later reading. |
| Count | No target; all qualifiers are included (35-50 names over 2013-2018) |
| Weighting | Single stock ≤ 20%. Large group (starting weight ≥ 5%) = 45%, small group = 55%. Stocks weighing > 4.5% total ≤ 45%. Capping uses the close of the **2nd Friday** of the rebalance month. |
| Review | Quarterly. Changes effective after the close of the 3rd Friday of Mar/Jun/Sep/Dec, i.e. at the open of the next trading day (wording used from 2019). The selection cut-off date was not disclosed. |

### 2c. MarketVector Global Gold Miners Index (MVGDX): GDX from 2025-09-22

Sources: MVGDX Index Guide v1.00 (06.2025, Wayback) and v1.03 (09.2026, current); 497 supplements of 2025-06-04 and 2026-11-09.

| Item | Rule |
|---|---|
| Universe | Global. Excluded listing countries: Bahrain, China domestic, India, Kuwait, Oman, Qatar, Russia, Saudi Arabia, UAE, Vietnam, plus Luxembourg (added in v1.03). Excluded segments (v1.03): Paris Euronext Auction, Hamburg, Berlin, Oslo Euronext Growth, LSE AIM/AIMI/ASQ*/ASX*/SFM*/SSQ3/SSX3/SSX4/EQS. Limited partnerships are excluded. |
| Pricing source | US listing first, then the LSE International Order Book, then the home market, then the most liquid foreign market. One share class per company: the largest by free-float cap; a non-selected class replaces it if it is ≥ 25% larger. |
| Industry | **≥ 50%** of revenues from gold and/or silver **mining, royalties or streaming**, **or** ≥ 50% of mineral resources in gold/silver. **Current constituents need only 25%.** |
| Size and liquidity, new names | Free float ≥ 10%. Full market cap **> US$150M**. 3-month ADVT ≥ **US$1M** at the current **and** the previous two quarters. ≥ **250k shares traded per month** over the last 6 months at the current and the previous two quarters. |
| Size and liquidity, current members | Free float ≥ 5%. Full market cap > **US$75M**. 3-month ADVT ≥ US$0.2M in at least 2 of the last 3 quarters. **And either** 3-month ADVT ≥ US$0.6M in one of the last 3 quarters, **or** ≥ 200k shares per month over 6 months in one of the last 3 quarters. |
| IPOs, spin-offs, de-SPACs | Fast-track entry if trading since the last trading day of the month two months before the review month. Requires > $150M, ≥ 10% free float, ADVT ≥ $1M, ≥ 250k shares/month. |
| Selection | Target **90% coverage** of eligible free-float cap, **minimum 25** names. Sort by free-float cap. The top **85%** qualify. Current members between **85% and 98%** also qualify. If coverage is still below 90% or fewer than 25 names are selected, add the largest remaining names. |
| Weighting | Large group: names with > 50% gold exposure weighing > 4.5%; at least the top 5, at most top 10 (v1.00) or top **9** (v1.03). Large group capped at **45%** in total, each name 5-20%. Small group: each name ≤ 4.5%. Names with < 50% gold exposure ≤ 20% in total. |
| Review | **Quarterly reconstitution** until the Nov-2026 cut-off. Selection cut-off: **last business day of Feb/May/Aug/Nov**. Weights from the Wednesday before the 2nd Friday. Announced on the 2nd Friday. Implemented at the close of the **3rd Friday** of Mar/Jun/Sep/Dec, effective the next dissemination day. **From the December 2026 review** (497 of 2026-11-09) the index is **reconstituted semi-annually in March and September** and rebalanced quarterly. |
| Corporate events | A deleted name is replaced (by the top-ranked non-member on the last selection list, at the same weight) **only if the count would drop below 20**. Otherwise its weight is redistributed. |

---

## 3. GDXJ: Market Vectors / MVIS Global Junior Gold Miners Index (MVGDXJ)

Sources: prospectuses 2009-11 to 2026-04; supplements 2011-11-29, 2013-01-23 and 2025-06-04; MarketVector Global Equity Index Guide v6.59 (03.2024); MVGDXJ guide (07.2024, Wayback) and v1.05 (09.2026); MarketVector notice on the MVGDXJ rule change.

| Period (effective) | Industry eligibility | Size and liquidity | "Junior" definition / selection | Review |
|---|---|---|---|---|
| **2009-11-10 to ≈2012** (4asset; MVIS from 2011-11-30) | (i) ≥ 50% of revenues from gold/silver mining, **or** (ii) property with potential to produce ≥ 50% of revenue from gold/silver when developed, **or** (iii) primarily invests in gold/silver. Global: "leading stock exchange", common stock or DRs. | New: market cap **> $150M**. Deleted if < **$75M** on a rebalancing date. 3-month ADVT **≥ $1M**. **≥ 250,000 shares traded each month** for 6 months. | Described only as "small- and medium-capitalization". No size band disclosed (≈ unknown). | **Quarterly** reconstitution at the close of the 3rd Friday of Mar/Jun/Sep/Dec. IPOs eligible after > 10 trading days. Additions and deletions announced the Wednesday (later Friday) before. |
| **≈2012-05 to 2017-06-16** (text first seen in the Apr-2013 prospectus) | ≥ 50% revenues from gold/silver mining (or, in certain cases, revenues related to it), **or** mining projects with ≥ 50% potential. From the **2016 prospectus**: mining/**royalties/streaming**, or ≥ 50% of assets. | As above; market cap measured at the **end of the month before the rebalancing month**. | **Target coverage 100% of the investable small-cap universe, ≥ 25 companies.** Per the 2017 prospectus, the band then in force was companies between **80% and 98%** of cumulative full market cap (current members 75-80% or 98-99%). Prospectus wording was "small- and medium-cap" (2013), "micro- and small-cap" (2014-2016), then "small-cap" (2017+). | Quarterly. IPO seasoning: 30 trading days. |
| **2017-06-17 onward** (June 2017 review) | Same, with royalties/streaming | Same | Band widened to **60-98%** of cumulative **full** market cap (companies, all lines grouped). The top 60% is excluded. **Current members ranked 55-60% or 98-99% are kept.** If fewer than 25 companies, the Index Owner adds names. | Quarterly |
| 2019-08-23 | — | Argentina listings no longer ineligible | — | — |
| 2022-08-31 | — | Market cap for junior selection taken from the **most liquid listing excluding DRs** | — | — |
| **June 2023 onward** (guide change 2023-04-18) | **25% threshold for current members** (documented in the Mar-2024 guide; start date ≈, not later than Mar 2024) | Standard MarketVector investability (same as the MVGDX table; documented Mar 2024; start ≈) | Same 60/98 band | **Reconstitution semi-annual (Mar/Sep)**, rebalance quarterly. Cut-off: last business day of Feb/Aug. Weighting: top 5 fixed at **7 / 6.5 / 6 / 5.5 / 5%**, others ≤ 4.5%, silver ≤ 4.5% each and ≤ 20% in total. |
| **≈2025-06-20 onward** (guide v1.02, 2025-05-30) | ≥ 50% (25% for current) of revenues from gold/silver mining, royalties or streaming, **or** ≥ 50% of **mineral resources** in gold/silver. The "development project potential" route is replaced. | Universe floor: full market cap > **$50M**. Exchange-segment exclusions added. | Same | The silver cap is replaced: names with **< 50% gold exposure** are each ≤ 4.5% and ≤ 20% in total. |

Deletions between reviews: a name is replaced only if the count would fall below 20; otherwise there is no replacement (2024 and 2026 guides).
The quarterly rebalances (Jun/Dec) after 2023 change only weights, never membership.

---

## 4. SMH and OIH: MVIS US Listed Semiconductor 25 / Oil Services 25 (MVSMH, MVOIH)

The two indexes share identical mechanics; only the industry definition differs.
Sources: prospectuses (SMH: Sept fiscal year, January filings 2011-10 to 2026-01; OIH: Dec fiscal year, April filings 2012-2026); Global Equity Index Guide v6.59 (03.2024); MVSMH guide (07.2024); MVSMH and MVOIH guides v1.04 (09.2026).

| Item | 2011-12-20 to ≈2014 | ≈2015 to 2018 | Documented by Mar 2024 / current (v1.04, 2026) |
|---|---|---|---|
| Universe | Common stocks and **depositary receipts of US exchange-listed companies**. Foreign issuers with US listings and ADRs (e.g. TSM, ASML, NXPI; SLB) are allowed. Shares must be "reported securities" on a US exchange. | same | Must be listed on a **US exchange**; US pricing source only. Limited partnerships excluded. |
| Industry, SMH | Derive "most" (2011) / **≥ 50%** (2013) of revenues from semiconductors, including **semiconductor equipment** | ≥ 50% of revenues (or, in some cases, ≥ 50% of assets; 2015-2016 wording) | ≥ 50% of revenues; **25% for current members** |
| Industry, OIH | "Most" / ≥ 50% of revenues from **oil services**: oil equipment, oil services, oil drilling | "Oil services to the **upstream** oil sector"; ≥ 50% of revenues or assets (2016) | ≥ 50%, **25% for current members** (upstream oil equipment, services, drilling) |
| Size | New: market cap > **$150M** (measured at end of month before rebalance from 2015/16). Deleted if < **$75M**. | same | New: full market cap > $150M, free float ≥ 10%. Current: > $75M, free float ≥ 5%. |
| Liquidity | 3-month ADVT ≥ **$1M**. **≥ 250k shares traded each month** for 6 months. | same | New: ADVT ≥ $1M and ≥ 250k shares/month at the current **and** previous 2 reviews. Current: ADVT ≥ $0.2M in 2 of 3 reviews, **and** ADVT ≥ $0.6M or ≥ 200k shares/month in 1 of 3 reviews. |
| Selection | Take the **largest 50** by full market cap, then the "top 25 by free-float market cap and 3-month ADVT" | same | Rank the top 50 by free-float cap (1 = largest) **plus** rank by 3-month ADVT. Sort by the sum, ties broken by size. **Buffer: ranks 1-10 always in; the other 15 slots go to current members ranked 11-40, then the best remaining.** Exactly 25 names (minimum 25). |
| Weighting | Cap-weighted, modified to meet RIC diversification rules (no numbers disclosed) | same | **4.5% / 20% / 50%**: large group (> 4.5%; at least top 5, at most top 10) capped at **50%** in total, each name 5-20%; small group each ≤ 4.5%. From **2025-05-30** (v1.01) only names with > 50% exposure can be in the large group, and names with < 50% exposure are ≤ 20% in total. |
| Review | **Semi-annual reconstitution** at the close of the **3rd Friday of March and September**. Quarterly share-weight rebalance (Mar/Jun/Sep/Dec). IPOs after 30 trading days. | IPO: trading since the last trading day of the month before the snapshot (end of Feb/Aug) | Cut-off: last business day of **Feb/Aug**. Weights from the Wednesday before the 2nd Friday. Effective after the close of the 3rd Friday. |
| Between reviews | Not disclosed | Not disclosed | 2018-11-30: "Removal of replacement rule for US listed indexes". Current guide: a deletion is replaced only if the count would drop below 20; otherwise the weight is redistributed, so the count can fall below 25 between reviews. |

When the 10/40 buffer and the two-quarter liquidity history started is **not documented** before the Mar-2024 guide (≈). The 2011-2014 prospectus language ("top 25 by free-float market cap and ADVT") is consistent with the same rank-sum method.

---

## 5. Review calendar summary

| Index | Reconstitution (membership) | Rebalance (weights) | Selection cut-off | Effective |
|---|---|---|---|---|
| GDM v1/v2 (GDX to 2025-09) | Quarterly: Mar/Jun/Sep/Dec | Quarterly; capping data from close of 2nd Friday | Not disclosed (≈ early in the review month) | After close of 3rd Friday, i.e. next trading day |
| MVGDX (GDX from 2025-09-22) | Quarterly until the Sep-2026 review; **semi-annual Mar/Sep from the Dec-2026 review** | Quarterly | Last business day of Feb/May/Aug/Nov (Feb/Aug once semi-annual) | After close of 3rd Friday |
| MVGDXJ | Quarterly to Mar 2023; **Mar/Sep from June 2023** | Quarterly | Last business day of the month before the review month (Feb/Aug) | After close of 3rd Friday |
| MVSMH / MVOIH | Semi-annual Mar/Sep (since 2011) | Quarterly | Last business day of Feb/Aug | After close of 3rd Friday |

If the 3rd Friday is a holiday, the review takes place on the last business day before it (MarketVector guides).

Rule look-up convention (`rules.py`): rules are keyed to the **effective date** of a review (the first trading day after the 3rd Friday). This means:
* The **Sep-2013** GDX review uses GDM v2.
* The **Sep-2025** GDX review uses MVGDX: GDX switched after the close of 2025-09-19, taking the MVGDX Sep-2025 composition (cut-off 2025-08-29).
* The **Jun-2023** GDXJ review and the **Dec-2026** MVGDX review are treated as **rebalance-only** (≈). The source wording is "effective June 2023 / effective with the December 2026 review ... reconstituted in March and September".

---

## 6. Notes for modelling

1. **Universe coverage.** GDM v2 (2013-09 to 2025-09), MVGDX and MVGDXJ are **global**. Many constituents have their primary listing on the **TSX/TSXV, ASX, JSE or LSE** and some have no US line at all (e.g. Northern Star, Evolution, many Canadian juniors). A US-only universe **is insufficient** for GDX after Sept 2013 and for GDXJ at any time. Only GDM v1 (2006-05 to 2013-09) and SMH/OIH are US-listed only. US-listed ADRs and foreign ordinary shares listed in the US (TSM, ASML, ARM, STM, NXPI; SLB, TS, etc.) **are allowed** in SMH and OIH.
2. **Revenue-based eligibility needs segment data.** You need the share of revenue from gold/silver mining, royalties or streaming; the share of mineral resources in gold/silver (from 2025); the share of revenue from semiconductors or semiconductor equipment; and the share from upstream oil services, equipment and drilling. Apply the **25% retention threshold** to current members. GDM never published a numeric threshold, so treat it as "primarily gold/silver mining", for example with the same 50% proxy, and mark it as an assumption.
3. **Membership state is required.** Every MVIS/MarketVector rule has new-member and current-member thresholds (market cap $150M vs $75M, free float 10% vs 5%, liquidity buffers, 25% revenue, GDXJ 55-60%/98-99% and MVGDX 85-98% coverage buffers, SMH/OIH 11-40 rank buffer). Simulate reviews **sequentially**, starting from the actual composition at the start date. GDM v2 also has its own deletion floor ($450M).
4. **Liquidity history.** From at least 2024, new names must pass the ADVT and shares tests at the current **and** previous two quarterly snapshots. Store quarterly liquidity snapshots even for the semi-annual indexes.
5. **Market cap definitions.** Eligibility and the GDXJ band use **full** market cap. GDXJ uses the most liquid listing excluding DRs (from 2022-08). Ranking for MVGDX coverage and SMH/OIH uses **free-float** cap. GDM used full market cap (press release: "not free float adjusted").
6. **Junior band is relative.** GDXJ membership depends on the cumulative full-cap distribution of the whole eligible gold/silver universe, so it can only be computed with the full global universe, including the mega-caps that are excluded from it.
7. **Index switch dates.** For GDX, use GDM v1 until 2013-09-20, GDM v2 from 2013-09-23, and MVGDX from 2025-09-22. MVGDX history before 2025-06-03 is a backtest and was never tracked by GDX.
8. **HOLDRS (SMH/OIH before 2011-12-20).** There is no rule-based membership. Use the actual fixed basket, or start the model at 2011-12-20.
9. **Between-review deletions** (mergers, delistings) are generally **not replaced** unless the count would drop below 20 (MarketVector). GDM gave the Exchange or ICE full discretion.
10. The fund's actual holdings can differ from the index (sampling, fund-level 20% ownership issues in GDXJ in 2017). Model the index, not the fund.

---

## 7. Sources

SEC EDGAR, VanEck (Market Vectors) ETF Trust, CIK 1137360. Base URL: `https://www.sec.gov/Archives/edgar/data/1137360/<accession-no-dashes>/<file>`

| Date | Form | Accession : file | Used for |
|---|---|---|---|
| 2006-10-06 | 485BPOS | 0000930413-06-007210 : c43469_485bpos.txt | Amex GDM v1 rules |
| 2007-04-27 | 485BPOS | 0000930413-07-003861 : c47833_485bpos.htm | GDX inception 2006-05-16 |
| 2008-04-25 | 485BPOS | 0000930413-08-002590 : c51405_485bpos.txt | GDM v1 |
| 2009-11-09 | 485BPOS | 0000930413-09-005657 : c58694_485bpos.htm | GDXJ launch prospectus |
| 2010-04-29 | 485BPOS | 0000930413-10-002426 : c60246_485bpos.htm | NYSE Arca GDM name; GDXJ v1 rules; GDXJ inception 2009-11-10 |
| 2011-04-15, 2012-04-30, 2013-04-25 | 485BPOS | 0000930413-11-002752, -12-002632, -13-002424 | GDM v1, GDXJ 2011-2013, OIH 2012-2013 |
| 2011-10-31 | 485BPOS | 0000930413-11-006896 : c66559_485bpos.htm | SMH/OIH initial index rules |
| 2011-11-29 | 497 | 0000930413-11-007619 : c67668_497.htm | GDXJ index provider 4asset to MVIS, 2011-11-30 |
| 2013-01-23 | 497 | 0000930413-13-000282 : c72325_497.htm | GDXJ index renamed "Global" |
| 2013-01-24 | 485BPOS | 0000930413-13-000330 : c71849_485bpos.htm | SMH 2013 rules; SMH inception 2011-12-20 |
| 2013-09-23 | 497 | 0000930413-13-004649 : c75094_497.htm | **GDM v2 rule text** |
| 2014-04-30 to 2026-04-29 (annual) | 485BPOS | e.g. 0000930413-14-002168, -16-006598, -17-001869 (June-2017 GDXJ band change), -18-001499, -19-001346; 0001137360-23-000345 (GDXJ semi-annual from June 2023), -25-000186 (GDXJ June 2025 change), -26-000433 | GDM v2, GDXJ, OIH by year |
| 2015-01-23 to 2026-01-27 (annual) | 485BPOS | 0000930413-15-000221, -16-005045, -17-000208, -18-000197, -19-000131; 0001137360-20-000006, -21-000028, -22-000033, -23-000050, -24-000031, -25-000019, -26-000029 | SMH by year |
| 2025-06-04 | 497 | 0001137360-25-000341 : vaneckgoldminersetf-indexc.htm | **GDX switch to MVGDX after close 2025-09-19** |
| 2026-11-09 | 497 | 0001137360-26-001008 : vanecketftrustgdx-mortxesp.htm | **MVGDX semi-annual reconstitution from Dec-2026 review** |

Index provider documents:
* MarketVector rulebooks (current, downloaded 2026-11-17): `https://www.marketvector.com/rulebooks/download/{MVGDX,MVGDXJ,MVSMH,MVOIH}_Index_Guide.pdf`. Versions: MVGDX v1.03, MVGDXJ v1.05, MVSMH v1.04, MVOIH v1.04 (09.2026), each with a change log.
* Wayback: MVGDX guide v1.00 (`web.archive.org/web/20250630103701id_/...MVGDX_Index_Guide.pdf`); MVGDXJ guide (20240730210057); MVSMH guide (20240730210058); **MarketVector Global Equity Indexes Index Guide v6.59, 03.2024** (`web.archive.org/web/20240306052946id_/https://www.marketvector.com/rulebooks/download/mv_equity_guide.pdf`). The 2022 Wayback copies of the equity guide are truncated at 1 MB and could not be read.
* MarketVector, "Introducing MarketVector Global Gold Miners Index" (Sept 2025): `https://www.marketvector.com/uploads/Introducing_MarketVector_Global_Gold_Miners_202509.pdf`
* MarketVector news, "MarketVector Indexes Announces Rule Changes for the MVGDXJ Index" (7% weighting, Mar/Sep review); "MVIS Global Junior Gold Miners Index: Important Update" (2017: 48 to 69 names).
* ICE/NYSE Euronext press release, 2013-09-16, "NYSE Euronext Announces Final Index Composition for Enhanced NYSE Arca Gold Miners Index" (effective 2013-09-23): `https://ir.theice.com/press/news-details/2013/NYSE-Euronext-Announces-Final-Index-Composition-for-Enhanced-NYSE-Arca-Gold-Miners-Index/default.aspx`
* HOLDRS exchange offers (Form 425/8-K, 2011) for Semiconductor HOLDRS (CIK 1110511) and Oil Service HOLDRS (CIK 1132338); press coverage (ThinkAdvisor 2011-11-23, Benzinga Aug 2011).

### Open questions and uncertainties
* No numeric GDM revenue threshold or selection cut-off date was found; the ICE GDM rulebook was not retrieved.
* GDXJ before ≈2012: the junior size band was not disclosed. The 80-98% band is known only from the 2017 "currently" wording, so its start date is ≈ (no later than Apr 2013, when "target coverage of the small-cap universe" first appears).
* The start dates of the 25%-for-current-members threshold, the 10/40 buffer and the two-quarter liquidity history for MVIS indexes are ≈; all are confirmed in the Mar-2024 guide. Earlier MVIS guides (mvis-indices.com, 2012-2022) could not be retrieved.
* GDXJ weighting before June 2023 and SMH/OIH capping before 2024 are not documented here.
* GDM v2 deletion rule: "or" versus "and" ambiguity (section 2b).
