#!/usr/bin/env python3
"""check_card.py: recounts counts.tsv from tables/dates.tsv by its own code, checks every dated mark drawn on card 1
(layout.tsv) against the dates table, card 2's footnote panel against tables/memo_footnotes.tsv, and checks every crop file against the sha256 its JSON records. Exit 0 when all hold.
  python3 -I -B check_card.py [--sources <folder>]            (the check)
  python3 -I -B check_card.py --planted [--sources <folder>]  (runs the planted faults: each must be caught; exit 0 when all are caught)
Company documents (Anthropic's pages and reports, the chief executive's essay) are not in this entry. With --sources <folder>
(the saved copies under the names in record/company_documents.tsv, column kept_outside_the_entry_as) every quotation of a
company document in claims.tsv is checked against its saved copy (sha256 first, then the words). Without it, each such claim
is listed as "not checked here: fetch the address and compare the sha256" and does not fail."""
import calendar, copy, csv, datetime as dt, hashlib, html, json, os, re, subprocess, sys
H = os.path.dirname(os.path.abspath(__file__))


def rd(p):
    with open(os.path.join(H, p), encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE, escapechar='\\'))


def months(a, b):  # whole months elapsed: a month counts once its day of the month is reached
    return (b.year - a.year) * 12 + b.month - a.month - (b.day < a.day)


def plus(a, n):
    y, m = divmod(a.month - 1 + n, 12)
    return dt.date(a.year + y, m + 1, min(a.day, calendar.monthrange(a.year + y, m + 1)[1]))


def check(dates, counts, layout):
    e = []
    D = {r['step']: dt.date.fromisoformat(r['date']) for r in dates}
    k = {r['count']: r['value'] for r in counts}
    end18 = plus(D['D1'], 18)
    laws = [D['D3'], D['D5'], D['D9']]
    want = {'state_laws_signed': str(len(laws)), 'months_page_to_last_signing': str(next(n for n in range(1, 60) if plus(D['D1'], n) >= max(laws))),
            'whole_months_elapsed_page_to_last_signing': str(months(D['D1'], max(laws))),
            'months_page_to_memo': str(months(D['D1'], D['D2'])), 'eighteen_months_end': end18.isoformat(),
            'laws_signed_inside_eighteen_months': str(sum(d <= end18 for d in laws)),
            'signed_texts_inside_eighteen_months': str(sum(d <= end18 for d in (D['D3'], D['D5'], D['D7'], D['D9']))),
            'months_after_eighteen_to_illinois': str(months(end18, D['D9']))}
    for n, v in want.items():
        if k.get(n) != v:
            e.append(f'count differs: {n} is {k.get(n)}, recounted {v}')
    marks = {l['text'].split(':')[0]: l['text'].split(':')[1:] for l in layout if l['kind'] == 'mark'}
    for step in ('D1', 'D2', 'D3', 'D5', 'D7', 'D9'):
        if step not in marks:
            e.append('mark not drawn: ' + step); continue
        iso, side = marks[step]
        if iso != D[step].isoformat():
            e.append(f'mark drawn at another date: {step}')
        if side != ('inside' if D[step] <= end18 else 'after'):
            e.append(f'mark drawn on the wrong side of the eighteen months: {step}')
    return e


def panel(notes, counts, layout):
    """Card 2's count panel: one drawn box per footnote of tables/memo_footnotes.tsv, filled exactly where the note points to
    anthropic.com; the number of notes and of hosts as counts.tsv states them."""
    e = []
    k = {r['count']: r['value'] for r in counts}
    drawn = {l['text'].split(':')[0]: l['text'].split(':') for l in layout if l['card'] == 'card2' and l['kind'] == 'footnote'}
    if len(notes) != int(k['memo_footnotes']) or len({n['host'] for n in notes}) != int(k['memo_footnote_hosts']):
        e.append('footnote table differs from counts.tsv')
    if set(drawn) != {n['note'] for n in notes}:
        e.append('footnote panel: drawn boxes differ from the footnote table')
    for n in notes:
        got = drawn.get(n['note'])
        if got and (got[1] != n['host'] or (got[2] == 'filled') != (n['host'] == 'anthropic.com')):
            e.append('footnote panel: box drawn wrong: note ' + n['note'])
    return e


