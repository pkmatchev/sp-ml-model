"""
Shares outstanding over time for a few mega-cap "anchor" companies, from SEC
XBRL (dei:EntityCommonStockSharesOutstanding, reported on each 10-K/10-Q cover).

Used to estimate what fraction of each company's float the Vanguard Total Stock
Market fund owns at each quarter-end (fund shares held / company shares), so that
fund position values can be scaled up to company market caps.

Output: data/anchor_shares.csv with cik, name, as_of, shares_out, filed.
"""
from __future__ import annotations

import json
import time
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "xbrl"
RAW.mkdir(parents=True, exist_ok=True)
UA = {"User-Agent": "research-script admin@example.com"}

# Widely held, single share class, ~100% float. (name pattern used to find them in holdings)
ANCHORS = {
    320193: "apple",
    789019: "microsoft",
    200406: "johnson & johnson",
    80424: "procter & gamble",
    34088: "exxon mobil",
    21344: "coca-cola",
    310158: "merck",
    77476: "pepsico",
}


def main() -> None:
    rows = []
    for cik, name in ANCHORS.items():
        p = RAW / f"dei_shares_{cik}.json"
        if not p.exists():
            url = f"https://data.sec.gov/api/xbrl/companyconcept/CIK{cik:010d}/dei/EntityCommonStockSharesOutstanding.json"
            p.write_text(requests.get(url, headers=UA, timeout=60).text)
            time.sleep(0.2)
        d = json.loads(p.read_text())
        for unit_rows in d["units"].values():
            for r in unit_rows:
                rows.append({"cik": cik, "name": name, "as_of": r["end"], "shares_out": r["val"], "filed": r["filed"]})
    df = pd.DataFrame(rows).drop_duplicates(["cik", "as_of"]).sort_values(["cik", "as_of"])
    df.to_csv(ROOT / "data" / "anchor_shares.csv", index=False)
    print(df.groupby("name").as_of.agg(["min", "max", "count"]))


if __name__ == "__main__":
    main()
