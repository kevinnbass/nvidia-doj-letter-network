#!/usr/bin/env python3
"""check_card.py: checks the cards of this entry against its own files.
  python3 -I -B check_card.py [--sources <folder>] [--planted]
1. Every claim of claims.tsv found again on its page (government files in this entry; company sentences on the saved copies kept
   outside the entry when --sources is given, else "not checked here: fetch the address and compare the sha256").
2. Every "a of b" and "+N mostly" drawn on card 1 (layout.tsv) equals counts.tsv; every bar's length is its share.
3. Every crop's JSON names a file of this entry whose sha256 it carries, and its passage is a claim of claims.tsv.
4. counts.tsv's rows of this entry's count equal tables/count_output_COUNTS.tsv.
5. (round 2) Every whole-count line under a crop of card 2 equals counts.tsv; the low end set in one line of type (if so) equals it.
--planted plants five faults (a wrong count on card 1, a quotation changed by one word, a crop's sha256 changed, a counts row
changed, a wrong whole count under a card 2 crop) and must catch all five: it prints "caught: 5 of 5"."""
import csv, hashlib, json, os, re, sys
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H, 'tools'))
import make_claims as mc  # noqa: E402


def rd(p):
    return list(csv.DictReader(open(os.path.join(H, p), encoding='utf-8'), delimiter='\t', quoting=csv.QUOTE_NONE))


def check(sources=None, plant=None):
    err, notes = [], []
    claims = rd('claims.tsv')
    docs = {d['address']: d for d in rd('record/company_documents.tsv')}
    for c in claims:
        q = c['quoted_passage'] + (' planted' if plant == 'quote' and c['claim'] == 'G02' else '')
        if c['page'].startswith(('pages/', 'tables/')):
            p = os.path.join(H, c['page'])
            if mc.sha(p) != c['sha256']:
                err.append(c['claim'] + ': sha256 of its page differs')
            if not mc.found(q, p, c['pdf_page']):
                err.append(c['claim'] + ': not found on its page')
        elif sources:
            d = docs[c['page']]
            p = os.path.join(sources, d['kept_outside_the_entry_as'])
            if mc.sha(p) != c['sha256'] or not mc.found(q, p, c['pdf_page']):
                err.append(c['claim'] + ': not found on the saved copy')
        else:
            notes.append(c['claim'] + ': not checked here: fetch the address and compare the sha256')
    cnt = {r['key']: r['value'] for r in rd('counts.tsv')}
    if plant == 'counts':
        cnt['ma_same'] = str(int(cnt['ma_same']) + 1)
    lay = rd('layout.tsv')
    if plant == 'card':
        for l in lay:
            m = re.fullmatch(r'(\d+) of (\d+)', l['text'])
            if l['card'] == 'card1' and m:
                l['text'] = '%d of %s' % (int(m.group(1)) + 1, m.group(2)); break
    for l in lay:
        if l['kind'] == 'bar':
            key, rest = l['text'].split(':', 1)
            v = dict(x.split('=') for x in rest.split(':'))
            for k, ck in (('same', '_same'), ('mostly', '_mostly'), ('total', '_total')):
                if v[k] != cnt[key + ck]:
                    err.append(f'bar {key}: {k} {v[k]} against counts.tsv {cnt[key + ck]}')
    drawn = [l['text'] for l in lay if l['card'] == 'card1' and l['kind'] == 'text' and re.fullmatch(r'\d+ of \d+', l['text'])]
    allowed = {f"{cnt[k + '_same']} of {cnt[k + '_total']}" for k in ('ma', 'ma2', 'ny2026', 'il', 'tn', 'la', 'ut', 'ny2025', 's5856')}
    for t in drawn:
        if t not in allowed:
            err.append('card 1 draws "' + t + '", no pair of counts.tsv')
    out = {(r['bill'], r['part']): r for r in rd('tables/count_output_COUNTS.tsv')}
    for k, b in (('ma', 'MA_S2630'), ('la', 'LA_SB474'), ('ut', 'UT_HB286S01'), ('tn', 'TN_SB2171'), ('ma2', 'MA_S3228')):
        r = out[(b, 'FRONTIER')]
        if [cnt[k + '_same'], cnt[k + '_mostly'], cnt[k + '_partly'], cnt[k + '_own'], cnt[k + '_total']] != [r['the_same_words'], r['mostly'], r['partly'], r['its_own'], r['total_units']]:
            err.append(f'counts.tsv {k} differs from the count output')
    want = {'c2_ma_deceptive': ('ma', 'Massachusetts S. 2630: {} of {} in the same words'), 'c2_la_deceptive': ('la', 'Louisiana: {} of {}'),
            'c2_ut_deceptive': ('ut', 'Utah: {} of {}')}
    seen = set()
    for l in lay:
        if l['kind'] == 'countline':
            nm, line = l['text'].split('|', 1)
            if plant == 'countline' and nm == 'c2_la_deceptive':
                line = line.replace(cnt['la_same'] + ' of', str(int(cnt['la_same']) + 1) + ' of')
            k, form = want[nm]
            if line != form.format(cnt[k + '_same'], cnt[k + '_total']):
                err.append(f'card 2 whole count under {nm}: "{line}" against counts.tsv')
            seen.add(nm)
        if l['kind'] == 'lowline':
            key, rest = l['text'].split(':', 1)
            v = dict(x.split('=') for x in rest.split(':'))
            if (v['same'], v['total']) != (cnt[key + '_same'], cnt[key + '_total']):
                err.append(f'card 1 low end {key}: {v} against counts.tsv')
    if seen != set(want):
        err.append('card 2 lacks a whole-count line: ' + ', '.join(sorted(set(want) - seen)))
    held = {mc.alnum(c['quoted_passage']) for c in claims}
    for f in sorted(os.listdir(os.path.join(H, 'crops'))):
        if f.endswith('.json'):
            m = json.load(open(os.path.join(H, 'crops', f), encoding='utf-8'))
            s = m['source_sha256'] + ('0' if plant == 'crop' and f.startswith('c2_ma') else '')
            if mc.sha(os.path.join(H, m['source_file'])) != s:
                err.append(f + ': source sha256 differs')
            if not any(mc.alnum(m['passage']) in h or h in mc.alnum(m['passage']) for h in held):
                err.append(f + ': passage is no claim')
    return err, notes


def main():
    sources = sys.argv[sys.argv.index('--sources') + 1] if '--sources' in sys.argv else None
    if '--planted' in sys.argv:
        n = sum(1 for p in ('card', 'quote', 'crop', 'counts', 'countline') if check(sources, p)[0])
        print(f'planted faults caught: {n} of 5')
        print(f'caught: {n} of 5')
        sys.exit(0 if n == 5 else 1)
    err, notes = check(sources)
    for x in notes:
        print(x)
    for x in err:
        print('FAIL', x)
    print('check_card: all hold' if not err else f'check_card: {len(err)} failures')
    sys.exit(1 if err else 0)


if __name__ == '__main__':
    main()
