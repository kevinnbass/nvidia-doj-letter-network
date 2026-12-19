#!/usr/bin/env python3
"""check_card.py: recounts counts.tsv from data/input/cells.tsv by its own code, and checks every mark drawn on card 1
(layout.tsv) against the cell table. Exit 0 when all hold.
  python3 -I -B check_card.py [--sources <folder>]            (the check)
  python3 -I -B check_card.py --planted [--sources <folder>]  (runs the planted faults: each must be caught; exit 0 when all are caught)
Company documents (Anthropic's pages and letters, the essays of Dario Amodei, the post on X) are not in this entry.
With --sources <folder> (the saved copies under the names in record/company_documents.tsv, column kept_outside_the_entry_as)
every quotation of a company document in claims.tsv is checked against its saved copy (sha256 first, then the words).
Without it, each such claim is listed as "not checked here: fetch the address and compare the sha256" and does not fail."""
import csv, hashlib, html, os, re, subprocess, sys, copy
H = os.path.dirname(os.path.abspath(__file__))


def rd(p):
    with open(os.path.join(H, p), encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE, escapechar='\\'))


def check(cells, counts, layout):
    errs = []
    tally = {}
    for c in cells:
        t = tally.setdefault(c['row'], [0, 0, 0, 0])
        t[0] += c['mark'] == 'full'; t[1] += c['mark'] == 'half'; t[2] += c['mark'] == 'pending'; t[3] += 1
    for k in counts:
        if [int(k['full_marks']), int(k['half_marks']), int(k['pending_cells']), int(k['of'])] != tally.get(k['row']):
            errs.append('count differs: ' + k['row'])
    if len(counts) != len(tally):
        errs.append('rows differ')
    drawn = {l['text'].rsplit(':', 1)[0]: l['text'].rsplit(':', 1)[1] for l in layout if l['kind'] == 'mark'}
    for c in cells:
        if drawn.get(c['row'] + ':' + c['element']) != c['mark']:
            errs.append('mark drawn differs: ' + c['row'] + ' ' + c['element'])
    for c in cells:
        if c['mark'] in ('full', 'half') and not c['sentence'].strip():
            errs.append('mark without sentence: ' + c['row'] + ' ' + c['element'])
    return errs


def alnum(t):
    return re.sub(r'[^a-z0-9]', '', t.lower().replace('\u2019', "'"))


def copy_text(path):
    if path.endswith('.html'):
        t = open(path, encoding='utf-8').read()
        t = re.sub(r'<script.*?</script>', ' ', t, flags=re.S)
        return html.unescape(re.sub(r'<[^>]+>', ' ', t))
    if path.endswith('.pdf'):
        return subprocess.run(['pdftotext', path, '-'], capture_output=True, text=True, check=True).stdout
    return open(path, encoding='utf-8').read()


def company_quotes(claims, sources):
    """(errors, notes) for every claim whose page is the address of a company document."""
    docs = {d['address']: d for d in rd('record/company_documents.tsv')}
    errs, notes, cache = [], [], {}
    for c in claims:
        d = docs.get(c['page'])
        if d is None:
            continue
        if not sources:
            notes.append(f"{c['claim']}: not checked here: fetch the address and compare the sha256 ({c['page']}; sha256 {c['sha256']})")
            continue
        path = os.path.join(sources, d['kept_outside_the_entry_as'])
        if path not in cache:
            b = open(path, 'rb').read()
            cache[path] = (hashlib.sha256(b).hexdigest(), alnum(copy_text(path)))
        h, t = cache[path]
        if h != c['sha256'] or h != d['sha256']:
            errs.append('saved copy sha256 differs: ' + c['claim'])
        elif c['quoted_passage'] and alnum(c['quoted_passage']) not in t:
            errs.append('quotation not in its saved copy: ' + c['claim'])
    return errs, notes


SOURCES = sys.argv[sys.argv.index('--sources') + 1] if '--sources' in sys.argv else None
cells, counts, layout = rd('data/input/cells.tsv'), rd('counts.tsv'), rd('layout.tsv')
claims = rd('claims.tsv')
if '--planted' in sys.argv:
    faults = 0
    c1 = copy.deepcopy(cells); c1[15]['mark'] = 'full' if c1[15]['mark'] != 'full' else 'empty'
    faults += bool(check(c1, counts, layout))
    k2 = copy.deepcopy(counts); k2[3]['full_marks'] = str(int(k2[3]['full_marks']) + 1)
    faults += bool(check(cells, k2, layout))
    l3 = [dict(l) for l in layout if not (l['kind'] == 'mark' and l['text'].startswith('S5856:E3'))]
    faults += bool(check(cells, counts, l3))
    c4 = copy.deepcopy(cells)
    for c in c4:
        if c['mark'] == 'full':
            c['sentence'] = ''; break
    faults += bool(check(c4, counts, layout))
    want = 4
    if SOURCES:  # a company quotation altered by one word must be caught against its saved copy
        want = 5
        c5 = copy.deepcopy(claims)
        k = next(c for c in c5 if c['claim'] == 'Q54')
        k['quoted_passage'] = 'These steps are mandatory.'
        faults += bool(company_quotes(c5, SOURCES)[0])
    print(f'planted faults caught: {faults} of {want}')
    sys.exit(0 if faults == want else 1)
e = check(cells, counts, layout)
ce, notes = company_quotes(claims, SOURCES)
e += ce
if notes:
    print('\n'.join(notes))
elif SOURCES:
    print(f'company quotations checked against the saved copies: {sum(1 for c in claims if c["page"].startswith("http"))}')
print('\n'.join(e) if e else 'check_card: all hold')
sys.exit(1 if e else 0)
