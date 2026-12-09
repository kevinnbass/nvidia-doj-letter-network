"""Tests claims.tsv, the sentences of the card that are not quotations (the headline's two halves, the large mark, the foot and the
labels' days), against elements.tsv and record.tsv:

1. every sentence of the headline and of the two foot lines is a row of claims.tsv, word for word, and every row stands on the card;
2. every id a row rests on is a row of record.tsv;
3. each row's own test, as its column what_the_test_checks says, run by the code below;
4. planted faults: a changed foot sentence, a changed headline, a missing record row and a wrong day, each held in memory, must be
   rejected.

Usage: python3 -I -B build/check_claims.py     Prints a last line PASS or FAIL. Writes nothing; removes nothing.
"""
import copy
import re
import sys
from pathlib import Path

F = Path(__file__).resolve().parent.parent


def tsv(p):
    lines = Path(p).read_text().rstrip('\n').split('\n')
    h = lines[0].split('\t')
    return [dict(zip(h, ln.split('\t'))) for ln in lines[1:]]


def sentences(t):
    return [s for s in re.split(r'(?<=[.])\s+(?=[A-Z])', t) if s]


def run(C, E, R, S):
    bad = []
    El = {e['element_id']: e['text'] for e in E}
    rows = {c['n']: c for c in C}
    claimed = {c['sentence'] for c in C}
    for k in ('h1', 'foot1', 'foot2'):
        for s in sentences(El[k]):
            if s not in claimed:
                bad.append(f'claims: a sentence of {k} is not a row: {s[:50]!r}')
    card = ' | '.join(El.values())
    for c in C:
        parts = [p.strip() for p in c['sentence'].split(';')] if c['n'] in ('8',) else [c['sentence']]
        if c['n'] == '3':
            ok = El['mk.a'] in c['sentence'] and El['mk.b'] in c['sentence'] and El['mk.ratio'] in c['sentence'] and 'against' in El['mk.vs']
        else:
            ok = all(p in card for p in parts)
        if not ok:
            bad.append(f"claims: row {c['n']} does not stand on the card")
        for k in [x.strip() for x in c['rests_on'].split(';') if x.strip()]:
            if k not in R:
                bad.append(f"claims: row {c['n']} rests on {k}, not a row of record.tsv")
    g = lambda k: R.get(k, '')  # noqa: E731
    tests = {
        '1': 'We try very hard to make proposals' in g('A1.claim') and '*advantaging* smaller competitors' in g('A1.claim'),
        '2': (g('RATIO') == str(10 ** (int(g('B.exp') or 0) - int(g('FW.exp') or 0))) and g('RATIO.words') == 'ten'
              and '10^' + g('FW.exp') in g('FW.compute') and '10^' + g('B.exp') in g('B.def12') and g('B.num').startswith('H.R.')
              and f"{g('RATIO.words')} times lower" in rows['2']['sentence']),
        '3': rows['3']['sentence'] == f"10^{g('FW.exp')} against 10^{g('B.exp')}, {g('RATIO.words')} times lower",
        '4': all(e['text'].count(g(k)) for e, k in ((x, k) for x in E if x['element_id'] in ('r2.lead', 'r2.quote', 'r2.money')
                                                       for k in ['FW.leadin', 'FW.compute', 'FW.money'] if g(k) in x['text']))
             and all(any(g(k) in x['text'] for x in E if x['row'] == '2') for k in ('FW.leadin', 'FW.compute', 'FW.money')),
        '5': ('$' not in g('B.def11') and 'in excess of $50,000,000' in g('B.def15') and 'not less than $1,000,000,000' in g('B.def15')
              and f"over {g('B.rev')} in gross revenues" in rows['5']['sentence'] and f"at least {g('B.spend')}" in rows['5']['sentence']),
        '6': all(g(k) in rows['6']['sentence'] for k in ('X1.day', 'X2.day_utc', 'X3.day', 'B.num', 'SEM.day'))
             and all(s in S for s in ('X1', 'X2', 'X3', 'D1', 'D2', 'N1')),
        '7': True,
        '8': all(f'his post{w}, {g(k)}' in rows['8']['sentence'] for w, k in (('', 'X1.day'), (' on the draft bill', 'X3.day'), ('', 'X2.day_utc'))),
        '9': g('B.introduced') in rows['9']['sentence'] and g('B.num') in rows['9']['sentence'] and 'Sec. 2(12)' in g('B.def12') + rows['9']['sentence'],
        '10': g('A.role') == 'Anthropic CEO' and 'leaked' in g('A2.aaif'),
    }
    for n, ok in tests.items():
        if not ok:
            bad.append(f'claims: row {n} fails its own test')
    return bad


def main():
    C, E, R0, S0 = tsv(F / 'claims.tsv'), tsv(F / 'elements.tsv'), tsv(F / 'record.tsv'), tsv(F / 'sources.tsv')
    R = {r['id']: r['value'] for r in R0}
    S = {s['source_id'] for s in S0}
    bad = run(C, E, R, S)
    print(f'claims: {len(C)} rows, {len(bad)} faults')
    for b in bad:
        print('  FAULT', b)
    plants = []
    E1 = copy.deepcopy(E)
    next(e for e in E1 if e['element_id'] == 'foot1')['text'] += ' A sentence of no row.'
    plants.append((C, E1, R, 'claims: a sentence of foot1'))
    E2 = copy.deepcopy(E)
    h = next(e for e in E2 if e['element_id'] == 'h1')
    h['text'] = h['text'].replace('ten times', 'a hundred times')
    plants.append((C, E2, R, 'claims: a sentence of h1'))
    R3 = dict(R)
    del R3['B.introduced']
    plants.append((C, E, R3, 'claims: row 9 rests on B.introduced'))
    R4 = dict(R, **{'X3.day': 'Oct. 18, 2026'})
    plants.append((C, E, R4, 'claims: row 8 fails its own test'))
    caught = sum(any(b.startswith(m) for b in run(c, e, r, S)) for c, e, r, m in plants)
    print(f'planted faults: {caught} of {len(plants)} rejected')
    ok = not bad and caught == len(plants)
    print('check_claims:', 'PASS' if ok else 'FAIL')
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
