#!/usr/bin/env python3
"""count_prints.py: every Illinois print in pages/illinois_prints/ against California's SB 53, by OVERLAP_RULE.md and the
SL4 entry's script build/overlap.py (UNCHANGED: its source is read and run without its last line, main(); no line edited).
  python3 -I -B build/count_prints.py --out <folder>
1. Each PDF's text layer: pdftotext -layout (poppler).
2. The Public Act (public_act_104-0538.pdf) is read exactly as the SL4 entry reads it (its count: 76 / 22 / 11 / 54 of 163).
   A bill print carries printed line numbers; each line is set into the Public Act's layout first: lines without a printed
   line number (page headers and footers, the LRB line) are dropped, the line number is removed, the print's base indent is
   removed (so a paragraph start keeps its 4-space indent); an amendment's opening quotation mark before "Section 1." is
   dropped so the section test reads it. Nothing else changes.
   THE COUNTED PART of every print is the WHOLE NEW ACT it would enact (the co-supervisor's ruling of Dec. 19, 2026, READ_THIS_1):
   every section except those that amend another statute (Sections 80 and 90). The unchanged script reads Sections 1 to 35 and 95 to
   99 (rule C3, written for the Public Act); HB 3506's Section 40 and HB 4705's (and SB 3261's) Sections 40, 45 and 50 are sections of
   their new Acts, so in the layout copy only their heading numbers are set to numbers no section of that print uses (RELABEL), and
   the tables give the printed numbers back. A section number is a marker the rule strips (2.3): no counted word changes.
3. Each print against SB 53 as chaptered; HB 4705, SB 3312 (and the act) also against SB 53's prints of July 17 and Sept. 5, 2025.
4. Controls: SB 53 against itself (every unit 100%); SB 53 shuffled (seed 20261219) against SB 53 (no unit at 90%, median 0);
   SB 3312 shuffled against SB 53 (no unit at 90%); a planted print (SB 3312 with every word of Section 30 reversed) loses its
   Section 30 matches.
Writes: prints_against_sb53.tsv, units_every_print_against_sb53.tsv, against_two_california_prints.tsv,
ilcompute_section_against_calcompute.tsv, units_sb53.tsv, CONTROLS.txt into --out."""
import argparse, collections, os, random, re, statistics, subprocess, sys

H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = open(os.path.join(H, 'build', 'overlap.py'), encoding='utf-8').read().rstrip()
assert SRC.endswith('main()')
SRC = SRC[:-len('main()')]

# (key, pdf, label on the card, the counted part)
RELABEL = {'HB3506': {'40': '2'}, 'HB4705': {'40': '2', '45': '3', '50': '4'}, 'SB3261': {'40': '2', '45': '3', '50': '4'}}
PRINTS = [
    ('HB3506', 'il_hb3506_introduced.pdf', 'HB 3506 as introduced (2025)'),
    ('HB4705', 'il_hb4705_introduced.pdf', 'HB 4705 as introduced'),
    ('SB3261', 'il_sb3261_introduced.pdf', 'SB 3261 as introduced'),
    ('SB3312', 'il_sb3312_introduced.pdf', 'SB 3312 as introduced'),
    ('SB315_FA1', 'il_sb0315_sfa1.pdf', 'SB 315, Senate Floor Amendment No. 1'),
    ('SB315_FA2', 'il_sb0315_sfa2.pdf', 'SB 315, Senate Floor Amendment No. 2'),
    ('SB315_ENG', 'il_sb0315_engrossed.pdf', 'SB 315 engrossed'),
    ('SB315_ENR', 'il_sb0315_enrolled.pdf', 'SB 315 enrolled'),
    ('PA104_0538', 'public_act_104-0538.pdf', 'Public Act 104-0538 (the law as published)'),
]
CA_PRINTS = [('CA_2025-07-17', 'PRINT__2025-07-17__Amended_Assembly__version_94.xml'),
             ('CA_2025-09-05', 'PRINT__2025-09-05__Amended_Assembly__version_92.xml'),
             ('CA_chaptered', 'CA-SB53-2025-CHP.xml')]


def load(root, run):
    os.environ['OVERLAP_ROOT'] = root
    g = {'__name__': 'overlap_unchanged'}
    argv = sys.argv
    sys.argv = ['overlap.py', run]
    exec(compile(SRC, 'build/overlap.py', 'exec'), g)
    sys.argv = argv
    return g


def text_layer(pdf, scratch):
    out = os.path.join(scratch, os.path.basename(pdf) + '.txt')
    subprocess.run(['pdftotext', '-layout', pdf, out], check=True)
    return open(out, encoding='utf-8').read()


