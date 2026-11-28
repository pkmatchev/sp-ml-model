# S&P Select Sector Indices (Select Sector SPDR ETFs): membership and weighting rules, 2006–2026

Each Select Sector Index holds **S&P 500 constituents assigned by GICS sector**. Membership changes on the same date as S&P 500 additions and deletions, and on the date S&P DJI implements a GICS reclassification in its indices. Capping affects **weights only, never membership**. So for modelling, membership follows from S&P 500 membership (see `../../sp500_criteria/README.md`), the point-in-time GICS code, and the few dated exceptions below.

Dates are **effective after the close** of the day shown unless stated otherwise. **≈** marks a date or fact I could not pin down exactly.

`rules.py` (stdlib only; run `python3 -I rules.py` for the smoke test) provides:
- `sector_index_for(sector, industry_group, date, *, gics_sub_industry_code=None, proforma_sector_code=None)` returns a list of ETFs. The list has 2 entries during the two overlap windows.
- `rules_as_of(date)` returns the live ETFs, each index's definition, capping rules, rebalance schedule and secondary check.
- `check_eligibility(snapshot, date, ticker_etf)` returns `(bool, reasons)`.

## Sources

| Source | What it gave |
|---|---|
| S&P DJI *S&P U.S. Indices Methodology*, editions Oct 2012, Sep 2013, Oct 2014, Oct 2025, Dec 2025, Nov 2026 (archived copies) | Select Sector section (constituents, sector table, capping steps, launch dates). Appendix C change log since 2015: entries dated 09/16/2016, 03/08/2018, 09/24/2018, 04/30/2019, 08/31/2020, 09/20/2024, 12/21/2024, 03/21/2025. The 2007–2011 editions have no Select Sector section, because NYSE/AMEX calculated the indices until 2011-01-28. |
| Select Sector SPDR Trust 485BPOS filings on SEC EDGAR (CIK 1064641): Jan 2008, Jan 2010, Jan 2012, Oct 2015 (XLRE/XLFS launch), Jun 2018 (XLC launch), Jan 2026, Oct 2026 | Pre-2011 construction rules (Merrill Lynch as Index Compilation Agent (ICA); 24.99%/4.99% limits, 24→23%, 4.6% step, equal redistribution); 2008 industry lists; 2015 "GICS with exceptions" wording; 2018 statement that XLC overlaps with XLK/XLY until the Rebalance Date of 2018-09-21; fund inception dates. |
| S&P DJI press release, 2016-06-07 | IXM (XLF): companies moving to the Real Estate sector dropped after the close on **2016-09-16**. IXRE and IXFS uncapped 2016-06-17. |
| S&P DJI/MSCI GICS releases (2016-03-08; Nov 2017; 2023) and press coverage (etf.com, SSGA, REIT.com, Indexology) | GICS event dates, and the dates S&P DJI implemented them. |
| S&P DJI consultation 2024-08-05, Indexology "Explaining changes to Select Sector indices" 2024-09-10 | Reason for the 2024 capping change and its date (effective before the open on 2024-09-23). |

## 1. Per-ETF table

