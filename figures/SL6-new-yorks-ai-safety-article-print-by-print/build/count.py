#!/usr/bin/env python3
"""count.py: the count again, from the official prints in pages/, by OVERLAP_RULE.md (unchanged) with the record's scripts
(build/overlap.py unchanged; build/e1_count.py, make_tables.py, make_numbers.py: only their folder-path lines changed).
  python3 -I -B build/count.py --scratch <folder>
1. e1_count.py: both articles' units (pdftotext -layout), each matched to its best twin in the other article, both ways,
   no name swap (both sides are New York); the three-way split of the 2026 article against the published SB 53 table.
2. make_tables.py and make_numbers.py: gone.tsv, came_in.tsv, searches.tsv, numbers_side_by_side.tsv, memo sentences.
3. this entry's tables (lower-case names) and counts.tsv, each number computed TWICE: from the run's COUNTS.tsv and again
   from the unit tables; a difference stops the build."""
import argparse, collections, csv, os, shutil, subprocess, sys
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T = os.path.join(H, 'tables')


def tsv(p):
    with open(p, encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--scratch', required=True)
    a = ap.parse_args()
    run = os.path.abspath(os.path.join(a.scratch, 'run'))
    if os.path.isdir(run):
        shutil.move(run, run + '.old.%d' % len(os.listdir(a.scratch)))
    py = [sys.executable, '-I', '-B']
    subprocess.run(py + [os.path.join(H, 'build', 'e1_count.py'), '--out', run], check=True, capture_output=True)
    subprocess.run(py + [os.path.join(H, 'build', 'make_tables.py'), '--run', run, '--out', T], check=True, capture_output=True)
    subprocess.run(py + [os.path.join(H, 'build', 'make_numbers.py'), '--run', run, '--out', T], check=True, capture_output=True)
    for src, dst in (('COUNTS.tsv', 'count_output_COUNTS.tsv'), ('CONTROLS.txt', 'count_output_CONTROLS.txt'),
                     ('UNITS_2025_AGAINST_2026.tsv', 'units_2025_against_2026.tsv'), ('UNITS_2026_AGAINST_2025.tsv', 'units_2026_against_2025.tsv'),
                     ('THREE_WAY.tsv', 'three_way.tsv')):
        shutil.copyfile(os.path.join(run, src), os.path.join(T, dst))
    for src, dst in (('GONE.tsv', 'gone.tsv'), ('CAME_IN.tsv', 'came_in.tsv'), ('GONE_BY_KIND.tsv', 'gone_by_kind.tsv'),
                     ('CAME_IN_BY_KIND.tsv', 'came_in_by_kind.tsv'), ('NUMBERS_SIDE_BY_SIDE.tsv', 'numbers_side_by_side.tsv'),
                     ('SEARCHES.tsv', 'searches_in_the_prints.tsv'), ('MEMO_SENTENCES.tsv', 'memo_sentences.tsv')):
        os.replace(os.path.join(T, src), os.path.join(T, dst))
    ctl = open(os.path.join(T, 'count_output_CONTROLS.txt'), encoding='utf-8').read()
    assert ctl.count('PASS') == 3 and 'FAIL' not in ctl, ctl
    # the units of both articles, one row each
    u25 = tsv(os.path.join(T, 'units_2025_against_2026.tsv'))
    u26 = tsv(os.path.join(T, 'units_2026_against_2025.tsv'))
    tw = tsv(os.path.join(T, 'three_way.tsv'))
    for name, rows, k in (('units_ny2025_s6953b.tsv', u25, '2025'), ('units_ny2026_s8828.tsv', u26, '2026')):
        with open(os.path.join(T, name), 'w', encoding='utf-8') as f:
            f.write('uid\tsection\tpage\tline\tn_words\tunit_as_printed\n')
            for r in rows:
                f.write('\t'.join((r['uid_' + k], r['section_' + k], r['page'], r['line'], r['n_words'], r['unit_' + k])) + '\n')
    # the 2026 units that stand in neither text, by kind (make_tables.kind26)
    g = {'__name__': 'mt', '__file__': os.path.join(H, 'build', 'make_tables.py')}
    src = open(os.path.join(H, 'build', 'make_tables.py'), encoding='utf-8').read()
    exec(compile(src[:src.rfind('\nmain()')], 'make_tables.py', 'exec'), g)
    nk = collections.Counter(g['kind26'](r['uid_2026']) for r in tw if r['four_way_at_50pct'] == 'in neither')
    with open(os.path.join(T, 'neither_by_kind.tsv'), 'w', encoding='utf-8') as f:
        f.write('kind\tunits_of_the_2026_article_in_neither_text\n')
        for k, v in sorted(nk.items(), key=lambda x: (-x[1], x[0])):
            f.write(f'{k}\t{v}\n')
    # counts, twice
    C = tsv(os.path.join(T, 'count_output_COUNTS.tsv'))
    FW = 'S6953-B Article 44-B (2025) units vs S8828 Article 44-B (2026) [no name swap]'
    RV = 'S8828 Article 44-B (2026) units vs S6953-B Article 44-B (2025) [no name swap]'

    def cnt(lbl, cls):
        v = [r['units'] for r in C if r['comparison'] == lbl and r['class_or_measure'] == cls]
        assert len(v) == 1, (lbl, cls)
        return int(v[0])

    def fourway(k):
        lbl = 'FOUR-WAY of the 126 S8828 article units: share >= 50% (the same words or mostly) counts as standing in a text'
        v = [r['units'] for r in C if r['comparison'] == lbl and r['class_or_measure'] == k]
        return int(v[0])
    CL = ['the same words', 'mostly the same words', 'partly', 'its own']
    sb_pub = tsv(os.path.join(T, 'overlap_ny2026_against_sb53.tsv'))
    sb_pub = [r for r in sb_pub if r['part'] == 'ARTICLE']
    rows = []

    def put(key, v1, v2, unit, what, how):
        assert v1 == v2, (key, v1, v2)
        rows.append((key, v1, unit, what, how))
    U = 'sentences and numbered items (units)'
    for k, cl in zip(('same', 'mostly', 'partly', 'own'), CL):
        put('a2025_' + k, cnt(FW, cl), sum(1 for r in u25 if r['class'] == cl), U, f"2025 article (S6953-B, Article 44-B), its units against the 2026 article: {cl}",
            'tables/count_output_COUNTS.tsv and again tables/units_2025_against_2026.tsv column class')
    put('a2025_total', cnt(FW, 'TOTAL'), len(u25), U, '2025 article: all units', 'the same two tables')
    put('a2025_kept', cnt(FW, 'KEPT (the same words or mostly: share >= 50%)'), sum(1 for r in u25 if float(r['share_pct']) >= 50), U,
        '2025 article: units still printed in the 2026 article in the same words or mostly (share 50% or more)', 'the same two tables')
    put('a2025_kept_or_partly', cnt(FW, 'KEPT (the same words or mostly: share >= 50%)') + cnt(FW, 'partly'), sum(1 for r in u25 if float(r['share_pct']) >= 20), U,
        '2025 article: units at 20% or more', 'the same two tables')
    for k, cl in zip(('same', 'mostly', 'partly', 'own'), CL):
        put('a2026_vs2025_' + k, cnt(RV, cl), sum(1 for r in u26 if r['class'] == cl), U, f"2026 article (S8828 § 2, Article 44-B), its units against the 2025 article: {cl}",
            'tables/count_output_COUNTS.tsv and again tables/units_2026_against_2025.tsv column class')
    put('a2026_total', cnt(RV, 'TOTAL'), len(u26), U, '2026 article: all units (the bill section 2 enacting sentence included, as in the published 126)', 'the same two tables')
    for k, lab in (('ca', "in California's words only"), ('both', 'in both'), ('a2025', "in the 2025 article's words only"), ('neither', 'in neither')):
        put('tw_' + k, fourway(lab), sum(1 for r in tw if r['four_way_at_50pct'] == lab), U,
            f"2026 article, where each unit stands (the same words or mostly, 50% or more): {lab}", 'tables/count_output_COUNTS.tsv FOUR-WAY and again tables/three_way.tsv column four_way_at_50pct')
    for k, cl in (('same', 'the same words'), ('mostly', 'mostly the same words'), ('partly', 'partly'), ('own', "New York's own")):
        put('sb53_' + k, sum(1 for r in sb_pub if r['class'] == cl), sum(1 for r in tw if r['class_vs_sb53_published'] == cl), U,
            f"2026 article against California SB 53, the published table: {cl}", 'tables/overlap_ny2026_against_sb53.tsv and again tables/three_way.tsv')
    put('tw_ca_any', fourway("in California's words only") + fourway('in both'), sum(1 for r in tw if float(r['share_vs_sb53_pct_published']) >= 50), U,
        "2026 article: units in California's words, the same or mostly (California only plus both)", 'the same two tables')
    put('neither_disclosure', nk['large frontier developer disclosure statement (filing, owners, contacts, assessments, per-day penalty, public list)'],
        sum(1 for r in tw if r['four_way_at_50pct'] == 'in neither' and 123 <= int(r['uid_2026'].split('-')[1]) <= 137), U,
        '2026 article, in neither text: the disclosure statement of section 1428', 'tables/neither_by_kind.tsv and again tables/three_way.tsv by unit range')
    KINDS = [('neither_office_reports', 'what the office does with reports; its annual report'), ('neither_definitions', 'definitions and who is covered'),
             ('neither_exceptions', 'exceptions (colleges and universities; Empire AI consortium)'), ('neither_rules', 'rulemaking authority of the office')]
    for key, kind in KINDS:
        lo_, hi_ = {'neither_office_reports': (92, 103), 'neither_definitions': (15, 47), 'neither_exceptions': (117, 119), 'neither_rules': (138, 139)}[key]
        put(key, nk[kind], sum(1 for r in tw if r['four_way_at_50pct'] == 'in neither' and lo_ <= int(r['uid_2026'].split('-')[1]) <= hi_), U,
            '2026 article, in neither text: ' + kind, 'tables/neither_by_kind.tsv and again tables/three_way.tsv by unit range')
    shown = nk['large frontier developer disclosure statement (filing, owners, contacts, assessments, per-day penalty, public list)'] + sum(nk[k] for _, k in KINDS)
    put('neither_other', sum(nk.values()) - shown, len([r for r in tw if r['four_way_at_50pct'] == 'in neither']) - shown, U,
        '2026 article, in neither text: all other kinds (incident reports, the federal route, the penalty sentence, the bill line that enacts the article, one transparency item)',
        'tables/neither_by_kind.tsv and again tables/three_way.tsv')
    with open(os.path.join(H, 'counts.tsv'), 'w', encoding='utf-8') as f:
        f.write('key\tvalue\tunit\twhat\thow\n')
        for r in rows:
            f.write('\t'.join(str(x) for x in r) + '\n')
    print('counts:', len(rows), 'kept', [r[1] for r in rows if r[0] == 'a2025_kept'])


main()
