#!/usr/bin/env python3
"""count.py: the count again, from the official files in pages/, by the record's rule (OVERLAP_RULE.md) and script
(build/overlap.py: the record's script; only its two folder-path lines differ, see REPRODUCE.md).
  python3 -I -B build/count.py --out <folder>
Steps: 1. the text layers of the three PDFs (pdftotext -layout, poppler); 2. S. 5856 flattened one row per enumerated
paragraph (build/flatten_bill.py, the record's tool); 3. overlap.py run on them; 4. the tables of this entry written
from its output (tables/, sentences_side_by_side.tsv, counts.tsv rows of the count). Needs poppler-utils and lxml."""
import argparse, csv, os, runpy, shutil, subprocess, sys, statistics, random
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    root = os.path.abspath(os.path.join(a.out, 'overlap_root'))
    for d in ('texts', 'pages/ca_official_bulk_prints', 'record_A0_map/helper_1/flat', 'run'):
        os.makedirs(os.path.join(root, d), exist_ok=True)
    pg = lambda *p: os.path.join(H, 'pages', *p)
    for pdf, txt in (('new_york/S8828.pdf', 's8828_layout.txt'), ('new_york/S6953B.pdf', 's6953b_layout.txt'),
                     ('illinois/public_act_104-0538.pdf', 'il_pa104_0538_layout.txt')):
        subprocess.run(['pdftotext', '-layout', pg(pdf), os.path.join(root, 'texts', txt)], check=True)
    shutil.copyfile(pg('california', 'CA-SB53-2025-CHP.xml'), os.path.join(root, 'pages/ca_official_bulk_prints/CA-SB53-2025-CHP.xml'))
    subprocess.run([sys.executable, '-I', '-B', os.path.join(H, 'build', 'flatten_bill.py'), pg('federal', 'BILLS-119s5856is.xml'),
                    os.path.join(root, 'record_A0_map/helper_1/flat/BILLS-119s5856is.txt')], check=True)
    run = os.path.join(root, 'run')
    os.environ['OVERLAP_ROOT'] = root
    argv = sys.argv
    sys.argv = ['overlap.py', run]
    g = runpy.run_path(os.path.join(H, 'build', 'overlap.py'))
    sys.argv = argv
    # the controls' rows, unit by unit, with the record's own functions (the same measure as its COUNTS.tsv rows)
    sb = [u for u in g['parse_sb53']() if u['kind'] == 'UNIT']
    fed = [u for u in g['parse_s5856']() if u['kind'] == 'UNIT']
    rnd = random.Random(20261219)
    shuf = []
    for u in sb:
        w = list(u['words']); rnd.shuffle(w); shuf.append(dict(u, words=w))
    with open(os.path.join(run, 'CONTROL_S5856_AGAINST_SB53.tsv'), 'w', encoding='utf-8') as f:
        f.write('s5856_uid\tsection\tn_words\ts5856_unit\tbest_sb53_uid\tsb53_section\tshare_pct\tclass\n')
        for u, t, s in g['best'](fed, sb):
            f.write('\t'.join(str(x) for x in (u['uid'], u['sec_label'], len(u['words']), u['text'], t['uid'], t['sec_label'], '%.1f' % (s * 100), g['klass'](s))) + '\n')
    with open(os.path.join(run, 'CONTROL_SB53_AGAINST_ITSELF_AND_SHUFFLED.tsv'), 'w', encoding='utf-8') as f:
        f.write('sb53_uid\tsection\tn_words\tshare_against_itself_pct\tshare_shuffled_pct\n')
        for (u, _, s1), (_, _, s2) in zip(g['best'](sb, sb), g['best'](shuf, sb)):
            f.write('\t'.join(str(x) for x in (u['uid'], u['sec_label'], len(u['words']), '%.1f' % (s1 * 100), '%.1f' % (s2 * 100))) + '\n')
    print('count written:', run)


main()
