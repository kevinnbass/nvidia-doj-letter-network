"""Makes the record the picture is drawn from, from this entry's own tables (record/inputs/): every sum, count and year of a line,
the title's numbers and every drawn string, with its numbers filled in by this script.
Writes <out>/record.json and <out>/elements.tsv (every drawn string, its kind and its source). Refuses a file that exists; removes nothing.
Usage: python3 -I -B build/make_record.py --out <folder>"""
import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
INP = ROOT / 'record' / 'inputs'
FAMILY = (('Coefficient Giving', 'cg'), ('Jaan Tallinn', 'tl'), ('Survival and Flourishing Fund', 'sff'), ('Future of Life Institute', 'fli'))
# the lines drawn: funder family, group; the one row of network.tsv each must equal
LINES = [('cg', 'lawai'), ('cg', 'averi'), ('cg', 'carnegie'), ('cg', 'fai'), ('cg', 'ari'), ('tl', 'lawai'), ('tl', 'fai'), ('tl', 'encode'),
         ('sff', 'fai'), ('sff', 'encode'), ('fli', 'encode')]
NET_NAME = {'cg': 'Coefficient Giving', 'tl': 'Jaan Tallinn', 'sff': 'Survival and Flourishing Fund', 'fli': 'Future of Life Institute'}
GROUP_IN_NET = {'lawai': 'Institute for Law & AI', 'averi': 'AI Verification & Evaluation Research Institute (AVERI)', 'carnegie': 'Carnegie Endowment',
                'fai': 'Foundation for American Innovation', 'ari': 'Americans for Responsible Innovation', 'encode': 'Encode AI'}
WORDS = {1: 'One', 2: 'Two', 3: 'Three', 4: 'Four', 5: 'Five', 6: 'Six', 7: 'Seven', 8: 'Eight', 9: 'Nine'}


def tsv(p):
    lines = Path(p).read_text(encoding='utf-8').rstrip('\n').split('\n')
    h = lines[0].split('\t')
    return [dict(zip(h, ln.split('\t'))) for ln in lines[1:] if ln.strip()]


def family(funder):
    for name, k in FAMILY:
        if funder.startswith(name):
            return k
    return None


def short(n):
    """$12,312,054 -> $12.3M; under a million, the whole amount."""
    return f'${n / 1e6:.1f}M' if n >= 1_000_000 else f'${n:,}'


def years(ys):
    a, b = min(ys), max(ys)
    return str(a) if a == b else f'{a}-{b}'


