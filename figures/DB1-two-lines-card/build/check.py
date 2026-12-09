"""Tests this folder's tables against each other, by its own code (no network, no browser):

1. words: each row of record/words.tsv is made again from its as_printed words by its named changes, and must equal as_written_here.
2. drawn: every quotation drawn on the card (the words between the outer quotation marks of an element of elements.tsv) equals
   a row of quotes.tsv (quotation_as_written_here), byte for byte; and quotes.tsv holds every row of record/words.tsv once.
3. record: the ratio (10 to the bill's exponent less the framework's) and its word; each exponent stands in its line as "10^N";
   the three posts' days, recounted from their UTC stamps with the system's time-zone tables (America/New_York, America/Chicago),
   not with build/make_record.py's own rule; the bill's two amounts and its period, read again from Sec. 2(15); that Sec. 2(11)
   names no amount of money.
4. limits: every quotation of three words or more in LIMITS.md stands in a row of quotes.tsv (as written here, or in the whole
   sentence with straight quotation marks); every "10^N", dollar amount and date of LIMITS.md stands in record.tsv or in a
   quotation of quotes.tsv.
5. sources: every source id used in record.tsv and quotes.tsv is a row of sources.tsv, and every row of sources.tsv is used; every
   address starts "https://".
6. planted faults: each test above run again on a copy of the tables, held in memory, with one fault put in; each must be rejected,
   with the message it is meant to give.

Usage: python3 -I -B build/check.py      Prints one line per test and a last line PASS or FAIL. Writes nothing; removes nothing.
"""
import copy
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

F = Path(__file__).resolve().parent.parent
MONTHS = ['Jan.', 'Feb.', 'March', 'April', 'May', 'June', 'July', 'Aug.', 'Sept.', 'Oct.', 'Nov.', 'Dec.']
DATE = re.compile(r'(?:Jan\.|Feb\.|March|April|May|June|July|Aug\.|Sept\.|Oct\.|Nov\.|Dec\.) \d{1,2}, \d{4}')
MONEY = re.compile(r'\$\d[\d,]*(?: (?:million|billion))?')
POWER = re.compile(r'10\^\d+')


def tsv(p):
    lines = Path(p).read_text().rstrip('\n').split('\n')
    h = lines[0].split('\t')
    return [dict(zip(h, ln.split('\t'))) for ln in lines[1:]]


def straight(s):
    for a, b in (('’', "'"), ('‘', "'"), ('“', '"'), ('”', '"'), ('``', '"'), ("''", '"')):
        s = s.replace(a, b)
    return s


def apply(s, changes):
    for c in [c.lstrip() for c in changes.split(';') if c.strip()] if changes else []:
        if c == 'marks':
            s = straight(s)
        elif c.startswith(('exp:', 'fn:')):
            a, b = c.split(':', 1)[1].split('>')
            if s.count(a) != 1:
                return None
            s = s.replace(a, b)
        elif c.startswith('cut-start:'):
            t = c[len('cut-start:'):]
            if not s.startswith(t):
                return None
            s = '... ' + s[len(t):]
        elif c.startswith('cut-end:'):
            t = c[len('cut-end:'):]
            if not s.endswith(t):
                return None
            s = s[:-len(t)] + ' ...'
        else:
            return None
    return s


def day(d):
    return f'{MONTHS[d.month - 1]} {d.day}, {d.year}'


def load():
    return {
        'words': tsv(F / 'record' / 'words.tsv'), 'defs': tsv(F / 'record' / 'definitions.tsv'), 'posts': tsv(F / 'record' / 'posts.tsv'),
        'record': tsv(F / 'record.tsv'), 'elements': tsv(F / 'elements.tsv'), 'quotes': tsv(F / 'quotes.tsv'),
        'sources': tsv(F / 'sources.tsv'), 'limits': (F / 'LIMITS.md').read_text(),
    }


