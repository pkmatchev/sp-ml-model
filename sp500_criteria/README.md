# S&P 500 addition and deletion rules, 2006–2026

These rules come from S&P Dow Jones Indices' *S&P U.S. Indices Methodology*. I read 11 archived editions of it: Jan 2007, Jul 2008, Jan 2009, Dec 2010, Jan 2011, Oct 2012, Sep 2013, Oct 2014, 2025, Jan 2026 and Nov 2026. Two appendices give exact dates:
- **Appendix A** lists every market-cap threshold change since 2007.
- **Appendix C** lists every methodology change since 2015.

Before 2015, some changes are only known to fall between two editions. Those are marked **≈** below, with the bracket shown.

Files:
- `sp500_rules.py` stores the rules by date:
  - `rules_as_of(date)` returns the rules in force on that date.
  - `check_addition_eligibility(snapshot, date)` returns pass/fail plus the reasons for a fail.
- `sp500_rules_by_year.csv` gives one row per year with the value on Jan 1, the value on Dec 31, and any threshold changes during the year. Regenerate it with `python3 sp500_rules.py > sp500_rules_by_year.csv`.

---

## 1. Year-by-year addition rules

The market cap minimum applies to **total company-level (unadjusted) market cap**. A change takes effect after the close on the date shown.

| Year | Min. market cap (US$) | Float | Liquidity | Profitability | IPO seasoning | Other changes that year |
|---|---|---|---|---|---|---|
| 2006 | ≥ $4.0B | Public float ≥ 50% | Annual $ traded ÷ **unadjusted** mcap ≥ 0.30 | Usually 4 consecutive quarters of positive as-reported GAAP earnings; leverage also considered | 6–12 months (guideline) | Exchanges: NYSE, AMEX, NASDAQ. ADRs, LPs, MLPs, closed-end funds and ETFs excluded. |
| 2007 | $4.0B → **$5.0B** (Jul 18) | ≥ 50% | ≥ 0.30 (unadj.) | 4 positive quarters | 6–12 mo | |
| 2008 | $5.0B → **$4.0B** (Sep 25) → **$3.0B** (Dec 18) | ≥ 50% | ≥ 0.30 (unadj.) | 4 positive quarters | 6–12 mo | NYSE Arca named as eligible (≈ by Jul 2008). Domicile spelled out: U.S. incorporation, HQ and governance, and a significant U.S. share of revenue and assets. |
| 2009 | $3.0B → **$3.5B** (Dec 9) | ≥ 50% | ≥ 0.30 (unadj.) | 4 positive quarters | 6–12 mo | |
| 2010 | ≥ $3.5B | ≥ 50% | **≈ Changed to: annual $ traded ÷ float-adjusted mcap ≥ 1.00, AND ≥ 250,000 shares traded in each of the prior 6 months** (bracket: Jan 2009 – Dec 2010) | 4 positive quarters | 6–12 mo | Business development companies (BDCs) explicitly eligible. |
| 2011 | $3.5B → **$4.0B** (Feb 16) | ≥ 50% | ≥ 1.00 FALR + 250k/mo | 4 positive quarters | 6–12 mo | |
| 2012 | ≥ $4.0B | ≥ 50% | ≥ 1.00 + 250k/mo | 4 positive quarters | 6–12 mo | Mortgage REITs still excluded. |
| 2013 | $4.0B → **$4.6B** (Jun 19) | ≥ 50% | ≥ 1.00 + 250k/mo | 4 positive quarters; REITs can use GAAP earnings **and/or** FFO | 6–12 mo | **≈ Mortgage REITs become eligible** (around the Mar 2013 rebalance). |
| 2014 | $4.6B → **$5.3B** (Jul 16) | ≥ 50% | ≥ 1.00 + 250k/mo | **≈ Changed to: sum of last 4 quarters' GAAP earnings > 0 AND most recent quarter > 0** (bracket: Sep 2013 – Oct 2014) | 6–12 mo | **≈ BDCs become ineligible**. "Domicile of convenience" rule: a tax-haven incorporation alone doesn't disqualify a company. |
| 2015 | ≥ $5.3B | ≥ 50% | ≥ 1.00 + 250k/mo | TTM > 0 and last quarter > 0 | 6–12 mo | Sep 18: each share-class line now carries only its own float (multi-class companies no longer consolidated into one line). |
| 2016 | ≥ $5.3B | ≥ 50% | ≥ 1.00 + 250k/mo | same | 6–12 mo | Jun 17: Bats BZX, BYX, EDGA and EDGX added as eligible exchanges. Jul 29: tracking stocks confirmed ineligible. |
| 2017 | $5.3B → **$6.1B** (Mar 10) | ≥ 50% | ≥ 1.00 + 250k/mo | same | **12 months minimum** (Mar 10) | **Jul 31:** companies with multiple share classes are **banned** (existing members grandfathered); a company removed from the S&P 1500 must **wait 1 year** before re-entry; U.S. governance-structure test dropped; IEX added as an eligible exchange. |
| 2018 | ≥ $6.1B | ≥ 50% | ≥ 1.00 + 250k/mo | same | 12 mo | Jun 30: spin-offs below the threshold may be kept at the committee's discretion. |
| 2019 | $6.1B → **$8.2B** (Feb 20) | **IWF ≥ 0.10 (was 0.50), AND float-adjusted mcap ≥ 50% of the threshold** (Apr 30 / May 1) | ≥ 1.00 + 250k/mo | same | 12 mo | |
| 2020 | $8.2B → **$9.8B** (Dec 8) | IWF ≥ 0.10; FMC ≥ 50% of threshold | ≥ 1.00 + 250k/mo | same | 12 mo | Dec 7: eligibility is measured on the day before the announcement. Moves between S&P 1500 indices (e.g. MidCap 400 → 500) need only meet the market cap rule. |
| 2021 | $9.8B → **$11.8B** (Mar 17) → **$13.1B** (Jun 3) | same | ≥ 1.00 + 250k/mo | same | 12 mo | |
| 2022 | $13.1B → **$14.6B** (Mar 4) | same | ≥ 1.00 + 250k/mo | same | 12 mo | **Feb 4: a de-SPAC counts as an IPO**, so it needs 12 months of trading after the merger. |
| 2023 | $14.6B → **$12.7B** (Jan 4) → **$14.5B** (Jul 5) | same | **FALR ≥ 0.75** (Jan 4) + 250k/mo | same | 12 mo | Jan 4: thresholds now target about the **85th percentile** of total-market cumulative cap, reviewed quarterly. **Apr 17: multi-class companies eligible again.** |
| 2024 | $14.5B → **$15.8B** (Jan 2) → **$18.0B** (Apr 1) | same | ≥ 0.75 + 250k/mo | same | 12 mo | Jul 17: eligibility is measured at the open **two business days** before the announcement. |
| 2025 | $18.0B → **$20.5B** (Jan 2) → **$22.7B** (Jul 1) | same | ≥ 0.75 + 250k/mo | same | 12 mo | Bats exchanges renamed Cboe; IEX no longer listed. |
| 2026 (to Nov) | ≥ **$22.7B** (no change through the Nov 2026 edition) | same | ≥ 0.75 + 250k/mo | same | 12 mo (an Apr 2026 consultation proposed 6 months; not adopted as of Nov 2026) | **Jul 6: Texas Stock Exchange added.** Jun 5: an alternative float test for very large companies applies to the Total Market Index only; the S&P 500 still needs IWF ≥ 0.10. |

