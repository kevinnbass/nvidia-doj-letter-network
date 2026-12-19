#!/usr/bin/env python3
"""Test ladder for the entry SF7 (two cards). Run from anywhere:  python3 -I build/ladder.py <scratch folder>
Levels: 0 static checks and the manifest; 1 a rebuild byte for byte in a scratch copy; 2 every number recomputed
from tables/cases.tsv; 3 every quotation on the cards found again in record/quotes.tsv; 4 planted faults, each of
which must fail its own check. Prints one line per check and a last line 'checks N failed F'; exit 0 only if F = 0."""
import csv, hashlib, os, re, shutil, subprocess, sys
from PIL import Image

ENTRY = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
SCR = os.path.abspath(sys.argv[1])
RES = []
FORBID = ['/' + 'home/', '/' + 'mnt/', '/' + 'tmp/', 'x_' + 'payouts', 'scratch' + 'pad', 'super' + 'visor', 'the ' + 'desk', r'\bla' + r'ne\b', 'R-' + '360',
          r'[\w.+-]+@[\w-]+\.(com|org|net)']
CARDS = ['card_SF7_1_of_2.png', 'card_SF7_2_of_2.png']


def ok(name, cond, detail=''):
    RES.append((name, bool(cond))); print(('PASS ' if cond else 'FAIL ') + name + (f'  [{detail}]' if detail and not cond else ''))


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def files(root):
    out = []
    for d, ds, fs in os.walk(root):
        ds[:] = [x for x in ds if x != '__pycache__']
        for f in fs:
            out.append(os.path.relpath(os.path.join(d, f), root))
    return sorted(out)


def static(root):
    """Level 0 on a folder: manifest exact, forbidden strings, sizes, shapes. Returns list of problems."""
    bad = []
    man = {}
    for ln in open(os.path.join(root, 'MANIFEST.sha256'), encoding='utf-8'):
        h, p = ln.rstrip('\n').split('  ', 1); man[p] = h
    fs = [f for f in files(root) if f != 'MANIFEST.sha256']
    if sorted(man) != fs:
        bad.append(f'manifest lists {len(man)} files, folder has {len(fs)}: {sorted(set(fs) ^ set(man))[:3]}')
    for f in fs:
        p = os.path.join(root, f)
        if f in man and sha(p) != man[f]:
            bad.append(f'sha256 differs: {f}')
        if os.path.getsize(p) > 6 * 1024 * 1024:
            bad.append(f'over 6 MB: {f}')
        if f.endswith(('.md', '.tsv', '.py', '.json', '.txt')) and f != 'build/ladder.py':
            t = open(p, encoding='utf-8', errors='replace').read()
            for pat in FORBID:
                if re.search(pat, t):
                    bad.append(f'forbidden {pat} in {f}')
    for cd in CARDS:
        im = Image.open(os.path.join(root, 'cards', cd))
        if im.width != 3000 or im.height > 1.25 * im.width:
            bad.append(f'shape {cd} {im.size}')
    return bad


def elements(root):
    out = []
    for cd in ('SF7_1_of_2', 'SF7_2_of_2'):
        out += list(csv.DictReader(open(os.path.join(root, 'tables', f'elements_{cd}.tsv'), encoding='utf-8'), delimiter='\t', quoting=csv.QUOTE_NONE))
    return out


def tie_counts(root):
    """The two tie counts: counts.tsv equals cases.tsv, and the panel draws that many tiles of each kind and prints the number."""
    bad = []
    cs = list(csv.DictReader(open(os.path.join(root, 'tables', 'cases.tsv'), encoding='utf-8'), delimiter='\t', quoting=csv.QUOTE_NONE))
    tab = {r['measure']: r['value'] for r in csv.DictReader(open(os.path.join(root, 'tables', 'counts.tsv'), encoding='utf-8'), delimiter='\t')}
    els = {e['id']: e for e in elements(root)}
    for tie, meas in (('yes', 'tied to a rival AI company, by the record'), ('no', 'no tie to a rival in the record')):
        n = sum(1 for c in cs if c['tied_to_rival'] == tie)
        tie_of = {c['case']: c['tied_to_rival'] for c in cs}
        tiles = [e for e in els.values() if e['id'].startswith('tile_C') and tie_of.get(e['id'][5:]) == tie]
        if tab.get(meas) != str(n): bad.append(f'{meas}: counts.tsv {tab.get(meas)}, cases.tsv {n}')
        if len(tiles) != n: bad.append(f'{meas}: {len(tiles)} tiles drawn, {n} rows')
        if els.get(f'group_n_{tie}', {}).get('text') != str(n): bad.append(f'{meas}: panel prints {els.get(f"group_n_{tie}", {}).get("text")}')
    return bad


