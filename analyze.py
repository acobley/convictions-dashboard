#!/usr/bin/env python3
"""
analyze.py - turn the Ministry of Justice "PNC convictions by nationality"
spreadsheet (.ods) into a self-contained dashboard.html.

    python3 analyze.py                    read the newest .ods in data/, write dashboard.html
    python3 analyze.py --ods FILE.ods --out FILE.html

No third-party packages: the .ods file is read with the Python standard
library (zipfile + xml). The chart library (lib/echarts.min.js) is copied
into the page, so dashboard.html works offline as a single file.

The spreadsheet has one group of sheets per year:
  YYYY_A   conviction occasions by nationality and offence group (7 groups)
  YYYY_B   ... Violence against the person, by offence
  YYYY_C   ... Sexual offences
  YYYY_D   ... Robbery
  YYYY_E   ... Theft offences
  YYYY_F   ... Criminal damage and arson
  YYYY_G   ... Drug offences
  YYYY_H   ... Possession of weapons
Cells marked [c] are suppressed (more than 0 but fewer than 10, or hidden to
stop them being worked out). They are stored as -1, and the dashboard lets
you count them as 0, 5 or 9.
"""
import argparse, datetime, glob, json, os, re, sys, time, zipfile
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
TABLE = '{urn:oasis:names:tc:opendocument:xmlns:table:1.0}'
OFFICE = '{urn:oasis:names:tc:opendocument:xmlns:office:1.0}'
TEXT = '{urn:oasis:names:tc:opendocument:xmlns:text:1.0}'
SUPPRESSED = -1
DETAIL_SHEETS = 'BCDEFGH'          # in the same order as the offence-group columns of sheet A
TOTAL_LABEL = re.compile(r'^total', re.I)


def cell_text(c):
    v = c.get(OFFICE + 'value')
    if v is not None:
        return v
    return '\n'.join(''.join(p.itertext()) for p in c.findall(TEXT + 'p')).strip()


def read_ods(path):
    """Return {sheet name: [[cell, ...], ...]} with trailing blanks trimmed."""
    with zipfile.ZipFile(path) as z:
        root = ET.fromstring(z.read('content.xml'))
    sheets = {}
    for t in root.iter(TABLE + 'table'):
        rows = []
        for r in t.iter(TABLE + 'table-row'):
            cells = []
            for c in r:
                if c.tag not in (TABLE + 'table-cell', TABLE + 'covered-table-cell'):
                    continue
                n = int(c.get(TABLE + 'number-columns-repeated', '1'))
                v = cell_text(c)
                cells.extend([v] * (n if v else min(n, 1)))
            while cells and cells[-1] == '':
                cells.pop()
            rep = int(r.get(TABLE + 'number-rows-repeated', '1'))
            if cells:
                rows.extend([cells] * rep)
            elif rows:
                rows.append([])           # keep one blank as a separator
        sheets[t.get(TABLE + 'name')] = rows
    return sheets


def num(s):
    s = (s or '').strip()
    if s == '[c]':
        return SUPPRESSED
    if s in ('', '-', '..'):
        return 0
    try:
        return int(round(float(s.replace(',', ''))))
    except ValueError:
        return None


def parse_table(rows):
    """A 'Nationality x columns' table -> (title, columns, {nat: [v]}, total row or None, notes)."""
    title = rows[0][0] if rows and rows[0] else ''
    head = next((i for i, r in enumerate(rows) if r and r[0].strip().lower() == 'nationality'), None)
    if head is None:
        return None
    cols = [c.strip() for c in rows[head][1:]]
    # a few sheets carry a 'Total' column as well as a Total row: drop it
    keep = [i for i, c in enumerate(cols) if not TOTAL_LABEL.match(c)]
    cols = [cols[i] for i in keep]
    body, total, notes = {}, None, []
    i = head + 1
    while i < len(rows):
        r = rows[i]
        i += 1
        if not r:
            continue
        name = r[0].strip()
        if name.lower() == 'notes':
            notes = [x[0].strip() for x in rows[i:] if x and x[0].strip()]
            break
        raw = r[1:] + [''] * (max(keep, default=-1) + 1 - (len(r) - 1))
        vals = [num(raw[i]) for i in keep]
        if any(v is None for v in vals):
            continue
        if not any(x.strip() for x in r[1:]):
            continue                      # rows with no figures, e.g. a "Source: ..." line
        if TOTAL_LABEL.match(name):
            total = vals
        else:
            body[name] = vals
    return title, cols, body, total, notes


