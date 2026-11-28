"""Parse fixed-width plain-text Statements of Net Assets (Vanguard N-30D / early
N-CSR .txt filings, and 2004 <pre>-formatted HTML) into the same block structure
that vg_parse.parse_doc returns.

Layout (2000-2004):
    ----------------------------------------------------------------
                                                              MARKET
    TOTAL STOCK MARKET                                        VALUE*
    INDEX FUND                              SHARES             (000)
    ----------------------------------------------------------------
    COMMON STOCKS (99.9%)(1)
    ----------------------------------------------------------------
      General Electric Co.                  32,473,695    $1,006,035
      American International
        Group, Inc.                          8,434,523       559,040
    ...
    TOTAL COMMON STOCKS (Cost $38,900,615)               42,493,002
The fund is named by the page header (left-hand text of the column-header lines).
"""
import re, html

NUM = r'(?:\d{1,3}(?:,\d{3})+|\d+)'
HOLD_RE = re.compile(r'^(?P<name>\S.*?\S|\S)\s{2,}(?P<sh>' + NUM + r')\s+\$?\s*(?P<val>' + NUM + r'|--?|—)\s*$')
HOLD_RE1 = re.compile(r'^(?P<name>\S.*?[^\d,\s])\s+(?P<sh>' + NUM + r')\s+\$?\s*(?P<val>' + NUM + r'|--?|—)\s*$')
VALONLY_RE = re.compile(r'^(?P<name>\S.*?\S)\s{2,}\$?\s*(?P<val>' + NUM + r')\s*$')
SECTOR_RE = re.compile(r'^(?P<s>[A-Za-z][^()]*?)\s*\((?P<p>-?[\d.]+%|\*)\)\s*(?:\(?\d\)?)*\s*$')
HDR_WORDS = re.compile(r'(?<!\S)(MARKET|VALUE[*\-^•]?|SHARES|\(000\)|FACE|AMOUNT|COUPON|DATE|MATURITY)(?!\S)', re.I)
MARK = re.compile(r'^[*^†#§+&@]+\s*|^\(\d\)\s*')
TAIL_NOTE = re.compile(r'(?:\s*/?\(\d\)/?|\s*\([a-z]\))+$')   # iShares "Microsoft Corp./(1)/"
ISH_UNIT = {'MID400_ISH', 'SML600_ISH'}   # values printed in dollars


def to_text(path):
    raw = open(path, 'rb').read().decode('latin-1')
    if re.search(r'<pre', raw, re.I):
        raw = re.sub(r'<br\s*/?>', '\n', raw, flags=re.I)
        raw = re.sub(r'<[^>]+>', '', raw)
        raw = html.unescape(raw).replace('\xa0', ' ')
    return raw.splitlines()


def fullname(s):
    nm = re.sub(r'[\s\-]', '', s).lower().replace('vanguard', '').replace('(r)', '').replace('\u00ae', '')
    return nm.replace('fundfund', 'fund')   # "500 INDEX FUND FUND" typo, 2001-06


def finish_hdr(hdr, cur):
    """Fund name from the left-hand header text; unnamed continuation headers keep cur."""
    return fullname(' '.join(hdr)) if hdr else cur


def num(s):
    s = s.strip().replace('$', '')
    if s in ('-', '--', '—', ''): return 0.0
    return float(s.replace(',', ''))


def clean(name, ish=False):
    name = name.strip()
    for _ in range(2):
        name = MARK.sub('', name).strip()
    name = re.sub(r'\s+', ' ', name)
    return TAIL_NOTE.sub('', name).strip() if ish else name


