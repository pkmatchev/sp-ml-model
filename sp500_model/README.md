# S&P 500 addition model

Question: when a seat in the S&P 500 opens, what is each eligible company's chance of being the one added?

## Portfolio backtest (2026-11-18)

Code: `backtest/prices.py` (tickers + Yahoo prices), `backtest/holdings_prices.py` (fallback prices
from Vanguard holdings), `backtest/run_backtest.py`. Results: `results/backtest/`; every variant is
saved under `runs/backtest_v1/`. Predictions are the walk-forward ones (each year's model trained only
on earlier years), 2014-01 to 2026-11, 203 additions, 84 rebalance dates.

**Timing rule.** You buy on the first trading day after the holdings snapshot the model used (median
~4 weeks before the addition), never earlier. A first version bought a fixed 20 trading days before
each addition; for about half of the additions that was *before* the snapshot, so the model had seen
price moves that happened after the purchase. That version showed big gains around each addition that
disappear with the correct timing (kept in `runs/backtest_v1/leaky_fixed20_entry/` for reference only).

**A. Around each addition** (buy after the snapshot, sell the day before the company joins):
the top-k baskets beat the MidCap 400 ETF (MDY) by 0.0-0.4% per addition, not distinguishable from zero.
There is no reliable "addition jump" left to collect once you can only use information available at the time.

**B. Always invested** (hold the model's top-k, rebalance at every new prediction, 10 bps per trade side;
`portfolio_summary.csv`, `portfolio_by_period.csv`):

| 2014-01 to 2026-11 | annual return | Sharpe | worst drop | extra vs pool / yr (95% range) |
|---|---|---|---|---|
| SPY (S&P 500) | 13.3% | 0.81 | -34% | |
| MDY (MidCap 400) | 9.4% | 0.55 | -42% | |
| whole candidate pool, equal weight | 10.4% | 0.59 | -41% | 0 |
| ranks 21-50 (placebo) | 9.3% | 0.50 | -46% | -0.5% |
| top 1 | 12.2% | 0.49 | -60% | +7% (-9 to +23) |
| top 3 | 13.4% | 0.57 | -45% | +5% (-5 to +16) |
| **top 5** | **17.9%** | 0.73 | -41% | +8% (-1 to +19) |
| **top 7** | **19.4%** | 0.81 | -43% | +9% (+1 to +17) |
| **top 10** | **18.6%** | 0.81 | -46% | +8% (+1 to +16) |
| top 15 | 16.1% | 0.71 | -46% | +6% (-1 to +13) |
| top 20 | 17.6% | 0.78 | -41% | +7% (+1 to +14) |
| top 10, weighted by probability | 14.1% | 0.61 | -41% | +5% |
| top 7, weighted by market cap | 20.4% | 0.75 | -52% | +12% |
| top 10, weighted by market cap | 19.8% | 0.76 | -52% | +10% |

Charts: https://claude.ai/artifact/A1zn84H5BpVPeM8TjfMoaZ (data files in `results/backtest/charts/`).

Range = block bootstrap of daily excess returns over the pool (21-day blocks).
Split by period, top 7 / top 10 earn +7% / +6% a year over the pool in 2014-2020 and +12% / +11% in 2021-2026.

Year by year (%, equal weight; 2026 is through Nov 17):

| | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| SPY | 15 | 1 | 12 | 22 | -5 | 31 | 18 | 29 | -18 | 26 | 25 | 18 | 8 |
| pool | 12 | -3 | 17 | 22 | -8 | 32 | 22 | 18 | -26 | 24 | 20 | 14 | 4 |
| top 5 | 23 | -4 | 14 | 27 | -10 | 30 | 59 | 15 | -26 | 34 | 43 | 20 | 34 |
| top 10 | 26 | -9 | 1 | 29 | -6 | 30 | 88 | 19 | -27 | 45 | 42 | 17 | 25 |

What this means:
- The profit does not come from the addition itself. It comes from holding the kind of company S&P
  tends to add (large, growing, profitable, already in the MidCap 400) **all the time**.
- Top 5-10, equal weight, is the sweet spot. Top 1-3 is too concentrated (one bad pick dominates);
  probability weighting concentrates in the top 1-2 names and does worse than equal weight.
