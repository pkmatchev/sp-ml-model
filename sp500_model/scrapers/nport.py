"""
Download and parse Vanguard NPORT-P filings (2019+) for the funds we use as
point-in-time universes:
  TSM     Vanguard Total Stock Market Index Fund   CIK 36405  S000002848
  VFIAX500 Vanguard 500 Index Fund                 CIK 36405  S000002839
  MID400  Vanguard S&P Mid-Cap 400 Index Fund      CIK 891190 S000030014
  SML600  Vanguard S&P Small-Cap 600 Index Fund    CIK 891190 S000030017

Output: data/nport_holdings.csv.gz with one row per fund x period x holding:
  fund, period_end, accession, name, title, cusip, isin, lei, shares, value_usd,
  pct_val, asset_cat, issuer_cat, inv_country, price
Raw XML is cached under data/raw/nport/ so reruns don't refetch.
"""
from __future__ import annotations

import gzip
import json
import re
import sys
import time
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "nport"
RAW.mkdir(parents=True, exist_ok=True)
UA = {"User-Agent": "research-script admin@example.com"}

FUNDS = {
    "S000002848": "TSM",
    "S000002839": "VFIAX500",
    "S000030014": "MID400",
    "S000030017": "SML600",
    "S000030006": "R3000",
}
CIKS = [36405, 891190, 1021882]

_last = [0.0]


def get(url: str, headers: dict | None = None) -> requests.Response:
    wait = 0.15 - (time.time() - _last[0])
    if wait > 0:
        time.sleep(wait)
    for attempt in range(5):
        r = requests.get(url, headers={**UA, **(headers or {})}, timeout=60)
        _last[0] = time.time()
        if r.status_code in (200, 206):
            return r
        time.sleep(2 * (attempt + 1))
    r.raise_for_status()
    return r


def list_nport_filings(cik: int) -> list[dict]:
    cache = RAW / f"submissions_{cik}.json"
    if not cache.exists():
        cache.write_text(get(f"https://data.sec.gov/submissions/CIK{cik:010d}.json").text)
    d = json.loads(cache.read_text())
    pages = [d["filings"]["recent"]]
    for f in d["filings"].get("files", []):
        p = RAW / f["name"]
        if not p.exists():
            p.write_text(get(f"https://data.sec.gov/submissions/{f['name']}").text)
        pages.append(json.loads(p.read_text()))
    out = []
    for r in pages:
        for i, form in enumerate(r["form"]):
            if form == "NPORT-P":
                out.append({"cik": cik, "acc": r["accessionNumber"][i], "report_date": r["reportDate"][i]})
    return out


def series_of(cik: int, acc: str) -> str | None:
    """Cheap check of a filing's series id using a byte-range request."""
    cache = RAW / f"series_{acc}.txt"
    if cache.exists():
        return cache.read_text() or None
    url = f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc.replace('-', '')}/primary_doc.xml"
    txt = get(url, {"Range": "bytes=0-6000"}).text
    m = re.search(r"<seriesId>([^<]+)</seriesId>", txt)
    sid = m.group(1) if m else ""
    cache.write_text(sid)
    return sid or None


def fetch_xml(cik: int, acc: str) -> str:
    p = RAW / f"{acc}.xml.gz"
    if p.exists():
        return gzip.decompress(p.read_bytes()).decode("utf-8", "replace")
    url = f"https://www.sec.gov/Archives/edgar/data/{cik}/{acc.replace('-', '')}/primary_doc.xml"
    txt = get(url).text
    p.write_bytes(gzip.compress(txt.encode()))
    return txt


def tag(block: str, t: str) -> str | None:
    m = re.search(rf"<{t}>([^<]*)</{t}>", block)
    return m.group(1).strip() if m else None


def parse(txt: str, fund: str, acc: str) -> pd.DataFrame:
    period = tag(txt, "repPdDate")
    rows = []
    for b in re.findall(r"<invstOrSec>(.*?)</invstOrSec>", txt, re.S):
        isin = re.search(r'<isin value="([^"]+)"', b)
        rows.append({
            "fund": fund, "period_end": period, "accession": acc,
            "name": tag(b, "name"), "title": tag(b, "title"), "cusip": tag(b, "cusip"),
            "isin": isin.group(1) if isin else None, "lei": tag(b, "lei"),
            "shares": float(tag(b, "balance") or "nan"), "units": tag(b, "units"),
            "value_usd": float(tag(b, "valUSD") or "nan"), "pct_val": float(tag(b, "pctVal") or "nan"),
            "asset_cat": tag(b, "assetCat"), "issuer_cat": tag(b, "issuerCat"),
            "inv_country": tag(b, "invCountry"),
        })
    df = pd.DataFrame(rows)
    df["price"] = df["value_usd"] / df["shares"]
    return df


def main() -> None:
    frames = []
    for cik in CIKS:
        filings = list_nport_filings(cik)
        print(f"CIK {cik}: {len(filings)} NPORT-P filings", file=sys.stderr)
        for f in filings:
            sid = series_of(cik, f["acc"])
            if sid not in FUNDS:
                continue
            txt = fetch_xml(cik, f["acc"])
            df = parse(txt, FUNDS[sid], f["acc"])
            print(f"  {FUNDS[sid]:9} {df.period_end.iloc[0] if len(df) else '?'} {len(df):5d} rows", file=sys.stderr)
            frames.append(df)
    out = pd.concat(frames, ignore_index=True)
    # amendments / duplicates: keep the latest accession per fund x period
    out = out.sort_values("accession")
    last = out.groupby(["fund", "period_end"])["accession"].transform("max")
    out = out[out["accession"] == last]
    out.to_csv(ROOT / "data" / "nport_holdings.csv.gz", index=False)
    print(out.groupby("fund").period_end.agg(["min", "max", "nunique"]), file=sys.stderr)


if __name__ == "__main__":
    main()
