"""Parse complete common-stock schedules of Vanguard index funds out of SEC
N-Q / N-CSR / N-CSRS HTML filings downloaded by vg_fetch.py.

Usage: python -I vg_parse.py <cache_dir> <out_csv_gz> <out_qc_csv>

Plain-text / <pre> filings (2000-2004) are handled by vg_txt.parse_txt.

Approach
  * each HTML document is flattened into rows (table rows -> list of cell texts,
    block text outside tables -> [text]) by vg_rows.rows();
  * a short single-cell row naming a fund ("Vanguard 500 Index Fund",
    "S&P Mid-Cap 400 Index Fund Schedule of Investments ...", page headers
    "500 Index Fund") sets the current fund;
  * capture starts at "Common Stocks" and stops at "Total Common Stocks";
    single-cell rows with "(x.x%)" are sector headings; rows whose last two
    cells are numbers are holdings (shares, value $000);
  * blocks that are "Investments Summary" (top holdings + "Other") are kept only
    when no complete schedule exists for that fund/period, flagged partial.
"""
import json, os, re, sys, gzip, csv
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vg_rows import rows as doc_rows
from vg_txt import parse_txt

# keys are lower-cased fund names with spaces/hyphens removed
FUNDS = {
    'totalstockmarketindexfund': 'TSM',
    'morningstartotalstockmarketindexfund': 'TSM',   # renamed in 2026
    '500indexfund': 'VFIAX500',
    's&pmidcap400indexfund': 'MID400',
    's&psmallcap600indexfund': 'SML600',
    'russell3000indexfund': 'R3000',
    # iShares Trust (values printed in dollars, not $000; see ISH_FUNDS)
    'isharess&pmidcap400indexfund': 'MID400_ISH',
    'isharess&psmallcap600indexfund': 'SML600_ISH',
}
ISH_FUNDS = {'MID400_ISH', 'SML600_ISH'}
ISH_HEAD = re.compile(r'^iShares\s*®?\s*(\S.{0,70}?Fund)\s*[*†‡§]*$', re.I)   # any iShares fund heading
ISH_SECTOR = re.compile(r'^([A-Z][A-Za-z0-9 &,/\-\.\'()]*?)\s*[—–-]+\s*\(?(-?[\d.]+)\)?%$')
ISH_NOTE = re.compile(r'(?:\s*\([a-z]\))+$')
FUND_RE = re.compile(
    r'^(?:Vanguard\s*®?\s*)?((?:[A-Za-z0-9&][\w&\-\.\']*\s+){0,8}?(?:Fund|Index(?=\s*(?:Schedule|Statement))))\s*®?\s*'
    r'(?:(Schedule of Investments|Statement of Net Assets|Financial Statements)(.*))?$')
NUM_RE = re.compile(r'^\(?-?\$?[\d,]+(?:\.\d+)?\)?$')
DASH = {'—', '–', '-', '— ', '−'}
PCT_RE = re.compile(r'^\(?-?[\d.]+%\)?\d*$')
SECTOR_RE = re.compile(r'^(.*?)\s*\((-?[\d.]+%|0\.0%|\*)\)\s*[\d,*§^‡†]*$')
MARK_CELL = re.compile(r'^[*§^‡†#¤,\d\s]+$')
LEAD_MARK = re.compile(r'^(?:(?:[*§^‡†#¤]+|1?\d)(?:,|\s*,\s*))*(?:[*§^‡†#¤]+|1?\d)\s+(?=\S)')
LEAD_SYM = re.compile(r'^[*§^‡†#¤,]+\s*')
HEADER_JUNK = re.compile(r'^(Market|Value[•\*]?|Shares|\(\$000\)|Market Value[•\*]?(?: \(\$000\))?|Value[•\*]? \(\$000\)|'
                         r'As of .*|[A-Z][a-z]+ \d{1,2}, \d{4}|\d{1,3}|Schedule of Investments.*|'
                         r'Statement of Net Assets.*|Financial Statements|Coupon|Face|Amount)$')


