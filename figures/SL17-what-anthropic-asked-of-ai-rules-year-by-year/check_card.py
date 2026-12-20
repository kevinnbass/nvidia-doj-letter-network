#!/usr/bin/env python3
"""check_card.py : checks this entry against its saved documents and its own tables.
  python3 -I -B check_card.py                   counts recomputed from data/input; government files (pages/) checked; company quotations "not checked here"
  python3 -I -B check_card.py --outside DIR     the same, and every counted row's quoted words found again in the company documents saved under DIR
  python3 -I -B check_card.py --outside DIR --write   also writes record/quotations_found_again.tsv and claims.tsv's found_again column
  python3 -I -B check_card.py --self-test       plants six faults and shows that each is caught
Needs pdftotext (poppler) for the PDFs. Exit 0 when everything holds."""
import argparse, csv, hashlib, html, os, re, subprocess, sys, unicodedata, zipfile
from collections import Counter
E = os.path.dirname(os.path.abspath(__file__))
def tsv(p):
    with open(p, encoding='utf-8', newline='') as f: return list(csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE))
def sh(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def norm(s):
    s = unicodedata.normalize('NFKC', s)
    s = s.translate({0x2018: "'", 0x2019: "'", 0x201c: '"', 0x201d: '"', 0x2013: '-', 0x2014: '-', 0x00ad: None, 0x00a0: ' ', 0x200b: None, 0xfeff: None})
    return re.sub(r'\s+', ' ', s).strip()
def text_of(path):
    if path.endswith('.pdf'):
        t = subprocess.run(['pdftotext', '-q', path, '-'], capture_output=True, text=True, check=True).stdout
        return '\n'.join(l for l in t.replace('\f', '\n').split('\n') if not re.fullmatch(r'\s*\d{1,2}\s*', l) and not l.startswith('Anthropic, PBC'))
    if path.endswith('.docx'):
        x = zipfile.ZipFile(path).read('word/document.xml').decode('utf-8')
        x = re.sub(r'</w:p>', '\n', x); return html.unescape(re.sub(r'<[^>]+>', '', x))
    s = open(path, encoding='utf-8', errors='replace').read()
    if path.endswith(('.html', '.htm')):
        s = re.sub(r'(?is)<(script|style)\b.*?</\1>', ' ', s); s = re.sub(r'(?i)</?(strong|em|b|i|a|span|sup|sub)\b[^>]*>', '', s); s = html.unescape(re.sub(r'<[^>]+>', ' ', s))
    return s
_cache = {}
def haystack(path):
    if path not in _cache:
        raw = text_of(path); t = norm(raw); _cache[path] = (t, norm(re.sub(r'(\w)-\s+(\w)', r'\1\2', raw)))
    return _cache[path]
def fragments(q):
    parts = re.split(r'\s*\[\.\.\.\]\s*|;\s*(?=")', norm(q))
    return [p.strip().strip('"').strip() for p in parts if p.strip().strip('"').strip()]
def found(q, paths):
    """every fragment of q stands in one of the saved files, word for word after spacing and marks are normalised"""
    for p in paths:
        a, b = haystack(p)
        parts = fragments(q)
        if parts and all(f in a or f in b for f in parts): return True
    return False
def doc_paths(d, outside):
    if d['saved_copy'] == 'in the entry': return [os.path.join(E, x) for x in d['saved_file'].split()]
    if not outside: return None
    return [os.path.join(outside, x) for x in d['saved_file'].split()]
SIDE = {'ASKED TO ADD': 'add', 'ENDORSED': 'add', 'ASKED TO CUT': 'cut', 'OPPOSED': 'cut'}
def year(a): m = re.match(r'(\d{4})', a); return m.group(1) if m else 'no ISO date'
def recount(rows):
    c = {}
    for r in rows:
        s = SIDE.get(r['c_drawn'])
        if s and year(r['a_date']) in ('2025', '2026'): c[(year(r['a_date']), s)] = c.get((year(r['a_date']), s), 0) + 1
    for r in tsv(os.path.join(E, 'tables', 'asks_2023_2024_both_readers.tsv')): c[(r['year'], r['direction'])] = c.get((r['year'], r['direction']), 0) + 1
    return c
NAME = {'add': 'asked to add or endorsed', 'cut': 'asked to cut or opposed'}
def check(outside, write=False, rows=None, docs=None, counts=None, quiet=False):
    rows = rows or tsv(os.path.join(E, 'data', 'input', 'ledger_rows.tsv')); docs = docs or {d['document_key']: d for d in tsv(os.path.join(E, 'data', 'input', 'documents.tsv'))}
    counts = counts or {r['count']: r['value'] for r in tsv(os.path.join(E, 'counts.tsv'))}
    bad, out = [], []
    for k, d in docs.items():
        ps = doc_paths(d, outside)
        if ps is None: continue
        if len(ps) != len(d['sha256'].split()): bad.append('hash count ' + k)
        for p, h in zip(ps, d['sha256'].split()):
            if not os.path.exists(p) or sh(p) != h: bad.append('sha ' + k)
    controls = 0
    for rf in ('reader_1_asks.tsv', 'reader_2_asks.tsv'):
        for r in tsv(os.path.join(E, 'data', 'input', rf)):
            d = docs[r['doc']]; ps = doc_paths(d, outside)
            if ps is None: out.append([r['row_id'], r['doc'], 'not checked here']); continue
            ok = found(r['sentence'], ps)
            words = r['sentence'].split()
            words[len(words)//2] = 'ALTEREDCONTROL'
            if found(' '.join(words), ps): bad.append('altered reader sentence ' + r['row_id'])
            else: controls += 1
            out.append([r['row_id'], r['doc'], 'yes' if ok else 'NO'])
            if not ok: bad.append('quote ' + r['row_id'])
    for r in rows:
        if r['c_drawn'] not in SIDE or year(r['a_date']) not in ('2025', '2026'): continue
        d = docs[r['document_key']]; ps = doc_paths(d, outside)
        if ps is None: out.append([r['row_id'], r['document_key'], 'not checked here']); continue
        ok = found(r['c_verb_quoted'], ps)
        if found('ALTEREDCONTROL '+r['c_verb_quoted'], ps): bad.append('altered ledger words ' + r['row_id'])
        else: controls += 1
        out.append([r['row_id'], r['document_key'], 'yes' if ok else 'NO'])
        if not ok: bad.append('quote ' + r['row_id'])
    rc = recount(rows)
    def tab(name): return tsv(os.path.join(E,'tables',name+'.tsv'))
    led = {r['row_id']:r for r in rows if r['a_date'][:4] in ('2025','2026') and r['c_drawn'] in SIDE}
    for r in led.values():
        if r['c_drawn'] != r['c_class'] or r['c_drawn'] != r['r2_c_class'] or r['agree_c']!='yes':
            bad.append('ledger readers disagree ' + r['row_id'])
    late = tab('asks_2025_2026_from_the_ledger')
    if {r['row_id']:r['class_drawn'] for r in late} != {k:r['c_drawn'] for k,r in led.items()} or len(late)!=len(led):
        bad.append('counted ledger rows')
    early = tab('asks_2023_2024_both_readers')
    units = tab('annual_positions')
    anchored = {r['count_id']:(r['year'],r['class_counted']) for r in early}
    anchored.update({k:(r['a_date'][:4],r['c_drawn']) for k,r in led.items()})
    if {r['count_id']:(r['year'],r['class']) for r in units}!=anchored or len(units)!=len(anchored):
        bad.append('annual units')
    if any(SIDE.get(r['class']) != r['side'] for r in units): bad.append('unit side')
    for yrow in tab('by_year'):
        y = yrow['year']
        if any(rc.get((y,s),0)!=int(yrow[NAME[s].replace(' ','_')]) for s in NAME): bad.append('year rows ' + y)
        if int(yrow['with_a_direction'])!=sum(t['year']==y for t in units): bad.append('year sum ' + y)
    classes = Counter(t[1] for t in anchored.values())
    for cl in SIDE:
        if str(classes[cl])!=counts.get('total class '+cl): bad.append('count class ' + cl)
    for side,label in NAME.items():
        if str(sum(v for (y,s),v in rc.items() if s==side))!=counts['total '+label]: bad.append('count total ' + side)
    if str(sum(rc.values()))!=counts['total with a direction']: bad.append('count total')
    if 'R801' in led or 'R802' not in led or led['R802']['c_drawn']!='ENDORSED':
        bad.append('contribution and endorsement')
    apart = tab('rows_counted_apart')
    if [(r['row_ids'],r['class']) for r in apart if r['counted_apart_as']=='contribution']!=[('R801','PAID FOR SPEECH')]:
        bad.append('contribution classification')
    if [r['row_ids'] for r in apart if r['date_basis']=='undated']!=['R008'] or sum(r['date_basis']=='reporting period' for r in apart)!=51:
        bad.append('reporting periods')
    if [r['row_id'] for r in tab('adds_of_2026_by_group') if r['group']=='chips']!=['R802']: bad.append('chip rows')
    letter = tab('letter_changes_and_sentences')
    single = [r for r in letter if r['change_reader_2']==r['sentence_first_row']]
    if Counter(r['direction'] for r in letter)!=Counter(cut=15,add=1,disputed=1) or Counter(r['direction'] for r in single)!=Counter(cut=14,add=1,disputed=1):
        bad.append('letter units')
    for unit,rs in [('changes',letter),('sentences',single)]:
        name = 'July 23 letter '+unit
        if str(len(rs))!=counts[name]: bad.append('count ' + name)
        for key in ('add','cut','disputed'):
            if str(sum(r['direction']==key for r in rs))!=counts[name+' '+key]:bad.append('count ' + name + ' ' + key)
    weighted = Counter(r['count_id'] for r in letter if r['annual_weight']=='1')
    if weighted!=Counter(r['count_id'] for r in early if r['document_key']=='sia_letter_20240723'): bad.append('letter annual weights')
    if len(out)!=159 or len({o[0] for o in out})!=len(out): bad.append('input and ledger row count')
    if outside and controls!=len(out): bad.append('altered row controls')
    for y in ('2023', '2024', '2025', '2026'):
        for s in ('add', 'cut'):
            if str(rc.get((y, s), 0)) != counts.get(f'{y} {NAME[s]}'): bad.append(f'count {y} {s}')
    rev = [r['revenue_in_millions_as_printed'] for r in tsv(os.path.join(E, 'data', 'input', 'revenue_as_printed.tsv'))]
    c22 = next(c['words_as_searched'] for c in tsv(os.path.join(E, 'claims.tsv')) if c['id'] == 'C22').replace('$ ', '').split()[1:]
    if c22!=['41','386','4,585','2,545','33,242'] or [c22[0], c22[1], c22[2], c22[4]] != rev: bad.append('revenue figures differ from the printed row')
    cl = tsv(os.path.join(E, 'claims.tsv')); cl_out = []
    for c in cl:
        d = docs[c['document_key']]; ps = doc_paths(d, outside)
        st = 'not checked here' if ps is None else str(found(c['words_as_searched'], ps))
        cl_out.append(st)
        if ps is not None and ((c['id'].startswith('C') and st != 'True') or (c['id'].startswith('P') and st != 'False')): bad.append('claim ' + c['id'])
    if not set(('C30','C32','C33','C34','C35','C37','C42','C43','P07','P08','P09','P10','P11')) <= {x['id'] for x in cl}: bad.append('claim coverage')
    index = {c['id']:c for c in cl}
    if len(index)!=len(cl):bad.append('duplicate claim identifier')
    for label in tsv(os.path.join(E,'data','input','card_labels.tsv')):
        if label['card']!='2':continue
        rid = label['row_id']
        citation = index.get(label['source_ref'])
        if not citation or rid not in led or led[rid]['document_key'] != citation['document_key']:
            bad.append('claim source for ' + rid)
    condition = next(x['words_as_searched'] for x in cl if x['id']=='C30')
    if 'falls short of best practices or relevant standards, in a way that materially contributed to the catastrophe' not in condition:
        bad.append('liability condition')
    if write and not bad:
        with open(os.path.join(E, 'record', 'quotations_found_again.tsv'), 'w', encoding='utf-8', newline='') as f:
            f.write('row_id\tdocument_key\tquoted_words_found_again\n'); [f.write('\t'.join(o) + '\n') for o in out]
        with open(os.path.join(E, 'claims.tsv'), 'w', encoding='utf-8', newline='') as f:
            f.write('\t'.join(cl[0].keys()) + '\n')
            for c, st in zip(cl, cl_out): c['found_again'] = st; f.write('\t'.join(c.values()) + '\n')
    if not quiet:
        n = sum(1 for o in out if o[2] == 'yes'); nc = sum(1 for o in out if o[2] == 'not checked here')
        print(f'{len(out)} source rows (116 reader excerpts, 43 ledger entries), found {n}, unchecked {nc}, altered controls missed {controls}, positive claims {sum(c["id"].startswith("C") for c in cl)}, planted claims {sum(c["id"].startswith("P") for c in cl)}, problems {bad}')
    return bad
def self_test(outside):
    rows = tsv(os.path.join(E, 'data', 'input', 'ledger_rows.tsv')); docs = {d['document_key']: d for d in tsv(os.path.join(E, 'data', 'input', 'documents.tsv'))}
    counts = {r['count']: r['value'] for r in tsv(os.path.join(E, 'counts.tsv'))}
    caught = 0
    r1 = [dict(r) for r in rows]; i = next(i for i, r in enumerate(r1) if r['document_key'].startswith('SB813'))
    r1[i]['c_verb_quoted'] = 'This bill is opposed by Anthropic'
    if any(b.startswith('quote') for b in check(outside, rows=r1, docs=docs, counts=counts, quiet=True)): caught += 1; print('planted quote: caught')
    c2 = dict(counts); c2['2024 asked to cut or opposed'] = '17'
    if any(b.startswith('count') for b in check(outside, rows=rows, docs=docs, counts=c2, quiet=True)): caught += 1; print('planted count: caught')
    d3 = {k: dict(v) for k, v in docs.items()}; k = next(k for k in d3 if d3[k]['saved_copy'] == 'in the entry'); d3[k]['sha256'] = '0' * 64
    if any(b.startswith('sha') for b in check(outside, rows=rows, docs=d3, counts=counts, quiet=True)): caught += 1; print('planted sha: caught')
    r4 = [dict(r) for r in rows]; j = next(i for i, r in enumerate(r4) if r['c_drawn'] == 'LOBBIED, NO POSITION PRINTED'); r4[j]['c_drawn'] = 'ASKED TO CUT'; r4[j]['a_date'] = '2025-01-01'; r4[j]['document_key'] = 'action_plan_20250723'; r4[j]['c_verb_quoted'] = 'we continue to oppose'
    if any(b.startswith('count') for b in check(outside, rows=r4, docs=docs, counts=counts, quiet=True)): caught += 1; print('planted class: caught')
    r5 = [dict(r) for r in rows]
    next(x for x in r5 if x['row_id']=='R801')['c_drawn'] = 'ENDORSED'
    if 'contribution and endorsement' in check(outside, rows=r5, docs=docs, counts=counts, quiet=True):
        caught+=1
        print('planted contribution as endorsement: caught')
    c6 = dict(counts)
    c6['July 23 letter changes cut']='14'
    if 'count July 23 letter changes cut' in check(outside, rows=rows, docs=docs, counts=c6, quiet=True):
        caught+=1
        print('planted sentence count used for changes: caught')
    return caught == 6
if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--outside')
    action = parser.add_mutually_exclusive_group()
    action.add_argument('--write', action='store_true')
    action.add_argument('--self-test', action='store_true')
    args = parser.parse_args()
    if args.write and not args.outside: parser.error('--write needs --outside')
    if args.self_test: sys.exit(0 if self_test(args.outside) else 1)
    sys.exit(1 if check(args.outside, write=args.write) else 0)
