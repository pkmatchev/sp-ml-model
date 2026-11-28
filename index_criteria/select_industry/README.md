# S&P Select Industry Indices: point-in-time eligibility rules (2006 to Nov 2026)

These are the indices behind the SPDR ETFs XBI, KRE, XME, XOP, XRT, XHB, XSD, XPH, XAR and XSW.
`rules.py` (stdlib only) encodes everything below. It provides `rules_as_of(date, etf)`,
`check_eligibility(snapshot, date, etf)`, `select_constituents(...)`, `sub_industries_as_of(...)`
and `rebalance_calendar(year)`. Run `python3 rules.py` for the smoke test.

Convention: every change takes effect **after the close** of the date given. A **≈** marks a
bracketed estimate, not a documented date.

## Sources

spglobal.com returns 403. The Wayback Machine was offline for the first pass and back for the
second. The chain combines Wayback editions, third-party copies and SEC filings.

| # | Document | Date | Where |
|---|---|---|---|
| M1 | S&P Select Industry Indices Methodology | June 2014 | spice-indices.com copy, `sources/methodology_select_industry_2014-06.pdf` |
| M2 | S&P Select Industry Indices Methodology, with Appendix II "Methodology changes since 2015-01-01" | April 2016 | securities.miraeasset.com copy, `sources/methodology_select_industry_2016-04.pdf` |
| A1 | Index announcement "S&P Select Industry Indices Methodology Update" (GICS 2014) | 2014-03-07 | spice-indices.com, `sources/announcement_2014-03-07_gics_update.pdf` |
| A2 | Index announcement "Methodology Change ... due to GICS Structural Changes" | 2016-09-01 | spice-indices.com, `sources/announcement_2016-09-01_gics_update.pdf` |
| P | SPDR Series Trust annual prospectuses (485BPOS), every October, 2006–2026 (CIK 1064642) | 2006-01 … 2026-10 | SEC EDGAR |
| S1 | SPDR 497 supplement: new Select Industry criteria and effective dates per ETF | 2011-01-26 | EDGAR 0000950123-11-005518, `sources/spdr_497_...txt` |
| S2 | SPDR 497 supplement: XSW renamed and index methodology changed | 2011-09-28 | EDGAR 0000950123-11-087205 |
| N | Structured-note filings that quote the S&P methodology of their date: Citigroup 2006-12-26, Lehman 2007-10-22 and 2008-03-07, Merrill 2008-10-03, Swedish Export Credit 2009-02-02, Morgan Stanley 2009-08-20, Credit Suisse 2010-06-24, JPMorgan 2011-05-20 | 2006–2011 | SEC EDGAR |
| WB | Wayback editions of the methodology: May 2013 (spindices.com), May 2019, May 2020, Jan 2021, Jun 2021, Mar 2022, Nov 2022, Mar 2023, Oct 2023, Jan 2024, **Dec 2024** (spglobal.com). The Dec 2024 edition has the full change log for 2015-01-01 onwards. Copies of May 2013, May 2019 and Dec 2024 are in `sources/`. | 2013–2024 | web.archive.org |

No archived S&P methodology from 2006–2010 was found. www2.standardandpoors.com holds only the
factsheet. So the 2007 and 2009 dates stay bracketed, based on the note filings (N).
The Dec 2024 change log lists **no** changes to thresholds, count targets or supplementary
lists after 2015-12-18. Its only entries for these 10 indices are 2016-06-17 (XSW),
2016-09-16 (XME, XRT), 2018-09-21 (XSW), 2023-03-17 (XRT, XSW), 2024-06-21 (weighting, TPV,
secondary reweighting) and 2024-12-21 (weight-setting prices).

## ETFs and their indices

| ETF | Index | ETF launch | Index launch (history from) | Index ever changed? |
|---|---|---|---|---|
| XBI | S&P Biotechnology Select Industry | 2006-01-31 | 2006-01-27 (1999-12-17) | no |
| XHB | S&P Homebuilders Select Industry | 2006-01-31 | 2006-01-27 (1999-12-17) | no |
| XSD | S&P Semiconductor(s) Select Industry | 2006-01-31 | 2006-01-27 (1999-12-17) | no (name gained the "s" ≈2011) |
| XME | S&P Metals & Mining Select Industry | 2006-06-19 | 2006-06-19 (1999-12-17) | no |
| XOP | S&P Oil & Gas Exploration & Production Select Industry | 2006-06-19 | 2006-06-19 (1999-12-17) | no |
| XPH | S&P Pharmaceuticals Select Industry | 2006-06-19 | 2006-06-19 (1999-12-17) | no |
| XRT | S&P Retail Select Industry | 2006-06-19 | 2006-06-19 (1999-12-17) | no |
| KRE | S&P Regional Banks Select Industry | 2006-06-19 | 2011-09-09 (2003-06-20); SPDR says 2011-09-12 | **yes**: tracked the KBW Regional Banking Index until **2011-10-24** |
| XAR | S&P Aerospace & Defense Select Industry | 2011-09-28 | 2006-06-19 (1999-12-17) | no |
| XSW | S&P Software & Services Select Industry | 2011-09-28 | 2011-09-19 (2003-06-20) | no. It was registered as "SPDR S&P Computer Software ETF (STW)" on the old Computer Software index, but launched as XSW. |

