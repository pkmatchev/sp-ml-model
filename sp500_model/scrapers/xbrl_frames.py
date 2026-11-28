"""
SEC XBRL "frames": one value per filer per calendar period.
  - us-gaap NetIncomeLoss, 3-month quarters (CYyyyyQn) and fiscal years (CYyyyy)
  - dei EntityCommonStockSharesOutstanding, instants (CYyyyyQnI)

Output
  data/xbrl_net_income.csv : cik, entity, period (e.g. 2020Q1), kind (Q/FY), end, val, accn
  data/xbrl_shares.csv     : cik, entity, period (2020Q1 instant), end, val

Caveat: frames return the latest filed value for each period, so restatements are
included (not strictly "as first reported").
"""
from __future__ import annotations

import json
import time
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "frames"
RAW.mkdir(parents=True, exist_ok=True)
UA = {"User-Agent": "research-script admin@example.com"}


def frame(taxonomy: str, concept: str, unit: str, period: str) -> list[dict]:
    p = RAW / f"{concept}_{period}.json"
    if not p.exists():
        url = f"https://data.sec.gov/api/xbrl/frames/{taxonomy}/{concept}/{unit}/{period}.json"
        r = requests.get(url, headers=UA, timeout=120)
        time.sleep(0.15)
        p.write_text(r.text if r.status_code == 200 else "{}")
    d = json.loads(p.read_text() or "{}")
    return d.get("data", [])


def main() -> None:
    ni, sh = [], []
    for y in range(2009, 2027):
        for q in range(1, 5):
            per = f"CY{y}Q{q}"
            for r in frame("us-gaap", "NetIncomeLoss", "USD", per):
                ni.append({"cik": r["cik"], "entity": r["entityName"], "period": f"{y}Q{q}", "kind": "Q",
                           "end": r["end"], "val": r["val"], "accn": r["accn"]})
            for r in frame("dei", "EntityCommonStockSharesOutstanding", "shares", per + "I"):
                sh.append({"cik": r["cik"], "entity": r["entityName"], "period": f"{y}Q{q}",
                           "end": r["end"], "val": r["val"]})
        for r in frame("us-gaap", "NetIncomeLoss", "USD", f"CY{y}"):
            ni.append({"cik": r["cik"], "entity": r["entityName"], "period": f"{y}", "kind": "FY",
                       "end": r["end"], "val": r["val"], "accn": r["accn"]})
        print(y, len(ni), len(sh), flush=True)
    pd.DataFrame(ni).to_csv(ROOT / "data" / "xbrl_net_income.csv", index=False)
    pd.DataFrame(sh).to_csv(ROOT / "data" / "xbrl_shares.csv", index=False)


if __name__ == "__main__":
    main()
