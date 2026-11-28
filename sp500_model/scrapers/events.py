"""
S&P 500 change events from Wikipedia ("Historical components of the S&P 500",
fetched 2026-11-17). Output data/sp500_events.csv: one row per added company:
  event_date, added_ticker, added_name, removed_ticker, removed_name, reason, reason_type
Wikipedia is reasonably complete from 2011 onward and sparse for 2006-2010.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "wiki"
RAW.mkdir(parents=True, exist_ok=True)
URL = "https://en.wikipedia.org/wiki/Historical_components_of_the_S%26P_500"


def reason_type(r: str) -> str:
    r = (r or "").lower()
    if "spin" in r:
        return "spinoff"
    if any(k in r for k in ("acquir", "merg", "bought", "purchas", "take private", "taken private", "buyout")):
        return "acquisition"
    if "market cap" in r or "rebalanc" in r or "index" in r:
        return "market_cap"
    if "bankrupt" in r or "delist" in r:
        return "delisting"
    return "other"


def main() -> None:
    html = RAW / "historical_components_sp500.html"
    if not html.exists():
        html.write_text(requests.get(URL, headers={"User-Agent": "research-script/1.0"}, timeout=60).text)
    t = pd.read_html(html)[0]
    t.columns = ["event_date", "added_ticker", "added_name", "removed_ticker", "removed_name", "reason", "refs"]
    t["event_date"] = pd.to_datetime(t["event_date"], errors="coerce")
    t["reason"] = t["reason"].fillna("").map(lambda s: re.sub(r"\[\d+\]", "", s).strip())
    t["reason_type"] = t["reason"].map(reason_type)
    t = t.dropna(subset=["event_date"]).drop(columns="refs")
    t.to_csv(ROOT / "data" / "sp500_changes_raw.csv", index=False)
    adds = t.dropna(subset=["added_ticker"]).sort_values("event_date")
    adds.to_csv(ROOT / "data" / "sp500_events.csv", index=False)
    print(f"{len(t)} change rows, {len(adds)} additions; "
          f"{(adds.event_date.dt.year >= 2011).sum()} additions since 2011", file=sys.stderr)
    print(adds.reason_type.value_counts().to_string(), file=sys.stderr)


if __name__ == "__main__":
    main()