## GICS sub-industries for each index

P = primary, S = supplementary (used only to bring the count up to the target).

| ETF | Sub-industries (code), with change dates | Supplementary | Target / floor |
|---|---|---|---|
| XBI | Biotechnology 35201010 | Life Sciences Tools & Services 35203010 | see the thresholds table |
| XHB | Homebuilding 25201030 | Building Products 20102010, Home Furnishings 25201020, Home Improvement Retail 25504030, Homefurnishing Retail 25504060, Household Appliances 25201040 (2006 holdings already include HD, LOW, SHW, MHK, LEG) | |
| XSD | Semiconductors 45301020 | Semiconductor Equipment 45301010 | |
| XPH | Pharmaceuticals 35202010 | none | |
| XAR | Aerospace & Defense 20101010 | none | |
| KRE | Regional Banks 40101015 | none | |
| XOP | Integrated Oil & Gas 10102010, Oil & Gas E&P 10102020, Oil & Gas Refining & Marketing 10102030, all since 2006 (2006 top holdings: XOM, CVX, COP, VLO) | none | |
| XME | Aluminum 15104010, Coal & Consumable Fuels 10102050, Diversified Metals & Mining 15104020, Gold 15104030, Precious Metals & Minerals 15104040, Steel 15104050 since 2006. **+Silver 15104045 from 2014-03-21** (GICS 2014; A1). **+Copper 15104025 from 2016-09-16** (A2: effective 2016-09-19 open). | none | |
| XRT | 2006: Catalog Retail 25502010, Internet Retail 25502020, Department Stores 25503010, General Merchandise Stores 25503020, Apparel Retail 25504010, Computer & Electronics Retail 25504020, Specialty Stores 25504040, Automotive Retail 25504050, Drug Retail 30101010, Food Retail 30101030, Hypermarkets & Super Centers 30101040. **2016-09-16**: Catalog Retail discontinued (folded into 25502020, renamed Internet & Direct Marketing Retail) (A2). **2023-03-17** (GICS 2023): 25502020, 25503010 and 25503020 discontinued and replaced by Broadline Retail 25503030; 25504040 renamed Other Specialty Retail; 30101040 renamed Consumer Staples Merchandise Retail (P 2023+). Home Improvement and Homefurnishing Retail were never in XRT. | none | |
| XSW | 2011-09-28: Application Software 45103010, Systems Software 45103020, Home Entertainment Software 45103030, IT Consulting & Other Services 45102010, Data Processing & Outsourced Services 45102020, Internet Software & Services 45101010 (S2). **2016-06-17**: Internet Software & Services removed (M2). **2018-09-21** (GICS 2018; S&P change log): Home Entertainment Software replaced by Interactive Home Entertainment 50202020 (P 2018). Internet Services & Infrastructure 45102030 was **not** added. **2023-03-17**: Data Processing & Outsourced Services removed (discontinued in GICS; it moved to Industrials 20202030 and to Financials 40201060). | none | |

The supplementary lists for XBI, XHB and XSD are the same in every methodology edition from May
2013 to Dec 2024. For 2006–2012 the filings only say "a supplementary list of highly correlated
sub-industries". Assuming the same lists is consistent with the 2006 XHB holdings.

## Common size and liquidity rules, year by year

FMC = float-adjusted market cap. LR = 12-month dollar value traded ÷ average 12-month market cap
(2006–2011). FALR = 12-month dollar value traded ÷ FMC at the reference date (2011 onwards).

