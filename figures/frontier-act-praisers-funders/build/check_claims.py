"""Checks every sentence of the texts that carries a number, a name or a quotation against this entry's tables.
Each row of claims.tsv names a file, a sentence (it must stand in that file as written) and the facts it states; every fact is counted again
(a key ending _some: the groups the sentence names are some of that list, and only of it)
here from record/inputs/ and quotes.tsv, and must stand in the sentence as formatted (a sum, a count in words or figures, a month, a name);
every figure in the sentence must be one of its facts'; every quotation in it must stand in a passage quotes.tsv holds or in a purpose the
grants index prints. Every sentence of the files with a figure, a quotation mark or a name of a funder or group must be a claim. No sentence
may say a grant bought a statement, that Anthropic funds or paid anyone, or that a funder asked for the praise.
Usage: python3 -I -B check_claims.py --claims <claims.tsv> --texts <folder of the files> [--inputs <record/inputs>] [--quotes <quotes.tsv>]
Prints one line per fault and a last line PASS or FAIL; exit 0 only on PASS. Reads only."""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORD = {1: 'one', 2: 'two', 3: 'three', 4: 'four', 5: 'five', 6: 'six', 7: 'seven', 8: 'eight', 9: 'nine', 10: 'ten'}
FAM = {'Coefficient Giving': 'cg', 'Jaan Tallinn': 'tl', 'Survival and Flourishing Fund': 'sff', 'Future of Life Institute': 'fli'}
REFUSED = re.compile(r'bought|paid for|paying for|in exchange for|Anthropic (funds|paid|pays|gave|funded)|funded by Anthropic|asked (them|the groups|for the praise|to praise)', re.I)
NAMES = re.compile(r'Coefficient|Open Philanthropy|Good Ventures|Moskovitz|Tallinn|Anthropic|Institute for Law|AVERI|Carnegie|Foundation for American|Fathom|Alliance|Canary|Encode|Americans for Responsible|Trahan|Survival and Flourishing|Future of Life')
MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']


def tsv(p):
    lines = Path(p).read_text(encoding='utf-8').rstrip('\n').split('\n')
    h = lines[0].split('\t')
    return [dict(zip(h, ln.split('\t'))) for ln in lines[1:] if ln.strip()]


def variants(org):
    v = {org}
    m = re.search(r'\(([^)]+)\)', org)
    if m:
        v.add(m.group(1))
    v.add(re.sub(r' AI$', '', org))
    v.add(re.sub(r' for AI Policy$', '', org))
    return v