def build(path):
    sheets = read_ods(path)
    years = sorted(int(m.group(1)) for n in sheets for m in [re.match(r'^(\d{4})_A$', n)] if m)
    if not years:
        sys.exit('no YYYY_A sheets found in %s' % path)

    groups, nats_set = None, set()
    a_tables, d_tables = {}, {}
    table_notes = []
    for y in years:
        t = parse_table(sheets['%d_A' % y])
        if not t:
            sys.exit('sheet %d_A has no Nationality header row' % y)
        title, cols, body, total, notes = t
        if groups is None:
            groups = cols
        elif cols != groups:
            sys.exit('offence groups in %d_A differ from %d_A: %r' % (y, years[0], cols))
        a_tables[y] = (body, total)
        nats_set.update(body)
        if notes and not table_notes:
            table_notes = notes
        for gi, letter in enumerate(DETAIL_SHEETS[:len(groups)]):
            rows = sheets.get('%d_%s' % (y, letter))
            if rows:
                dt = parse_table(rows)
                if dt:
                    d_tables[(y, gi)] = dt
                    nats_set.update(dt[2])

    # Nationalities: alphabetical, with United Kingdom, Unknown and Other pinned last
    special = ['United Kingdom', 'Unknown', 'Other']
    nats = sorted(n for n in nats_set if n not in special) + [n for n in special if n in nats_set]
    nat_ix = {n: i for i, n in enumerate(nats)}

    # Sheet A as A[year index][nationality index] = [7 values] (or null: not listed that year)
    A = []
    totals = []
    for y in years:
        body, total = a_tables[y]
        A.append([body.get(n) for n in nats])
        totals.append(total)

    # Detailed offences: one list per group, merged across years. Each cell is
    # [year index, nationality index, offence index, value]; zeros are dropped.
    offences, detail, dtotals = [], [], []
    for gi in range(len(groups)):
        names, cells, tot = [], [], []
        for yi, y in enumerate(years):
            dt = d_tables.get((y, gi))
            if not dt:
                tot.append(None)
                continue
            _, cols, body, total, _ = dt
            ix = []
            for c in cols:
                c = 'Unknown offence' if c == 'Unknown' else c
                if c not in names:
                    names.append(c)
                ix.append(names.index(c))
            for n, vals in body.items():
                for oi, v in zip(ix, vals):
                    if v:
                        cells.append([yi, nat_ix[n], oi, v])
            tot.append({ix[k]: v for k, v in enumerate(total)} if total else None)
        offences.append(names)
        detail.append(cells)
        dtotals.append(tot)

    notes_sheet = [r[0].strip() for r in sheets.get('Notes', [])[1:] if r and r[0].strip()]
    titles = {y: sheets['%d_A' % y][0][0] for y in years}
    return {
        'source': os.path.basename(path),
        'generated': int(time.time()),
        'years': years,
        'groups': groups,
        'nats': nats,
        'A': A,
        'totals': totals,
        'offences': offences,
        'detail': detail,
        'dtotals': [[t and {str(k): v for k, v in t.items()} for t in g] for g in dtotals],
        'notes': notes_sheet,
        'tableNotes': table_notes,
        'title': titles[years[0]],
    }


def inline_scripts(html):
    """Replace <script src="lib/..."></script> with the file's contents so the page is one file."""
    def repl(m):
        p = os.path.join(HERE, m.group(1))
        if not os.path.exists(p):
            sys.exit('missing %s' % p)
        with open(p, encoding='utf-8') as f:
            js = f.read().replace('</script', '<\\/script')
        return '<script>/* %s */\n%s\n</script>' % (m.group(1), js)
    return re.sub(r'<script src="(lib/[^"]+)"></script>', repl, html)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--ods', help='the spreadsheet (default: newest .ods in data/)')
    ap.add_argument('--out', default=os.path.join(HERE, 'dashboard.html'))
    ap.add_argument('--template', default=os.path.join(HERE, 'dashboard.template.html'))
    ap.add_argument('--no-inline', action='store_true', help='keep lib/echarts.min.js as a separate file')
    a = ap.parse_args()

    path = a.ods
    if not path:
        found = sorted(glob.glob(os.path.join(HERE, 'data', '*.ods')), key=os.path.getmtime)
        if not found:
            sys.exit('no .ods file in data/ (or pass --ods FILE)')
        path = found[-1]

    print('== Reading', path)
    data = build(path)
    n_cells = sum(1 for y in data['A'] for r in y if r for v in r if v == SUPPRESSED)
    print('   %d years (%d-%d), %d nationalities, %d offence groups, %d detailed offences, %d suppressed group cells'
          % (len(data['years']), data['years'][0], data['years'][-1], len(data['nats']), len(data['groups']),
             sum(len(o) for o in data['offences']), n_cells))
    js = json.dumps(data, separators=(',', ':'), ensure_ascii=False).replace('</', '<\\/')
    with open(a.template, encoding='utf-8') as f:
        html = f.read()
    if '/*__DATA__*/null' not in html:
        sys.exit('template is missing the /*__DATA__*/null placeholder')
    html = html.replace('/*__DATA__*/null', js, 1)
    if not a.no_inline:
        html = inline_scripts(html)
    with open(a.out, 'w', encoding='utf-8') as f:
        f.write(html)
    print('== Wrote %s (%.1f MB)' % (a.out, os.path.getsize(a.out) / 1e6))


if __name__ == '__main__':
    main()