def num(s):
    s = s.strip().replace('$', '')
    if s in DASH or s == '': return 0.0
    neg = s.startswith('(') and s.endswith(')')
    v = float(s.strip('()').replace(',', ''))
    return -v if neg else v


def isnum(s):
    s = s.strip()
    if '$' in s: return False
    return s in DASH or bool(NUM_RE.match(s))


def clean_name(parts):
    parts = [p for p in parts if not MARK_CELL.match(p)]
    name = ' '.join(parts)
    name = name.translate(str.maketrans({'\u2019': "'", '\u2018': "'", '\u201c': '"', '\u201d': '"'}))
    name = re.sub(r'\s+', ' ', name).strip()
    for _ in range(2):
        name = LEAD_MARK.sub('', name)
        name = LEAD_SYM.sub('', name)
    return name.strip()


def fund_of(cell):
    if len(cell) > 160: return None, False
    m = FUND_RE.match(cell)
    if not m: return None, False
    nm = re.sub(r'\s+', ' ', m.group(1)).strip().lower()
    nm = re.sub(r'^vanguard\s*', '', nm)
    nm = re.sub(r'[\s\-]', '', nm)
    if nm.endswith('index'):
        nm += 'fund'
    return nm, True


def m_tail(c0):
    return bool(re.search(r'(Schedule of Investments|Statement of Net Assets)', c0)) and 'Summary' not in c0


NUMTOK = r'(?:\(?[\d,]+(?:\.\d+)?\)?|—)'


def split_glued(cells):
    """Fix cells where PDF-to-HTML conversion glued shares/value together."""
    out = []
    for i, c in enumerate(cells):
        m = re.match(r'^(' + NUMTOK + r')\s+(' + NUMTOK + r')$', c)
        if m and i > 0:
            out += [m.group(1), m.group(2)]
            continue
        out.append(c)
    # name glued to share count: "Regions Financial Corp. 20,310,989" | value
    if len(out) >= 2 and isnum(out[-1]) and not isnum(out[-2]):
        m = (re.match(r'^(.*[^\d,\s])\s?(\d{1,3}(?:,\d{3})+)$', out[-2])
             or re.match(r'^(.*[^\d,\s])\s(\d{1,3})$', out[-2]))
        if m:
            out = out[:-2] + [m.group(1), m.group(2), out[-1]]
    return out


HDR_CELL = re.compile(r'^(Shares|Market|Market Value\S*(?:\s*\(\$?000\))?|Value\S*(?:\s*\(\$?000\))?|\(\$?000\)|'
                      r'Percentage of Net Assets|Face Amount(?:\s*\(\$?000\))?)$', re.I)
JUNK_TOK = re.compile(r'Table of Contents|Market|Value[•·\*]?|Shares|\(\$000\s*\)|\$000|Coupon|Face|Amount|Maturity|Date|[•·]')


def is_junk(cells):
    t = ' '.join(cells)
    return JUNK_TOK.sub('', t).strip() == '' or bool(HEADER_JUNK.match(t))


def secchk(blk, sector):
    if blk.get('secn', 0) > 1:
        blk['badsub'] += 1
        blk['notes'].append(f"no matching subtotal for {sector}: running sum {blk['secsum']:.0f} over {blk['secn']} rows")
    blk['secsum'] = 0.0; blk['secn'] = 0


def close(blk, blocks, note=None):
    secchk(blk, 'last sector')
    if note:
        blk['notes'].append(note)
    if note and not any(r[2] == r[2] for r in blk['rows']):
        return  # junk block (e.g. Level-3 reconciliation table) - drop
    blocks.append(blk)


def is_text_layout(path):
    """Plain-text (.txt) filings and <pre>-formatted HTML without tables."""
    if path.lower().endswith('.txt'):
        return True
    raw = open(path, 'rb').read()
    return bool(re.search(rb'<pre', raw, re.I)) and len(re.findall(rb'<tr', raw, re.I)) < 50