def to_act_layout(raw, relabel=None):
    rows = []
    for L in raw.split('\n'):
        L = L.replace('\x0c', '')
        m = re.match(r'^\s*(\d{1,2})( +)(\S.*)$', L)
        if not m:
            continue
        rows.append(L[m.end(1):])
    ind = collections.Counter(len(r) - len(r.lstrip(' ')) for r in rows)
    base = min(k for k, v in ind.items() if v >= 5)
    out = []
    for r in rows:
        r = r[base:] if r[:base].strip() == '' else r.lstrip(' ')
        r = re.sub(r'^(\s*)"(Section 1\. )', r'\1\2', r)
        if relabel:
            r = re.sub(r'^(\s*Section )(\d+)(\. )', lambda m: m.group(1) + relabel.get(m.group(2), m.group(2)) + m.group(3), r)
        out.append(r)
    return '\n'.join(out) + '\n'


def make_root(scratch, name, layout_text, ca_xml):
    r = os.path.join(scratch, 'roots', name)
    for d in ('texts', 'pages/ca_official_bulk_prints', 'run'):
        os.makedirs(os.path.join(r, d), exist_ok=True)
    open(os.path.join(r, 'texts/il_pa104_0538_layout.txt'), 'w', encoding='utf-8').write(layout_text)
    open(os.path.join(r, 'pages/ca_official_bulk_prints/CA-SB53-2025-CHP.xml'), 'wb').write(open(ca_xml, 'rb').read())
    return r


def run_one(scratch, name, layout_text, ca_xml):
    r = make_root(scratch, name, layout_text, ca_xml)
    g = load(r, os.path.join(r, 'run'))
    sb = [u for u in g['parse_sb53']() if u['kind'] == 'UNIT']
    il = [u for u in g['parse_il']() if u['kind'] == 'UNIT']
    return g, sb, il, g['best'](il, sb)


