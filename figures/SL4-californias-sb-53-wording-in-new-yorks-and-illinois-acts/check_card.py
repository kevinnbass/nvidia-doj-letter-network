#!/usr/bin/env python3
"""check_card.py: checks the cards against the tables and the pages. Exit 0 when all hold.
  python3 -I -B check_card.py [--sources <folder>]            (the check)
  python3 -I -B check_card.py --planted [--sources <folder>]  (planted faults: each must be caught; exit 0 when all are caught)
What it checks:
 1. counts.tsv against the per-unit tables: every class count of New York's two articles, Illinois' act and S. 5856 recounted
    from tables/overlap_*.tsv and tables/control_s5856_against_sb53.tsv by this file's own code;
 2. every bar drawn on card 1 (layout.tsv) against counts.tsv, and every number printed beside a bar;
 3. every date printed on card 1 against dates.tsv and the official history page it names;
 4. every crop of a government document: its passage is on its page (the official file's own text) and in the JSON beside it;
 5. every quotation of claims.tsv on its page (government documents here; company documents only with --sources, the saved
    copies kept outside this entry; without it each is listed as "not checked here: fetch the address and compare the sha256")."""
import csv, hashlib, html, json, os, re, subprocess, sys, copy
H = os.path.dirname(os.path.abspath(__file__))


def rd(p):
    with open(os.path.join(H, p), encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE, escapechar='\\'))


def alnum(t):
    return re.sub(r'[^a-z0-9]', '', t.lower().replace('\u2019', "'"))


def page_text(path):
    """The words of a page as a reader finds them: an XML or HTML without its tags; a PDF's text layer (pdftotext -layout) without
    New York's margin line numbers and page headers or Illinois' page headers; any other file as it stands."""
    if path.endswith(('.xml', '.html')):
        t = open(path, encoding='utf-8').read()
        t = re.sub(r'<script.*?</script>|<style.*?</style>', ' ', t, flags=re.S)
        return html.unescape(re.sub(r'<[^>]+>', ' ', t))
    if path.endswith('.pdf'):
        t = subprocess.run(['pdftotext', '-layout', path, '-'], capture_output=True, text=True, check=True).stdout
        out = []
        for ln in t.split('\n'):
            ln = ln.replace('\x0c', '')
            if re.match(r'^\s*S\. \d{4}\s+\d+\s*$', ln) or ln.startswith(('Public Act 104-0538', 'SB0315 Enrolled')):
                continue
            out.append(re.sub(r'^\s{0,6}\d{1,2}(?=\s{2,}|$)', ' ', ln))
        return '\n'.join(out)
    return open(path, encoding='utf-8').read()


CL = ['the same words', 'mostly the same words', 'partly', "New York's own"]
TABLES = {'ny2026': ('tables/overlap_ny2026_against_sb53.tsv', lambda r: r['part'] == 'ARTICLE'),
          'ny2025': ('tables/overlap_ny2025_against_sb53.tsv', lambda r: r['part'] == 'ARTICLE'),
          'il': ('tables/overlap_illinois_against_sb53.tsv', lambda r: True),
          's5856': ('tables/control_s5856_against_sb53.tsv', lambda r: True)}


def recount():
    out = {}
    for k, (t, keep) in TABLES.items():
        rows = [r for r in rd(t) if keep(r)]
        for cls, key in zip(CL, ('same', 'mostly', 'partly', 'own')):
            out[f'{k}_{key}'] = sum(1 for r in rows if r['class'] == cls)
        out[f'{k}_total'] = len(rows)
        out[f'{k}_50plus'] = sum(1 for r in rows if float(r['share_pct']) >= 50)
    return out


