"""Checks the drawn map against this entry's tables, from the page's own geometry (geometry.tsv, read back from the rendered page by
build/build.py) and its strings (elements.tsv). Independent of build/make_record.py: every sum, count and year is counted again here from
record/inputs/funder_rows.tsv.
Rules: (1) one money line for each pair of network.tsv drawn (11), no other; each line's sum equals its network row and the sum of its funder
rows; (2) each line's width is the width its dollars give (3 + 15 * sqrt(sum / 12,312,054), to 0.1 px); (3) each line starts on the foot of its
funder's box and ends on the top edge of its group's tile, inside both; (4) its colour is its funder's; (5) no line ends at a group with no
funder row; (6) the two ties under the tiles: thin (at most 3 px), gray, the people tie dotted and the own-list tie solid, never as wide as a
money line; (7) the title's and sub-head's numbers, counted again; (8) every drawn quotation is held by quotes.tsv, found in its saved page with its speaker, and every drawn
string uses straight quotation marks; (9) no drawn string says a grant bought a statement, that Anthropic funds or paid anyone, or that a
funder asked for the praise.
Usage: python3 -I -B build/check.py [--geo <geometry.tsv>] [--elements <elements.tsv>] [--inputs <folder>]   Prints one line per fault and
a last line PASS or FAIL; exit 0 only on PASS. Reads only; writes nothing."""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COLOUR = {'cg': '#e0601c', 'tl': '#1f6fd1', 'sff': '#79a6e6', 'fli': '#8f8b80'}
FUNDER = {'cg': 'Coefficient Giving', 'tl': 'Jaan Tallinn', 'sff': 'Survival and Flourishing Fund', 'fli': 'Future of Life Institute'}
BOX = {'cg': 'cg', 'tl': 'tl', 'sff': 'tl', 'fli': 'fli'}
REFUSED = re.compile(r'bought|paid for|in exchange|Anthropic (funds|paid|pays|gave)|asked (them|for the praise|to praise)|funded by Anthropic', re.I)


def tsv(p):
    lines = Path(p).read_text(encoding='utf-8').rstrip('\n').split('\n')
    h = lines[0].split('\t')
    return [dict(zip(h, ln.split('\t'))) for ln in lines[1:] if ln.strip()]