| Period (after close) | Selection rule | Liquidity | Count rule | Current-member buffer | Source |
|---|---|---|---|---|---|
| launch → ≈2007-12-21 | Top stocks to **90% cumulative FMC** of the sub-industry. If fewer than 21, add stocks below the 90% line with FMC > US$500M, largest first, until 21 (the SPDR 2006 prospectuses say **US$1B**; S&P-derived note texts from Dec 2006 and Oct 2007 say US$500M) | LR **> 30%** | target **21**, then supplementary, then relax the mcap | none (turnover clause only) | P 2006–07, N Citi 2006, N Lehman 2007-10 |
| ≈2007-12-21 → ≈2009-06-19 | same | LR **> 60%**; US domicile stated explicitly | 21 | none | N Lehman 2008-03 (as of 2008-01-24), N Merrill 2008-10, P 2008/09 |
| ≈2009-06-19 → 2011-03-18 | FMC **> US$500M**, added by size until cumulative 90%; the 90% rule may be relaxed | LR > 60% | target **25** via supplementary; mcap relaxed to reach a floor of **22** | none | N MS 2009-08, N CS 2010-06, P 2010 |
| **2011-03-18** → | **All** stocks with FMC > **US$500M** and FALR > **90%**, or FMC > **US$400M** and FALR > **150%** (100% coverage) | FALR | target **35** via supplementary; floor **22** via mcap relaxation | members stay unless FMC < **US$300M** or FALR < **50%** | S1 (lists 2011-03-18 for XBI XHB XME XOP XPH XRT XSD, "immediately" for funds not yet launched), P 2011+, M1 |
| **2015-12-18** → | same thresholds. Supplementary buffer: if there are ≥35 eligible primary stocks, all supplementary stocks are dropped; otherwise add by FMC to 35, but an outsider must exceed **1.2×** the FMC of the incumbent supplementary stock it replaces. One (primary) share line per company. | same | same | same | M2 change log |
| ≈2018 → 2026 | same, worded "≥". This is a wording change only and is not in the S&P change log (methodology Apr 2016 says "above", May 2019 says "≥"; P 2017-10 says ">", P 2018-10 says "≥"). Multiple share classes: one "Designated Listing" per company. | same; IPOs and spin-offs have their dollar value traded annualised | same | same | WB 2019–2024, P 2018–2026 |

There are no index-specific thresholds for these 10 ETFs. Appendix I of M1 sets different
thresholds only for Banks (KBE), Insurance, Mortgage Finance, Capital Markets, Software & Services
(the same as the standard tiers) and Regional Banks (the same as the standard tiers).

Every year from 2006 to 2026 maps onto those rows:
2006–07 R0 · 2008 R1 · 2009 R1 then R2 (≈Jun) · 2010 R2 · 2011 R2 until Mar 18, then R3 · 2012–2015 R3 · Dec-2015 onwards R4 · 2018–2026 R5 (identical numbers).

## Selection and expansion algorithm (2011 onwards)

1. Start from the stocks that are in the S&P TMI, US-domiciled, and in a primary sub-industry. Use the primary listing only from 2015-12-18.
2. Add every stock that passes an addition tier. Keep every current member that passes the retention test (US$300M / 50%).
3. If there are fewer than 35, add supplementary stocks that pass the tiers, largest FMC first, until there are 35. From 2015-12-18 apply the 1.2× buffer against incumbent supplementary stocks. Indices without a supplementary list stay below 35.
4. If there are still fewer than 22, relax the mcap minimum to reach 22.

Before 2011 the order was different: 90% coverage first, then a below-line fill above US$500M, then supplementary stocks. The target was 21 until ≈mid-2009, then 25 with a floor of 22.

## Deletions and changes between rebalancings (M1/M2, the same in the 2008–2011 notes)

* **Deletion from the TMI** (bankruptcy, delisting, acquisition) leads to deletion from the index. There is **no replacement**, unless the count would fall below 22. In that case each deletion is paired with an addition at the deleted stock's weight.
* **Mergers**: if the merged company still meets eligibility it stays at the survivor's weight. If both companies were members, the acquirer's weight is used.
* **Spin-offs** follow TMI treatment. Parent and spin-off both stay until the next rebalance, even when the spin-off is off-theme.
* **GICS change** to an ineligible sub-industry: removal at the **next rebalance**, not immediately.
* **Ownership restrictions**: a company may be excluded, with up to 5 days' notice.
* There are **no other mid-quarter additions**. IPOs enter only at quarterly rebalances, through the TMI.

## Rebalance calendar

* The index is reviewed and reconstituted **quarterly**. It takes effect after the close of the **third Friday of March, June, September and December**. This is unchanged from 2006 to 2026, and there is no separate annual reconstitution.
* The reference date for FMC and liquidity is the **close of the last trading day of the previous month**.
* GICS is read as of the rebalancing effective date (stated in M2 in 2016; earlier editions just say "reference date for additions and deletions").
* Weights are set using closing prices from the **second Friday** of the rebalance month; from the Dec-2024 rebalance onwards, the **Wednesday before the second Friday**.
* Since 2024-06-21 there has also been a **secondary reweighting check** on the third-to-last business day of each quarter-end month. It runs if the sum of weights above 4.8% exceeds 50%, and any reweight takes effect after the close of the month's last business day.

