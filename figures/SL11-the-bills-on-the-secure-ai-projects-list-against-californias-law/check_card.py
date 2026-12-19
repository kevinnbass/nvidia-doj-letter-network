#!/usr/bin/env python3
"""check_card.py: checks the card against this entry's tables and saved pages.  python3 -I -B check_card.py [--sources <folder>] [--plant <fault>]
1 every bar and every "n of N" on the card equals ranked.tsv; the bars stand in the order of the share; S. 2630's line and the three of
  another kind equal counts.tsv / ranked.tsv; 2 every status drawn is ranked.tsv's, and its words are found again in its saved page
  (tags stripped, spaces joined); 3 every ranked row's numbers are recounted from its overlap table; 4 no barred word on the card;
  5 the two crops: their JSON names the page, the sha256 of the saved copy and the marked words; with --sources (the folder holding the
  saved list page, which is not part of this entry) the two sentences are found again in it and its sha256 matches; without it:
  "not checked here".
--plant takes one of: number, order, status, recount, barred, crop  (each must make the check FAIL; the ladder runs them)."""
import argparse, csv, hashlib, html, json, os, re, subprocess, sys
K = os.path.dirname(os.path.abspath(__file__))
rd = lambda p: list(csv.DictReader(open(os.path.join(K, p), encoding='utf-8'), delimiter='\t', quoting=csv.QUOTE_NONE))
ap = argparse.ArgumentParser(); ap.add_argument('--sources'); ap.add_argument('--plant'); a = ap.parse_args()
BARRED = ['copied', 'copy ', 'lifted', 'template', 'model bill', 'wrote the', 'drafted', 'authored', 'behind', 'identical', 'one text',
          'one law', 'lobby', 'witness slip', '$', 'dollar', 'funder', 'funded', 'donor', 'Rep.', 'Sen.', 'Asm.', 'Assemblyman', 'Senator']
lay = rd('layout.tsv'); ranked = rd('ranked.tsv'); counts = {r['key']: r['value'] for r in rd('counts.tsv')}
texts = [r['text'].replace('\u00a0', ' ') for r in lay if r['kind'] == 'text']
bars = [r for r in lay if r['kind'] == 'bar']
if a.plant == 'number': texts = [t.replace('62 of 126', '63 of 126') for t in texts]
if a.plant == 'order': bars = bars[::-1]
if a.plant == 'status': ranked[0] = dict(ranked[0], status_found_as='SIGNED CHAP.97')
if a.plant == 'recount': ranked[2] = dict(ranked[2], same=str(int(ranked[2]['same']) + 1))
if a.plant == 'barred': texts.append('the words were copied')
err = []
fr = [r for r in ranked if r['kind'] == 'frontier']
card_all = ' '.join(texts)
# 1 numbers and order
for r in fr:
    if f"{r['same']} of {r['total']}" not in texts: err.append('number not on the card: ' + r['key'])
    b = [x for x in bars if x['text'].startswith(r['key'] + ':')]
    if len(b) != 1 or b[0]['text'] != f"{r['key']}:same={r['same']}:total={r['total']}" or int(b[0]['size_or_width']) != round(1500 * int(r['same']) / int(r['total'])):
        err.append('bar differs: ' + r['key'])
order = [x['text'].split(':')[0] for x in bars]
want = [r['key'] for r in sorted(fr, key=lambda r: -int(r['same']) / int(r['total']))]
if order != want: err.append('bars not in the order of the share: %s' % order)
if f"S. 2630: {counts['s2630_same']} of {counts['s2630_total']}" not in card_all: err.append("S. 2630's line differs")
o = {r['key']: r for r in ranked}
if f"{o['ab1864']['same']} of {o['ab1864']['total']}, {o['a3283']['same']} of {o['a3283']['total']}, {o['co']['same']} of {o['co']['total']}" not in card_all:
    err.append('the three of another kind differ')
# 2 statuses
def strip(p):
    if p.endswith('.pdf'):
        t = subprocess.run(['pdftotext', '-layout', p, '-'], capture_output=True, text=True).stdout
    else:
        t = open(p, encoding='utf-8', errors='replace').read()
        if not (p.endswith('.json') or p.endswith('.dat')):
            t = re.sub(r'(?s)<(script|style)[^>]*>.*?</\1>', ' ', t); t = html.unescape(re.sub(r'<[^>]+>', ' ', t))
    return re.sub(r'\s+', ' ', t)
for r in fr:
    if r['status_short'] not in card_all: err.append('status not on the card: ' + r['key'])
    if r['status_found_as'] not in strip(os.path.join(K, r['status_page'])): err.append('status not found in its page: ' + r['key'])
# 3 recount from the overlap tables
SRC = {'ma': ('overlap_MA_S3228_against_sb53.tsv', 'A'), 'tn': ('overlap_TN_SB2171_against_sb53.tsv', 'FRONTIER'), 'ne': ('overlap_NE_LB1083_INTRO_against_sb53.tsv', 'A'),
       'ut': ('overlap_UT_HB286S01_against_sb53.tsv', 'FRONTIER'), 'nj': ('overlap_NJ_A5864_I1_against_sb53.tsv', 'A'), 'mi': ('overlap_MI_HB4668_INTRO_against_sb53.tsv', 'A'),
       'ny': ('overlap_NY_S8828_against_sb53.tsv', 'ARTICLE'), 'il': ('overlap_IL_PA104_0538_against_sb53.tsv', None),
       'ab1864': ('overlap_CA_AB1864_CHP_against_sb53.tsv', 'A'), 'a3283': ('overlap_NY_A3283C_against_sb53.tsv', 'A'), 'co': ('overlap_CO_HB25_1212_INTRO_against_sb53.tsv', 'A')}
for r in ranked:
    fn, part = SRC[r['key']]
    rows = [x for x in rd('tables/' + fn) if part is None or x['part'] == part]
    same = sum(1 for x in rows if x['class'] == 'the same words')
    if (same, len(rows)) != (int(r['same']), int(r['total'])): err.append('recount differs: %s %d of %d' % (r['key'], same, len(rows)))
# 4 barred words
for w in BARRED:
    for t in texts:
        if w.lower() in t.lower(): err.append('barred word on the card: %r in %r' % (w, t[:60]))
# 5 crops
for nm in ('c1_list_advised_on_and_promoted', 'c2_list_nine_states'):
    j = json.load(open(os.path.join(K, 'crops', nm + '.json'), encoding='utf-8'))
    if a.plant == 'crop' and nm.startswith('c2'): j['saved_copy_sha256'] = '0' * 64
    if not j.get('marked') or len(j.get('saved_copy_sha256', '')) != 64: err.append('crop record incomplete: ' + nm)
    if a.sources:
        p = os.path.join(a.sources, 'body.html')
        if hashlib.sha256(open(p, 'rb').read()).hexdigest() != j['saved_copy_sha256']: err.append('saved copy differs from the crop record: ' + nm)
        if j['passage'] not in strip(p): err.append('sentence not found in the saved page: ' + nm)
        for m in j['marked']:
            if m not in j['passage']: err.append('marked words not in the sentence: ' + nm)
print('company page: ' + ('checked against the saved copy' if a.sources else 'not checked here (the saved copy is kept outside the entry)'))
for e in err: print('FAIL', e)
print('check_card: %s (%d problems)' % ('PASS' if not err else 'FAIL', len(err)))
sys.exit(1 if err else 0)
