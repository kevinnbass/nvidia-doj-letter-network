"""Makes record.json (every count and sum the picture draws) and elements.tsv (every drawn string, filled from record.json) from the tables in
record/inputs/. Every number is computed here from funder_rows.tsv and groups.tsv; strings.tsv holds the words with the numbers left as names.
Usage: python3 -I -B build/make_record.py --out <folder>   (writes record.json and elements.tsv there; refuses a file that exists; removes nothing)"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INP = ROOT / 'record' / 'inputs'
WORDS = {1: 'one', 2: 'two', 3: 'three', 4: 'four', 5: 'five', 6: 'six', 7: 'seven', 8: 'eight', 9: 'nine'}
TITLE_FAMS = ('cg', 'tl')  # the title counts Coefficient Giving's index and Jaan Tallinn's ledger
FAM_ORDER = ('cg', 'tl', 'sff', 'fli')


def tsv(p):
    lines = Path(p).read_text(encoding='utf-8').rstrip('\n').split('\n')
    h = lines[0].split('\t')
    return [dict(zip(h, ln.split('\t'))) for ln in lines[1:] if ln.strip()]


def usd(n):
    return f'${n:,}'


def millions(n):
    return f'${n / 1e6:.1f} million'


def years(rows):
    ys = sorted(r['date_or_year'][:4] for r in rows)
    return ys[0], ys[-1]


def tag(fam, rows):
    s = sum(int(r['amount_usd']) for r in rows)
    y0, y1 = years(rows)
    span = y0 if y0 == y1 else f'{y0}-{y1}'
    n = len(rows)
    if fam == 'cg':
        return f'{usd(s)} · {n} grants, {span}' if n > 1 else f'{usd(s)} · {span}'
    if fam == 'tl':
        rec = sorted({r['recipient_as_printed'] for r in rows})
        base = f'{usd(s)} · {n} rows, {span}' if n > 1 else f'{usd(s)} · {span}'
        return base if rec == [GROUP_NAMES[rows[0]['group']]] else f'{base} · to {", ".join(rec)}'
    return f'{usd(s)} recommended · {span}'


GROUP_NAMES = {}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for n in ('record.json', 'elements.tsv'):
        if (out / n).exists():
            sys.exit(f'make_record.py: {out / n} exists')
    groups = tsv(INP / 'groups.tsv')
    rows = tsv(INP / 'funder_rows.tsv')
    for g in groups:
        GROUP_NAMES[g['group']] = g['organisation_as_printed']
    rec = {'groups': [], 'tags': {}}
    listed, listed_rows = [], []
    for g in groups:
        gr = [r for r in rows if r['group'] == g['group']]
        fams = [f for f in FAM_ORDER if any(r['family'] == f for r in gr)]
        for f in fams:
            fr = [r for r in gr if r['family'] == f]
            rec['tags'][f'{g["group"]}.{f}'] = {'family': f, 'sum': sum(int(r['amount_usd']) for r in fr), 'n': len(fr),
                                                 'rows': [r['row_id'] for r in fr], 'text': tag(f, fr)}
        if any(r['family'] in TITLE_FAMS for r in gr):
            listed.append(g['group'])
            listed_rows += [r for r in gr if r['family'] in TITLE_FAMS]
        if (g['no_funder_found'] == 'yes') == bool(gr):
            sys.exit(f'make_record.py: {g["group"]} no_funder_found={g["no_funder_found"]} but {len(gr)} rows')
        rec['groups'].append({'group': g['group'], 'org': g['organisation_as_printed'], 'who': g['speaker_as_printed'], 'words': g['drawn_words'],
                              'families': fams})
    none = [g for g in groups if g['no_funder_found'] == 'yes']
    fli = [r for r in rows if r['group'] == 'fli']
    y0, y1 = years(listed_rows)
    f0, f1 = years(fli)
    v = {'groups_n': str(len(groups)), 'groups_word': WORDS[len(groups)].upper(), 'listed_n': str(len(listed)),
         'listed_sum': sum(int(r['amount_usd']) for r in listed_rows), 'listed_y0': y0, 'listed_y1': y1,
         'none_n': str(len(none)), 'none_names': ', '.join(g['organisation_as_printed'] for g in none), 'fli_y0': f0, 'fli_y1': f1}
    v['listed_sum_m'] = millions(v['listed_sum'])
    rec['values'] = v
    rec['listed_groups'] = listed
    rec['listed_rows'] = [r['row_id'] for r in listed_rows]
    els = []
    for s in tsv(INP / 'strings.tsv'):
        text = re.sub(r'\{(\w+)\}', lambda m: str(v[m.group(1)]), s['template'])
        els.append((s['element'], s['kind'], text))
    for g in rec['groups']:
        els.append((f'{g["group"]}.org', 'org', g['org']))
        els.append((f'{g["group"]}.who', 'who', g['who']))
        els.append((f'{g["group"]}.words', 'quotation', f'"{g["words"]}"'))
        for f in g['families']:
            els.append((f'tag.{g["group"]}.{f}', 'tag', rec['tags'][f'{g["group"]}.{f}']['text']))
    (out / 'record.json').write_text(json.dumps(rec, indent=1, ensure_ascii=False) + '\n')
    (out / 'elements.tsv').write_text('element\tkind\ttext\n' + ''.join(f'{e}\t{k}\t{t}\n' for e, k, t in els))
    print(f'make_record: {len(els)} strings; {len(listed)} of {len(groups)} groups on the two lists, {usd(v["listed_sum"])}')


if __name__ == '__main__':
    main()
