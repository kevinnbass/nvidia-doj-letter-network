#!/usr/bin/env python3
"""check_card.py: checks entry SL13 from its own files. Prints one line per check and "check_card: PASS" or "check_card: FAIL".
  python3 -I -B check_card.py [--sources <folder holding pages/anthropic/...>] [--plant <fault>]
Without --sources, the quotations of Anthropic's two letters are "not checked here" (the letters are company documents, kept
outside the entry; their address and sha256 are in record/company_documents.tsv).
Planted faults (each must make the check FAIL): count, marker, quote, company, crop, shape, headline, typeset, base.
Round 2: classes 4 / 8 / 5 (M4a, whose place differs, is drawn "not changed": no print excludes military or intelligence operations);
the typeset passages of cards 2 and 3 are checked against claims.tsv; the base rate (base_rate.tsv) is recounted by base_rate.py."""
import argparse, csv, hashlib, html, json, os, re, subprocess, sys
H = os.path.dirname(os.path.abspath(__file__))


def tsv(name):
    with open(os.path.join(H, name), encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE))


def norm(s):
    s = s.replace('\u2019', "'").replace('\u2018', "'").replace('\u201c', '"').replace('\u201d', '"').replace('\u00a0', ' ')
    return re.sub(r'\s+', ' ', s).strip()


def page_text(rel):
    s = open(os.path.join(H, rel), encoding='utf-8', errors='replace').read()
    s = re.sub(r'<(script|style)[^>]*>.*?</\1>', ' ', s, flags=re.S | re.I)
    return norm(html.unescape(re.sub(r'<[^>]+>', ' ', s)))


