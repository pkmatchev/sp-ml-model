"""Download (with on-disk cache) Vanguard N-Q / N-CSR / N-CSRS (and older N-30D)
filings for the registrants in CIKS:
  Vanguard Index Funds (CIK 36405; TSM, 500), Vanguard Admiral Funds
  (CIK 891190; MID400, SML600), Vanguard Scottsdale Funds (CIK 1021882; R3000),
  iShares Trust (CIK 1100663; IJH = S000004307, IJR = S000004313 -> MID400_ISH, SML600_ISH).
For multi-fund registrants (iShares) a filing is kept only if its period-end month is in
the fund's fiscal-quarter months and, when the EDGAR index lists series IDs (2006+),
one of the wanted series is among them.
Usage: python -I vg_fetch.py <cache_dir> [--list-only]
"""
import json, os, sys, time, re, requests
UA = {'User-Agent': 'research-script admin@example.com'}
CACHE = sys.argv[1]
# cik -> (submissions pages, earliest filing date, latest filing date[, wanted series, period months])
CIKS = {36405: (['CIK0000036405.json', 'CIK0000036405-submissions-001.json'], '2000-08-01', '9999'),
        891190: (['CIK0000891190.json', 'CIK0000891190-submissions-001.json'], '2010-06-01', '9999'),
        1021882: (['CIK0001021882.json', 'CIK0001021882-submissions-001.json'], '2010-06-01', '9999'),
        1100663: (['CIK0001100663-submissions-011.json', 'CIK0001100663-submissions-012.json'],
                  '2000-01-01', '2011-09-01', {'S000004307', 'S000004313'}, {'03', '06', '09', '12'})}
FORMS = ('N-Q', 'N-CSR', 'N-CSRS', 'N-Q/A', 'N-CSRS/A', 'N-CSR/A', 'N-30D', 'N-30D/A')
_last = [0.0]

def get(url, path):
    if os.path.exists(path) and os.path.getsize(path) > 0:
        return open(path, 'rb').read()
    dt = time.time() - _last[0]
    if dt < 0.34: time.sleep(0.34 - dt)   # ~3 req/s
    for k in range(5):
        r = requests.get(url, headers=UA, timeout=120)
        _last[0] = time.time()
        if r.status_code == 200: break
        time.sleep(2 + 3 * k)
    r.raise_for_status()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'wb').write(r.content)
    return r.content

def filings():
    out = []
    for cik, spec in CIKS.items():
        files, lo, hi = spec[:3]
        months = spec[4] if len(spec) > 4 else None
        for f in files:
            d = json.loads(get('https://data.sec.gov/submissions/' + f, os.path.join(CACHE, f)))
            r = d['filings']['recent'] if 'filings' in d else d
            for i in range(len(r['form'])):
                if r['form'][i] in FORMS and lo <= r['filingDate'][i] < hi and (
                        months is None or r['reportDate'][i][5:7] in months):
                    out.append(dict(cik=cik, period=r['reportDate'][i], filed=r['filingDate'][i],
                                    form=r['form'][i], acc=r['accessionNumber'][i],
                                    primary=r['primaryDocument'][i]))
    return sorted(out, key=lambda x: (x['cik'], x['period'], x['acc']))

def docs(f):
    a = f['acc'].replace('-', '')
    base = f"https://www.sec.gov/Archives/edgar/data/{f['cik']}/{a}/"
    idx = get(base + f"{f['acc']}-index.htm", os.path.join(CACHE, str(f['cik']), a, '_index.htm')).decode('latin-1')
    names = re.findall(r'href="(?:/ix\?doc=)?/Archives/edgar/data/\d+/\d+/([^"]+\.(?:html?|txt))"', idx, re.I)
    names = [n for n in dict.fromkeys(names) if not n.endswith('-index.htm') and not n.endswith('-index-headers.html')
             and not re.fullmatch(r'\d{10}-\d{2}-\d{6}\.txt', n)]  # full submission file
    return base, names


def wanted(f):
    spec = CIKS[f['cik']]
    if len(spec) < 4:
        return True
    a = f['acc'].replace('-', '')
    idx = open(os.path.join(CACHE, str(f['cik']), a, '_index.htm'), encoding='latin-1').read()
    ser = set(re.findall(r'S\d{9}', idx))
    return not ser or bool(ser & spec[3])

if __name__ == '__main__':
    fl = filings()
    json.dump(fl, open(os.path.join(CACHE, 'filings.json'), 'w'), indent=1)
    for f in fl:
        base, names = docs(f)
        f['docs'] = names
        f['wanted'] = wanted(f)
        print(f['cik'], f['period'], f['form'], f['acc'], names, f['wanted'], flush=True)
        if '--list-only' in sys.argv or not f['wanted']: continue
        for n in [n for n in names if not re.search(r'cert|coe|codeeth|code-eth|ethics', n, re.I)]:
            get(base + n, os.path.join(CACHE, str(f['cik']), f['acc'].replace('-', ''), n))
    json.dump(fl, open(os.path.join(CACHE, 'filings.json'), 'w'), indent=1)
