#!/usr/bin/env python3
"""e1_count.py: New York's Article 44-B of S6953-B (2025) against Article 44-B of S8828 (2026), both ways, by OVERLAP_RULE.md
(sha256 32aea87e...), with the functions of the pack's overlap.py (copied unchanged beside this file; its final `main()` call
is not run). Usage:  python3 -I -B scripts/e1_count.py --out <folder>
Inputs (read-only): the two official PDFs (pdftotext -layout), the SB 53 XML (for a recount of the published SB 53 class),
the published table overlap_ny2026_against_sb53.tsv.
PRIMARY count: "no name swap" (the task's words): the rule's SWAPS list emptied; both sides are New York, so the State's name
needs none. SENSITIVITY: the rule's swaps as written (COUNTS.tsv rows marked 'with the rule's swaps')."""
import argparse, os, sys, subprocess, statistics, shutil, hashlib

HERE = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(os.path.dirname(HERE), 'pages')  # pack edit: the pack's own pages
PACK = os.path.dirname(HERE)  # pack edit: this entry
PDF25 = os.path.join(P, 'new_york', 'S6953B.pdf')  # pack edit
PDF26 = os.path.join(P, 'new_york', 'S8828.pdf')  # pack edit
SB53XML = os.path.join(PACK, 'pages', 'california', 'CA-SB53-2025-CHP.xml')
PUB = os.path.join(PACK, 'tables', 'overlap_ny2026_against_sb53.tsv')


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def load_overlap(root, out):
    src = open(os.path.join(HERE, 'overlap.py'), encoding='utf-8').read()
    assert src.rstrip().endswith('main()')
    src = src.rstrip()[:-len('main()')]
    os.environ['OVERLAP_ROOT'] = root
    argv = sys.argv
    sys.argv = ['overlap.py', out]
    ns = {'__name__': 'overlap_lib', '__file__': os.path.join(HERE, 'overlap.py')}
    exec(compile(src, 'overlap.py', 'exec'), ns)
    sys.argv = argv
    return ns


def cls4(s):
    return ('the same words' if s >= 0.9 else 'mostly the same words' if s >= 0.5 else 'partly' if s >= 0.2 else 'its own')


