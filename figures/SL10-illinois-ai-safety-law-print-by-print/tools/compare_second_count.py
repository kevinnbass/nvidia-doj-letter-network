#!/usr/bin/env python3
"""compare_second_count.py: this entry's count beside the second count (a program written from OVERLAP_RULE.md alone by another helper,
which did not open this entry's program), print by print, class by class and unit by unit.
  python3 -I -B tools/compare_second_count.py <the second count's folder>
Units are matched by their text (letters and digits only). Both are read as the whole new Act each print would enact
(the second count's part B). Writes tables/second_count_comparison.tsv (one row per print and class)
and tables/second_count_differing_units.tsv (every unit that is in one count only, or in another class)."""
import csv, collections, os, re, sys
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEC = sys.argv[1]
MAP = {'HB3506': 'il_hb3506_introduced', 'HB4705': 'il_hb4705_introduced', 'SB3261': 'il_sb3261_introduced', 'SB3312': 'il_sb3312_introduced',
       'SB315_FA1': 'il_sb0315_sfa1', 'SB315_FA2': 'il_sb0315_sfa2', 'SB315_ENG': 'il_sb0315_engrossed', 'SB315_ENR': 'il_sb0315_enrolled'}
CL = {'the same words': 'same', 'mostly the same words': 'mostly', 'partly': 'partly', 'its own': 'own'}


def an(s):
    return re.sub(r'[^a-z0-9]', '', s.lower())


def rd(p):
    with open(p, encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE))


def main():
    mine = collections.defaultdict(list)
    for r in rd(os.path.join(H, 'tables', 'units_every_print_against_sb53.tsv')):
        mine[r['print']].append((an(r['unit']), CL[r['class']], r['unit'], r['section'], r['share_pct']))
    rows, diffs = [], []
    for k, fn in MAP.items():
        theirs = []
        for r in rd(os.path.join(SEC, 'my_units_%s.tsv' % fn)):
            if 'B_new_act' in r['parts']:  # the whole new Act each print would enact, the part this entry counts (READ_THIS_1)
                theirs.append((an(r['unit_text']), r['class'], r['unit_text'], r['section'], '%.1f' % (100 * float(r['share']))))
        cm = collections.Counter(c for _, c, *_ in mine[k])
        ct = collections.Counter(c for _, c, *_ in theirs)
        rows.append([k, len(mine[k]), len(theirs)] + [x for c in ('same', 'mostly', 'partly', 'own') for x in (cm[c], ct[c])]
                    + ['agree' if (len(mine[k]) == len(theirs) and cm == ct) else 'DIFFER'])
        tm = collections.Counter(t for t, *_ in mine[k]); tt = collections.Counter(t for t, *_ in theirs)
        cls_m = {t: (c, u, s, sh) for t, c, u, s, sh in mine[k]}; cls_t = {t: (c, u, s, sh) for t, c, u, s, sh in theirs}
        for t in tm:
            if t not in tt:
                c, u, s, sh = cls_m[t]
                diffs.append([k, 'this entry only (the other cut differs)', 'Section ' + s.replace('Section ', ''), c, sh, '', '', u])
            elif cls_m[t][0] != cls_t[t][0]:
                diffs.append([k, 'both, other class', 'Section ' + cls_m[t][2].replace('Section ', ''), cls_m[t][0], cls_m[t][3], cls_t[t][0], cls_t[t][3], cls_m[t][1]])
        for t in tt:
            if t not in tm:
                c, u, s, sh = cls_t[t]
                diffs.append([k, 'second count only (the other cut differs)', 'Section ' + s, '', '', c, sh, u])
    with open(os.path.join(H, 'tables', 'second_count_comparison.tsv'), 'w', encoding='utf-8') as f:
        f.write('print\tunits_this_entry\tunits_second\tsame_this\tsame_second\tmostly_this\tmostly_second\tpartly_this\tpartly_second\town_this\town_second\tverdict\n')
        for r in rows:
            f.write('\t'.join(str(x) for x in r) + '\n')
    with open(os.path.join(H, 'tables', 'second_count_differing_units.tsv'), 'w', encoding='utf-8') as f:
        f.write('print\twhere\tsection\tclass_this_entry\tshare_this_entry\tclass_second\tshare_second\tunit\n')
        for r in diffs:
            f.write('\t'.join(str(x).replace('\t', ' ') for x in r) + '\n')
    for r in rows:
        print(r)
    print(len(diffs), 'differing units')


main()