| ETF | Index (ticker) | Fund inception | Index launch | GICS included | Definition changes |
|---|---|---|---|---|---|
| XLB | Materials Select Sector (IXB) | 1998-12-16 (trading 12-22) | 1998-12-16 | Sector 15 | none |
| XLE | Energy Select Sector (IXE) | 1998-12-16 | 1998-12-16 | 10 | none |
| XLF | Financial Select Sector (IXM) | 1998-12-16 | 1998-12-16 | 40 | **Through 2016-09-16: all of GICS 40, including the Real Estate industry group (REITs and RE management & development).** After the close on 2016-09-16, Real Estate companies were dropped and moved to XLRE. Mortgage REITs stayed in Financials. XLF paid a special distribution of XLRE shares (0.139146 XLRE per XLF; ex-date 2016-09-19). **After 2023-03-17: gains V, MA, PYPL, FIS, FISV, GPN, JKHY, FLT** (from IT). |
| XLI | Industrial Select Sector (IXI) | 1998-12-16 | 1998-12-16 | 20 | 2023-03-17: gains ADP, PAYX, BR (≈ list) from IT |
| XLK | Technology Select Sector (IXT) | 1998-12-16 | 1998-12-16 | **45 + 50 until 2018-09-21; 45 only after** | Before the change, GICS 50 Telecommunication Services (T, VZ, CTL, …) was **inside XLK**. Confirmed by the 2012/2014 methodology ("Technology (Combination of IT sector & Telecommunication Services sector)"), the 2015 prospectus, and the change log entry "Technology Select Sector Index 09/24/2018: GICS 45 and 50 → GICS 45". At the 2018-09-21 rebalance XLK lost GOOGL/GOOG, FB, ATVI, EA, TTWO (≈ list) and all telecoms; eBay moved IT→CD. On 2023-03-17 it lost the 8 payments names to XLF and ADP/PAYX/BR (≈) to XLI. |
| XLP | Consumer Staples Select Sector (IXR) | 1998-12-16 | 1998-12-16 | 30 | 2023-03-17: gains TGT, DG, DLTR from CD |
| XLU | Utilities Select Sector (IXU) | 1998-12-16 | 1998-12-16 | 55 | none |
| XLV | Health Care Select Sector (IXV) | 1998-12-16 | 1998-12-16 | 35 | none |
| XLY | Consumer Discretionary Select Sector (IXY, ≈) | 1998-12-16 | 1998-12-16 | 25 | 2018-09-21: loses media/entertainment (CMCSA, DIS, NFLX, CHTR, FOXA/FOX, CBS, VIAB, DISCA/K, DISH, OMC, IPG, NWSA/NWS, TRIP; ≈ list) to XLC; gains EBAY. 2023-03-17: loses TGT, DG, DLTR to XLP. |
| XLRE | Real Estate Select Sector (IXRE) | **2015-10-07** (trading 10-08) | 2015-08-17 | **Until 2016-09-16: GICS Real Estate industry group 4040 (inside Financials) excluding Mortgage REITs. After: GICS sector 60** | From 2015-10-07 to 2016-09-16 every XLRE stock **was also in XLF** (2015 prospectus: Financial Select Sector stocks "will also be assigned to either the Financial Services Select Sector Index or the Real Estate Select Sector Index"). Capped until 2016-06-17, then uncapped (float-cap weight) until the Sept 2016 switch (≈; the release says "uncapped to float market cap weight"). |
| XLC | Communication Services Select Sector | **2018-06-18** (trading 06-19) | 2018-04-30 (history back-calculated) | **Until 2018-09-21: S&P 500 names that would be GICS 50 under the new structure (pro-forma). After: GICS sector 50** | From 2018-06-18 to 2018-09-21 XLC **overlapped** XLK (telecom, Alphabet, Facebook, gaming) and XLY (media). Per the June 2018 prospectus, "certain stocks will be included in both the Fund and either" XLY or XLK until the Rebalance Date. |

Not one of the 11 funds: **XLFS**, the Financial Services Select Sector SPDR (2015-10-07; Financials excluding the Real Estate industry group but including mortgage REITs). Its index became the same as Financial Select Sector after 2016-09-16, and the fund later closed (≈). New funds that don't change these 11 indices: Premium Income ETFs (XL?I, 2025/26), and S&P 500 *Market Sector* SPDRs (XLYM/XLPM/XLEM/XLKM; prospectus 2026-10-13), which hold the same constituents with different weights. The funds were rebranded "State Street … Select Sector SPDR ETF" (≈ 2025–26). Their indices did not change.

**No ETF ever switched to a different index.** Each index's *definition* changed only at the dates above.

## 2. Year-by-year rule table