def facts(I, quotes):
    ten = tsv(I / 'the_ten.tsv')
    rows = [r for r in tsv(I / 'funder_rows.tsv') if r['amount_usd'] and r['in_network'] == 'yes']
    every = tsv(I / 'funder_rows.tsv')
    groups = sorted({r['group'] for r in ten})
    org = {}
    for r in ten:
        org.setdefault(r['group'], r['organization'])
    fam = lambda r: next((v for k, v in FAM.items() if r['funder_as_printed'].startswith(k)), None)
    cg = [r for r in rows if fam(r) == 'cg' and r['group'] in groups]
    cgg = sorted({r['group'] for r in cg})
    cgt = sorted({r['group'] for r in rows if fam(r) in ('cg', 'tl', 'sff') and r['group'] in groups})
    tlg = sorted({r['group'] for r in rows if fam(r) == 'tl' and r['group'] in groups})
    none = sorted(set(groups) - {r['group'] for r in every})
    big = max(cg, key=lambda r: int(r['amount_usd']))
    month = lambda d: f'{MONTHS[int(d[5:7]) - 1]} {d[:4]}'
    enc = [r for r in rows if fam(r) == 'tl' and r['group'] == 'encode']
    ari = sum(int(r['amount_usd']) for r in rows if fam(r) == 'cg' and r['group'] == 'ari')
    pub = {q['element']: q['quotation'] for q in quotes if q['quotation'].startswith('PUBLISHED:')}
    rd = pub['kicker'][len('PUBLISHED: '):]
    F = {'cg_n': [str(len(cgg))], 'groups_n': [str(len(groups))], 'cgt_n': [str(len(cgt))], 'none_n': [str(len(none))],
         'cg_n_word': [WORD[len(cgg)]], 'groups_n_word': [WORD[len(groups)]], 'cgt_n_word': [WORD[len(cgt)]], 'none_n_word': [WORD[len(none)]],
         'quotes_n_word': [WORD[len(ten)]],
         'cg_sum': [f"${sum(int(r['amount_usd']) for r in cg) / 1e6:.1f} million"], 'cg_first': [str(min(int(r['date_or_year'][:4]) for r in cg))],
         'cg_largest': [f"${int(big['amount_usd']):,}"], 'cg_largest_name': sorted(variants(org[big['group']])), 'cg_largest_title': [big['purpose_as_printed']],
         'cg_largest_month': [month(big['date_or_year'])],
         'tl_encode': [f"${sum(int(r['amount_usd']) for r in enc):,}"], 'tl_encode_month': sorted({month(r['date_or_year']) for r in enc}),
         'ari': [f'${ari / 1e6:.1f} million'],
         'release_date': [f'{MONTHS[int(rd[5:7]) - 1]} {int(rd[8:10])}'], 'seriesa_year': [pub['seriesa'][len('PUBLISHED: '):][:4]]}
    F['release_year'] = [rd[:4]]
    d = sorted({r['saved_utc'][:10] for r in cg})[0]
    F['cg_saved'] = [f"{MONTHS[int(d[5:7]) - 1][:3]}. {int(d[8:10])}, {d[:4]}"]
    short = lambda n: f'${n / 1e6:.1f}M' if n >= 1_000_000 else f'${n:,}'
    for r in rows:
        k = f"line.{fam(r)}.{r['group']}"
        F[k] = [short(sum(int(x['amount_usd']) for x in rows if fam(x) == fam(r) and x['group'] == r['group']))]
    F['carnegie_ai'] = [short(sum(int(r['amount_usd']) for r in cg if r['group'] == 'carnegie' and ' AI ' in f" {r['purpose_as_printed']} "))]
    lists = {'cg_names': cgg, 'tl_names': tlg, 'none_names': none}
    return F, lists, org


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--claims', required=True)
    ap.add_argument('--texts', required=True)
    ap.add_argument('--inputs', default=str(ROOT / 'record' / 'inputs'))
    ap.add_argument('--quotes', default=str(ROOT / 'quotes.tsv'))
    a = ap.parse_args()
    I, T = Path(a.inputs), Path(a.texts)
    quotes = tsv(a.quotes)
    F, lists, org = facts(I, quotes)
    held = [q['passage_straight_marks'] for q in quotes] + [q['quotation'] for q in quotes] + [r['purpose_as_printed'] for r in tsv(I / 'funder_rows.tsv')]
    claims = tsv(a.claims)
    bad = []
    texts = {c['file']: (T / c['file']).read_text(encoding='utf-8') for c in claims}
    for c in claims:
        s, t = c['sentence'], texts[c['file']]
        if s not in t:
            bad.append(f"{c['claim_id']}: the sentence is not in {c['file']} as written")
        keys = [k for k in c['facts'].split(';') if k]
        allowed = []
        for k in keys:
            if k.endswith('_some') and k[:-5] in lists:
                gs = lists[k[:-5]]
                named = [g for g in org if any(v in s for v in variants(org[g]))]
                if not named or any(g not in gs for g in named):
                    bad.append(f"{c['claim_id']}: {k}: the sentence names {named}, not a part of {gs}")
                continue
            if k in lists:
                gs = lists[k]
                found = [g for g in gs if any(v in s for v in variants(org[g]))]
                if len(found) != len(gs):
                    bad.append(f"{c['claim_id']}: {k} wants {gs}, the sentence names {found}")
                continue
            vals = F.get(k)
            if vals is None:
                bad.append(f"{c['claim_id']}: no fact named {k}")
                continue
            if not any(v.lower() in s.lower() for v in vals):
                bad.append(f"{c['claim_id']}: {k} is {vals}, not in the sentence")
            allowed += vals
        for n in re.findall(r'\$?\d[\d,.]*', s):
            n = n.rstrip('.,')
            if not any(n in v for v in allowed):
                bad.append(f"{c['claim_id']}: the figure {n} is none of its facts' ({allowed})")
        for q in re.findall(r'"([^"]+)"', s):
            if not any(re.search(r'(?<![A-Za-z])' + re.escape(q.lower()) + r'(?![A-Za-z])', h.lower()) for h in held):
                bad.append(f"{c['claim_id']}: the quotation {q!r} stands in no passage held")
    for f, t in texts.items():
        if not f.endswith('.txt'):
            continue  # a table of drawn strings: its claims are checked above; its source column is not prose
        for s in (x.strip() for x in re.split(r'(?<=[.!?])\s+|\n+', t) if x.strip()):
            if REFUSED.search(s):
                bad.append(f'{f}: refused words {REFUSED.search(s).group(0)!r} in {s[:60]!r}')
            if (re.search(r'\d|"', s) or NAMES.search(s)) and not any(s in c['sentence'] for c in claims if c['file'] == f):
                bad.append(f'{f}: a sentence with a figure, a quotation or a name is not a claim: {s[:70]!r}')
    for b in bad:
        print('  CLAIM', b)
    print(f'check_claims: {len(claims)} claims in {len(texts)} files, {len(bad)} faults')
    print('check_claims:', 'PASS' if not bad else 'FAIL')
    sys.exit(0 if not bad else 1)


if __name__ == '__main__':
    main()