def row_facts(root):
    """Steinberger's row says he is employed by OpenAI, from TechCrunch's sentence; Windsurf's row gives Kaplan's sentence."""
    bad = []
    Q = {r['key']: r for r in csv.DictReader(open(os.path.join(root, 'record', 'quotes.tsv'), encoding='utf-8'), delimiter='\t', quoting=csv.QUOTE_NONE)}
    cs = {c['case']: c for c in csv.DictReader(open(os.path.join(root, 'tables', 'cases.tsv'), encoding='utf-8'), delimiter='\t', quoting=csv.QUOTE_NONE)}
    els = {e['id']: e for e in elements(root)}
    t = els.get('tieline_C4', {}).get('text', '')
    if 'Employed by OpenAI, TechCrunch reported' not in t: bad.append('C4 row lacks its tie to OpenAI')
    if cs['C4']['tied_to_rival'] != 'yes' or 'employed by Anthropic rival OpenAI' not in Q.get(cs['C4']['tie_source'], {}).get('quote', ''):
        bad.append('C4 tie_source is not the TechCrunch sentence')
    if 'I think it would be odd for us to be selling Claude to OpenAI' not in els.get('reason_C1', {}).get('text', '') or 'TechCrunch' not in els.get('reason_C1', {}).get('text', ''):
        bad.append("C1 row lacks Kaplan's sentence as TechCrunch reported")
    if cs['C1']['tie_source'] != 'q_ws5' or cs['C1']['tied_to_rival'] != 'yes': bad.append('C1 tie_source is not WS-5')
    return bad


def run(args, cwd):
    return subprocess.run([sys.executable, '-I'] + args, cwd=cwd, capture_output=True, text=True)


def fresh(name):
    d = os.path.join(SCR, name)
    if os.path.exists(d):
        os.rename(d, d + '.old.' + str(len(os.listdir(SCR))))
    shutil.copytree(ENTRY, d, ignore=shutil.ignore_patterns('__pycache__'))
    return d


