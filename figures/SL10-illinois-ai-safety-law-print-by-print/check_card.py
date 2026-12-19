#!/usr/bin/env python3
"""check_card.py: checks every count drawn on the three cards against the tables, every crop against its official file, every claim
row's sha256 against the saved page, and the act row against the posted count (76 / 22 / 11 / 54 of 163).
  python3 -I -B check_card.py            -> exit 0 when every check passes
  python3 -I -B check_card.py --plant bar|crop|act|claim   -> plants one fault; the check must then FAIL (exit 1)"""
import csv, hashlib, json, os, re, sys
H = os.path.dirname(os.path.abspath(__file__))


def rd(p):
    with open(os.path.join(H, p), encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE))


def sha(p):
    return hashlib.sha256(open(os.path.join(H, p), 'rb').read()).hexdigest()


def main():
    plant = sys.argv[sys.argv.index('--plant') + 1] if '--plant' in sys.argv else ''
    fails, n = [], 0
    pr = {r['print']: r for r in rd('tables/prints_against_sb53.tsv')}
    sec = {r['print']: r for r in rd('tables/second_count_comparison.tsv')}
    want_bar = {k: (r['the_same_words'], r['units']) for k, r in pr.items()}
    want_bar['HB3506'] = (sec['HB3506']['same_second'], sec['HB3506']['units_second'])  # the rule as written (FIX I2 ruling 1)
    two = {(r['illinois_print'], r['california_print']): r for r in rd('tables/against_two_california_prints.tsv')}
    lay = rd('layout.tsv')
    if plant == 'hb3506':
        for r in lay:
            if r['kind'] == 'bar' and r['text'].startswith('HB3506:'):
                r['text'] = r['text'].replace('of 73', 'of 72')
    if plant == 'bar':
        for r in lay:
            if r['kind'] == 'bar' and r['text'].startswith('SB3312:'):
                r['text'] = r['text'].replace('=101 of', '=102 of')
    for r in lay:
        if r['kind'] != 'bar':
            continue
        n += 1
        m = re.match(r'^(\w+):the same words=(\d+) of (\d+)$', r['text'])
        if m:
            if (m.group(2), m.group(3)) != want_bar[m.group(1)]:
                fails.append('card bar ' + r['text'])
            continue
        m = re.match(r'^(\w+) (jul17|sep05)=(\d+) of (\d+)$', r['text'])
        if m:
            row = two[(m.group(1), {'jul17': 'CA_2025-07-17', 'sep05': 'CA_2025-09-05'}[m.group(2)])]
            if (m.group(3), m.group(4)) != (row['the_same_words'], row['illinois_units']):
                fails.append('card bar ' + r['text'])
            continue
        fails.append('bar not understood: ' + r['text'])
    ilc = rd('tables/ilcompute_section_against_calcompute.tsv')
    for r in lay:
        if r['kind'] == 'squares':
            n += 1
            m = re.match(r'^Section 30 (same|mostly|other)=(\d+)$', r['text'])
            want = {'same': sum(1 for x in ilc if x['class'] == 'the same words'), 'mostly': sum(1 for x in ilc if x['class'] == 'mostly the same words')}
            want['other'] = len(ilc) - want['same'] - want['mostly']
            if not m or int(m.group(2)) != want[m.group(1)]:
                fails.append('squares ' + r['text'])
    act = dict(pr['PA104_0538'])
    if plant == 'act':
        act['units'] = '162'
    n += 1
    if (act['units'], act['the_same_words'], act['mostly_the_same_words'], act['partly'], act['under_20_pct']) != ('163', '76', '22', '11', '54'):
        fails.append('the act row is not the posted count 76 / 22 / 11 / 54 of 163')
    for f in sorted(os.listdir(os.path.join(H, 'crops'))):
        if not f.endswith('.json'):
            continue
        n += 1
        meta = json.load(open(os.path.join(H, 'crops', f), encoding='utf-8'))
        want = meta['source_sha256'] if plant != 'crop' else '0' * 64
        if sha(meta['source_file']) != want:
            fails.append('crop source differs: ' + f)
    for r in rd('claims.tsv'):
        if r['saved_as'].startswith('kept outside'):
            continue
        n += 1
        want = r['sha256'] if not (plant == 'claim' and r['claim'] == 'D01') else '1' * 64
        if sha(r['saved_as']) != want or 'NOT FOUND' in r['how_read']:
            fails.append('claim ' + r['claim'])
    for f in fails:
        print('FAIL', f)
    print('check_card: %d checks, %d failed%s' % (n, len(fails), ' (planted: %s)' % plant if plant else ''))
    sys.exit(1 if fails else 0)


main()
