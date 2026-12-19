#!/usr/bin/env python3
"""check_card.py [--outside FOLDER] [--self-test] : checks the three cards of this entry against its tables and saved pages.
Run from the entry's folder. 1. the counts printed on card 1 and 2 equal counts.tsv; 2. each bill's strip of quarters on card 1 equals
tables/the_11_bills_and_the_printed_positions.tsv; 3. SUPPORT is drawn only for the bills the table marks; 4. each crop's document is in
pages/ with the sha256 its JSON gives, and every printed line of the crop stands in that document's text; 5. the "developer" counts drawn
on card 2 equal the table and a fresh count of the chaptered XML; 7. the round-2 cells and labels (SB 53 cell, AB 1864 name, the typeset 406214 sentence, the headline, the SB 813 note, the SB 53 label, the foot); 6. claims.tsv: every row from a file in the entry found again, the planted
rows not; rows from Anthropic's documents are checked only with --outside <folder holding their saved copies>, otherwise "not checked here".
--self-test plants four faults (a count, a strip, a crop line, a word of the typeset sentence on card 2) and must see each one fail. Exit 0 when all pass."""
import csv, hashlib, html, json, os, re, subprocess, sys, zipfile
E = os.path.dirname(os.path.abspath(__file__))
def tsv(p):
    with open(os.path.join(E, p), encoding='utf-8', newline='') as f: return list(csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE))
def docx_text(p):
    xml = zipfile.ZipFile(p).read('word/document.xml').decode('utf-8', 'replace')
    xml = re.sub(r'</w:p>', '\n', xml); return html.unescape(re.sub(r'<[^>]+>', '', xml))