CL = ['the same words', 'mostly the same words', 'partly', 'its own']


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    out = os.path.abspath(a.out)
    root = os.path.join(out, 'overlap_root')
    os.makedirs(os.path.join(root, 'texts'), exist_ok=True)
    os.makedirs(os.path.join(root, 'pages', 'ca_official_bulk_prints'), exist_ok=True)
    os.makedirs(os.path.join(root, 'scratch'), exist_ok=True)
    subprocess.run(['pdftotext', '-layout', PDF25, os.path.join(root, 'texts', 's6953b_layout.txt')], check=True)
    subprocess.run(['pdftotext', '-layout', PDF26, os.path.join(root, 'texts', 's8828_layout.txt')], check=True)
    shutil.copyfile(SB53XML, os.path.join(root, 'pages', 'ca_official_bulk_prints', 'CA-SB53-2025-CHP.xml'))
    g = load_overlap(root, os.path.join(root, 'scratch'))
    rule_swaps = list(g['SWAPS'])

    def units(swaps):
        g['SWAPS'] = swaps
        u25 = [u for u in g['parse_ny'](os.path.join(root, 'texts', 's6953b_layout.txt'), 'S6953B') if u['kind'] == 'UNIT']
        u26 = [u for u in g['parse_ny'](os.path.join(root, 'texts', 's8828_layout.txt'), 'S8828') if u['kind'] == 'UNIT']
        return u25, u26

    # ---- primary: no name swap
    u25, u26 = units([])
    a25 = [u for u in u25 if u['part'] == 'ARTICLE']
    a26 = [u for u in u26 if u['part'] == 'ARTICLE']
    fwd = g['best'](a25, a26)   # 2025 units against the 2026 article
    rev = g['best'](a26, a25)   # 2026 units against the 2025 article
    # sensitivity: the rule's swaps as written
    s25, s26 = units(rule_swaps)
    sa25 = [u for u in s25 if u['part'] == 'ARTICLE']
    sa26 = [u for u in s26 if u['part'] == 'ARTICLE']
    sfwd = g['best'](sa25, sa26)
    srev = g['best'](sa26, sa25)
    # SB 53 recount with the rule's swaps (check of the published class)
    sb = [u for u in g['parse_sb53']() if u['kind'] == 'UNIT']
    rsb = g['best'](sa26, sb)
    g['SWAPS'] = rule_swaps
    # controls: 2025 article against itself; 2025 words shuffled; a planted text
    import random
    rself = g['best'](a25, a25)
    rnd = random.Random(20261219)
    shuf = []
    for u in a25:
        w = list(u['words']); rnd.shuffle(w); shuf.append(dict(u, words=w))
    rsh = g['best'](shuf, a26)

    pub = {}
    for ln in open(PUB, encoding='utf-8').read().splitlines()[1:]:
        f = ln.split('\t')
        if f[1] == 'ARTICLE':
            pub[f[0]] = f
    os.makedirs(out, exist_ok=True)

    def W(name, header, rows):
        with open(os.path.join(out, name), 'w', encoding='utf-8') as fh:
            fh.write('\t'.join(header) + '\n')
            for r in rows:
                fh.write('\t'.join(str(x).replace('\t', ' ') for x in r) + '\n')

    rows = []

    def add(label, res):
        c = {k: [0, 0] for k in CL}
        for u, t, s in res:
            k = cls4(s); c[k][0] += 1; c[k][1] += len(u['words'])
        for k in CL:
            rows.append((label, k, c[k][0], c[k][1]))
        rows.append((label, 'TOTAL', sum(c[k][0] for k in CL), sum(c[k][1] for k in CL)))
        rows.append((label, 'KEPT (the same words or mostly: share >= 50%)', c[CL[0]][0] + c[CL[1]][0], c[CL[0]][1] + c[CL[1]][1]))
        for th in (0.8, 0.95):
            rows.append((label, 'share >= %d%%' % int(th * 100), sum(1 for _, _, s in res if s >= th), sum(len(u['words']) for u, _, s in res if s >= th)))
        rows.append((label, 'median share %', round(statistics.median([s for _, _, s in res]) * 100, 1), ''))
        rows.append((label, 'deciles 0..100 %', ' '.join(str(x) for x in g['deciles'](res)), ''))

    add('S6953-B Article 44-B (2025) units vs S8828 Article 44-B (2026) [no name swap]', fwd)
    add('S8828 Article 44-B (2026) units vs S6953-B Article 44-B (2025) [no name swap]', rev)
    add('S6953-B Article 44-B (2025) units vs S8828 Article 44-B (2026) [with the rule\'s swaps]', sfwd)
    add('S8828 Article 44-B (2026) units vs S6953-B Article 44-B (2025) [with the rule\'s swaps]', srev)
    add('RECOUNT S8828 Article 44-B vs SB 53 [rule\'s swaps; published: 62/22/5/37 of 126]', rsb)
    add('CONTROL S6953-B article vs itself (must be all 100%)', rself)
    add('CONTROL S6953-B article, words shuffled, vs S8828 article (must be near nothing)', rsh)
    W('COUNTS.tsv', ['comparison', 'class_or_measure', 'units', 'words'], rows)

    # per-unit tables
    W('UNITS_2025_AGAINST_2026.tsv', ['uid_2025', 'section_2025', 'page', 'line', 'n_words', 'unit_2025', 'share_pct', 'class',
                                      'best_twin_2026', 'section_2026', 'page_2026', 'line_2026', 'twin_text_2026', 'share_pct_with_rule_swaps'],
      [(u['uid'], u['sec_label'], u['page'], u['line'], len(u['words']), u['text'], '%.1f' % (s * 100), cls4(s),
        t['uid'], t['sec_label'], t['page'], t['line'], t['text'], '%.1f' % (ss * 100))
       for (u, t, s), (_, _, ss) in zip(fwd, sfwd)])
    W('UNITS_2026_AGAINST_2025.tsv', ['uid_2026', 'section_2026', 'page', 'line', 'n_words', 'unit_2026', 'share_pct', 'class',
                                      'best_twin_2025', 'section_2025', 'page_2025', 'line_2025', 'twin_text_2025', 'share_pct_with_rule_swaps'],
      [(u['uid'], u['sec_label'], u['page'], u['line'], len(u['words']), u['text'], '%.1f' % (s * 100), cls4(s),
        t['uid'], t['sec_label'], t['page'], t['line'], t['text'], '%.1f' % (ss * 100))
       for (u, t, s), (_, _, ss) in zip(rev, srev)])

    # THREE_WAY: each of the 126 units: published SB 53 class x class against 2025
    tw, mism = [], 0
    for (u, t, s), (_, tsb, ssb) in zip(rev, rsb):
        p = pub.get(u['uid'])
        assert p is not None and p[6] == u['text'], ('unit mismatch with published table', u['uid'])
        pub_cls = p[11]; pub_share = float(p[10])
        if abs(pub_share - round(ssb * 100, 1)) > 0.05:
            mism += 1
        ca = pub_share >= 50.0
        ny = s >= 0.5
        four = ('in both' if ca and ny else "in California's words only" if ca else "in the 2025 article's words only" if ny else 'in neither')
        ca20 = pub_share >= 20.0; ny20 = s >= 0.2
        four20 = ('in both' if ca20 and ny20 else "in California's words only" if ca20 else "in the 2025 article's words only" if ny20 else 'in neither')
        tw.append((u['uid'], u['sec_label'], u['page'], u['line'], len(u['words']), pub_cls, '%.1f' % pub_share, p[7], p[8],
                   cls4(s), '%.1f' % (s * 100), t['uid'], t['sec_label'], four, four20, u['text']))
    assert len(tw) == 126, len(tw)
    W('THREE_WAY.tsv', ['uid_2026', 'section_2026', 'page', 'line', 'n_words', 'class_vs_sb53_published', 'share_vs_sb53_pct_published',
                        'best_sb53_uid', 'sb53_section', 'class_vs_2025_article', 'share_vs_2025_pct', 'best_2025_uid', 'section_2025',
                        'four_way_at_50pct', 'four_way_at_20pct', 'unit_2026'], tw)
    # the four-way count table
    fw = []
    for col, label in ((13, 'share >= 50% (the same words or mostly) counts as standing in a text'), (14, 'share >= 20% (any but its own) counts')):
        for k in ("in California's words only", "in the 2025 article's words only", 'in both', 'in neither'):
            fw.append((label, k, sum(1 for r in tw if r[col] == k), sum(r[4] for r in tw if r[col] == k)))
        fw.append((label, 'TOTAL', len(tw), sum(r[4] for r in tw)))
    cross = []
    for a_ in ['the same words', 'mostly the same words', 'partly', "New York's own"]:
        for b_ in CL:
            cross.append(('cross: vs SB 53 (published) x vs 2025 article', '%s | %s' % (a_, b_),
                          sum(1 for r in tw if r[5] == a_ and r[9] == b_), sum(r[4] for r in tw if r[5] == a_ and r[9] == b_)))
    with open(os.path.join(out, 'COUNTS.tsv'), 'a', encoding='utf-8') as fh:
        for r in fw + cross:
            fh.write('FOUR-WAY of the 126 S8828 article units: ' + '\t'.join(str(x) for x in r) + '\n')
    with open(os.path.join(out, 'CONTROLS.txt'), 'w', encoding='utf-8') as fh:
        mn = min(s for _, _, s in rself)
        fh.write('S6953-B article vs itself: minimum share %.3f (must be 1.000): %s\n' % (mn, 'PASS' if mn == 1.0 else 'FAIL'))
        n90 = sum(1 for _, _, s in rsh if s >= 0.9); md = statistics.median([s for _, _, s in rsh])
        fh.write('S6953-B shuffled vs S8828: units >=90%% = %d, median %.3f (must be 0 and under 0.05): %s\n' % (n90, md, 'PASS' if n90 == 0 and md < 0.05 else 'FAIL'))
        fh.write('Recount of S8828 article vs SB 53 against the published table: %d of 126 shares differ: %s\n' % (mism, 'PASS' if mism == 0 else 'FAIL'))
        fh.write('Units: S6953-B article %d, S8828 article %d\n' % (len(a25), len(a26)))
        fh.write('Inputs sha256: S6953-B %s; S8828 %s; SB53 XML %s; published table %s\n' % (sha(PDF25), sha(PDF26), sha(SB53XML), sha(PUB)))
    print('written', out)


main()