- It is not just size or momentum: ranking the same pool by size alone gives top-5 14.6% a year
  (Sharpe 0.57, worst drop -59%); by past-year growth alone 20.0% (Sharpe 0.61, worst drop -83%).
  The model gets similar return with much less risk.
- Risk is higher than the S&P 500 (volatility ~25-28% vs 17%), so per unit of risk it is about level
  with SPY (Sharpe ~0.8). 2020 (+88% for top 10) is a large share of the gain; the model beat the
  pool in 8 of 13 years.

Caveats:
- **Missing prices.** Yahoo has no prices for most delisted companies: 84% of top-10 picks are priced,
  73% of the pool. Missing names are mostly takeovers (CDK, Jarden, VMware, LinkedIn). Pricing them from
  Vanguard's reported holdings prices (`FILL=1`, `runs/backtest_v1/fill_holdings_prices/`) gives top 7
  18.5% vs pool 9.1%, so the gap does not flatter the result. Pricing only survivors adds ~1%/yr to
  the pool versus MDY; compare against the pool, not against MDY.
- Earnings filed between the snapshot and 7 days before the addition can still reach the model
  (small leak); the departing company's sector is known only at announcement (small).
- Rebalance dates follow actual additions (~6.5 per year); no taxes; 10 bps per side.
- Model settings were chosen on 2014-2020 additions, so 2021-2026 is the cleaner test.

Rerun:  `python backtest/prices.py` (`TOP_N=100000 REFRESH=1` for the full pool),
`python backtest/holdings_prices.py`, `python backtest/run_backtest.py`
(`FILL=1`, `RANK_BY=size|growth4q|growth1q`, `ENTRY_MODE=fixed ENTRY=20`, `COST_BPS=` for variants).


### Factor regression: `backtest/factor_regression.py` (2026-11-18)
Regresses daily and monthly portfolio returns on Fama-French 5 factors + momentum (free Ken French files in `data/raw/french/`), Newey-West errors, sample Jan 2014 – Sep 2026 (factor data end). Top 7 equal weight, FF5+MOM, daily: alpha +7.7%/yr (t 1.9), beta 1.05, momentum +0.36, size +0.22, profitability −0.36, investment −0.18. Top 7 minus all candidates: alpha +8.5%/yr (t 2.2). SPY: alpha 0.0, beta 0.99 (sanity check). Output `results/factor_regression/`; slide chart `slide_factor_regression.png`.

### Factor weights over training: `factor_weights.py`
Refits, for each test year 2014–2026, the exact models behind `rolling_v2_predictions` (predictions match to 0.0) and writes `results/factor_weights/` (logit standardized coefficients, XGBoost gain shares). `results/backtest/charts/make_factor_csv.py` turns them into the dashboard's "What the model weighted" heatmap.

## v2 (overnight 2026-11-18): data improvements, all free sources

**Evaluation:** walk-forward. Each test year is predicted by a model trained only on earlier years.
- "Average" is the mean of the conditional logit and the XGBoost ranker.
- The v1 baseline was re-scored with the same method (`runs/v1_baseline/`).

| Average model, 2014–2026 (~205 additions) | Top 1 | Top 3 | Top 5 | Top 10 | Median rank | Log loss |
|---|---|---|---|---|---|---|
| v1 | 8% | 26% | 37% | 51% | 10 | 4.01 |
| **v2** | **25%** | **45%** | **53%** | **64%** | **4** | **3.47** |

| v2 by period | Top 1 | Top 3 | Top 5 | Top 10 | Log loss |
|---|---|---|---|---|---|
| 2014–2020 (126 additions) | 20% | 42% | 48% | 58% | 3.70 |
| 2021–2026 (77 additions) | 34% | 49% | 60% | 73% | 3.09 |

The gain is not noise. A paired bootstrap on the 203 additions both versions cover gives these 95% intervals for v2 minus v1:
- top 5: +15 points (+10 to +21);
- top 10: +12 points (+7 to +18);
- log loss: −0.51 (−0.36 to −0.66).

