#!/usr/bin/env python3
"""The stricter count (check point 8): of the sentences both readers class as binding every frontier developer, leave
out the two in each law that bind only a developer that chooses the federal-compliance route, and California's burden
of proof in an employee's lawsuit. Usage: python3 -I -B build/tools/stricter_count.py PACK_DIR"""
import csv, os, sys

OUT = {'CA B&P 22757.13(i)(1)': 'binds only a developer that chooses the federal-compliance route',
       'CA B&P 22757.13(i)(2)': 'binds only a developer that chooses the federal-compliance route',
       'CA Lab 1107.1(g)': "a burden of proof in an employee's civil action",
       'NY GBL 1422(9)(a)': 'binds only a developer that chooses the federal-compliance route',
       'NY GBL 1422(9)(b)': 'binds only a developer that chooses the federal-compliance route',
       'IL Sec. 17(b)(1)': 'binds only a developer that chooses the federal-compliance route',
       'IL Sec. 17(b)(2)': 'binds only a developer that chooses the federal-compliance route'}


def main(pack):
    rows = [r for r in csv.DictReader(open(os.path.join(pack, 'tables', 'matched_rows.tsv'), encoding='utf-8'), delimiter='\t')
            if r['both_agree'] == 'yes' and r['x2_class'] == 'EVERY']
    seen = {r['law'] + ' ' + r['x2_section'] for r in rows}
    missing = [k for k in OUT if k not in seen]
    if missing:
        raise SystemExit('sections not among the both-readers EVERY rows: %s' % missing)
    w = csv.writer(open(os.path.join(pack, 'tables', 'stricter_count_duties_of_conduct.tsv'), 'w', encoding='utf-8', newline=''), delimiter='\t', lineterminator='\n')
    w.writerow(['law', 'both_readers_every', 'left_out', 'duties_of_conduct', 'sections_left_out'])
    for law in ('CA', 'NY', 'IL'):
        mine = [r for r in rows if r['law'] == law]
        out = [r['law'] + ' ' + r['x2_section'] for r in mine if r['law'] + ' ' + r['x2_section'] in OUT]
        w.writerow([law, len(mine), len(out), len(mine) - len(out), '; '.join('%s (%s)' % (s, OUT[s]) for s in out)])
        print(law, len(mine), '-', len(out), '=', len(mine) - len(out))


if __name__ == '__main__':
    main(sys.argv[1])