def make():
    ten = tsv(INP / 'the_ten.tsv')
    rows = [r for r in tsv(INP / 'funder_rows.tsv') if r['amount_usd'] and r['in_network'] == 'yes']
    net = tsv(INP / 'network.tsv')
    groups = sorted({r['group'] for r in ten})
    lines = {}
    for fam, g in LINES:
        rs = [r for r in rows if family(r['funder_as_printed']) == fam and r['group'] == g]
        if not rs:
            sys.exit(f'make_record: no row for the line {fam}.{g}')
        s = sum(int(r['amount_usd']) for r in rs)
        ys = [int(r['date_or_year'][:4]) for r in rs]
        ai = sum(int(r['amount_usd']) for r in rs if ' AI ' in f" {r['purpose_as_printed'].replace('(', ' ')} ")
        n = [x for x in net if x['funder'] == NET_NAME[fam] and x['recipient_group'].startswith(GROUP_IN_NET[g])]
        if len(n) != 1 or int(n[0]['sum_usd_of_rows_read']) != s or int(n[0]['rows']) != len(rs) or sorted(n[0]['row_ids'].split(',')) != sorted(r['row_id'] for r in rs):
            sys.exit(f'make_record: the line {fam}.{g} ({s}, {len(rs)} rows) does not equal its row of network.tsv')
        lines[f'{fam}.{g}'] = {'funder': fam, 'group': g, 'sum': s, 'n': len(rs), 'rows': sorted(r['row_id'] for r in rs),
                               'years': years(ys), 'first_year': min(ys), 'ai_sum': ai,
                               'verb': sorted({r['verb_on_page'] for r in rs})}
    cg_groups = sorted({l['group'] for l in lines.values() if l['funder'] == 'cg'} & set(groups))
    cgt_groups = sorted({l['group'] for l in lines.values() if l['funder'] in ('cg', 'tl', 'sff')} & set(groups))
    none = sorted(set(groups) - {l['group'] for l in lines.values()} - {r['group'] for r in tsv(INP / 'funder_rows.tsv') if r['group'] in groups})
    cg_sum = sum(l['sum'] for k, l in lines.items() if l['funder'] == 'cg' and l['group'] in groups)
    saved = sorted({r['saved_utc'][:10] for r in rows if family(r['funder_as_printed']) == 'cg'})
    if len(saved) != 1:
        sys.exit(f'make_record: the grants index rows were saved on {saved}')
    import datetime
    d = datetime.date.fromisoformat(saved[0])
    rec = {'groups': groups, 'groups_n': len(groups), 'quotations_n': len(ten), 'cg_groups': cg_groups, 'cg_n': len(cg_groups),
           'cg_or_tallinn_groups': cgt_groups, 'cgt_n': len(cgt_groups), 'groups_no_funder_row': none, 'none_n': len(none),
           'cg_sum_to_ten': cg_sum, 'cg_rows_to_ten': sum(l['n'] for l in lines.values() if l['funder'] == 'cg' and l['group'] in groups),
           'cg_first_year': min(l['first_year'] for l in lines.values() if l['funder'] == 'cg' and l['group'] in groups),
           'cg_saved': f"{d.strftime('%b')}. {d.day}, {d.year}", 'lines': lines}
    vals = {'cg_n': rec['cg_n'], 'groups_n': rec['groups_n'], 'cgt_n': rec['cgt_n'], 'cg_first_year': rec['cg_first_year'],
            'cg_sum_words': f'${cg_sum / 1e6:.1f} million', 'ari_sum_words': f"${lines['cg.ari']['sum'] / 1e6:.1f} million",
            'none_word': WORDS[len(none)], 'cg_saved': rec['cg_saved']}
    for k, l in lines.items():
        vals[f'{k}.sum'] = short(l['sum'])
        vals[f'{k}.n'] = l['n']
        vals[f'{k}.years'] = l['years']
        vals[f'{k}.ai_sum'] = short(l['ai_sum'])
    els = []
    for s in tsv(INP / 'strings.tsv'):
        miss = [m for m in re.findall(r'\{([a-z_.]+)\}', s['text']) if m not in vals]
        if miss:
            sys.exit(f'make_record: no value for {miss} in {s["element"]}')
        text = re.sub(r'\{([a-z_.]+)\}', lambda m: str(vals[m.group(1)]), s['text'])
        els.append({'element': s['element'], 'kind': s['kind'], 'text': text, 'source': s['source']})
    return rec, els


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for n in ('record.json', 'elements.tsv'):
        if (out / n).exists():
            sys.exit(f'refused: {n} exists in {out}')
    rec, els = make()
    with open(out / 'record.json', 'x', encoding='utf-8') as f:
        json.dump(rec, f, indent=1, sort_keys=True)
        f.write('\n')
    with open(out / 'elements.tsv', 'x', encoding='utf-8') as f:
        f.write('element\tkind\ttext\tsource\n')
        for e in els:
            f.write('\t'.join(e[c] for c in ('element', 'kind', 'text', 'source')) + '\n')
    print(f"make_record: {rec['cg_n']} of {rec['groups_n']} groups on Coefficient Giving's list, ${rec['cg_sum_to_ten']:,} in {rec['cg_rows_to_ten']} rows since {rec['cg_first_year']}; "
          f"{rec['cgt_n']} of {rec['groups_n']} counting Tallinn; {rec['none_n']} with no funder row; {len(rec['lines'])} lines; {len(els)} strings")


if __name__ == '__main__':
    main()
