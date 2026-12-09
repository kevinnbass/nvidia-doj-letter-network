"""Tests the picture's numbers and sizes against the tables, after a build.
1 the picture is 3000 by 3000 pixels;
2 every amount bar's sum (geometry.tsv) equals the sum of its rows in record/inputs/funder_rows.tsv, and its drawn width equals the scale's;
3 every amount printed in a tag (layout.tsv) equals the sum of that tag's rows; the counts of grants and rows equal the rows counted;
4 the title's count, total and years are remade from the rows of the two lists it names (Coefficient Giving's index, Jaan Tallinn's ledger);
5 the groups marked with no funder found have no row, and each of them is drawn with the words "No funder found on the lists read";
6 every text is at least 8.5 px when the picture is shown 560 wide;
7 no drawn string says that amounts are never added, since the title adds the rows of two lists.
Usage: python3 -I -B build/check.py --fig <folder holding figure.png, layout.tsv, geometry.tsv> [--inputs <record/inputs>]
Last line 'check: PASS (...)' or 'check: FAIL (...)'; exit 0 only on PASS. Reads only."""
import argparse
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BAR_MAX, BAR_TOP, BAR_MIN = 260.0, 3446500, 4.0


def tsv(p):
    lines = Path(p).read_text(encoding='utf-8').rstrip('\n').split('\n')
    h = lines[0].split('\t')
    return [dict(zip(h, ln.split('\t'))) for ln in lines[1:] if ln.strip()]


def png_size(p):
    b = Path(p).read_bytes()[:24]
    return struct.unpack('>II', b[16:24])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--fig', required=True)
    ap.add_argument('--inputs', default=str(ROOT / 'record' / 'inputs'))
    a = ap.parse_args()
    fig, inp = Path(a.fig), Path(a.inputs)
    F = []
    if png_size(fig / 'figure.png') != (3000, 3000):
        F.append(f'1 picture is {png_size(fig / "figure.png")}')
    rows = tsv(inp / 'funder_rows.tsv')
    groups = tsv(inp / 'groups.tsv')
    lay = {r['element']: r for r in tsv(fig / 'layout.tsv')}
    geo = tsv(fig / 'geometry.tsv')
    for g in geo:
        grp, fam = g['bar'].split('.')
        rr = [r for r in rows if r['group'] == grp and r['family'] == fam]
        s = sum(int(r['amount_usd']) for r in rr)
        if int(g['sum_usd']) != s:
            F.append(f'2 bar {g["bar"]}: {g["sum_usd"]} drawn, rows sum {s}')
        want = round(max(BAR_MIN, BAR_MAX * s / BAR_TOP), 1)
        if abs(float(g['drawn_width']) - want) > 0.5:
            F.append(f'2 bar {g["bar"]}: width {g["drawn_width"]}, scale {want}')
        t = lay.get(f'tag.{g["bar"]}', {}).get('text', '')
        amt = re.match(r'\$([0-9,]+)', t)
        if not amt or int(amt.group(1).replace(',', '')) != s:
            F.append(f'3 tag {g["bar"]}: "{t}" against rows sum {s}')
        cnt = re.search(r'(\d+) (grants|rows)', t)
        if cnt and int(cnt.group(1)) != len(rr):
            F.append(f'3 tag {g["bar"]}: count {cnt.group(1)}, rows {len(rr)}')
    title = lay['title']['text']
    two = [r for r in rows if r['family'] in ('cg', 'tl')]
    n_groups = len({r['group'] for r in two})
    total = sum(int(r['amount_usd']) for r in two)
    ys = sorted(r['date_or_year'][:4] for r in two)
    want = f'{n_groups} of the {len(groups)} groups'
    if want not in title or f'${total / 1e6:.1f} million' not in title or f'{ys[0]} to {ys[-1]}' not in title:
        F.append(f'4 title "{title}" against {want}, ${total:,}, {ys[0]} to {ys[-1]}')
    for g in groups:
        has = any(r['group'] == g['group'] for r in rows)
        if g['no_funder_found'] == 'yes':
            if has:
                F.append(f'5 {g["group"]} marked no funder found but has rows')
            if lay.get(f'none.{g["group"]}', {}).get('text') != 'No funder found on the lists read':
                F.append(f'5 {g["group"]}: no "No funder found" text drawn')
        elif not has:
            F.append(f'5 {g["group"]} has no rows but is not marked')
    for k, r in lay.items():
        if float(r['px_at_560']) < 8.5:
            F.append(f'6 {k} {r["px_at_560"]} px at 560')
    for k, r in lay.items():
        if re.search(r'never added|not added together', r['text']) and k != 'title':
            F.append(f'7 {k} says amounts are never added; the title adds two lists')
    for f in F:
        print('FAULT', f)
    if F:
        print(f'check: FAIL ({len(F)} faults)')
        sys.exit(1)
    print(f'check: PASS ({len(geo)} bars and tags read back against {len(rows)} rows; title {want}, ${total:,}; {len(lay)} texts at 8.5 px or more at 560)')


if __name__ == '__main__':
    main()
