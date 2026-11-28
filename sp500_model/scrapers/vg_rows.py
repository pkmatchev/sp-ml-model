"""Flatten an EDGAR HTML document into a list of rows in document order.
Each row: list of non-empty cell strings (table rows) or [text] for block text."""
import re, lxml.html
BLOCK = {'p', 'div', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'li', 'center', 'br'}
WS = re.compile(r'[\s ​  ]+')

def norm(s):
    return WS.sub(' ', s).strip()

def load(path):
    raw = open(path, 'rb').read()
    # strip SGML wrapper
    m = re.search(rb'<html', raw, re.I)
    if m: raw = raw[m.start():]
    raw = re.sub(rb'<br\s*/?>', b' ', raw, flags=re.I)
    raw = re.sub(rb'</?(ix:[a-z]+)[^>]*>', b'', raw, flags=re.I)  # unwrap inline XBRL
    return lxml.html.fromstring(raw)

def rows(path):
    doc = load(path)
    out = []
    for el in doc.iter():
        if not isinstance(el.tag, str):
            continue
        t = el.tag.lower()
        if t == 'tr':
            cells = []
            for td in el:
                if not isinstance(td.tag, str) or td.tag.lower() not in ('td', 'th'):
                    continue
                cells.append(norm(td.text_content()))
            cells = [c for c in cells if c]
            if cells:
                out.append(cells)
        elif t in ('p', 'div', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6') and el.getparent() is not None:
            # only text blocks that are not inside a table and contain no nested blocks/tables
            if any(a.tag in ('table', 'td') for a in el.iterancestors() if isinstance(a.tag, str)):
                continue
            if any(isinstance(c.tag, str) and c.tag.lower() in ('table', 'p', 'div') for c in el.iterdescendants()):
                continue
            s = norm(el.text_content())
            if s:
                out.append([s])
    return out

if __name__ == '__main__':
    import sys
    for r in rows(sys.argv[1]):
        print(' | '.join(r))
