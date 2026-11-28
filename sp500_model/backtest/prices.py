"""
Ticker mapping and daily prices for the backtest (free: SEC ticker list + Yahoo Finance).

For every candidate ranked in the top N of an addition event (walk-forward predictions in
results/rolling_v2_predictions.csv.gz) find a ticker, in this order:
  1. the event's own winner: the ticker in the event id (from Wikipedia);
  2. a name match against companies added to / removed from the S&P 500 (Wikipedia);
  3. SEC's current CIK -> ticker list;
  4. tickers in SEC submissions (data/filer_meta.csv).
Then download daily prices from Yahoo and accept a ticker for an event only if Yahoo's
unadjusted close near the holdings report date is within 20% of the price Vanguard reported
(guards against reused tickers and wrong matches).

Writes data/backtest/ticker_map.csv and data/backtest/prices.csv.gz (adjusted close, wide).
Delisted companies are mostly missing from Yahoo; coverage is reported, not hidden.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yfinance as yf

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from build_panel import name_key  # noqa: E402

DATA = ROOT / "data"
OUT = DATA / "backtest"
OUT.mkdir(exist_ok=True)
TOP_N = int(os.environ.get("TOP_N", "25"))
BENCH = ["SPY", "MDY", "IJH", "RSP", "IJR"]


def candidates() -> pd.DataFrame:
    p = pd.read_csv(ROOT / "results/rolling_v2_predictions.csv.gz", parse_dates=["event_date"])
    p["rank"] = p.groupby("event_id").p_avg.rank(ascending=False, method="first")
    p = p[(p["rank"] <= TOP_N) | (p.chosen == 1)]
    d = pd.read_csv(DATA / "choice_rows_enriched.csv.gz", low_memory=False,
                    usecols=["event_id", "name", "cik", "price", "period_end"])
    c = p.merge(d, on=["event_id", "name"], how="left")
    # N-Q/N-CSR holdings (before 2019) have no price column: price = value / shares
    h = pd.read_csv(DATA / "vanguard_html_holdings.csv.gz", usecols=["period_end", "name", "shares", "value_usd"])
    h = h[(h.shares > 0) & (h.value_usd > 0)]
    h["price_h"] = h.value_usd / h.shares
    h = h.groupby(["period_end", "name"]).price_h.median().reset_index()
    c = c.merge(h, on=["period_end", "name"], how="left")
    c["price"] = c.price.fillna(c.price_h)
    return c.drop(columns="price_h")


def ticker_sources(c: pd.DataFrame) -> pd.DataFrame:
    c = c.copy()
    c["key"] = c.name.map(name_key)
    wiki = pd.read_csv(DATA / "sp500_changes_raw.csv")
    w = pd.concat([wiki[["added_name", "added_ticker"]].set_axis(["n", "t"], axis=1),
                   wiki[["removed_name", "removed_ticker"]].set_axis(["n", "t"], axis=1)]).dropna()
    w["key"] = w.n.map(name_key)
    wmap = w.drop_duplicates("key").set_index("key").t
    sec = json.load(open(DATA / "raw/prices/sec_company_tickers.json"))
    secmap = pd.DataFrame(sec.values()).drop_duplicates("cik_str").set_index("cik_str").ticker
    fm = pd.read_csv(DATA / "filer_meta.csv").dropna(subset=["tickers"]).set_index("cik").tickers
    cik = c.cik.astype("Int64")
    c["t_event"] = np.where(c.chosen == 1, c.event_id.str.split("_", n=1).str[1], None)
    c["t_wiki"] = c.key.map(wmap)
    c["t_sec"] = cik.map(secmap)
    c["t_meta"] = cik.map(fm).astype(object).map(lambda s: s.split(",")[0] if isinstance(s, str) else None)
    return c


def yahoo(t: str) -> str:
    return t.replace(".", "-").strip().upper()


def download(tickers: list[str]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Adjusted close and split-unadjusted close (Yahoo 'Close' is split-adjusted)."""
    adj, raw = {}, {}
    chunks = [tickers[i:i + 80] for i in range(0, len(tickers), 80)]
    for i, ch in enumerate(chunks):
        df = yf.download(ch, start="2013-01-01", end="2026-11-18", auto_adjust=False,
                         actions=True, progress=False, threads=True, group_by="ticker")
        for t in ch:
            if t not in df.columns.get_level_values(0):
                continue
            g = df[t].dropna(subset=["Close"])
            if g.empty:
                continue
            split = g["Stock Splits"].replace(0, 1.0).fillna(1.0)
            # factor applied to price at t = product of splits strictly after t
            after = split[::-1].cumprod()[::-1].shift(-1).fillna(1.0)
            adj[t] = g["Adj Close"]
            raw[t] = g["Close"] * after
        print(f"chunk {i + 1}/{len(chunks)}: {len(adj)} tickers with data", flush=True)
    return pd.DataFrame(adj), pd.DataFrame(raw)


def main() -> None:
    c = ticker_sources(candidates())
    cols = ["t_event", "t_wiki", "t_sec", "t_meta"]
    allt = sorted({yahoo(t) for col in cols for t in c[col].dropna()} | set(BENCH))
    print(f"{len(c)} candidate rows, {len(allt)} distinct tickers to try")
    cache = OUT / "yahoo_cache.pkl"
    if cache.exists():
        adj, raw = pd.read_pickle(cache)
        missing = [t for t in allt if t not in adj]
        if missing and os.environ.get("REFRESH"):
            a2, r2 = download(missing)
            adj, raw = adj.join(a2, how="outer"), raw.join(r2, how="outer")
    else:
        adj, raw = download(allt)
    pd.to_pickle((adj, raw), cache)

    # pick the first source whose Yahoo price matches the reported holdings price
    c["period_end"] = pd.to_datetime(c.period_end)
    chosen, src = [], []
    for r in c.itertuples():
        pick, how = None, None
        for col in cols:
            t = getattr(r, col)
            if not isinstance(t, str):
                continue
            t = yahoo(t)
            if t not in raw or pd.isna(r.price) or pd.isna(r.period_end):
                continue
            s = raw[t].dropna()
            s = s[(s.index >= r.period_end - pd.Timedelta(days=5)) & (s.index <= r.period_end + pd.Timedelta(days=1))]
            if len(s) and abs(np.log(s.iloc[-1] / r.price)) < np.log(1.2):
                pick, how = t, col
                break
        chosen.append(pick)
        src.append(how)
    c["ticker"], c["ticker_src"] = chosen, src
    keep = ["event_id", "event_date", "name", "cik", "chosen", "rank", "p_avg", "test_year",
            "period_end", "price", "ticker", "ticker_src"] + cols
    c[keep].to_csv(OUT / "ticker_map.csv", index=False)
    used = sorted(set(c.ticker.dropna()) | set(BENCH))
    adj[[t for t in used if t in adj]].to_csv(OUT / "prices.csv.gz")

    print("\ncoverage (matched ticker with price):")
    for k in (3, 5, 10, 25):
        print(f"  top{k:<3} {c[c['rank'] <= k].ticker.notna().mean():.1%}")
    print(f"  winners {c[c.chosen == 1].ticker.notna().mean():.1%}")
    print(c.ticker_src.value_counts(dropna=False).to_string())


if __name__ == "__main__":
    main()