def label(c):
    # the unchanged SL4 script names the class under 20% after New York; this entry's tables print "its own" (FIX I2)
    return c if c in ('the same words', 'mostly the same words', 'partly') else 'its own'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--scratch', required=True)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    os.makedirs(a.scratch, exist_ok=True)
    pg = lambda *p: os.path.join(H, 'pages', *p)
    chp = pg('california', 'CA-SB53-2025-CHP.xml')
    layouts = {}
    for key, pdf, lab in PRINTS:
        raw = text_layer(pg('illinois_prints', pdf), a.scratch)
        layouts[key] = raw if key == 'PA104_0538' else to_act_layout(raw, RELABEL.get(key))
    rows, units = [], []
    res_by = {}
    for key, pdf, lab in PRINTS:
        g, sb, il, res = run_one(a.scratch, key, layouts[key], chp)
        res_by[key] = res
        c = collections.Counter(g['klass'](s) for _, _, s in res)
        n = len(res)
        rows.append([key, lab, pdf, n, c['the same words'], c['mostly the same words'], c['partly'], n - c['the same words'] - c['mostly the same words'] - c['partly'],
                     '%.1f' % (100 * c['the same words'] / n) if n else '', '%.1f' % (100 * statistics.median([s for _, _, s in res])) if n else ''])
        back = {'Section ' + v: 'Section ' + k for k, v in RELABEL.get(key, {}).items()}
        for u, t, s in res:
            u['sec_label'] = back.get(u['sec_label'], u['sec_label'])
            units.append([key, u['uid'], u['sec_label'], len(u['words']), u['text'], t['uid'], t['sec_label'], '%.1f' % (100 * s), label(g['klass'](s))])
    with open(os.path.join(a.out, 'prints_against_sb53.tsv'), 'w', encoding='utf-8') as f:
        f.write('print\twhat\tsaved_as\tunits\tthe_same_words\tmostly_the_same_words\tpartly\tunder_20_pct\tsame_words_pct_of_units\tmedian_share_pct\n')
        for r in rows:
            f.write('\t'.join(str(x) for x in r) + '\n')
    with open(os.path.join(a.out, 'units_every_print_against_sb53.tsv'), 'w', encoding='utf-8') as f:
        f.write('print\tuid\tsection\tn_words\tunit\tbest_sb53_uid\tsb53_section\tshare_pct\tclass\n')
        for r in units:
            f.write('\t'.join(str(x).replace('\t', ' ') for x in r) + '\n')
    # SB 53's own units (for the crops and the twins)
    g, sb, _, _ = run_one(a.scratch, 'sb53', layouts['SB3312'], chp)
    with open(os.path.join(a.out, 'units_sb53.tsv'), 'w', encoding='utf-8') as f:
        f.write('uid\tsection\tn_words\ttext\n')
        for u in sb:
            f.write('\t'.join(str(x) for x in (u['uid'], u['sec_label'], len(u['words']), u['text'])) + '\n')
    # two California prints
    two = []
    per = collections.defaultdict(dict)
    for key in ('HB4705', 'SB3312', 'PA104_0538'):
        for cak, fn in CA_PRINTS:
            g2, ca, il, res = run_one(a.scratch, key + '__' + cak, layouts[key], pg('california', fn))
            n = len(res)
            same = sum(1 for _, _, s in res if s >= .9)
            two.append([key, cak, fn, len(ca), n, same, sum(1 for _, _, s in res if s >= .5)])
            back = {'Section ' + v: 'Section ' + k for k, v in RELABEL.get(key, {}).items()}
            for u, t, s in res:
                per[(key, u['uid'])][cak] = (s, t['uid'], u['text'], back.get(u['sec_label'], u['sec_label']))
    with open(os.path.join(a.out, 'against_two_california_prints.tsv'), 'w', encoding='utf-8') as f:
        f.write('illinois_print\tcalifornia_print\tsaved_as\tcalifornia_units\tillinois_units\tthe_same_words\tshare_ge_50\n')
        for r in two:
            f.write('\t'.join(str(x) for x in r) + '\n')
    with open(os.path.join(a.out, 'units_against_two_california_prints.tsv'), 'w', encoding='utf-8') as f:
        f.write('illinois_print\tuid\tsection\tshare_jul17_pct\ttwin_jul17\tshare_sep05_pct\ttwin_sep05\tshare_chaptered_pct\ttwin_chaptered\tsame_words_only_from_sep05\tunit\n')
        for (key, uid), d in per.items():
            j, s5, c = d['CA_2025-07-17'], d['CA_2025-09-05'], d['CA_chaptered']
            f.write('\t'.join([key, uid, j[3], '%.1f' % (100 * j[0]), j[1], '%.1f' % (100 * s5[0]), s5[1], '%.1f' % (100 * c[0]), c[1],
                               'yes' if (s5[0] >= .9 and j[0] < .9) else 'no', j[2]]) + '\n')
    # the ILCompute section: SB 3312 Section 30
    il30 = [(u, t, s) for u, t, s in res_by['SB3312'] if u['sec_label'] == 'Section 30']
    with open(os.path.join(a.out, 'ilcompute_section_against_calcompute.tsv'), 'w', encoding='utf-8') as f:
        f.write('sb3312_uid\tsection\tn_words\tunit\tbest_sb53_uid\tsb53_section\tshare_pct\tclass\n')
        for u, t, s in il30:
            f.write('\t'.join(str(x) for x in (u['uid'], u['sec_label'], len(u['words']), u['text'], t['uid'], t['sec_label'], '%.1f' % (100 * s), label(g['klass'](s)))) + '\n')
    # controls
    out = []
    selfmin = min(s for _, _, s in g['best'](sb, sb))
    out.append('SB 53 against itself: minimum share %.3f (must be 1.000): %s' % (selfmin, 'PASS' if selfmin == 1.0 else 'FAIL'))
    rnd = random.Random(20261219)
    shuf = []
    for u in sb:
        w = list(u['words']); rnd.shuffle(w); shuf.append(dict(u, words=w))
    rs = g['best'](shuf, sb)
    n90 = sum(1 for _, _, s in rs if s >= .9); med = statistics.median([s for _, _, s in rs])
    out.append('SB 53 shuffled against SB 53: units at 90%% or more %d, median %.3f (must be 0 and 0): %s' % (n90, med, 'PASS' if n90 == 0 and med == 0 else 'FAIL'))
    il = [u for u, _, _ in res_by['SB3312']]
    rnd = random.Random(20261219)
    sh2 = []
    for u in il:
        w = list(u['words']); rnd.shuffle(w); sh2.append(dict(u, words=w))
    r2 = g['best'](sh2, sb)
    n90 = sum(1 for _, _, s in r2 if s >= .9)
    out.append('SB 3312 shuffled against SB 53: units at 90%% or more %d (must be 0): %s' % (n90, 'PASS' if n90 == 0 else 'FAIL'))
    planted = [dict(u, words=list(reversed(u['words']))) if u['sec_label'] == 'Section 30' else u for u in il]
    rp = g['best'](planted, sb)
    p30 = sum(1 for u, _, s in rp if u['sec_label'] == 'Section 30' and s >= .9)
    out.append('planted: SB 3312 with Section 30 words reversed: Section 30 units at 90%% or more %d (must be 0): %s' % (p30, 'PASS' if p30 == 0 else 'FAIL'))
    pa = [r for r in rows if r[0] == 'PA104_0538'][0]
    ok = (pa[3], pa[4], pa[5], pa[6], pa[7]) == (163, 76, 22, 11, 54)
    out.append('the act row equals the SL4 published count 76 / 22 / 11 / 54 of 163: %s %s' % (pa[3:8], 'PASS' if ok else 'FAIL'))
    open(os.path.join(a.out, 'CONTROLS.txt'), 'w').write('\n'.join(out) + '\n')
    print('\n'.join(out))
    for r in rows:
        print(r)
    for r in two:
        print(r)


main()
