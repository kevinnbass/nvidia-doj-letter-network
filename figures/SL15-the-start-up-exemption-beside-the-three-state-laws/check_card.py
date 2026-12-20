#!/usr/bin/env python3
"""Check the entry's cards against its tables and saved pages, with planted faults that must fail.

Usage: python3 -I -B check_card.py [SOURCES_KEPT_OUTSIDE_THE_ENTRY]
1. The count: tables/both_readers_counts.tsv (route 1, text matching) equals tables/recount_route_2.tsv (route 2, word sets),
   law by law, for "every covered developer" and "only over the revenue line".
2. The cards draw those numbers: each stands in layout.tsv as drawn text on card 1.
3. Every government sentence of claims.tsv is found again in its saved page in pages/; its planted control is not.
4. Company sentences: checked only when the folder of the saved company documents is given; otherwise "not checked here".
5. Planted faults: a count changed by one, and a sentence with one word changed, must each be refused.
Exit 0 when every check passes and every planted fault is refused."""
import csv, importlib.util, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('mc', os.path.join(HERE, 'build', 'tools', 'make_claims.py'))
mc = importlib.util.module_from_spec(spec); spec.loader.exec_module(mc)


def tsv(p):
    return list(csv.DictReader(open(os.path.join(HERE, p), encoding='utf-8'), delimiter='\t'))


def counts_agree(r1, r2):
    a = {(r['law'], r['measure']): int(r['count']) for r in r1}
    for r in r2:
        if a[(r['law'], 'both_every_covered_developer')] != int(r['both_every_covered_developer']):
            return False
        if a[(r['law'], 'both_only_over_the_revenue_line')] != int(r['both_only_over_the_revenue_line']):
            return False
    return True


def main(outside=None):
    ok = True
    r1, r2 = tsv('tables/both_readers_counts.tsv'), tsv('tables/recount_route_2.tsv')
    c1 = counts_agree(r1, r2)
    bad = [dict(r) for r in r2]; bad[0]['both_every_covered_developer'] = str(int(bad[0]['both_every_covered_developer']) + 1)
    f1 = not counts_agree(r1, bad)
    print('1 count, two routes agree:', c1, '| planted +1 refused:', f1); ok &= c1 and f1
    drawn = {x['text'] for x in tsv('layout.tsv') if x['card'].startswith('card_1') and x['kind'] == 'text'}
    want = {str(int(r['count'])) for r in r1 if r['measure'] in ('both_every_covered_developer', 'both_only_over_the_revenue_line')}
    c2 = want <= drawn
    print('2 card 1 draws', sorted(want, key=int), ':', c2); ok &= c2
    cache, n, nf, nc = {}, 0, 0, 0
    for r in tsv('claims.tsv'):
        if r['where_kept'] != 'pack':
            continue
        p = os.path.join(HERE, r['saved_copy'])
        if p not in cache:
            cache[p] = mc.key(mc.text_of(p))
        n += 1
        nf += mc.key(r['sentence_whole_as_used']) in cache[p]
        nc += mc.key(mc.plant(r['sentence_whole_as_used'])) in cache[p]
    c3 = n == nf and nc == 0
    print('3 government sentences found %d of %d; planted controls found %d' % (nf, n, nc)); ok &= c3
    if outside:
        m = mf = 0
        for r in tsv('claims.tsv'):
            if r['where_kept'] == 'pack':
                continue
            p = os.path.join(outside, r['saved_copy'])
            m += 1
            mf += mc.key(r['sentence_whole_as_used']) in mc.key(mc.text_of(p))
        print('4 company sentences found %d of %d' % (mf, m)); ok &= m == mf
    else:
        print('4 company sentences: not checked here (give the folder sources_kept_outside_the_entry)')
    print('5 planted faults refused:', f1 and nc == 0)
    print('check_card:', 'PASS' if ok else 'FAIL')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main(*sys.argv[1:2]))