def t_words(T):
    bad = []
    for r in T['words']:
        if apply(r['as_printed'], r['changes']) != r['as_written_here']:
            bad.append(f"words: {r['id']} is not its printed words with its changes")
    return len(T['words']), bad


def t_drawn(T):
    bad, n = [], 0
    Q = {q['quotation_as_written_here'] for q in T['quotes']}
    for e in T['elements']:
        if 'quotation' not in e['kind'] and e['element_id'] != 'r2.sem':
            continue
        m = re.search(r'"(.*)"$', e['text'])
        if not m:
            bad.append(f"drawn: {e['element_id']} has no quotation")
            continue
        n += 1
        if m.group(1) not in Q:
            bad.append(f"drawn: {e['element_id']} is not a quotation of quotes.tsv byte for byte")
    ids = [q['id'] for q in T['quotes']]
    W = {w['id']: w for w in T['words']}
    if sorted(ids) != sorted(W) or len(set(ids)) != len(ids):
        bad.append('drawn: quotes.tsv does not hold every row of record/words.tsv once')
    for q in T['quotes']:
        w = W.get(q['id'])
        if w and (q['quotation_as_written_here'] != w['as_written_here'] or q['whole_sentence_as_the_source_prints_it'] != w['as_printed']
                  or q['whose_words'] != w['whose_words'] or q['source_id'] != w['source_id']):
            bad.append(f"drawn: quotes.tsv row {q['id']} differs from record/words.tsv")
    return n, bad


