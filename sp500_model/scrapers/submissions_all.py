"""SEC submissions metadata (name, former names, tickers, SIC) for every filer that reports
shares outstanding in XBRL frames. Output: data/filer_meta.csv (one row per cik) and
data/filer_names.csv (cik, name, from, to) including former names."""
import json, time, sys
from pathlib import Path
import pandas as pd, requests
ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "submissions"; RAW.mkdir(parents=True, exist_ok=True)
UA = {"User-Agent": "research-script admin@example.com"}
ni = pd.read_csv(ROOT / "data" / "xbrl_net_income.csv", usecols=["cik", "val"])
big = set(ni[ni.val.abs() >= 5e7].cik)          # filers large enough to matter for S&P candidates
ciks = sorted(set(pd.read_csv(ROOT / "data" / "xbrl_shares.csv", usecols=["cik"]).cik) & big)
meta, names = [], []
for i, c in enumerate(ciks):
    p = RAW / f"{c}.json"
    if not p.exists():
        for _ in range(3):
            try:
                r = requests.get(f"https://data.sec.gov/submissions/CIK{c:010d}.json", headers=UA, timeout=60)
                break
            except requests.RequestException:
                time.sleep(3)
        time.sleep(0.12)
        d = r.json() if r.status_code == 200 else {}
        p.write_text(json.dumps({k: d.get(k) for k in ("cik", "name", "sic", "sicDescription", "tickers", "exchanges", "formerNames", "stateOfIncorporation")}))
    d = json.loads(p.read_text())
    meta.append({"cik": c, "name": d.get("name"), "sic": d.get("sic"), "sic_desc": d.get("sicDescription"),
                 "tickers": "|".join(t for t in (d.get("tickers") or []) if t),
                 "exchanges": "|".join(t for t in (d.get("exchanges") or []) if t),
                 "state_inc": d.get("stateOfIncorporation")})
    if d.get("name"):
        names.append({"cik": c, "name": d["name"], "from": None, "to": None})
    for f in d.get("formerNames") or []:
        names.append({"cik": c, "name": f.get("name"), "from": (f.get("from") or "")[:10], "to": (f.get("to") or "")[:10]})
    if i % 1000 == 0: print(i, len(ciks), flush=True)
pd.DataFrame(meta).to_csv(ROOT / "data" / "filer_meta.csv", index=False)
pd.DataFrame(names).to_csv(ROOT / "data" / "filer_names.csv", index=False)