def crops():
    e = []
    sums = {l.split()[1].split('/')[-1]: l.split()[0] for l in open(os.path.join(H, 'crops', 'memo_shared', 'SHA256SUMS.txt'))}
    for f, h in sums.items():
        if hashlib.sha256(open(os.path.join(H, 'crops', 'memo_shared', f), 'rb').read()).hexdigest() != h:
            e.append('shared memo crop differs: ' + f)
    for sub in ('memo_marked', 'memo_rewrapped'):
        m = json.load(open(os.path.join(H, 'crops', sub, 'CROPS.json'), encoding='utf-8'))
        for c in m['crops']:
            for l in c['lines']:
                if hashlib.sha256(open(os.path.join(H, 'crops', sub, l['file']), 'rb').read()).hexdigest() != l['sha256']:
                    e.append('memo crop differs: ' + l['file'])
    for j in sorted(os.listdir(os.path.join(H, 'crops', 'company'))):
        if j.endswith('.json'):
            m = json.load(open(os.path.join(H, 'crops', 'company', j), encoding='utf-8'))
            for l in m['lines']:
                if hashlib.sha256(open(os.path.join(H, 'crops', 'company', l['file']), 'rb').read()).hexdigest() != l['sha256']:
                    e.append('company crop differs: ' + l['file'])
    return e


def alnum(t):
    return re.sub(r'[^a-z0-9]', '', t.lower())


def copy_text(path, pages=''):
    if path.endswith('.html'):
        t = open(path, encoding='utf-8').read()
        t = re.sub(r'(?is)<(script|style)\b.*?</\1>', ' ', t)
        return html.unescape(re.sub(r'<[^>]+>', ' ', t))
    if path.endswith('.pdf'):
        a = ['pdftotext']
        if pages:
            f, _, l = pages.partition('-')
            a += ['-f', f, '-l', l or f]
        t = subprocess.run(a + [path, '-'], capture_output=True, text=True, check=True).stdout
        return re.sub(r'(?m)^\s*\d+\s+Our assessment\s*$', ' ', t)
    return open(path, encoding='utf-8').read()


def company_quotes(claims, sources):
    docs = {d['document']: d for d in rd('record/company_documents.tsv')}
    by_title = {d['title']: d for d in docs.values() if not d['document'].endswith('.rendered')}
    errs, notes, cache = [], [], {}
    for c in claims:
        if c['kind'] != 'company document':
            continue
        d = by_title[c['document']]
        if not sources:
            notes.append(f"{c['claim']}: not checked here: fetch the address and compare the sha256 ({c['page']}; sha256 {c['sha256']})")
            continue
        path = os.path.join(sources, d['kept_outside_the_entry_as'])
        key = (path, c['pdf_page'])
        if key not in cache:
            b = open(path, 'rb').read()
            cache[key] = (hashlib.sha256(b).hexdigest(), alnum(copy_text(path, c['pdf_page'])))
        h, t = cache[key]
        if h != c['sha256'] or h != d['sha256']:
            errs.append('saved copy sha256 differs: ' + c['claim'])
        elif alnum(c['quoted_passage']) not in t:
            errs.append('quotation not in its saved copy: ' + c['claim'])
    return errs, notes


SOURCES = sys.argv[sys.argv.index('--sources') + 1] if '--sources' in sys.argv else None
dates, counts, layout, claims = rd('tables/dates.tsv'), rd('counts.tsv'), rd('layout.tsv'), rd('claims.tsv')
notes_fn = rd('tables/memo_footnotes.tsv')
if '--planted' in sys.argv:
    caught = 0
    d1 = copy.deepcopy(dates); next(r for r in d1 if r['step'] == 'D9')['date'] = '2026-04-06'  # Illinois moved inside the span
    caught += bool(check(d1, counts, layout))
    k2 = copy.deepcopy(counts); next(r for r in k2 if r['count'] == 'months_page_to_last_signing')['value'] = '20'
    caught += bool(check(dates, k2, layout))
    l3 = [l for l in layout if not (l['kind'] == 'mark' and l['text'].startswith('D5:'))]
    caught += bool(check(dates, counts, l3))
    l4 = copy.deepcopy(layout)
    for l in l4:
        if l['kind'] == 'mark' and l['text'].startswith('D9:'):
            l['text'] = l['text'].replace(':after', ':inside')
    caught += bool(check(dates, counts, l4))
    l5 = copy.deepcopy(layout)
    for l in l5:
        if l['card'] == 'card2' and l['kind'] == 'footnote' and l['text'].startswith('7:'):
            l['text'] = l['text'].replace(':open', ':filled')  # a third source drawn as Anthropic's
    caught += bool(panel(notes_fn, counts, l5))
    want = 5
    if SOURCES:
        want = 6
        c5 = copy.deepcopy(claims)
        k = next(c for c in c5 if c['claim'] == 'T04')
        k['quoted_passage'] = k['quoted_passage'].replace('backstop', 'first choice')
        caught += bool(company_quotes(c5, SOURCES)[0])
    print(f'planted faults caught: {caught} of {want}')
    sys.exit(0 if caught == want else 1)
e = check(dates, counts, layout) + panel(notes_fn, counts, layout) + crops()
ce, notes = company_quotes(claims, SOURCES)
e += ce
if notes:
    print('\n'.join(notes))
elif SOURCES:
    print(f'company quotations checked against the saved copies: {sum(c["kind"] == "company document" for c in claims)}')
print('\n'.join(e) if e else 'check_card: all hold')
sys.exit(1 if e else 0)
