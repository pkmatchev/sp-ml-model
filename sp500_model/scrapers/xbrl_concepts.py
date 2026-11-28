"""
Point-in-time quarterly earnings per candidate company from SEC XBRL "companyconcept"
(every reported fact with its filing date), for the CIKs that appear in the choice rows.

Concepts tried, in order: NetIncomeLoss, ProfitLoss,
NetIncomeLossAvailableToCommonStockholdersBasic.

Output data/xbrl_ni_facts.csv: cik, concept, start, end, val, filed, form, fy, fp
(one row per reported fact; the same quarter appears once per filing that reported it,
so "as first reported" = earliest `filed` for a given (start, end)).
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "concepts"
RAW.mkdir(parents=True, exist_ok=True)
UA = {"User-Agent": "research-script admin@example.com"}
CONCEPTS = ["NetIncomeLoss", "ProfitLoss", "NetIncomeLossAvailableToCommonStockholdersBasic"]


def fetch(cik: int, concept: str) -> dict:
    p = RAW / f"{cik}_{concept}.json"
    if not p.exists():
        url = f"https://data.sec.gov/api/xbrl/companyconcept/CIK{cik:010d}/us-gaap/{concept}.json"
        for _ in range(3):
            try:
                r = requests.get(url, headers=UA, timeout=60)
                break
            except requests.RequestException:
                time.sleep(3)
        time.sleep(0.13)
        p.write_text(r.text if r.status_code == 200 else "{}")
    try:
        return json.loads(p.read_text() or "{}")
    except json.JSONDecodeError:
        return {}


def main() -> None:
    rows = pd.read_csv(ROOT / "data" / "choice_rows_enriched.csv.gz", usecols=["cik"], low_memory=False)
    ciks = sorted(rows.cik.dropna().astype(int).unique())
    out = []
    for i, c in enumerate(ciks):
        for concept in CONCEPTS:
            d = fetch(c, concept)
            for u in d.get("units", {}).get("USD", []):
                if "start" not in u:
                    continue
                out.append({"cik": c, "concept": concept, "start": u["start"], "end": u["end"],
                            "val": u["val"], "filed": u.get("filed"), "form": u.get("form"),
                            "fy": u.get("fy"), "fp": u.get("fp")})
        if i % 250 == 0:
            print(i, len(ciks), len(out), flush=True, file=sys.stderr)
    pd.DataFrame(out).to_csv(ROOT / "data" / "xbrl_ni_facts.csv.gz", index=False)


if __name__ == "__main__":
    main()
