"""SIC industry code per SEC filer (for every CIK we link to). Output data/cik_sic.csv."""
import json, time, sys
from pathlib import Path
import pandas as pd, requests
ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "submissions"; RAW.mkdir(parents=True, exist_ok=True)
UA = {"User-Agent": "research-script admin@example.com"}
ciks = sorted(set(pd.read_csv(ROOT / "data" / "xbrl_shares.csv", usecols=["cik"]).cik)
              | set(pd.read_csv(ROOT / "data" / "xbrl_net_income.csv", usecols=["cik"]).cik))
import sys as _s; _s.path.insert(0, str(ROOT))
from enrich import name_to_cik
k2c = name_to_cik()
panel_keys = set(pd.read_csv(ROOT / "data" / "panel.csv.gz", usecols=["key", "est_float_mcap"]).query("est_float_mcap > 1e9").key)
want = {k2c[k] for k in panel_keys if k in k2c}
rows = []
for i, c in enumerate(sorted(want)):
    p = RAW / f"{c}.json"
    if not p.exists():
        r = requests.get(f"https://data.sec.gov/submissions/CIK{c:010d}.json", headers=UA, timeout=60)
        time.sleep(0.12)
        d = r.json() if r.status_code == 200 else {}
        p.write_text(json.dumps({k: d.get(k) for k in ("cik", "name", "sic", "sicDescription", "tickers", "exchanges", "formerNames", "stateOfIncorporation")}))
    d = json.loads(p.read_text())
    rows.append({"cik": c, "sic": d.get("sic"), "sic_desc": d.get("sicDescription"),
                 "tickers": "|".join(t for t in (d.get("tickers") or []) if t), "exchanges": "|".join(t for t in (d.get("exchanges") or []) if t),
                 "former_names": "|".join(x["name"] for x in (d.get("formerNames") or []))})
    if i % 500 == 0: print(i, len(want), flush=True)
pd.DataFrame(rows).to_csv(ROOT / "data" / "cik_sic.csv", index=False)
