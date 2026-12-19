#!/usr/bin/env python3
"""check_card.py: checks entry SL7 against its own tables and the official XML in pages/.
  python3 -I -B check_card.py [--sources <folder with the saved company copies>] [--plant <fault>|list]
Prints one line per check and 'check_card: PASS' or 'check_card: FAIL'; exit 0 or 1. A planted fault must make it FAIL."""
import argparse, csv, glob, hashlib, html, json, os, re, subprocess, sys
H = os.path.dirname(os.path.abspath(__file__))
FAULTS = ['count', 'sentence', 'search', 'planted', 'crop', 'shape', 'company', 'kind', 'analysis', 'para2']


def tsv(name):
    with open(os.path.join(H, name), encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE, quotechar=None, escapechar='\\'))


def norm(s):
    s = s.replace('\u2019', "'").replace('\u2018', "'").replace('\u201c', '"').replace('\u201d', '"').replace('\u00a0', ' ')
    return re.sub(r'\s+', ' ', s).strip()


def act(f, whole=False):
    s = open(os.path.join(H, 'pages', 'california', f), encoding='utf-8').read()
    s = re.sub(r'<\?.*?\?>', '', s, flags=re.S)
    if not whole:
        s = s[s.find('<caml:Bill '):]
    s = re.sub(r'<span class="(EnSpace|ThinSpace)"/>', ' ', s)
    s = re.sub(r'</p>|<caml:Num>', ' \n', s)
    return norm(html.unescape(re.sub(r'<[^>]+>', ' ', s)))