| Year | Live ETFs | Membership rule | Capping / schedule | Other |
|---|---|---|---|---|
| 2006–2010 | 9 | S&P 500 members. Each is in exactly one index. Merrill Lynch (ICA) assigns them after consulting S&P, "on the basis of sales and earnings composition and the sensitivity of the stock price…". In practice this followed GICS (≈), with XLK = IT + Telecom and XLF = all Financials incl. REITs. | 25%/5%-50% RIC limits. Trigger >24% → 23%, equal redistribution. Aggregate weight of names >4.8% ≤50%, else the first breaching name → 4.6%. Rebalance after close on the 2nd-to-last business day of each quarter-end month; reference prices from 2 business days earlier. | Calculated by the AMEX (later NYSE) Index Services Group |
| 2011 | 9 | same | same | **2011-01-28: S&P DJI takes over calculation** (TR versions launched) |
| 2012–2014 | 9 | Methodology wording becomes "assigns … based on GICS" (≈ 2012). XLK = GICS 45+50. | same (2014 edition adds share-class rule: cap at company level, split pro rata) | ICA = BofA Merrill Lynch |
| 2015 | 9 → 11 index-wise; ETFs: 9, then +XLRE (Oct 7) | XLRE/XLFS carved out of XLF's universe. XLF unchanged, so overlap. | same | IXRE launched 2015-08-17 |
| 2016 | 10 | **After close 2016-09-16:** GICS RE sector (60) implemented in S&P indices; RE names leave XLF; XLRE = GICS 60 | same | GICS itself effective 2016-08-31 |
| 2017 | 10 | same | same | |
| 2018 | 10 → 11 (XLC 06-18) | **After close 2018-09-21:** XLK = GICS 45 only; XLC = GICS 50 Communication Services. XLC overlapped XLK/XLY from 06-18 to 09-21. | **2018-03-08:** rebalance moves to after the close on the **3rd Friday** of Mar/Jun/Sep/Dec, reference = **2nd Friday**; aggregate step 4.6% → **4.5%**; redistribution equal → **proportional**. | GICS official 2018-09-28; S&P implemented 09-21 (log shows 09/24 = next open) |
| 2019 | 11 | same | **2019-04-30:** formal secondary check. If on the 3rd-to-last business day a name is >24% or Σ(>4.8%) >50%, rebalance at the open of the last business day. | |
| 2020 | 11 | same | **2020-08-31:** secondary check moved to the 2nd-to-last business day, effective after the close of the last business day | |
| 2021–2022 | 11 | same | same | |
| 2023 | 11 | **After close 2023-03-17:** GICS 2023 changes (14 S&P 500 stocks changed sector, ≈3% of S&P 500 cap) | same | |
| 2024 | 11 | same | **June 2024 XLK episode** (see §3). **2024-09-20 (effective open 09-23):** new proportional aggregate capping; secondary check uses capped weights/AWFs. **2024-12-21 (Dec 2024 rebalance):** reference date = **Wednesday before the 2nd Friday**. | |
| 2025 | 11 | same | same. (03/21/2025 change is to the separate *Daily Capped 25/20* indices, not used by these ETFs) | |
| 2026 (to Nov 17) | 11 | same | same. No Select Sector entries in the 2026 change log. | GICS consultation 2026-07-17 → 10-30. Results due Nov 2026; any changes would apply in 2027 (≈) |

## 3. Capping / weighting history (weights only)

All versions target the RIC diversification test: no issuer >25%, and the issuers >5% must sum to ≤50%. Buffers are 24/23% and 4.8%/4.6% or 4.5%.

1. **1998 → 2018-03-08 (original).** Capping happens only on a breach. If any company >24%, cap at 23% and redistribute the excess **equally**, iterating. Then if Σ(weights >4.8%) >50%, rank descending and cut the first name that causes the breach to **4.6%**; redistribute equally to names <4.6%; iterate. Effective after the close on the 2nd-to-last business day of Mar/Jun/Sep/Dec, priced 2 business days before the last business day. The reweight may be repeated before quarter-end if needed.
2. **2018-03-08 → 2024-09-20.** Same algorithm with **4.5%** and **proportional** redistribution. Schedule: effective after close on the **3rd Friday**, reference prices from the **2nd Friday**. Secondary check formalised 2019-04-30, revised 2020-08-31 (see table).
3. **June 2024 problem (no rule change).** The sequential rule meant whichever of AAPL/NVDA/MSFT ranked 3rd at the reference date was cut to 4.5%, while the others kept about 20%+ (a "weight cliff"). At the June 2024 XLK rebalance (reference 2024-06-14, effective after close 2024-06-21) NVDA had passed AAPL. So NVDA was sized up to about 21% and AAPL cut to about 4.5% (≈ figures, press reports).
4. **2024-09-20 → now.** If any company >24%, **all** companies are capped at 23%. If Σ(>4.8%) >50%, every company >4.8% gets `max(45% × Wi / ΣWi, 4.5%)`. The excess is redistributed proportionally to companies with an initial weight <4.8%, with a 4.5% upper bound. Secondary check: if on the 2nd-to-last business day any company is >24% or Σ(>4.8%) >50%, reweight from that day's capped weights, effective after the close of the last business day. **2024-12-21:** reference date moved to the Wednesday before the 2nd Friday.
5. Other rules. Intra-quarter additions enter with AWF = 1, so they are uncapped until the next rebalance (2025/2026 text; start date unknown, ≈). Multi-class companies are capped at company level and split by FMC. Separate S&P "Select Sector Capped 20%", "Daily Capped 25/20 / 35/20", "15/60" and "15/40 Plus" variants have the same constituents but other caps. **The 11 SPDRs track the plain Select Sector Indices.**