def parse_txt(path, funds):
    """funds: dict normalised-name -> code (same normaliser as vg_parse.fund_of)."""
    L = to_text(path)
    blocks = []
    cur = None
    blk = None
    sector = None
    pending = []
    want_total = False
    hdr = []          # left texts of the current column-header block
    in_hdr = False
    for raw in L:
        line = raw.rstrip()
        s = line.strip()
        if s.startswith('<') and s.endswith('>') or re.fullmatch(r'<S>.*', s):
            continue
        if not s or s.startswith('<PAGE>') or re.fullmatch(r'[-=_]{10,}', s) or re.fullmatch(r'\d{1,3}', s):
            if s and in_hdr and re.fullmatch(r'[-=_]{10,}', s):
                cur = finish_hdr(hdr, cur); hdr = []; in_hdr = False
            continue
        # column-header lines end with MARKET / VALUE* / SHARES / (000)
        if re.search(r'(?:^|\s{3,})(MARKET|VALUE[*\-^\u2022]?|SHARES|\(000\))\s*$', s, re.I):
            in_hdr = True
            left = re.split(r'\s{3,}', s)[0].strip()
            if left and not HDR_WORDS.fullmatch(left) and left.upper() != 'SECURITY':
                hdr.append(left)
            continue
        if in_hdr:
            cur = finish_hdr(hdr, cur); hdr = []; in_hdr = False
        if re.fullmatch(r'(?:VANGUARD\S*\s+)?(?:[A-Z0-9&\-]+\s)+INDEX FUND', s.upper()) and len(s) < 60 and fullname(s) in funds:
            cur = fullname(s)
        elif re.fullmatch(r'iShares\b.*\bFund', s, re.I) and len(s) < 80:
            cur = fullname(s)   # any other iShares fund heading ends the current fund
        if want_total:
            want_total = False
            m = re.search(r'\$?\s*(' + NUM + r')\s*$', s)
            if m and blocks:
                blocks[-1]['total'] = num(m.group(1)) * 1000
                continue
        u = s.upper()
        if blk is None:
            if cur in funds and re.match(r'^COMMON STOCKS\b', u) and 'TOTAL' not in u:
                blk = dict(fund=funds[cur], rows=[], total=None, summary=False, cont=0, notes=['text layout'],
                           secsum=0.0, secn=0, badsub=0, nsub=0)
                sector = None; pending = []
            continue
        if re.match(r'^COMMON STOCKS\b', u):   # repeated on continuation pages
            pending = []
            continue
        if u.startswith('TOTAL COMMON STOCKS'):
            m = re.search(r'\)\s*\$?\s*(' + NUM + r')\s*$', s) or re.search(r'\s\$?\s*(' + NUM + r')\s*$', s)
            if m:
                blk['total'] = num(m.group(1)) * 1000
            else:
                want_total = True
            blocks.append(blk); blk = None
            continue
        if re.match(r'^(TEMPORARY CASH|TOTAL INVESTMENTS|OTHER ASSETS AND|PREFERRED STOCK|CONVERTIBLE)', u):
            blk['notes'].append('ended at: ' + s[:40])
            blocks.append(blk); blk = None
            continue
        m = SECTOR_RE.match(s)
        if m and not re.search(r'\d{1,3},\d{3}', s):
            sector = m.group('s').strip(); pending = []
            continue
        m = HOLD_RE.match(s) or HOLD_RE1.match(s)
        if m:
            name = clean(' '.join(pending + [m.group('name')]), blk['fund'] in ISH_UNIT)
            if pending: blk['cont'] += 1
            pending = []
            if name:
                blk['rows'].append((sector, name, num(m.group('sh')), num(m.group('val')) * 1000))
            continue
        m = VALONLY_RE.match(s)
        if m and not re.match(r'(?i)schedules? of investments', m.group('name')):
            name = clean(' '.join(pending + [m.group('name')]), blk['fund'] in ISH_UNIT)
            pending = []
            blk.setdefault('noshares', []).append((sector, name, num(m.group('val')) * 1000))
            blk['notes'].append('noshares:' + name[:40])
            continue
        if re.fullmatch(r'\$?\s*' + NUM, s):   # sector subtotal
            pending = []
            continue
        if len(s) > 70 or re.search(r'\s{3,}', s):   # prose / footnote / unrelated table
            pending = []
            continue
        pending.append(s)
    if blk is not None:
        blk['notes'].append('unterminated')
        blocks.append(blk)
    out = []
    for b in blocks:
        if not b['rows']:
            continue
        if b['fund'] in ISH_UNIT:   # dollars, not $000
            b['rows'] = [(sec, nm, sh, v / 1000) for sec, nm, sh, v in b['rows']]
            b['total'] = b['total'] / 1000 if b['total'] else b['total']
            b['noshares'] = [(sec, nm, v / 1000) for sec, nm, v in b.get('noshares', [])]
        out.append(b)
    return out