def parse_doc(path):
    """Yield blocks: dict(fund, rows=[(sector,name,shares,value)], total, summary, notes)."""
    if is_text_layout(path):
        return parse_txt(path, FUNDS)
    R = doc_rows(path)
    blocks = []
    cur = None          # current fund name (normalised) or None
    summary_ctx = False  # 'Investments Summary' seen since last fund heading
    blk = None
    sector = None
    pending = []        # continuation name fragments
    want_total = False
    for r in R:
        if r[0].startswith('Table of Contents'):
            r = [re.sub(r'^Table of Contents\s*', '', r[0])] + r[1:]
            if not r[0]:
                r = r[1:]
            if not r:
                continue
        one = len(r) == 1
        c0 = r[0]
        if not one and len(r) <= 5 and all(HDR_CELL.match(x) for x in r[1:]) and not isnum(c0):
            # 2004-05 layout: "September 30, 2004 Vanguard 500 Index Fund | Shares | Market Value (000)"
            nm, ok = fund_of(re.sub(r'^(?:As of )?[A-Z][a-z]+ \d{1,2}, \d{4}\s*', '', c0))
            if ok:
                if nm != cur:
                    summary_ctx = False
                cur = nm
                continue
        if one and ISH_HEAD.match(c0):
            # iShares page heading: "iSHARES® S&P MIDCAP 400 INDEX FUND"
            cur = 'ishares' + re.sub(r'[\s\-]', '', ISH_HEAD.match(c0).group(1).lower())
            summary_ctx = False
            if blk is not None and FUNDS.get(cur) != blk['fund']:   # e.g. "COMMON STOCKS—(0.13)%" short positions ran into the next fund
                close(blk, blocks, 'unterminated')
                blk = None
            continue
        if one:
            nm, ok = fund_of(c0)
            if ok:
                if nm != cur:
                    summary_ctx = False
                cur = nm
                if 'Summary' in c0: summary_ctx = True
                elif m_tail(c0): summary_ctx = False
                continue
            if 'Investments Summary' in c0:
                summary_ctx = True
            elif len(c0) < 90 and re.match(r'^(Schedule of Investments|Statement of Net Assets)', c0):
                summary_ctx = False
        if want_total:
            want_total = False
            nums = [x for x in r if isnum(x)]
            if nums and len(r) <= 2 and blocks:
                blocks[-1]['total'] = num(nums[-1]) * 1000
                continue
        if blk is None:
            if cur in FUNDS and re.match(r'^Common Stocks?\b', c0, re.I) and (
                    one or (len(r) <= 2 and not isnum(r[-1]))) and 'total' not in c0.lower():
                blk = dict(fund=FUNDS[cur], rows=[], total=None, summary=summary_ctx,
                           cont=0, notes=[], secsum=0.0, secn=0, badsub=0, nsub=0)
                sector = None
                pending = []
            continue
        # inside a common-stock block
        if re.match(r'^Common Stocks?\s*\(\d', c0, re.I) and len(r) <= 2:
            close(blk, blocks, 'unterminated')
            blk = dict(fund=FUNDS.get(cur, blk['fund']), rows=[], total=None, summary=summary_ctx,
                       cont=0, notes=[], secsum=0.0, secn=0, badsub=0, nsub=0)
            sector = None; pending = []
            continue
        if re.match(r'^(Total Investments|Temporary Cash Investments|Other Assets and Liabilities|Preferred Stocks?|Total Preferred)', c0, re.I):
            if c0.lower().startswith('total investments'):
                nums = [x for x in r[1:] if isnum(x)]
                blk['notes'].append('total taken from Total Investments line')
                if nums:
                    blk['total'] = num(nums[0]) * 1000
                else:
                    want_total = True
            else:
                blk['notes'].append('ended at: ' + c0[:40])
            close(blk, blocks)
            blk = None
            continue
        if re.match(r'^Total Common Stocks?', c0, re.I):
            nums = [x for x in r[1:] if isnum(x)]
            if nums:
                blk['total'] = num(nums[0]) * 1000
            else:
                want_total = True
            close(blk, blocks)
            blk = None
            continue
        if one:
            if isnum(c0):
                pending = []  # sector subtotal line: check against running sum
                v = num(c0) * 1000
                if blk['secn'] and abs(v - blk['secsum']) <= 1000 * (0.5 * blk['secn'] + 1):
                    blk['nsub'] += 1
                    blk['secsum'] = 0.0; blk['secn'] = 0
                continue
            if PCT_RE.match(c0):
                pending = []
                continue
            if is_junk([c0]):
                continue
            if blk['fund'] in ISH_FUNDS and ISH_SECTOR.match(c0):
                secchk(blk, sector)
                sector = ISH_SECTOR.match(c0).group(1).strip()
                pending = []
                continue
            m = SECTOR_RE.match(c0)
            if m:
                secchk(blk, sector)
                sector = m.group(1).strip()
                pending = []
                continue
            if MARK_CELL.match(c0) or LEAD_SYM.fullmatch(c0 + ' '):
                continue
            if len(c0) > 120:  # prose: page footnotes etc.
                pending = []
                continue
            pending.append(c0)
            continue
        cells = list(r)
        if blk['fund'] in ISH_FUNDS:
            # "Name(a)(b) | 137,307 | $ | 3,775,942"
            cells = [c for c in cells if c != '$']
            if cells:
                cells[0] = ISH_NOTE.sub('', cells[0])
        if is_junk(cells):
            continue
        cells = split_glued(cells)
        if cells and re.match(r'^\$\s*[\d,]+$', cells[-1]):   # 2004-05: "$732,990" in one cell
            cells[-1] = cells[-1].lstrip('$ ')
        if cells and PCT_RE.match(cells[-1]):  # summary-format % of net assets column
            cells = cells[:-1]
            blk['summary'] = True
        if len(cells) >= 3 and isnum(cells[-1]) and isnum(cells[-2]) and not isnum(cells[0]) or (
                len(cells) >= 3 and isnum(cells[-1]) and isnum(cells[-2]) and MARK_CELL.match(cells[0])):
            name = clean_name(pending + cells[:-2]) if pending else clean_name(cells[:-2])
            if pending:
                blk['cont'] += 1
            pending = []
            if not name:
                continue
            blk['rows'].append((sector, name, num(cells[-2]), num(cells[-1]) * 1000))
            blk['secsum'] += num(cells[-1]) * 1000; blk['secn'] += 1
        elif (len(cells) == 3 and len(cells[0]) <= 3 and MARK_CELL.match(cells[0]) and isnum(cells[-1])
              and not isnum(cells[1]) and 'Miscellaneous' in cells[1]):
            # "2 | Miscellaneous Securities | 47,676": unnamed aggregate, value only
            pending = []
            blk.setdefault('noshares', []).append((sector, cells[1], num(cells[-1]) * 1000))
            blk['secsum'] += num(cells[-1]) * 1000; blk['secn'] += 1
            blk['notes'].append('noshares:' + cells[1][:40])
        elif len(cells) == 2 and isnum(cells[-1]) and not isnum(cells[0]):
            # name | value with no share count (e.g. summary "Other" line)
            name = clean_name(pending + cells[:1])
            pending = []
            blk.setdefault('noshares', []).append((sector, name, num(cells[-1]) * 1000))
            blk['secsum'] += num(cells[-1]) * 1000; blk['secn'] += 1
            if not blk['summary']:
                blk['notes'].append('noshares:' + name[:40])
        elif not any(isnum(x) for x in cells):
            frag = clean_name(cells)
            if frag and len(frag) <= 120:
                pending.append(frag)
            else:
                pending = []
        else:
            pending = []
    if blk is not None:
        close(blk, blocks, 'unterminated')
    return [ish_scale(b) for b in blocks]


