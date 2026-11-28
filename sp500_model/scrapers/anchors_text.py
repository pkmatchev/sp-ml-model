"""
Pre-XBRL (2000-2009) shares outstanding for the anchor companies, read from the cover page
of their 10-K / 10-Q filings ("... shares of common stock outstanding as of <date>").
Appends to data/anchor_shares.csv (source='cover_text'); XBRL rows are kept as they are.
"""
from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "anchor_text"
RAW.mkdir(parents=True, exist_ok=True)
UA = {"User-Agent": "research-script admin@example.com"}
sys.path.insert(0, str(ROOT / "scrapers"))
from anchors import ANCHORS  # noqa: E402

NUM = re.compile(r"(\d{1,3}(?:,\d{3}){2,4})")


def get(url: str) -> str:
    for _ in range(3):
        try:
            r = requests.get(url, headers=UA, timeout=60)
            time.sleep(0.3)
            return r.text if r.status_code == 200 else ""
        except requests.RequestException:
            time.sleep(3)
    return ""


def filings(cik: int) -> list[dict]:
    p = RAW / f"sub_{cik}.json"
    if not p.exists():
        p.write_text(get(f"https://data.sec.gov/submissions/CIK{cik:010d}.json"))
    d = json.loads(p.read_text())
    pages = [d["filings"]["recent"]]
    for f in d["filings"].get("files", []):
        q = RAW / f["name"]
        if not q.exists():
            q.write_text(get(f"https://data.sec.gov/submissions/{f['name']}"))
        pages.append(json.loads(q.read_text()))
    out = []
    for r in pages:
        for i, form in enumerate(r["form"]):
            if form in ("10-K", "10-Q", "10-K405") and "2000-01-01" <= r["filingDate"][i] <= "2010-03-31":
                out.append({"acc": r["accessionNumber"][i], "doc": r["primaryDocument"][i],
                            "filed": r["filingDate"][i], "period": r["reportDate"][i], "form": form})
    return out


def cover_shares(text: str) -> int | None:
    t = re.sub(r"<[^>]+>", " ", text)
    t = re.sub(r"&nbsp;|&#160;|\s+", " ", t)[:20000]          # cover page is near the top
    m = re.search(r"outstanding", t, re.I)
    best = None
    for mm in re.finditer(r"outstanding", t, re.I):
        window = t[max(0, mm.start() - 400): mm.end() + 400]
        nums = [int(x.replace(",", "")) for x in NUM.findall(window)]
        nums = [n for n in nums if 1e8 <= n <= 5e10]
        if nums:
            best = max(nums)
            break
    return best if m else None


def main() -> None:
    rows = []
    for cik, name in ANCHORS.items():
        for f in filings(cik):
            p = RAW / f"{f['acc']}.txt"
            if not p.exists():
                doc = f["doc"] or ""
                url = (f"https://www.sec.gov/Archives/edgar/data/{cik}/{f['acc'].replace('-', '')}/{doc}"
                       if doc else f"https://www.sec.gov/Archives/edgar/data/{cik}/{f['acc']}.txt")
                p.write_text(get(url)[:400000])
            n = cover_shares(p.read_text())
            if n:
                # shares are stated "as of" a date shortly after the period end; use the filing date
                rows.append({"cik": cik, "name": name, "as_of": f["filed"], "shares_out": n,
                             "filed": f["filed"], "source": "cover_text"})
        print(name, sum(r["cik"] == cik for r in rows), flush=True)
    new = pd.DataFrame(rows)
    old = pd.read_csv(ROOT / "data" / "anchor_shares.csv")
    old = old[old.get("source", pd.Series("xbrl", index=old.index)).fillna("xbrl") != "cover_text"]
    old["source"] = "xbrl"
    allr = pd.concat([old, new], ignore_index=True).sort_values(["cik", "as_of"])
    allr.to_csv(ROOT / "data" / "anchor_shares.csv", index=False)


if __name__ == "__main__":
    main()