def fam(funder):
    for k, v in FUNDER.items():
        if funder.startswith(v):
            return k


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--geo', default=str(ROOT / 'geometry.tsv'))
    ap.add_argument('--elements', default=str(ROOT / 'elements.tsv'))
    ap.add_argument('--inputs', default=str(ROOT / 'record' / 'inputs'))
    ap.add_argument('--quotes', default=str(ROOT / 'quotes.tsv'))
    a = ap.parse_args()
    I = Path(a.inputs)
    bad, n = [], 0
    net = tsv(I / 'network.tsv')
    ten = tsv(I / 'the_ten.tsv')
    rows = [r for r in tsv(I / 'funder_rows.tsv') if r['amount_usd'] and r['in_network'] == 'yes']
    groups = sorted({r['group'] for r in ten})
    by_group_name = {}
    for r in rows:
        by_group_name.setdefault(r['group'], set()).add(r['recipient_as_printed'])
    geo = tsv(a.geo)
    money = [g for g in geo if not g['line'].startswith('tie.')]
    ties = [g for g in geo if g['line'].startswith('tie.')]
    want = {}
    for r in rows:
        k = f"{fam(r['funder_as_printed'])}.{r['group']}"
        want.setdefault(k, []).append(r)
    # (1)
    n += 1
    if sorted(g['line'] for g in money) != sorted(want):
        bad.append(f"(1) lines drawn {sorted(g['line'] for g in money)} are not the pairs with rows {sorted(want)}")
    for g in money:
        f, grp = g['line'].split('.')
        rs = want.get(g['line'], [])
        s = sum(int(r['amount_usd']) for r in rs)
        nr = [x for x in net if x['funder'] == FUNDER[f] and set(x['row_ids'].split(',')) == {r['row_id'] for r in rs}]
        n += 4
        if len(nr) != 1 or int(nr[0]['sum_usd_of_rows_read']) != s or int(g['sum_usd']) != s:
            bad.append(f"(1) {g['line']}: drawn sum {g['sum_usd']}, rows {s}, network row {nr[0]['sum_usd_of_rows_read'] if len(nr) == 1 else 'none'}")
        w = round(3 + 15 * (s / 12312054) ** 0.5, 1)
        if abs(float(g['width']) - w) > 0.05:
            bad.append(f"(2) {g['line']}: width {g['width']}, its dollars give {w}")
        bl, bt, br, bb = map(float, g['from_box_ltrb'].split(','))
        tl_, tt, tr, tb = map(float, g['to_tile_ltrb'].split(','))
        x0, y0, x1, y1 = (float(g[c]) for c in ('x0', 'y0', 'x1', 'y1'))
        if g['from_box'] != BOX[f] or abs(y0 - bb) > 0.5 or not (bl + 4 <= x0 <= br - 4):
            bad.append(f"(3) {g['line']}: starts at ({x0}, {y0}), not on the foot of box {BOX[f]} {g['from_box_ltrb']}")
        hw = float(g['width']) / 2
        if g['to_tile'] != grp or abs(y1 - tt) > 0.5 or not (tl_ + hw - 0.5 <= x1 <= tr - hw + 0.5):
            bad.append(f"(3) {g['line']}: ends at ({x1}, {y1}) on tile {g['to_tile']}, not inside the top edge of tile {grp} {g['to_tile_ltrb']}")
        if g['colour'] != COLOUR[f] or g['dash'] != 'solid':
            bad.append(f"(4) {g['line']}: colour {g['colour']} {g['dash']}, not {COLOUR[f]} solid")
    # (5)
    n += 1
    no_row = sorted(set(groups) - {r['group'] for r in tsv(I / 'funder_rows.tsv')})
    if any(g['to_tile'] in no_row for g in money):
        bad.append(f'(5) a line ends at a group with no funder row ({no_row})')
    # (6)
    n += 1
    tw = {g['line']: g for g in ties}
    if sorted(tw) != ['tie.fathom_averi', 'tie.leicht']:
        bad.append(f'(6) ties drawn: {sorted(tw)}')
    else:
        lm = min(float(g['width']) for g in money)
        for k, dash in (('tie.fathom_averi', 'solid'), ('tie.leicht', 'dotted')):
            g = tw[k]
            if float(g['width']) > 3 or float(g['width']) >= lm or (g['dash'] == 'solid') != (dash == 'solid') or g['colour'] in COLOUR.values():
                bad.append(f"(6) {k}: width {g['width']}, {g['dash']}, {g['colour']}: not a thin gray {dash} tie")
        if (tw['tie.fathom_averi']['from_box'], tw['tie.fathom_averi']['to_tile']) != ('fathom', 'averi') or (tw['tie.leicht']['from_box'], tw['tie.leicht']['to_tile']) != ('fathom', 'carnegie'):
            bad.append('(6) a tie joins the wrong tiles')
    # (7)
    E = {e['element']: e['text'] for e in tsv(a.elements)}
    cg = [r for r in rows if fam(r['funder_as_printed']) == 'cg' and r['group'] in groups]
    cg_groups = sorted({r['group'] for r in cg})
    cgt = sorted({r['group'] for r in rows if fam(r['funder_as_printed']) in ('cg', 'tl', 'sff') and r['group'] in groups})
    total = sum(int(r['amount_usd']) for r in cg)
    first = min(int(r['date_or_year'][:4]) for r in cg)
    ari = sum(int(r['amount_usd']) for r in rows if fam(r['funder_as_printed']) == 'cg' and r['group'] == 'ari')
    exp_title = (f"Coefficient Giving awarded grants to {len(cg_groups)} of the {len(groups)} groups quoted praising the FRONTIER Act: "
                 f"${total / 1e6:.1f} million since {first}. Counting Jaan Tallinn's money, {len(cgt)} of {len(groups)}.")
    n += 3
    if E.get('title') != exp_title:
        bad.append(f'(7) title {E.get("title")!r} is not {exp_title!r}')
    if f'${ari / 1e6:.1f} million to Americans for Responsible Innovation' not in E.get('subhead', ''):
        bad.append('(7) the sub-head does not carry the critic\'s sum counted again')
    nofunder = len(no_row)
    if not E.get('subhead', '').endswith(f"{['Zero', 'One', 'Two', 'Three', 'Four', 'Five'][nofunder]} of the nine groups name no funder at all."):
        bad.append(f'(7) the sub-head does not say {nofunder} groups name no funder')
    # (8)
    Q = {}
    for q in tsv(Path(a.quotes)):
        Q.setdefault(q['element'], []).append(q)
    for k, v in E.items():
        n += 1
        if re.search('[‘’“”]', v):
            bad.append(f'(8) {k} has a curly quotation mark')
        if k.endswith('.words') and k.startswith('q'):
            ok = [q for q in Q.get(k, []) if q['found'] == 'yes' and q['quotation'] == v and v.lower() in q['passage_straight_marks'].lower()]
            if not ok:
                bad.append(f'(8) {k} {v!r} is not held, found, by quotes.tsv')
        if REFUSED.search(v):
            bad.append(f'(9) {k}: {REFUSED.search(v).group(0)!r}')
    for b in bad:
        print('  CHECK', b)
    print(f'check: {n} checks, {len(money)} lines and {len(ties)} ties read back, {len(bad)} faults')
    print('check:', 'PASS' if not bad else 'FAIL')
    sys.exit(0 if not bad else 1)


if __name__ == '__main__':
    main()