def main():
    os.makedirs(SCR, exist_ok=True)
    # 0
    b = static(ENTRY); ok('L0 static: manifest, forbidden strings, sizes, card shapes', not b, '; '.join(b[:4]))
    # 1
    d = fresh('rebuild')
    r1 = run(['build/counts.py'], d); r2 = run(['build/build_card.py'], d)
    ok('L1 rebuild runs', r1.returncode == 0 and r2.returncode == 0, r2.stderr[-300:])
    for cd in CARDS:
        ok(f'L1 {cd} byte for byte', sha(os.path.join(d, 'cards', cd)) == sha(os.path.join(ENTRY, 'cards', cd)))
    ok('L1 counts.tsv byte for byte', sha(os.path.join(d, 'tables', 'counts.tsv')) == sha(os.path.join(ENTRY, 'tables', 'counts.tsv')))
    # 2
    sys.path.insert(0, os.path.join(ENTRY, 'build')); import counts as CO
    comp = {r['measure']: str(r['value']) for r in CO.compute(CO.cases(ENTRY))}
    tab = {r['measure']: r['value'] for r in csv.DictReader(open(os.path.join(ENTRY, 'tables', 'counts.tsv'), encoding='utf-8'), delimiter='\t')}
    ok('L2 every count recomputed from cases.tsv', comp == tab)
    els = []
    for cd in ('SF7_1_of_2', 'SF7_2_of_2'):
        els += list(csv.DictReader(open(os.path.join(ENTRY, 'tables', f'elements_{cd}.tsv'), encoding='utf-8'), delimiter='\t', quoting=csv.QUOTE_NONE))
    cnt = [e for e in els if e['source'].startswith("('counts.tsv'") and not e['source'].endswith("'measure')")]  # 'measure': a label naming the measure
    good = all(any(v in e['text'] for v in tab.values()) or any(w in e['text'] for w in ('six', 'seven', 'Three')) for e in cnt)
    ok('L2 every count element prints a value of counts.tsv', good and len(cnt) >= 6)
    hl = [e for e in els if e['id'] == 'headline'][0]['text']
    ok('L2 headline six = rows counted', tab['cases counted in the headline'] == '6' and 'six companies and people' in hl)
    ok('L2 headline "Three of them" = headline rows with no tie', tab['headline: no tie to a rival'] == '3' and 'Three of them had no tie' in hl)
    b = tie_counts(ENTRY); ok('L2 the two tie counts (4 tied, 3 not) match cases.tsv and the tiles drawn', not b and tab['tied to a rival AI company, by the record'] == '4', '; '.join(b))
    b = row_facts(ENTRY); ok("L2 row facts: Steinberger employed by OpenAI (OC-7); Windsurf, Kaplan's sentence (WS-5)", not b, '; '.join(b))
    # 3
    Q = [r['quote'] for r in csv.DictReader(open(os.path.join(ENTRY, 'record', 'quotes.tsv'), encoding='utf-8'), delimiter='\t', quoting=csv.QUOTE_NONE)]
    frags = []
    for e in els:
        frags += [f.rstrip(',.') for f in re.findall(r'“(.+?)”', e['text'])]
    miss = [f for f in frags if not any(f in q for q in Q)]
    ok(f'L3 {len(frags)} quotations on the cards found in record/quotes.tsv', frags and not miss, str(miss[:2]))
    ok('L3 control: an altered quotation is not found', not any('accusing me of hacking' in q for q in Q))
    # 4 planted faults
    d = fresh('fault_word')
    p = os.path.join(d, 'tables', 'cases.tsv'); t = open(p, encoding='utf-8').read().replace('accusing me of distillation', 'accusing me of hacking')
    open(p, 'w', encoding='utf-8').write(t)
    ok('L4 a changed word in a quotation is refused', run(['build/build_card.py'], d).returncode != 0)
    d = fresh('fault_count')
    p = os.path.join(d, 'tables', 'counts.tsv'); t = open(p, encoding='utf-8').read().replace('cases counted in the headline\t6', 'cases counted in the headline\t7')
    open(p, 'w', encoding='utf-8').write(t)
    ok('L4 a changed count is refused', run(['build/build_card.py'], d).returncode != 0)
    d = fresh('fault_tie')
    p = os.path.join(d, 'tables', 'cases.tsv'); t = open(p, encoding='utf-8').read().replace('\tEmployed by OpenAI, TechCrunch reported', '\t')
    open(p, 'w', encoding='utf-8').write(t)
    run(['build/build_card.py'], d)
    ok("L4 Steinberger's tie removed fails the row-fact check", bool(row_facts(d)))
    d = fresh('fault_tile')
    p = os.path.join(d, 'tables', 'counts.tsv'); t = open(p, encoding='utf-8').read().replace('tied to a rival AI company, by the record\t4', 'tied to a rival AI company, by the record\t5')
    open(p, 'w', encoding='utf-8').write(t)
    ok('L4 a tile count changed is refused by the build and fails the tie-count check', run(['build/build_card.py'], d).returncode != 0 and bool(tie_counts(d)))
    d = fresh('fault_path')
    with open(os.path.join(d, 'README.md'), 'a', encoding='utf-8') as f:
        f.write('\nsee /' + 'home/someone/file\n')
    ok('L4 a machine path fails L0', any('forbidden' in x for x in static(d)))
    d = fresh('fault_tall')
    Image.new('RGB', (3000, 3800), 'white').save(os.path.join(d, 'cards', CARDS[1]))
    ok('L4 a card too tall fails L0', any('shape' in x for x in static(d)))
    d = fresh('fault_stray')
    open(os.path.join(d, 'tables', 'stray.tsv'), 'w').write('x\n')
    ok('L4 a stray file fails L0', any('manifest lists' in x for x in static(d)))
    d = fresh('fault_tall_build')
    p = os.path.join(d, 'tables', 'cases.tsv'); t = open(p, encoding='utf-8').read().replace('Back: not stated', 'Back: not stated ' + 'x ' * 400)
    open(p, 'w', encoding='utf-8').write(t)
    ok('L4 a row that makes a card too tall is refused by the build', run(['build/build_card.py'], d).returncode != 0)
    f = sum(1 for _, c in RES if not c)
    print(f'checks {len(RES)} failed {f}')
    sys.exit(1 if f else 0)


if __name__ == '__main__':
    main()