### What changed
1. **Fixed a leak in candidate pools.**
   - Companies added between the snapshot and the opening were still listed as candidates (e.g. Casey's in a June 2026 pool after its April addition).
   - Companies now drop out if added since the 500 fund's last report, or flagged as members in a report more than 10 days before the effective date.
2. **More snapshot dates.** Vanguard Russell 3000 fund holdings fill the months between the Total Market fund's quarter-ends: Feb/May/Aug/Nov, from SEC N-PORT and HTML filings.
   - Median staleness at an addition is now 45 days (was up to 3+ months).
   - Growth, time listed and time in the MidCap 400 are now measured in calendar time.
3. **Longer history (2000–2010).**
   - Total Market and 500 fund holdings go back to 2000: semiannual to 2004, then quarterly.
   - MidCap 400 and SmallCap 600 membership for 2000–2011 comes from iShares IJH/IJR SEC filings.
   - Pre-2009 market caps are scaled with anchor share counts read from 10-K/10-Q cover pages.
   - Additions before 2011, where Wikipedia is incomplete, are derived from the holdings: a company that newly appears in the 500 fund and was already trading. Per-year counts closely match the GitHub fja05680/sp500 history.
   - Usable additions: 407, up from 250.
4. **Better company→SEC linking.** Linking now runs in this order:
   - CUSIP, via the free leoliu0/cik-cusip-mapping;
   - names seen with that CUSIP;
   - current and former SEC filer names;
   - XBRL entity names.

   Winners linked: 94%, up from 83%. HTML entities and footnote markers in names are now cleaned.
5. **Point-in-time earnings.**
   - Net income comes from SEC companyconcept facts (NetIncomeLoss, ProfitLoss, NetIncomeLossAvailableToCommonStockholdersBasic).
   - Only filings made at least 7 days before the effective date are used, each quarter as first reported.
   - Missing quarters are derived from year-to-date figures.
   - Winners with earnings data, 2011+: 77–100% per year (was 62–100%).
   - XBRL starts in 2009, so 2004–2008 additions have no earnings inputs.
6. **Rule inputs.**
   - multi-class share-structure ban (2017-07-31 to 2023-04-17);
   - estimated public float below S&P's minimum (50% before 2019-04-30, 10% after);
   - "waiting list" time (years continuously above 50% of the minimum while not a member).
7. **Recency weighting.** Training events are weighted with a 3-year half-life.
   - **Why:** S&P's behaviour shifts over time. In 2004–2010 MidCap 400 promotions were about as common as their share of the pool. In 2014–2021 they were 65–80% of winners. In 2022–2025 they fell to 35–50% as more large caps were added directly.
   - **Effect:** log loss on 2014–2020 improved from 3.81 to 3.74.
8. **Rename/re-organisation filter.** A candidate that just appeared under a new name, matches a current member's name and has a similar size is treated as that member renamed (e.g. "ExxonMobil Holdings Corp").

Tried and not adopted (no gain on 2014–2020, decided before looking at 2021–2026):
- interaction terms;
- size relative to the top-5 candidates;
- dropping weak inputs;
- deeper or longer XGBoost models (depth 2 and 80 rounds remains best);
- a hard filter for filers with no US-GAAP earnings: it mostly catches mis-linked US companies, so 9 real winners would be lost.

### Live forecast: `predict_now.py` → `results/next_addition_candidates.csv`
- **Training:** all past additions.
- **Scoring:** the candidate pool as of 2026-11-18 (holdings snapshot 2026-08-31; S&P membership as of 2026-06-30, plus Wikipedia additions since).
- **Probabilities:** the top 5 together hold 56% and the top 10 hold 66%.
- **Leading candidates:** TechnipFMC 34.5%, ATI 13.1%, then about 3% or less each.
- **`rule_flags` column:** marks names that break rules the model cannot see, such as listed under 12 months (SpaceX) or likely foreign filers (Spotify, Nu Holdings).

### Still not covered
- **Trading volume and the liquidity rule:** no free source covers delisted companies.
- **Exact announcement dates:** the snapshot is taken at least 14 days before the effective date instead.
- **Total market cap for multi-class companies:** often understated, because shares outstanding cover one class only (e.g. TKO, EchoStar).
- **Domicile:** no clean test, so foreign filers can still enter pools. They are flagged in the live output.
- **Earnings for 2004–2008 additions:** none, because XBRL starts in 2009.

### Run order (v2)
1. `scrapers/nport.py`, `scrapers/vg_fetch.py` + `vg_parse.py` (holdings);
2. `scrapers/anchors.py` + `scrapers/anchors_text.py` (anchor share counts);
3. `scrapers/events.py`;
4. `scrapers/xbrl_frames.py`;
5. `scrapers/submissions_all.py`;
6. `scrapers/xbrl_concepts.py`. Run it after `enrich.py` has run once, then rerun `enrich.py`.

Then run `build_panel.py`, `build_events.py`, `enrich.py`, `sectors.py`, `eval_rolling.py [first_year last_year tag]` and `predict_now.py`.

Snapshots of this run are in `runs/v2_overnight/`. The free CIK–CUSIP map and the GitHub membership history are in `data/raw/github/`.

---

## v1 results (2026-11-18, single train/test split)

- **Training data:** 171 additions, 2010–2020.
- **Test data:** 79 additions, 2021–2026.
- **Candidates per addition:** median 228 in the test years.
- **Uniform guessing:** gives the true pick about a 0.4% chance.

| Test 2021–2026 | Top 1 | Top 3 | Top 10 | Median rank of true pick | Log loss (lower is better) |
|---|---|---|---|---|---|
| **Conditional logit** | **12.7%** | **31.6%** | **55.7%** | **6** | **3.78** |
| Rule: largest MidCap 400 member first | 15.2% | 30.4% | 48.1% | 33 | n/a (not real probabilities) |
| Rule: largest market cap first | 5.1% | 19.0% | 24.1% | 25 | n/a |
| Uniform guess | 0.4% | 1.3% | 4.4% | ~114 | 5.51 |

### Gradient-boosted trees (XGBoost ranking model, `model_gbt.py`)
- **Settings chosen on 2019–2020 validation events:** pairwise ranking objective, depth 2, 79 trees.
- **Probabilities:** a per-event softmax whose temperature is fitted on the validation events.
- **Final model:** refit on 2010–2020 and tested on the same 79 additions from 2021–2026.

| Test 2021–2026 | Top 1 | Top 3 | Top 10 | Median rank | Log loss |
|---|---|---|---|---|---|
| GBT | 16.5% | 34.2% | 57.0% | 6 | 3.75 |
| Conditional logit | 12.7% | 31.6% | 55.7% | 6 | 3.78 |

- **The GBT is slightly ahead on every measure, but the gap is not significant.** A paired bootstrap over the 79 test events gives these 95% intervals for logit minus GBT:
  - log loss: −0.17 to +0.22;
  - top-1: −13 to +4 points;
  - top-10: −8 to +5 points.
- **The trees mostly use size and profitability:** total and float market cap against the minimum, size rank in the pool, the profitability-rule flag, rank among MidCap 400 members, and time in the MidCap 400.
- **Inputs the trees never split on:** the sector-of-departing-company flag, the SmallCap 600 flag, and the history flags.
- **Running it on macOS without Homebrew's libomp:** add `DYLD_FALLBACK_LIBRARY_PATH=<venv>/lib/python3.x/site-packages/sklearn/.dylibs`. This uses scikit-learn's bundled copy of the library.

What the coefficients say (`results/clogit_coefficients.csv`; standardised):
- **Size relative to S&P's minimum** is the strongest positive input.
- **Rank among MidCap 400 members** matters: the largest MidCap names are favoured, i.e. promotion from the 400.
- **Failing the profitability rule** (by our data) is a clear negative.
- **Smaller positives:** at least 4 quarters of history (seasoned), recent quarterly market-cap growth, and more profitable quarters.
- **Sector balance and "same sector as the departing company"** add almost nothing. The winner was in the departing company's sector only 11.6% of the time, against 9.7% for an average candidate.

## Pipeline

All scripts are in this folder. Run them in order (Python 3, `pip install -r requirements.txt`):

| Step | Script | Output |
|---|---|---|
| S&P 500 changes (Wikipedia "Historical components of the S&P 500") | `scrapers/events.py` | `data/sp500_events.csv` |
| Vanguard holdings 2019+ (SEC N-PORT XML: Total Stock Market, 500, S&P MidCap 400, S&P SmallCap 600) | `scrapers/nport.py` | `data/nport_holdings.csv.gz` |
| Vanguard holdings 2010–2026 (SEC N-Q / N-CSR HTML schedules, with sector headings) | `scrapers/vg_fetch.py`, `vg_parse.py` | `data/vanguard_html_holdings.csv.gz` |
| Mega-cap share counts (SEC XBRL) used to scale fund positions to company market caps | `scrapers/anchors.py` | `data/anchor_shares.csv` |
| Quarterly company panel: float market cap, price, S&P 500 / 400 / 600 membership | `build_panel.py` | `data/panel.csv.gz` |
| One candidate pool per addition | `build_events.py` | `data/choice_rows.csv.gz`, `data/event_qc.csv` |
| Net income and shares outstanding (SEC XBRL frames) | `scrapers/xbrl_frames.py`, `enrich.py` | `data/choice_rows_enriched.csv.gz` |
| SIC codes and former names (SEC submissions) | `scrapers/sic.py` | `data/cik_sic.csv` |
| Sector, sector balance, sector of the departing company | `sectors.py` | (adds columns to the enriched rows) |
| Model and evaluation | `model_clogit.py`, `model_gbt.py` (`SPLIT_DATE` env var, default 2021-01-01) | `results/clogit_*`, `results/gbt_*` |

### How a candidate pool is built
1. **Snapshot:** the latest quarter-end at least 14 days before the effective date. Announcements come about a week before the effective date, and the snapshot must not reflect the announcement.
2. **Pool:**
   - U.S. stocks held by Vanguard Total Stock Market;
   - not in the S&P 500 at the snapshot;
   - estimated float market cap ≥ 40% of S&P's minimum on that date (the rule is 50%; the extra slack absorbs estimation error);
   - partnerships, ETFs, funds and similar excluded.
3. **Winner:** the company that appears in Vanguard's 500 fund by the next quarter-end and whose name matches Wikipedia's added company.
4. **Excluded:**
   - spin-offs from members (added automatically);
   - additions with no snapshot or no match (see `data/event_qc.csv`).

Of 336 additions from 2010 on, 250 were usable. The rest:
- 37 spin-offs (excluded on purpose);
- 14 with no usable snapshot;
- 13 not found in the panel;
- 12 already held by the 500 fund at the snapshot;
- 6 below the pool cut;
- 4 not in the fund by the next quarter.

### Inputs used
- **Size:**
  - log(float market cap ÷ S&P minimum) and log(total market cap ÷ minimum);
  - size rank in the pool;
  - size rank among MidCap 400 members.
- **Momentum:** 1-quarter and 4-quarter market-cap growth, with missing flags.
- **Index membership:**
  - in the MidCap 400 or SmallCap 600 now;
  - number of quarters in the MidCap 400;
  - previously in the S&P 500.
- **History:** seasoned (4+ quarters of history).
- **Profitability:**
  - fails the profitability rule (last 4 quarters' net income > 0 and latest quarter > 0);
  - profitable quarters out of the last 8;
  - earnings yield;
  - earnings-data-missing flag.
- **Sector:** sector-weight gap (S&P 1500 vs S&P 500) and same sector as the departing company.

## Caveats (data built from free public sources)
- **Market caps are estimated.**
  - Float market cap = Vanguard position ÷ the share of each company the fund owns. That share is calibrated each quarter on 8 mega-caps and is stable at 1–3%.
  - Total market cap = price × SEC shares outstanding, where linked.
  - **Snapshots are quarterly,** so a company's size can be up to about 3 months stale at an addition.
- **Matching by company name.**
  - Wikipedia → holdings, holdings across years, and holdings → SEC filers are all matched by name.
  - Renamed companies can fail to link: SEC frames carry only the current name.
  - **Earnings data exists for 72% of winners.**
- **Earnings come from SEC XBRL "frames",** which hold the latest filed values. Restatements therefore leak in slightly; they aren't the figures as first reported. Only quarters ending ≥ 60 days before the addition are used.
- **Liquidity is not used;** there's no trading-volume data.
- **Sectors:**
  - Sectors come from GICS headings in Vanguard's S&P fund reports, falling back to the Total Market fund's ICB-style headings, then SEC SIC codes.
  - The S&P 1500 sector mix is approximated with fixed 82/12/6 weights for the 500, 400 and 600.
- **Wikipedia's change list** is the event source. It looks complete from 2011.
- **Survivorship:** there's no survivorship bias in the universe. Delisted and acquired companies are present because the source is fund holdings.