def print_text(rel):
    x = open(os.path.join(H, rel), encoding='utf-8').read()
    x = re.sub(r'<\?xm-[^?]*\?>', '', re.sub(r'<\?xm-deletion_mark data="[^"]*"\?>', '', x))
    return norm(html.unescape(re.sub(r'<[^>]+>', ' ', x)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--sources')
    ap.add_argument('--plant')
    a = ap.parse_args()
    fails, lines = [], []

    def check(ok, what):
        lines.append(('PASS ' if ok else 'FAIL ') + what)
        if not ok:
            fails.append(what)
    asks = tsv('asks_at_the_next_print.tsv')
    if a.plant == 'count':
        asks[5]['drawn_class'] = 'made as asked'
    n = {k: sum(r['drawn_class'] == k for r in asks) for k in ('made as asked', 'in part or another way', 'not changed')}
    diff = sum(r['place_at_aug19'] == 'differs' for r in asks)
    check(len(asks) == 17 and list(n.values()) == [4, 8, 5] and diff == 13, f'17 asks; classes {list(n.values())} (4 / 8 / 5); places that differ {diff} (13, in the table only)')
    check(all((r['place_at_aug19'] == 'differs') == (r['drawn_class'] != 'not changed' or r['ask_id'] == 'M4a') for r in asks), 'every ask whose place differs is outside "not changed", except M4a (the stricter reading), and only those')
    check(all((int(r['aimed_words_july3']) != int(r['aimed_words_aug19'])) == (r['place_at_aug19'] == 'differs') for r in asks), 'the place verdict follows the aimed-word counts')
    c = {r['what']: r['n'] for r in tsv('counts.tsv')}
    check(c['places where the Aug. 19, 2024 print differs from the July 3, 2024 print'] == str(diff), 'counts.tsv agrees with the table')
    # markers, recounted from the prints by this file's own reading
    prints = {'2024-07-03': 'pages/california/PRINT__2024-07-03__Amended_Assembly__version_91.xml', '2024-08-19': 'pages/california/PRINT__2024-08-19__Amended_Assembly__version_90.xml'}
    T = {d: print_text(p) for d, p in prints.items()}
    if a.plant == 'marker':
        T['2024-08-19'] += ' Frontier Model Division'
    mk = {r['marker']: r for r in tsv('markers_in_the_prints.tsv')}
    for m in ['Frontier Model Division', 'price schedule', 'perjury', 'within 72 hours', 'computing cluster', 'covered model', 'Frontier Model Divisionx']:
        got = (T['2024-07-03'].count(m), T['2024-08-19'].count(m))
        want = (int(mk[m]['whole_2024-07-03']), int(mk[m]['whole_2024-08-19']))
        check(got == want, f'"{m}": {got[0]} and {got[1]} in the two prints (table {want[0]} and {want[1]})')
    check(T['2024-07-03'].count('Frontier Model Divisionx') == 0 and T['2024-07-03'].count('covered model') > 0, 'controls: the planted word 0, "covered model" found')
    # the Senator's pages: every quotation of claims.tsv found in its saved page, sha256 as in pages/INDEX.tsv
    idx = {r['saved_as']: r for r in tsv('pages/INDEX.tsv')}
    for r in idx.values():
        p = os.path.join(H, 'pages', r['saved_as'])
        check(hashlib.sha256(open(p, 'rb').read()).hexdigest() == r['sha256'], 'sha256 of pages/' + r['saved_as'])
    claims = tsv('claims.tsv')
    if a.plant == 'quote':
        claims[0]['text'] = claims[0]['text'].replace('very reasonable', 'very many')
    for r in claims:
        if r['file_or_address'].startswith('pages/senator_wiener/'):
            check(norm(r['text']) in page_text(r['file_or_address']), f'{r["id"]} found in its saved page')
        elif r['file_or_address'].startswith('pages/california/') and r['file_or_address'].endswith(('.txt', '.dat')):
            t = norm(open(os.path.join(H, r['file_or_address']), encoding='utf-8').read())
            check(norm(r['text']) in t, f'{r["id"]} found in {r["file_or_address"]}')
    # company quotations
    comp = {r['document']: r for r in tsv('record/company_documents.tsv')}
    if a.sources:
        for key, rel in [('july_letter', 'pages/anthropic/sb1047_letter_20240723__documentcloud_copy.pdf'), ('aug_letter', 'pages/anthropic/letter_newsom_20240821.pdf')]:
            p = os.path.join(a.sources, rel)
            check(hashlib.sha256(open(p, 'rb').read()).hexdigest() == comp[key]['sha256'], 'sha256 of the company document ' + key)
            for r in claims:
                if r['file_or_address'] == comp[key]['address'] and r['pdf_page']:
                    t = norm(subprocess.run(['pdftotext', '-layout', '-f', r['pdf_page'], '-l', r['pdf_page'], p, '-'], capture_output=True, text=True).stdout)
                    q = norm(r['text'])
                    if a.plant == 'company' and r['id'] == 'A01':
                        q = q.replace('many others', 'all others')
                    check(q in t, f'{r["id"]} found on p. {r["pdf_page"]} of {key}')
    else:
        lines.append('---- the quotations of the two letters: not checked here (give --sources)')
    # crops: files, claims, layout
    lay = tsv('layout.tsv')
    names = sorted({r['text_or_name'].split(';')[0] for r in lay if r['kind'] == 'crop'})
    if a.plant == 'crop':
        names.append('c9_missing')
    ids = {r['id'] for r in claims}
    for nm in names:
        jp = os.path.join(H, 'crops', nm + '.json')
        ok = os.path.exists(jp)
        if ok:
            meta = json.load(open(jp, encoding='utf-8'))
            ok = all(os.path.exists(os.path.join(H, 'crops', f['file'])) for f in meta['files']) and all(i in ids for i in meta['claims'])
            ok = ok and all(norm(m) in norm(meta['passage']) for m in meta['marked'])
        check(ok, f'crop {nm}: files, claim ids, marked words inside the passage')
    # shape and the headline numbers
    sizes = [r for r in lay if r['kind'] == 'size']
    if a.plant == 'shape':
        sizes[0]['y'] = '4000'
    for r in sizes:
        check(int(r['y']) / int(r['x']) <= 1.25, f'{r["text_or_name"]}: {int(r["y"]) / int(r["x"]):.3f} tall to wide (at most 1.25)')
    head = ' '.join(r['text_or_name'] for r in lay if r['card'] == 'card1' and r['kind'] == 'text')
    if a.plant == 'headline':
        head = head.replace('4 of 17', '13 of 17')
    check('4 of 17' in head and '17 changes' in head and '27 days later, 4 were made as asked' in head and '13 of 17' not in head and '13 of the 17' not in head,
          'card 1 carries 17 changes, 27 days, 4 made as asked; "13 of 17" nowhere')
    # the base rate: recounted from the prints by base_rate.py, the same as the table and card 1's foot
    br = subprocess.run([sys.executable, '-I', '-B', os.path.join(H, 'base_rate.py'), H], capture_output=True, text=True).stdout
    tab = open(os.path.join(H, 'base_rate.tsv'), encoding='utf-8').read()
    if a.plant == 'base':
        tab = tab.replace('\t64\t', '\t68\t')
    b0 = tsv('base_rate.tsv')[0]
    check(br == tab and f"{b0['found_word_for_word_in_b']} of the July 3 print's {b0['sentences_over_40_characters_in_a']} sentences" in head,
          f"base rate recounted ({b0['found_word_for_word_in_b']} of {b0['sentences_over_40_characters_in_a']}) and on card 1's foot")
    # the typeset passages (cards 2 and 3): word for word the claim's text, in the card's text rows
    cl = {r['id']: norm(r['text']) for r in claims}
    t2 = norm(' '.join(r['text_or_name'] for r in lay if r['card'] == 'card2' and r['kind'] == 'text'))
    t3 = norm(' '.join(r['text_or_name'] for r in lay if r['card'] == 'card3' and r['kind'] == 'text'))
    if a.plant == 'typeset':
        t2 = t2.replace('substantially narrowed', 'narrowed')
    for cid, t in [('A04', t2), ('A05', t2), ('L01', t3)]:
        check(cl[cid] in t, f'{cid} typeset word for word on its card')
    check(sum(1 for r in lay if r['kind'] == 'typeset') == 3, 'three typeset passages (card 2: two; card 3: one), each with its label')
    h3 = ' '.join(r['text_or_name'] for r in lay if r['card'] == 'card3' and r['kind'] == 'text')
    check('names it 31 times' in h3 and 'names it 0 times' in h3, 'card 3 carries 31 and 0')
    for ln in lines:
        print(ln)
    print('check_card: ' + ('PASS' if not fails else 'FAIL'))
    return 0 if not fails else 1


if __name__ == '__main__':
    sys.exit(main())