### Rules that held for the whole period
- **Domicile:** the company must be U.S.-domiciled for index purposes. That means it files 10-K, 10-Q and 8-K reports as a domestic issuer, has a U.S. primary listing, and has a U.S. HQ and/or a plurality of its revenue and assets in the U.S.
- **Eligible securities:** common stock of operating corporations, including equity REITs.
- **Ineligible securities:** LPs, MLPs, LLCs, closed-end funds, ETFs, ETNs, royalty trusts, tracking stocks, ADRs/ADSs, preferred stock, warrants, rights, unit trusts, OTC/pink-sheet issues, and pre-merger SPACs.
- **Sector balance:** the committee compares each GICS sector's weight in the index with its weight in the market for that size range.
- **Fixed count:** the index always holds 500 companies, and additions are made only to fill vacancies. There is no scheduled reconstitution. Changes happen as needed, often alongside the quarterly rebalances.
- **Exceptions to the addition rules:**
  - **Spin-offs** from S&P 1500 members.
  - **Migrations** from the MidCap 400 or SmallCap 600. Since 2020 these need only meet the market cap rule.
  - **Non-members that acquire a member in a stock deal** can be added at the committee's discretion.

## 2. Deletion rules (the same throughout, with minor wording changes)
1. **Mergers, acquisitions or major restructurings** that leave a company no longer eligible. A company delisted this way is removed at close on its last trading day or when the tender offer expires. **This is the main cause of deletions.**
2. **A member that "substantially violates" one or more addition criteria** can be removed at the committee's discretion. In practice that means it has shrunk far below the threshold or has become a long-running loss-maker. These removals usually come in pairs with an addition, often at a quarterly rebalance.
3. **Moved to the pink sheets / OTC bulletin board, or bankrupt:** removed.
4. **Addition criteria are not membership criteria.** S&P says explicitly that a member that "appears to violate" them is not dropped unless conditions persist.
5. Since Jul 31 2017, **a removed company must wait 12 months** before it can be considered again.

## 3. Notes for building the model
- **These are necessary conditions, not sufficient ones.** Every year many companies pass all the hard filters and still aren't added, because additions only happen when a slot opens. Good features include:
  - market cap rank relative to the threshold (e.g. mcap ÷ threshold);
  - whether the company is in the MidCap 400 (most additions are migrations from it);
  - how under- or over-weight its sector is in the index;
  - how many vacancies are expected from pending M&A.
- **Don't limit the universe to NYSE.** Nasdaq-listed companies make up a large share of S&P 500 members and additions. Use NYSE + NYSE American + NYSE Arca + Nasdaq (+ Cboe + TXSE).
- **Deletions need a different set of rules.** The deletion label is mostly M&A, which can't be predicted from the addition rules. Consider splitting deletion targets into "acquired" and "discretionary drop". Only the second is driven by fundamentals (very small mcap relative to the threshold, sustained losses, low float).
- **Use point-in-time data** (prices, share counts, GAAP quarterly net income *as originally reported*) and the rules in force on each date (`rules_as_of`). Otherwise the labels will leak future information.
- **Treat the ≈-dated rule changes (2010 liquidity, 2013 mortgage REITs, 2014 earnings test and BDC exclusion) as fuzzy**, e.g. by applying both versions around the bracket.