## Weighting (brief)

| Period | Scheme |
|---|---|
| 2006 → ≈2011 | Equal weight, reset quarterly (N Lehman 2008, N Merrill 2008: "equal weighted") |
| ≈2011-03-18 (bracket 2008-10-03 … 2011-05-20) → 2015-12-18 | **Modified equal weight**. Each weight is capped at its 3-month **average** daily value traded ÷ US$500M, the excess is redistributed, then a **4.5%** single-stock cap is applied. With exactly 22 stocks the index is pure equal weight. |
| 2015-12-18 → | The cap uses the 3-month **median** daily value traded ÷ the index's theoretical portfolio value: XBI, XHB, XOP and KRE $2B; XME, XPH and XRT $1B; XAR, XSD and XSW $0.5B. These values are reviewed annually (in September per the 2025 edition). |
| 2024-06-21 → | Max weight = **min(4.5%, 3 × 3-month median daily value traded ÷ TPV, 4.5% × FMC ÷ TPV)**. MDVT and price are taken at the last business day of Feb/May/Aug/Nov. Excess weight is redistributed iteratively. If no solution is feasible, relax in this order: liquidity multiplier −0.1, then single-stock cap +0.1% (up to 4.8%), then TPV −US$100M. **TPV** is reviewed each September: take the maximum aggregate index-linked ETP AUM over the past year, round up to US$1B, add 20%, and round up to US$1B again (US$2B if no ETP tracks the index). **Secondary reweighting**: if on the third-to-last business day of a quarter-end month the sum of weights above 4.8% exceeds 50%, weights reset after the close of that month's last business day. The fixed TPVs listed above were unchanged in every edition from 2015 to Jan 2024. |
| 2024-12-21 (change-log date; the rebalance itself was 2024-12-20) → | Index shares are set using closing prices of the **Wednesday before the second Friday** (previously the second Friday). |

## Notes for modelling

1. **Data you need for each rebalance**:
   * S&P TMI membership (a proxy: US-domiciled common stock on an eligible exchange, excluding ADRs, MLPs, LPs, royalty trusts, closed-end funds and OTC/pink-sheet stocks);
   * GICS sub-industry *as used by S&P on the effective date*;
   * FMC on the reference date (last trading day of Feb/May/Aug/Nov);
   * 12-month dollar volume (annualised for IPOs/spin-offs);
   * prior membership (for the 2011+ retention buffer and for the supplementary 1.2× buffer).
2. **The retention buffer causes path dependence from 2011 onwards**: the US$300M / 50% rule depends on whether the stock was already a member. Simulate each period sequentially from a known starting membership. Before 2011, the 90%-coverage rule makes membership depend on the size of the stock relative to its sub-industry, not on an absolute cutoff.
3. **Use float-adjusted cap**, not total cap, in every period: every source back to 2006 says "float-adjusted". The only measure that changed is the liquidity denominator: average 12-month market cap until 2011, FMC at the reference date afterwards. When only FALR is available pre-2011, `rules.py` uses it as a proxy and says so in a note.
4. **Supplementary stocks dominate XHB**: building products, home-improvement retail and so on are usually more than half of the 35 names. Supplementary stocks also appear in XSD and XBI when primary counts are thin. XAR, XPH and XME can sit below 35 because they have no supplementary list.
5. **KRE before 2011-10-24 is a KBW index**. Do not apply these rules to KRE holdings before that date.
6. **GICS dates**: GICS 2014 was implemented at the 2014-03-21 rebalance, GICS 2016 on 2016-09-16, GICS 2018 on 2018-09-21 and GICS 2023 on 2023-03-17. Each coincides with a quarterly rebalance, so code reclassified stocks with the new GICS from that effective date.
7. Deleted members are not replaced mid-quarter (unless the count would fall below 22), so constituent counts drift down between rebalances.
8. **Known gaps**:
   * the 2007 and 2009 change dates and the 2006 US$1B versus US$500M fallback are brackets (no 2006–2010 methodology is archived);
   * the start of liquidity-capped weighting is a bracket (2008-10 … 2011-05; it is already in the May 2013 edition);
   * the 2025–2026 editions were not checked (the latest archived edition is Dec 2024; SPDR prospectuses from Oct 2025 and Oct 2026 show the same thresholds).

The pre-2011 fill and the relaxation steps in `select_constituents()` are approximations.