def ish_scale(b):
    """iShares schedules print values in dollars; the parser assumes $000."""
    if b['fund'] in ISH_FUNDS and 'text layout' not in b['notes']:
        b['rows'] = [(sec, nm, sh, v / 1000) for sec, nm, sh, v in b['rows']]
        if b['total']:
            b['total'] /= 1000
        if b.get('noshares'):
            b['noshares'] = [(sec, nm, v / 1000) for sec, nm, v in b['noshares']]
    return b


# Manual findings from inspecting the filings, appended to the QC notes.
KNOWN_NOTES = {
    ('VFIAX500', '2011-06-30'): 'SOURCE OMISSION: Salesforce.com row absent from filing HTML '
                                '(IT subtotal exceeds listed rows by $161.1M)',
    ('VFIAX500', '2004-12-31'): 'SOURCE ANOMALY: orphan value cell 24,416 ($000) with no name/shares in '
                                'Auto & Transportation (subtotal exceeds listed rows by exactly $24.4M)',
}


def main():
    cache, out_csv, out_qc = sys.argv[1:4]
    fl = json.load(open(os.path.join(cache, 'filings.json')))
    cands = defaultdict(list)
    for f in fl:
        a = f['acc'].replace('-', '')
        for d in f['docs']:
            if re.search(r'cert|coe|codeeth|code-eth|ethics', d, re.I):
                continue
            p = os.path.join(cache, str(f['cik']), a, d)
            if not os.path.exists(p):
                continue
            for b in parse_doc(p):
                b.update(period=f['period'], form=f['form'], acc=f['acc'], doc=d)
                cands[(b['fund'], f['period'])].append(b)
                print(b['fund'], f['period'], f['form'], d, len(b['rows']), b['summary'],
                      b['total'], b['notes'][:3], file=sys.stderr, flush=True)
    os.makedirs(os.path.dirname(out_csv), exist_ok=True)
    qc = []
    with gzip.open(out_csv, 'wt', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['fund', 'period_end', 'form', 'accession', 'sector', 'name', 'shares',
                    'value_usd', 'partial_schedule'])
        for key in sorted(cands):
            bl = cands[key]
            full = [b for b in bl if not b['summary']]
            # prefer full schedule; among those prefer original over amendments,
            # then the most holdings
            pool = full or bl
            def score(b):
                s_ = sum(r[3] for r in b['rows'])
                ok = bool(b['total']) and abs(s_ / b['total'] - 1) < 0.01
                return ('unterminated' in b['notes'], not ok, '/A' in b['form'], -len(b['rows']))
            pool.sort(key=score)
            b = pool[0]
            partial = bool(b['summary'])
            for (sec, name, sh, val) in b['rows']:
                w.writerow([b['fund'], b['period'], b['form'], b['acc'], sec or '', name,
                            '' if sh != sh else sh, val, partial])
            s = sum(v for _, _, _, v in b['rows'])
            notes = list(b['notes'])
            if b['cont']: notes.append(f"{b['cont']} wrapped-name merges")
            if b.get('noshares'): notes.append(f"{len(b['noshares'])} rows without share count excluded (value {sum(x[2] for x in b['noshares']):.0f})")
            notes.insert(0, f"sector subtotals checked {b['nsub']}, mismatched {b['badsub']}")
            if len(bl) > 1:
                notes.append('candidates=' + ';'.join(f"{x['form']}:{x['doc']}:{len(x['rows'])}{'S' if x['summary'] else ''}" for x in bl))
            if key in KNOWN_NOTES:
                notes.append(KNOWN_NOTES[key])
            tot = b['total']
            qc.append(dict(fund=b['fund'], period_end=b['period'], form=b['form'],
                           accession=b['acc'], n_holdings=len(b['rows']),
                           n_zero_value=sum(1 for r in b['rows'] if r[3] == 0),
                           sum_value_usd=s, reported_total_common_usd=tot,
                           ratio=(s / tot if tot else None), partial_schedule=partial,
                           notes=' | '.join(notes)))
    with open(out_qc, 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(qc[0].keys()))
        w.writeheader()
        w.writerows(qc)


if __name__ == '__main__':
    main()