def alnum(s):
    return re.sub(r'[^a-z0-9]', '', norm(s).lower())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--sources')
    ap.add_argument('--plant')
    a = ap.parse_args()
    if a.plant == 'list':
        print('\n'.join(FAULTS)); return 0
    bad = []
    def ok(c, msg):
        print(('ok    ' if c else 'FAIL  ') + msg)
        if not c:
            bad.append(msg)
    rows = tsv('ask_by_ask.tsv')
    if a.plant == 'count':
        rows[0]['drawn_class'] = 'as asked'
    asks = [r for r in rows if r['group'] == 'ask']
    fw = [r for r in rows if r['group'] != 'ask']
    n = [sum(r['drawn_class'] == k for r in asks) for k in ('as asked', 'in part', 'not as asked or no counterpart')]
    ok(len(asks) == 17 and n == [9, 4, 4], f'the 17 asks: {n} (want 9, 4, 4)')
    nf = [sum(r['drawn_class'] == k for r in fw) for k in ('as asked', 'in part', 'not as asked or no counterpart')]
    ok(len(fw) == 3 and nf == [0, 2, 1], f'the framework: {nf} (want 0, 2, 1)')
    # round 2: the kind of each ask (ask_kind), judged from the letter's verb (ask_verb, printed in the ask sentence)
    if a.plant == 'kind':
        [r for r in asks if r['ask_id'] == 'M4a'][0]['ask_kind'] = 'take out or loosen'
    verb_ok = all(r['ask_verb (as printed in the ask sentence)'] and r['ask_verb (as printed in the ask sentence)'] in r['ask_sentence_whole (the letter, straight marks)'] for r in asks)
    take = [r['ask_id'] for r in asks if r['ask_kind'] == 'take out or loosen']
    take_aa = [r['ask_id'] for r in asks if r['ask_kind'] == 'take out or loosen' and r['drawn_class'] == 'as asked']
    ok(verb_ok and len(take) == 8 and len(take_aa) == 8 and all(r['ask_kind'] in ('take out or loosen', 'put in or change') for r in asks),
       f'the kinds: {len(take_aa)} of the {n[0]} as asked are of kind take out or loosen; {len(take)} asks of that kind in all (want 8 and 8); every verb printed in its ask')
    order = ['AS ASKED', 'AS ASKED IN PART', 'NOT AS ASKED', 'NO SUCH POINT']
    cls = {'AS ASKED': 'as asked', 'AS ASKED IN PART': 'in part', 'NOT AS ASKED': 'not as asked or no counterpart', 'NO SUCH POINT': 'not as asked or no counterpart'}
    ok(all(r['stricter_verdict'] == max(r['reader_1_verdict'], r['reader_2_verdict'], key=order.index) and r['drawn_class'] == cls[r['stricter_verdict']] for r in rows),
       'every row: stricter_verdict is the stricter reader verdict and drawn_class follows it')
    T = {'sb53': act('CA-SB53-2025-CHP.xml'), 'jul3': act('CA-SB1047-2024-AMD-0703.xml'), 'enr': act('CA-SB1047-2024-ENR.xml')}
    W53 = act('CA-SB53-2025-CHP.xml', whole=True)
    claims = tsv('claims.tsv')
    if a.plant == 'sentence':
        claims[[i for i, c in enumerate(claims) if c['claim'].startswith('G')][0]]['quoted_passage (straight marks; whole sentence unless noted)'] += ' planted'
    g = [c for c in claims if c['claim'].startswith('G')]
    miss = [c['claim'] for c in g if norm(c['quoted_passage (straight marks; whole sentence unless noted)']) not in T['sb53']]
    ok(not miss, f'{len(g)} SB 53 sentences of claims.tsv found in the official XML' + (f'; missing {miss}' if miss else ''))
    sents = []
    for r in rows:
        for part in r['sb53_sentences_whole (re-found in the official XML by this script)'].split(' || '):
            if ': "' in part:
                sents.append(part.split(': "', 1)[1][:-1])
    for r in tsv('beyond_the_letter.tsv'):
        sents.append(r['sb53_sentence_whole'])
    miss = [s[:50] for s in sents if norm(s) not in T['sb53']]
    ok(sents and not miss, f'{len(sents)} SB 53 sentences of ask_by_ask.tsv and beyond_the_letter.tsv found' + (f'; missing {miss}' if miss else ''))
    S = tsv('searches.tsv')
    if a.plant == 'search':
        S[0]['hits_sb53_act'] = '3'
    if a.plant == 'planted':
        S[-1]['term (case-insensitive, substring)'] = 'liab'
    for r in S:
        t = r['term (case-insensitive, substring)'].lower()
        got = [T['sb53'].lower().count(t), T['jul3'].lower().count(t), T['enr'].lower().count(t), W53.lower().count(t)]
        want = [int(r['hits_sb53_act']), int(r['hits_sb1047_july3_print']), int(r['hits_sb1047_enrolled']), int(r['hits_sb53_whole_file_with_digest'])]
        good = got == want and (r['ask_id'] != 'planted' or not any(got)) and (r['ask_id'] == 'planted' or got[0] > 0 or got[1] > 0 or got[2] > 0)
        ok(good, f'search {r["search_id"]} "{r["term (case-insensitive, substring)"]}": {got}' + ('' if got == want else f' (table: {want})'))
    # round 2: the Legislature's analyses (K rows), re-found in the saved .docx (word/document.xml)
    import zipfile
    def paras(f):
        x = zipfile.ZipFile(os.path.join(H, 'pages', 'california', f)).read('word/document.xml').decode('utf-8')
        x = x.replace('<w:tab/>', ' ').replace('<w:br/>', ' / ')  # a printed line break inside a paragraph reads as ' / ', as the K rows write it
        return [norm(html.unescape(re.sub(r'<[^>]+>', '', q))) for q in re.findall(r'<w:p[ >].*?</w:p>', x, re.S)]
    idx = {r['saved_as']: r for r in tsv('pages/INDEX.tsv')}
    K = [c for c in claims if c['claim'].startswith('K')]
    if a.plant == 'analysis':
        K[0] = dict(K[0]); K[0]['quoted_passage (straight marks; whole sentence unless noted)'] = 'SOURCE: Quuxian Directorate'
    kmiss = []
    for c in K:
        f = [k for k, r in idx.items() if r['sha256'] == c['sha256_of_saved_copy'] and k.endswith('.docx')]
        ps = paras(f[0].split('/', 1)[1]) if f else []
        joined = ' / '.join(ps)
        if not f or norm(c['quoted_passage (straight marks; whole sentence unless noted)']) not in (joined + ' / ' + ' '.join(ps)):
            kmiss.append(c['claim'])
    planted_hit = any('Quuxian Directorate' in ' '.join(paras(k.split('/', 1)[1])) for k in idx if k.endswith('.docx'))
    ok(len(K) == 3 and not kmiss and not planted_hit, f'{len(K)} analysis passages found in the saved analyses; a planted name finds nothing' + (f'; missing {kmiss}' if kmiss else ''))
    # round 2: card 2's typeset line for 22757.13(c)(2) agrees with its whole sentence (G17), which is in the XML
    lay = [r['text_or_name'] for r in tsv('layout.tsv') if r['card'] == 'card2' and r['kind'] == 'text']
    p2 = ' '.join(t for t in lay if 'Paragraph (2)' in t or '22757.13(c)(2)' in t or 'risk of death' in t)
    if a.plant == 'para2':
        p2 = p2.replace('24 hours', '48 hours')
    g17 = [c for c in claims if c['page_or_section'] == 'Bus. & Prof. Code 22757.13(c)(2)']
    sent = norm(g17[0]['quoted_passage (straight marks; whole sentence unless noted)']) if g17 else ''
    ok(sent and sent in T['sb53'] and 'within 24 hours to an authority' in sent and 'imminent risk of death or serious physical injury' in sent
       and all(w in p2 for w in ('Paragraph (2)', 'within 24 hours to an authority', 'imminent risk of death or serious physical injury', '22757.13(c)(2)')),
       'card 2: the typeset line of 22757.13(c)(2) carries the words of its sentence (G17), found in the official XML')
    ids = {c['claim'] for c in claims}
    crops = sorted(glob.glob(os.path.join(H, 'crops', '*.json')))
    for j in crops:
        m = json.load(open(j, encoding='utf-8'))
        files = [f['file'] for f in m['files']]
        if a.plant == 'crop':
            files.append('planted_missing.png')
        ok(all(os.path.exists(os.path.join(H, 'crops', f)) for f in files) and all(c in ids for c in m['claims']),
           f'crop {m["crop"]}: files exist, claims {m["claims"]} exist')
        if m['passage'] and m['claims'][0].startswith('G'):
            ok(norm(m['passage']) in T['sb53'], f'crop {m["crop"]}: passage found in SB 53')
    from PIL import Image
    for f in sorted(glob.glob(os.path.join(H, 'card_*.png'))):
        w, h = Image.open(f).size
        if a.plant == 'shape':
            h = int(w * 1.3)
        ok(w == 3000 and h <= 1.25 * w, f'{os.path.basename(f)}: {w} x {h}')
    if a.sources:
        docs = {d['document']: d for d in tsv('record/company_documents.tsv')}
        text = {}
        for d in docs.values():
            p = os.path.join(a.sources, d['kept_outside_the_entry_as'])
            ok(hashlib.sha256(open(p, 'rb').read()).hexdigest() == d['sha256'], f'{d["document"]}: sha256 of the saved copy')
            if p.endswith('.pdf'):
                text[d['sha256']] = alnum(subprocess.run(['pdftotext', p, '-'], capture_output=True, text=True, check=True).stdout)
            else:
                s = open(p, encoding='utf-8').read()
                s = re.sub(r'(?s)<script.*?</script>|<style.*?</style>', '', s)
                text[d['sha256']] = alnum(html.unescape(re.sub(r'<[^>]+>', '', s)))
        comp = [c for c in claims if c['claim'][0] in 'LAE']
        if a.plant == 'company':
            comp[0] = dict(comp[0]); comp[0]['quoted_passage (straight marks; whole sentence unless noted)'] = 'Anthropic asks for a planted change.'
        miss = [c['claim'] for c in comp if alnum(c['quoted_passage (straight marks; whole sentence unless noted)']) not in text[c['sha256_of_saved_copy']]]
        ok(not miss, f'{len(comp)} company quotations found in their saved copies' + (f'; missing {miss}' if miss else ''))
    else:
        print('note  company quotations (L, A, E): not checked here (give --sources)')
    print('check_card: ' + ('FAIL' if bad else 'PASS'))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