def t_record(T):
    R = {r['id']: r['value'] for r in T['record']}
    W = {w['id']: w for w in T['words']}
    bad, n = [], 0

    def want(k, v, why):
        nonlocal n
        n += 1
        if R.get(k) != v:
            bad.append(f'record: {k} is {R.get(k)!r}, recounted {v!r} ({why})')
    fe, be = int(R['FW.exp']), int(R['B.exp'])
    want('RATIO', str(10 ** (be - fe)), 'the ratio')
    want('RATIO.words', {10: 'ten'}.get(10 ** (be - fe), '?'), 'the ratio in words')
    n += 2
    if W['FW.compute']['as_written_here'].count(f'10^{fe}') != 1:
        bad.append('record: the framework\'s line does not hold its exponent')
    if W['B.def12']['as_written_here'].count(f'10^{be}') != 1:
        bad.append('record: the bill\'s line does not hold its exponent')
    for p in T['posts']:
        d = datetime.strptime(p['stamped_utc'], '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc)
        s = p['source_id']
        want(f'{s}.day_utc', day(d), 'UTC day')
        want(f'{s}.day_et', day(d.astimezone(ZoneInfo('America/New_York'))), 'Eastern day')
        c = d.astimezone(ZoneInfo('America/Chicago'))
        want(f'{s}.ct', f"{c.strftime('%I:%M %p').lstrip('0')} on {day(c)}", 'Central time')
    b15 = W['B.def15']['as_printed']
    m1 = re.search(r'in excess of \$([\d,]+);', b15)
    m2 = re.search(r'not less than \$([\d,]+) in AI-related', b15)
    want('B.rev', '$50 million' if m1 and m1.group(1) == '50,000,000' else '?', 'Sec. 2(15)(A)')
    want('B.spend', '$1 billion' if m2 and m2.group(1) == '1,000,000,000' else '?', 'Sec. 2(15)(B)')
    n += 1
    if '$' in W['B.def11']['as_printed'] or R.get('B.def11.money') != 'no':
        bad.append('record: Sec. 2(11) names an amount of money')
    return n, bad


def t_limits(T):
    text = T['limits']
    pool = [q['quotation_as_written_here'] for q in T['quotes']] + [straight(q['whole_sentence_as_the_source_prints_it']) for q in T['quotes']]
    bad, n = [], 0
    for m in re.finditer(r'"([^"\n]+)"', text):
        q = m.group(1)
        if len(q.split()) < 3:
            continue
        n += 1
        core = q.replace('... ', '').replace(' ...', '').rstrip()
        if not any(core in p for p in pool):
            bad.append(f'limits: a quotation not in quotes.tsv: {q[:50]!r}')
    values = ' | '.join(r['value'] + ' ' + r['source_words'] for r in T['record']) + ' | ' + ' | '.join(pool)
    for rx in (DATE, MONEY, POWER):
        for m in rx.finditer(text):
            n += 1
            if m.group(0) not in values:
                bad.append(f'limits: {m.group(0)!r} stands in no row of record.tsv or quotes.tsv')
    return n, bad


def t_sources(T):
    S = {s['source_id']: s for s in T['sources']}
    used = set()
    for r in T['record']:
        used |= {x for x in re.split(r'[; ]+', r['source']) if x in S}
    used |= {q['source_id'] for q in T['quotes']}
    bad = [f'sources: {u} is used and not a row' for u in sorted({q['source_id'] for q in T['quotes']} - set(S))]
    bad += [f'sources: {s} is a row used by nothing' for s in sorted(set(S) - used)]
    bad += [f'sources: {s} has no https address' for s, r in S.items() if not r['public_address'].startswith('https://')]
    return len(S), bad


TESTS = [('words', t_words), ('drawn', t_drawn), ('record', t_record), ('limits', t_limits), ('sources', t_sources)]


def plant(T, k):
    T = copy.deepcopy(T)
    if k == 1:
        e = next(e for e in T['elements'] if e['element_id'] == 'r4.quote')
        e['text'] = e['text'].replace('does the opposite', 'does the reverse')
        return T, 'drawn: r4.quote is not a quotation'
    if k == 2:
        next(r for r in T['record'] if r['id'] == 'RATIO')['value'] = '100'
        return T, 'record: RATIO is'
    if k == 3:
        next(r for r in T['record'] if r['id'] == 'X2.day_utc')['value'] = 'Dec. 6, 2026'
        return T, 'record: X2.day_utc'
    if k == 4:
        T['limits'] = T['limits'].replace('simply an attempt', 'only an attempt', 1)
        return T, 'limits: a quotation not in quotes.tsv'
    if k == 5:
        T['sources'] = [s for s in T['sources'] if s['source_id'] != 'N1']
        return T, 'sources: N1 is used and not a row'
    if k == 6:
        w = next(w for w in T['words'] if w['id'] == 'B.def11')
        w['as_printed'] = w['as_printed'].replace('interstate', 'interstate ($1)')
        return T, 'record: Sec. 2(11) names an amount of money'
    if k == 7:
        w = next(w for w in T['words'] if w['id'] == 'FW.compute')
        w['changes'] = ''
        return T, 'words: FW.compute'
    if k == 8:
        T['limits'] = T['limits'] + '\nA line of $70 million.\n'
        return T, "limits: '$70 million'"
    if k == 9:
        T['quotes'] = T['quotes'][1:]
        return T, 'drawn: quotes.tsv does not hold every row'
    if k == 10:
        next(r for r in T['record'] if r['id'] == 'B.spend')['value'] = '$10 billion'
        return T, 'record: B.spend'
    raise IndexError


def run(T):
    out, allbad = [], []
    for name, fn in TESTS:
        n, bad = fn(T)
        out.append((name, n, bad))
        allbad += bad
    return out, allbad


def main():
    T = load()
    out, allbad = run(T)
    for name, n, bad in out:
        print(f'{name}: {n} items, {len(bad)} faults')
        for b in bad:
            print('  FAULT', b)
    caught, k = 0, 1
    while True:
        try:
            P, msg = plant(T, k)
        except IndexError:
            break
        _, b = run(P)
        if any(x.startswith(msg) for x in b):
            caught += 1
        else:
            print(f'  PLANT {k} not rejected as meant ({msg}); got {b[:2]}')
        k += 1
    print(f'planted faults: {caught} of {k - 1} rejected')
    ok = not allbad and caught == k - 1
    print('check:', 'PASS' if ok else 'FAIL')
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