## 4. GICS reclassification events that moved many S&P 500 companies

| Event | GICS effective | Implemented in S&P DJI indices (what matters for the Select Sector Indices) | Main Select Sector effects |
|---|---|---|---|
| 2006 / 2008 / 2014 GICS annual reviews | ≈ 2006-04-28, ≈ 2008-04-30, ≈ 2014-02-28 | same (≈) | Mostly within-sector sub-industry changes. I did not verify any material cross-sector moves of S&P 500 names. |
| Real Estate sector (60) created | **2016-08-31** | **after close 2016-09-16** (with the Sept rebalance) | Equity REITs and RE management & development leave Financials. Mortgage REITs stay in Financials (new Mortgage REITs industry). XLF → XLRE. |
| Telecom → Communication Services (50) | **2018-09-28** | **after close 2018-09-21** | Telecom + Media & Entertainment. Alphabet, Facebook, Activision, EA, Take-Two, Twitter (IT→50); Comcast, Disney, Netflix, Charter, Fox, CBS, Viacom, Discovery, DISH, Omnicom, IPG, News Corp, TripAdvisor (CD→50); eBay (IT→CD). (≈ name lists) |
| 2023 restructuring | **2023-03-17** | **after close 2023-03-17** | IT→Financials (new Transaction & Payment Processing Services): V, MA, PYPL, FIS, FISV, GPN, JKHY, FLT. CD→Staples (Consumer Staples Merchandise Retail): TGT, DG, DLTR. IT→Industrials (Data Processing & Outsourced Services / HR services): ADP, PAYX, BR (≈). 14 S&P 500 stocks in total. Internet & Direct Marketing Retail folded into Broadline Retail (within CD). Real Estate IG split into Equity REITs (6010) and RE Mgmt & Dev (6020), within sector 60. |
| 2026 consultation | pending (2027 structure, ≈) | — | Proposals concern AI/HPC-as-a-service and semiconductors. Not final as of 2026-11-17. |

Company-level GICS reclassifications (e.g. a single company moving sector after a business change) happen at any time. S&P announces them and applies them to the Select Sector Indices at the same time as to the S&P 500 sector indices, normally with ≥1 week notice (2018 prospectus).

## 5. Notes for modelling

- **Membership = S&P 500 ∩ GICS sector**, evaluated at each close. Additions and deletions happen on S&P 500 event dates, not only at the quarterly rebalance. Quarterly rebalances change **weights**, not membership.
- **Use the GICS code S&P DJI applied in its indices**, not the GICS Direct date: 2016 (08-31 vs 09-16) and 2018 (09-28 vs 09-21) differ. Historical GICS history from vendors may use the GICS Direct dates.
- **GICS sector 50 means different things**: before 2018-09-22 it is Telecom Services and belongs to **XLK**; after, it is Communication Services and belongs to **XLC**. Don't map "50 → XLC" for 2006–2018.
- **Before 2016-09-17, REITs are in XLF.** A sector-60 code won't exist before then in point-in-time data. RE companies carry sector 40, IG 4040.
- **Two overlap windows** break the "one stock, one index" rule: XLF/XLRE (2015-10-07 → 2016-09-16) and XLK|XLY/XLC (2018-06-18 → 2018-09-21). For XLC in 2018 you need the pro-forma new-GICS code (`proforma_sector_code`).
- **Don't train on XLC before 2018-06-18 or XLRE before 2015-10-07.** Back-calculated index history exists, but the funds did not.
- **Big reclassification dates create mass add/delete events** that are unrelated to S&P 500 decisions: 2016-09-16, 2018-09-21, 2023-03-17. Flag them or the model will see clustered "deletions" from XLF/XLK/XLY.
- **Pre-2012 assignment was by the Merrill Lynch ICA** "after consultation with S&P" on business mix. I found no evidence of departures from GICS (beyond the documented Telecom→XLK rule), but this is not proven (≈).
- Capping only matters if you model weights or flows (e.g. the June 2024 NVDA/AAPL swap). It never removes a stock.
