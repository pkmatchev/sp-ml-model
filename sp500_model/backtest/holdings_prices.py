"""
Fallback prices for candidates Yahoo does not have (mostly delisted/acquired companies):
the price Vanguard reported in its holdings (N-PORT price; value/shares in N-Q/N-CSR),
one point per report date (monthly to quarterly), keyed by normalized company name.
Not dividend-adjusted; a company that leaves the holdings is held flat at its last price.

Writes data/backtest/holdings_prices.csv.gz (wide: date x "H:<name key>").
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from build_panel import name_key  # noqa: E402

DATA = ROOT / "data"


def main() -> None:
    tm = pd.read_csv(DATA / "backtest/ticker_map.csv")
    need = set(tm[tm.ticker.isna()].name.map(name_key))
    n = pd.read_csv(DATA / "nport_holdings.csv.gz", usecols=["period_end", "name", "price", "asset_cat", "units"])
    n = n[(n.asset_cat == "EC") & (n.units == "NS")][["period_end", "name", "price"]]
    h = pd.read_csv(DATA / "vanguard_html_holdings.csv.gz", usecols=["period_end", "name", "shares", "value_usd"])
    h = h[(h.shares > 0) & (h.value_usd > 0)]
    h["price"] = h.value_usd / h.shares
    a = pd.concat([n, h[["period_end", "name", "price"]]])
    a["key"] = a.name.map(name_key)
    a = a[a.key.isin(need) & (a.price > 0)]
    a["period_end"] = pd.to_datetime(a.period_end)
    w = a.groupby(["period_end", "key"]).price.median().unstack()
    w.columns = ["H:" + k for k in w.columns]
    w.to_csv(DATA / "backtest/holdings_prices.csv.gz")
    print(f"{w.shape[1]} of {len(need)} missing names have holdings prices, {w.shape[0]} report dates")


if __name__ == "__main__":
    main()