def check(counts, layout, dates, crops, claims, sources):
    errs, notes = [], []
    rc = recount()
    cv = {c['key']: c['value'] for c in counts}
    for k, v in rc.items():
        if str(v) != cv.get(k):
            errs.append(f'count differs: {k} table {v} counts.tsv {cv.get(k)}')
    for l in layout:
        if l['kind'] == 'bar':
            key, *kv = l['text'].split(':')
            kv = dict(x.split('=') for x in kv)
            for f in ('same', 'mostly', 'total'):
                if cv.get(f'{key}_{f}') != kv[f]:
                    errs.append(f'bar drawn differs: {key} {f}')
    shown = ' '.join(l['text'] for l in layout if l['kind'] == 'text' and l['card'] == 'card1')
    for m in re.finditer(r'(signed|approved) ([A-Z][a-z]+\.? \d{1,2}, \d{4})', shown):
        iso = DATEWORDS.get(m.group(2))
        if not iso or not any(d['date_iso'] == iso for d in dates):
            errs.append('date on card 1 not in dates.tsv: ' + m.group(2))
            continue
        d = next(d for d in dates if d['date_iso'] == iso)
        page = d['page_in_this_entry']
        if os.path.exists(os.path.join(H, page)):
            pt = alnum(page_text(os.path.join(H, page)))
            for part in d['line_as_printed'].split(' ; '):
                if alnum(part.strip('`')) not in pt:
                    errs.append(f'date line not on its page: {part} ({page})')
    for name, meta in crops.items():
        if meta['source_file'].startswith('pages/'):
            if alnum(meta['passage']) not in alnum(page_text(os.path.join(H, meta['source_file']))):
                errs.append('crop words not on their page: ' + name)
        elif sources is None:
            notes.append(f'crop {name}: not checked here: fetch the address and compare the sha256')
    docs = {d['address']: d for d in rd('record/company_documents.tsv')}
    cache = {}
    for c in claims:
        if not c['quoted_passage']:
            continue
        if c['page'] in docs:
            if sources is None:
                notes.append(f"{c['claim']}: not checked here: fetch the address and compare the sha256 ({c['page']}; sha256 {c['sha256']})")
                continue
            path = os.path.join(sources, docs[c['page']]['kept_outside_the_entry_as'])
        else:
            path = os.path.join(H, c['page'])
        if path not in cache:
            b = open(path, 'rb').read()
            cache[path] = (hashlib.sha256(b).hexdigest(), alnum(page_text(path)))
        h, t = cache[path]
        if h != c['sha256']:
            errs.append('page sha256 differs: ' + c['claim'])
        elif alnum(c['quoted_passage']) not in t:
            errs.append('quotation not on its page: ' + c['claim'])
    return errs, notes


MONTHS = {'Jan.': 1, 'Feb.': 2, 'March': 3, 'April': 4, 'May': 5, 'June': 6, 'July': 7, 'Aug.': 8, 'Sept.': 9, 'Oct.': 10, 'Nov.': 11, 'Dec.': 12}
DATEWORDS = {}
for mo, k in MONTHS.items():
    for dd in range(1, 32):
        for yy in (2025, 2026):
            DATEWORDS[f'{mo} {dd}, {yy}'] = f'{yy}-{k:02d}-{dd:02d}'

SOURCES = sys.argv[sys.argv.index('--sources') + 1] if '--sources' in sys.argv else None
counts, layout, dates, claims = rd('counts.tsv'), rd('layout.tsv'), rd('dates.tsv'), rd('claims.tsv')
crops = {f[:-5]: json.load(open(os.path.join(H, 'crops', f), encoding='utf-8')) for f in sorted(os.listdir(os.path.join(H, 'crops'))) if f.endswith('.json')}
if '--planted' in sys.argv:
    faults = []
    c2 = copy.deepcopy(counts)
    next(c for c in c2 if c['key'] == 'ny2026_same')['value'] = '63'
    faults.append(('a changed count (62 to 63)', (c2, layout, dates, crops, claims)))
    l2 = copy.deepcopy(layout)
    for l in l2:
        if l['card'] == 'card1' and 'March 27, 2026' in l['text']:
            l['text'] = l['text'].replace('March 27, 2026', 'March 26, 2026')
    faults.append(('a swapped date (March 27 to March 26)', (counts, l2, dates, crops, claims)))
    k2 = copy.deepcopy(crops)
    k2['c2_false_il']['passage'] = k2['c2_false_il']['passage'].replace('materially false', 'knowingly false')
    faults.append(('a crop whose words are not on its page', (counts, layout, dates, k2, claims)))
    q2 = copy.deepcopy(claims)
    next(c for c in q2 if c['claim'] == 'G04')['quoted_passage'] += ' or else'
    faults.append(('a quotation changed', (counts, layout, dates, crops, q2)))
    caught = 0
    for name, args in faults:
        e, _ = check(*args, SOURCES)
        print(('caught: ' if e else 'NOT CAUGHT: ') + name + (f' ({e[0]})' if e else ''))
        caught += bool(e)
    print(f'caught: {caught} of {len(faults)}')
    sys.exit(0 if caught == len(faults) else 1)
errs, notes = check(counts, layout, dates, crops, claims, SOURCES)
for n in notes:
    print(n)
for e in errs:
    print('FAIL', e)
print('checked against the saved copies' if SOURCES else 'company quotations: not checked here: fetch the address and compare the sha256')
print('check_card: ' + ('all hold' if not errs else f'{len(errs)} fail'))
sys.exit(1 if errs else 0)
