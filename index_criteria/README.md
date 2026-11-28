# Index eligibility rules, 2006–2026: overview

This page summarizes the rules for every index behind the ETFs on our list. Each folder holds:
- a `README.md` with the year-by-year rules and the sources used;
- a `rules.py` that uses only the standard library and provides `rules_as_of(date[, etf])` and `check_eligibility(...)`.

The S&P 500 (SPY) lives in `../sp500_criteria/`. Every `rules.py` smoke test passed on 2026-11-17.

## ETF → index map

| ETF | Index (dates the ETF tracked it) | Universe | How members are chosen | Review schedule | Folder |
|---|---|---|---|---|---|
| SPY | S&P 500 | U.S. companies, eligible U.S. exchanges | **Committee decision**, subject to rules; fixed count of 500 | Whenever needed; often at the quarterly rebalance | `../sp500_criteria` |
| QQQ | Nasdaq-100 | Companies listed on Nasdaq Global Select or Global Market; **foreign companies allowed**; financials excluded | Ranked by total market cap; top 100, with current members kept down to rank 125 | Each December; since 2026-05 also quarterly removals and Fast Entry | `nasdaq100` |
| IWM | Russell 2000 | Russell U.S. universe (price ≥ $1, mcap ≥ $30M, float > 5%) | **Mechanical**: ranks 1001–3000 by total mcap; ±2.5% band at #1000 only | Every June; **twice a year from Dec 2026**; IPOs added quarterly | `russell2000` |
| XLK XLF XLV XLE XLI XLY XLP XLU XLB XLRE XLC | Select Sector indices | S&P 500 members | **No separate choice**: S&P 500 members in that GICS sector | Follows S&P 500 and GICS changes; weights capped quarterly | `select_sectors` |
| XBI KRE XME XOP XRT XHB XSD XPH XAR XSW | S&P Select Industry indices (KRE only from 2011-10-24) | S&P Total Market Index, U.S. companies, specific GICS sub-industries | Since 2011: float mcap ≥ $500M and liquidity ≥ 90% to join, ≥ $300M and 50% to stay; target 35 stocks, minimum 22. Before 2011: the largest stocks covering 90% of each sub-industry's market cap | Quarterly | `select_industry` |
| GDX | NYSE Arca Gold Miners until 2025-09-19, then MarketVector Global Gold Miners | **Global from 2013-09-23** | Size and liquidity tests (plus, from 2025, a gold-revenue test), with separate bars for joiners and current members | Quarterly; March and September only from Dec 2026 | `vaneck_gdx_gdxj_smh_oih` |
| GDXJ | MVIS Global Junior Gold Miners | **Global** | ≥ 50% revenue from gold or silver; a "junior" slice of cumulative market cap (80–98%, then 60–98% from 2017-06-17) | Quarterly; March and September from 2023 | same |
| SMH, OIH | HOLDRS fixed baskets until 2011-12-20, then MVIS US Listed Semiconductor 25 / Oil Services 25 | U.S.-listed, ADRs allowed | ≥ 50% of revenue from the industry; top 25 with a buffer (ranks 1–10 always in, members ranked 11–40 kept) | March and September | same |
| IBB | Nasdaq Biotechnology until 2021-06-20, then ICE (later NYSE) Biotechnology | Nasdaq only, then all U.S. exchanges | mcap ≥ $200M and volume ≥ 100k shares a day; the industry classification also changes at the switch | Twice a year until 2013, then each December | `ishares_ibb_itb` |
| ITB | Dow Jones U.S. Select Home Construction | DJ U.S. universe, **old DJ industry codes rather than GICS** | Float mcap ≥ $500M to join, ≥ $100M to stay; non-homebuilders added ≈2008 | Quarterly | same |

## What matters for building eligible sets per period

1. **The eligible universe has to be global and include delisted companies.**
   - QQQ, SMH and OIH include foreign ADRs.
   - GDX (after 2013) and GDXJ include Canadian, Australian, South African and UK listings.
   - Every index needs companies that were later acquired or delisted, so a list of today's listings isn't enough.
2. **Data needed, point-in-time:**
   - price and total and float-adjusted shares;
   - trading volume and dollar volume;
   - GAAP quarterly net income as originally reported (S&P only);
   - **GICS history as S&P applied it**, plus ICB (Nasdaq), ICE and old Dow Jones codes;
   - country and domicile flags;
   - security type;
   - **revenue by segment** for the gold, semiconductor and oil-services indices.
3. **Most reviews depend on the previous membership.** Joiners and current members face different bars in the Nasdaq-100 (rank 100 vs 125), Select Industry ($500M vs $300M), VanEck, ITB, and Nasdaq Biotech before 2013. Eligibility has to be computed review by review, starting from a known membership.
4. **Several structural breaks would show up as fake signal unless they're labelled:**
   - **Index switches:** KRE (2011), SMH and OIH (2011), IBB (2021), GDX (2025).
   - **Mass GICS reclassifications:** 2016-09-16, 2018-09-21, 2023-03-17.
   - **Large rule changes:**
     - Select Industry, 2011-03-18;
     - GDX, 2013-09-23;
     - GDXJ, 2017-06-17;
     - Nasdaq-100, 2024-06-24 and 2026-05-01;
     - Russell twice a year from 2026-12.
5. **How predictable each index is:** the Russell 2000 and Nasdaq-100 are nearly mechanical. Select Industry, VanEck and IBB/ITB follow fixed rules but depend on the previous membership. The S&P 500 is a committee decision, and the Select Sectors follow it. The ML problem differs a lot between these groups.
6. **Mark approximate (≈) dates as fuzzy.** Each folder lists which dates are bracketed between archived editions. Main gaps:
   - Select Industry before 2011 (2007/2009 changes);
   - Select Industry methodology after Dec 2024 (not re-read);
   - MVIS guides 2012–2022;
   - ITB before 2008;
   - S&P 500 liquidity rule, ≈2010.