norm = lambda s: re.sub(r'[^a-z0-9]', '', s.replace('\u2019', "'").lower())
def check(plant=None):
    fails = []
    C = {r['count']: r['value'] for r in tsv('counts.tsv')}
    if plant == 'count': C['bills named on the reports'] = '12'
    L = tsv('layout.tsv'); txt = {c: ' '.join(r['text'] for r in L if r['card'] == c and r['kind'] == 'text') for c in {r['card'] for r in L}}
    c1 = [c for c in txt if c.startswith('card_1')][0]; c2 = [c for c in txt if c.startswith('card_2')][0]
    n, k = C['bills named on the reports'], C['bills where the Legislature prints Anthropic in support']
    for s in (f'name {n} bills.', f'support on {k}.', f'{k} of {n}'):
        if s not in txt[c1]: fails.append(f'card 1 lacks "{s}"')
    B = {r['bill']: r for r in tsv('tables/the_11_bills_and_the_printed_positions.tsv')}
    Q = ['2024 Q3', '2024 Q4', '2025 Q1', '2025 Q2', '2025 Q3', '2025 Q4', '2026 Q1', '2026 Q2', '2026 Q3']
    held = [r['quarter'] for r in tsv('tables/reports.tsv')]
    strips = {r['text'].split(':')[0]: r['text'].split(': ')[1] for r in L if r['kind'] == 'strip'}
    for b, r in B.items():
        qs = r['quarters_named_on_its_reports'].split(', ')
        want = ' '.join('1' if q in qs else ('x' if q not in held else '0') for q in Q)
        got = strips.get(b, '')
        if plant == 'strip' and b == 'SB 53': got = got.replace('1', '0', 1)
        if got != want: fails.append(f'strip of {b}: card {got!r}, table {want!r}')
    if txt[c1].count('SUPPORT') != sum(r['legislature_prints'] == 'SUPPORT' for r in B.values()):
        fails.append('SUPPORT drawn a different number of times than the table marks')
    for f in sorted(os.listdir(os.path.join(E, 'crops'))):
        if not f.endswith('.json'): continue
        m = json.load(open(os.path.join(E, 'crops', f), encoding='utf-8'))
        p = os.path.join(E, m['document_in_pages'])
        if hashlib.sha256(open(p, 'rb').read()).hexdigest() != m['document_sha256']: fails.append(f'{f}: document sha256 differs')
        t = norm(docx_text(p)); lines = list(m['printed_lines'])
        if plant == 'crop' and f.startswith('c2_sb53_formalize'): lines[0] = lines[0].replace('formalize', 'replace')
        for ln in lines:
            if norm(ln) not in t: fails.append(f'{f}: printed line not in its document: {ln[:60]}')
    D = {r['bill']: r for r in tsv('tables/the_four_supported_laws_whom_each_binds.tsv')}
    for b, r in D.items():
        x = open(os.path.join(E, r['chaptered_file']), encoding='utf-8').read()
        x = re.sub(r'(?s)<\?xm-deletion_mark\b.*?\?>', '', x); x = (re.search(r'(?s)<caml:Bill\b.*?</caml:Bill>', x) or re.search(r'(?s).*', x)).group(0)
        n_dev = len(re.findall(r'(?i)\bdevelopers?\b', html.unescape(re.sub(r'<[^>]+>', ' ', x))))
        if str(n_dev) != r['word_developer_in_the_law_text']: fails.append(f'{b}: developer count {n_dev} vs table')
        if f'"Developer" in the law: {n_dev} times' not in txt[c2].replace(' "Developer"', ' "Developer"'):
            if f'in the law: {n_dev} times' not in txt[c2]: fails.append(f'{b}: card 2 lacks its developer count')
    # 7. round 2 (task FIX L2): the changed cells and labels of cards 1 and 2
    cl = {r['id']: r for r in tsv('claims.tsv')}
    t2 = txt[c2]
    if plant == 'typeset': t2 = t2.replace('third party experts', 'outside experts')
    want = [(c1, 'Frontier developers report safety incidents to the State; penalties. Its letter: these requirements would formalize practices it already follows.'),
            (c1, 'The makers of gene synthesis machines and the providers of synthetic DNA'),
            (c2, '"' + cl['C30']['words_as_searched'] + '"'),
            (c2, 'Three of the four put no duty on an AI developer as a developer.'),
            (c2, 'The makers of gene synthesis machines and the providers of synthetic DNA'),
            (c2, 'The law says "develops"; it requires no one who develops AI to engage an IVO.'),
            (c2, 'the five the letter lists above it, among them reporting critical safety incidents to the State within 15 days and monetary penalties'),
            (c2, 'Law sentences from the chaptered XML; cuts marked; AB 1864 (b) described.')]
    for c, w in want:
        if w not in (t2 if c == c2 else txt[c]): fails.append(f'{c[:6]} lacks {w[:50]!r}')
    if 'YES' not in txt[c1].split(): fails.append('card 1 lacks the SB 53 cell YES')
    outside = None
    if '--outside' in sys.argv: outside = sys.argv[sys.argv.index('--outside') + 1]
    for r in tsv('claims.tsv'):
        if r['document_file'].startswith('kept outside'):
            if outside is None: continue
            pdf = os.path.join(outside, r['document_file'].split(': ')[1])
            t = subprocess.run(['pdftotext', pdf, '-'], capture_output=True, text=True).stdout
            found = norm(r['words_as_searched']) in norm(t)
        else:
            f = os.path.join(E, r['document_file'])
            t = docx_text(f) if f.endswith('.docx') else open(f, encoding='utf-8').read()
            if f.endswith('.xml'): t = html.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'(?s)<\?xm-deletion_mark\b.*?\?>', '', t)))
            found = norm(r['words_as_searched'].replace(' / ', ' ')) in norm(t)
        if found != (not r['id'].startswith('P')): fails.append(f"claim {r['id']} found={found}")
    return fails
if '--self-test' in sys.argv:
    ok = True
    for p in ('count', 'strip', 'crop', 'typeset'):
        f = check(p); print(f'planted fault {p}: ' + ('caught' if f else 'MISSED')); ok &= bool(f)
    sys.exit(0 if ok else 1)
f = check()
print('\n'.join(f) if f else 'check_card: all checks pass' + ('' if '--outside' in sys.argv else ' (claims from Anthropic\'s documents not checked here)'))
sys.exit(1 if f else 0)
