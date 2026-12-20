#!/usr/bin/env python3
"""Route 1: match the two readers' duty-sentence tables (X1, X2) sentence by sentence and count,
for each of the three laws, the sentences BOTH readers class as binding every covered developer and
the sentences BOTH class as binding only developers over the revenue line.

Usage: python3 -I -B tools/match_count.py X1_DUTIES.tsv X2_DUTIES.tsv OUT_DIR
Writes OUT_DIR/matched_rows.tsv, OUT_DIR/classed_differently.tsv, OUT_DIR/one_table_only.tsv,
OUT_DIR/both_readers_counts.tsv.
Matching: normalised text (NFKC, straight marks, lower case, leading enumerators dropped, letters and
digits only). Step 1 equal; step 2 one contained in the other (X1 joins list items differently);
step 3 difflib ratio >= 0.90, best pair first, each row used once.
"""
import csv, difflib, re, sys, unicodedata

LAW1 = {'CA_SB53_2025_chaptered': 'CA', 'NY_S8828_ch96_2026': 'NY', 'IL_PA_104-0538': 'IL'}


def norm(s):
    s = unicodedata.normalize('NFKC', s)
    for a, b in (('\u2019', "'"), ('\u2018', "'"), ('\u201c', '"'), ('\u201d', '"'), ('\u2014', '-'), ('\u2013', '-')):
        s = s.replace(a, b)
    s = s.lower().strip()
    s = re.sub(r'^(\(\s*[0-9a-z]{1,4}\s*\)\s*)+', '', s)
    return re.sub(r'[^0-9a-z]+', '', s)


def cls(c):
    c = c.upper()
    if c.startswith('EVERY'):
        return 'EVERY'
    if c.startswith('ONLY ABOVE'):
        return 'ONLY_LARGE'
    if c.startswith('A THIRD'):
        return 'THIRD_PARTY'
    if c.startswith('DROP'):
        return 'DROP'
    raise ValueError(c)


def load(x1, x2):
    a = []
    for r in csv.DictReader(open(x1, encoding='utf-8'), delimiter='\t'):
        if r['law'] in LAW1:
            a.append({'law': LAW1[r['law']], 'id': 'X1-' + r['row'], 'section': r['section'],
                      'class': cls(r['class']), 'raw_class': r['class'], 'text': r['sentence_whole'],
                      'n': norm(r['sentence_whole'])})
    b = []
    for i, r in enumerate(csv.DictReader(open(x2, encoding='utf-8'), delimiter='\t'), 1):
        b.append({'law': r['law'], 'id': 'X2-%d' % i, 'section': r['section_as_printed'],
                  'class': cls(r['class']), 'raw_class': r['class'], 'text': r['sentence_whole'],
                  'n': norm(r['sentence_whole'])})
    return a, b


def match(a, b):
    pairs = []
    ua, ub = set(), set()
    for step in ('equal', 'contained', 'ratio'):
        cand = []
        for i, ra in enumerate(a):
            if i in ua:
                continue
            for j, rb in enumerate(b):
                if j in ub or ra['law'] != rb['law']:
                    continue
                if step == 'equal' and ra['n'] == rb['n']:
                    cand.append((1.0, i, j))
                elif step == 'contained' and min(len(ra['n']), len(rb['n'])) > 60 and (ra['n'] in rb['n'] or rb['n'] in ra['n']):
                    cand.append((min(len(ra['n']), len(rb['n'])) / max(len(ra['n']), len(rb['n'])), i, j))
                elif step == 'ratio':
                    r = difflib.SequenceMatcher(None, ra['n'], rb['n'], autojunk=False).ratio()
                    if r >= 0.90:
                        cand.append((r, i, j))
        for r, i, j in sorted(cand, reverse=True):
            if i in ua or j in ub:
                continue
            ua.add(i); ub.add(j)
            pairs.append((step, round(r, 3), a[i], b[j]))
    return pairs, [r for i, r in enumerate(a) if i not in ua], [r for j, r in enumerate(b) if j not in ub]


def main(x1, x2, out):
    a, b = load(x1, x2)
    pairs, only_a, only_b = match(a, b)
    W = lambda name: csv.writer(open(out + '/' + name, 'w', encoding='utf-8', newline=''), delimiter='\t', lineterminator='\n')
    w = W('matched_rows.tsv')
    w.writerow(['law', 'match_step', 'match_score', 'x1_row', 'x1_section', 'x1_class', 'x2_row', 'x2_section', 'x2_class', 'both_agree', 'sentence_as_x2_holds_it'])
    for step, r, ra, rb in sorted(pairs, key=lambda p: (p[2]['law'], p[3]['id'])):
        w.writerow([ra['law'], step, r, ra['id'], ra['section'], ra['class'], rb['id'], rb['section'], rb['class'], 'yes' if ra['class'] == rb['class'] else 'no', rb['text']])
    w = W('classed_differently.tsv')
    w.writerow(['law', 'x1_row', 'x1_section', 'x1_class', 'x2_row', 'x2_section', 'x2_class', 'sentence_as_x2_holds_it'])
    for step, r, ra, rb in sorted(pairs, key=lambda p: (p[2]['law'], p[3]['id'])):
        if ra['class'] != rb['class']:
            w.writerow([ra['law'], ra['id'], ra['section'], ra['class'], rb['id'], rb['section'], rb['class'], rb['text']])
    w = W('one_table_only.tsv')
    w.writerow(['law', 'reader', 'row', 'section', 'class', 'sentence'])
    for r in sorted(only_a + only_b, key=lambda r: (r['law'], r['id'])):
        w.writerow([r['law'], r['id'][:2], r['id'], r['section'], r['class'], r['text']])
    w = W('both_readers_counts.tsv')
    w.writerow(['law', 'measure', 'count', 'unit'])
    unit = 'sentences of the print that put a duty on a developer (a sentence with its list counted once)'
    for law in ('CA', 'NY', 'IL'):
        P = [p for p in pairs if p[2]['law'] == law]
        ev = sum(1 for p in P if p[2]['class'] == p[3]['class'] == 'EVERY')
        lg = sum(1 for p in P if p[2]['class'] == p[3]['class'] == 'ONLY_LARGE')
        diff = sum(1 for p in P if p[2]['class'] != p[3]['class'])
        diff_duty = sum(1 for p in P if p[2]['class'] != p[3]['class'] and ({p[2]['class'], p[3]['class']} & {'EVERY', 'ONLY_LARGE'}))
        for m, c in (('both_every_covered_developer', ev), ('both_only_over_the_revenue_line', lg),
                     ('matched_rows', len(P)), ('matched_classed_differently', diff),
                     ('matched_classed_differently_touching_every_or_large', diff_duty),
                     ('x1_only_rows', sum(1 for r in only_a if r['law'] == law)),
                     ('x2_only_rows', sum(1 for r in only_b if r['law'] == law)),
                     ('x1_every', sum(1 for r in a if r['law'] == law and r['class'] == 'EVERY')),
                     ('x2_every', sum(1 for r in b if r['law'] == law and r['class'] == 'EVERY')),
                     ('x1_large', sum(1 for r in a if r['law'] == law and r['class'] == 'ONLY_LARGE')),
                     ('x2_large', sum(1 for r in b if r['law'] == law and r['class'] == 'ONLY_LARGE'))):
            w.writerow([law, m, c, unit])


if __name__ == '__main__':
    main(*sys.argv[1:4])
