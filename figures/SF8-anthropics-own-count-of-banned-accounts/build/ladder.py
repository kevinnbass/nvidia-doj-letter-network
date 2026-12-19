#!/usr/bin/env python3
"""Test ladder for the entry SF8 (two cards). Run from anywhere:  python3 -I -B build/ladder.py <scratch folder>
Levels: 0 static checks and the manifest; 1 a rebuild byte for byte in a scratch copy; 2 every figure and derived number
recomputed from tables/series.tsv, and every bar checked to scale; 3 every quotation on the cards found again in
record/quotes.tsv; 4 planted faults, each of which must fail its own check.
Round 2: both of Lydia Hallie's quotations on card 2 found again in her post (record/posts.tsv), and no stop inside a closing
quotation mark unless the quoted sentence ends there in the full original; with --texts DIR the same stop check runs on DIR/*.txt.
Prints one line per check and a last line 'checks N failed F'; exit 0 only if F = 0."""
import csv, hashlib, os, re, shutil, subprocess, sys
from PIL import Image

ENTRY = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
ARGS = sys.argv[1:]
TEXTS = None
if '--texts' in ARGS:
    i = ARGS.index('--texts'); TEXTS = os.path.abspath(ARGS[i + 1]); del ARGS[i:i + 2]
SCR = os.path.abspath(ARGS[0])
RES = []
FORBID = ['/' + 'home/', '/' + 'mnt/', '/' + 'tmp/', 'x_' + 'payouts', 'scratch' + 'pad', 'super' + 'visor', 'the ' + 'desk', r'\bla' + r'ne\b', 'R-' + '360',
          r'[\w.+-]+@[\w-]+\.(com|org|net)']
CARDS = ['card_SF8_1_of_2.png', 'card_SF8_2_of_2.png']
NAMES = ['SF8_1_of_2', 'SF8_2_of_2']
HB, BW = 1050, 1300          # the full bar: card 1 height, card 2 length (build/build_card.py)


def ok(name, cond, detail=''):
    RES.append((name, bool(cond))); print(('PASS ' if cond else 'FAIL ') + name + (f'  [{detail}]' if detail and not cond else ''))


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def tsv(*p):
    return list(csv.DictReader(open(os.path.join(*p), encoding='utf-8'), delimiter='\t', quoting=csv.QUOTE_NONE))


def files(root):
    out = []
    for d, ds, fs in os.walk(root):
        ds[:] = [x for x in ds if x != '__pycache__']
        for f in fs:
            out.append(os.path.relpath(os.path.join(d, f), root))
    return sorted(out)


def static(root):
    bad, man = [], {}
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
        if '__pycache__' in f or f.endswith(('.pyc', '.log')):
            bad.append(f'cache or log: {f}')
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
    for n in NAMES:
        out += tsv(root, 'tables', f'elements_{n}.tsv')
    return out


def printed_value(s):
    m = re.fullmatch(r'([\d.]+)\s*(M|k| million)', s)
    return round(float(m.group(1)) * {'M': 1e6, ' million': 1e6, 'k': 1e3}[m.group(2)]) if m else None


def series_check(root):
    """Each value equals its printed figure."""
    bad = []
    for r in tsv(root, 'tables', 'series.tsv'):
        for k in ('banned', 'appeals', 'overturns'):
            if printed_value(r[k + '_as_printed']) != int(r[k]):
                bad.append(f"{r['half']} {k}: {r[k]} is not {r[k + '_as_printed']}")
    return bad


def scale_check(root):
    """Every bar to scale from its value (within 1 px), and every figure beside a bar the printed figure of its row."""
    bad = []
    S = {r['half']: r for r in tsv(root, 'tables', 'series.tsv')}
    E = {e['id']: e for e in elements(root)}
    vb = max(int(r['banned']) for r in S.values()); vo = max(int(r['overturns']) for r in S.values())
    for h, r in S.items():
        b = E.get(f'bar_banned_{h}'); o = E.get(f'bar_overturns_{h}')
        if not b or abs(int(b['h']) - HB * int(r['banned']) / vb) > 1:
            bad.append(f'bar_banned_{h} height {b and b["h"]}, to scale {HB * int(r["banned"]) / vb:.1f}')
        if not o or abs(int(o['w']) - BW * int(r['overturns']) / vo) > 1:
            bad.append(f'bar_overturns_{h} length {o and o["w"]}, to scale {BW * int(r["overturns"]) / vo:.1f}')
        if b and b['text'] != r['banned']:
            bad.append(f'bar_banned_{h} drawn for {b["text"]}')
        if E.get(f'fig_banned_{h}', {}).get('text') != r['banned_as_printed']:
            bad.append(f'fig_banned_{h} prints {E.get(f"fig_banned_{h}", {}).get("text")}')
        if E.get(f'fig_overturns_{h}', {}).get('text') != r['overturns_as_printed']:
            bad.append(f'fig_overturns_{h} prints {E.get(f"fig_overturns_{h}", {}).get("text")}')
        if E.get(f'appeals_{h}', {}).get('text') != f"of {r['appeals_as_printed']} appeals":
            bad.append(f'appeals_{h}')
        if not any(e['id'] == f'crop_banned_{h}' for e in E.values()):
            bad.append(f'crop_banned_{h} missing')
    if min(int(E[f'bar_banned_{h}']['h']) for h in S) < 20 or min(int(E[f'bar_overturns_{h}']['w']) for h in S) < 20:
        bad.append('a small bar under 20 px')
    return bad


def N(s):
    return re.sub(r'\s+', ' ', s.replace('’', "'").replace('‘', "'").replace('“', '"').replace('”', '"')).strip()


HALLIE = '2133283399297298466'
LH_IDS = ('lh_reason', 'lh_legit')


def hallie_check(root):
    """Each quotation of the Hallie rows of card 2 is a stretch of her post's text in record/posts.tsv."""
    post = [r for r in tsv(root, 'record', 'posts.tsv') if r['id'] == HALLIE]
    if len(post) != 1:
        return ['her post is not one row of record/posts.tsv']
    pt = N(post[0]['text']); bad = []; n = 0
    E2 = {e['id']: e for e in tsv(root, 'tables', 'elements_SF8_2_of_2.tsv')}
    for i in LH_IDS:
        frs = re.findall(r'“(.+?)”', E2.get(i, {}).get('text', ''))
        if not frs:
            bad.append(f'{i}: no quotation')
        for fr in frs:
            n += 1
            if N(fr) not in pt:
                bad.append(f'{i}: "{fr}" not in her post')
    return bad if n >= 3 else bad + [f'only {n} quotations']


def full_sources(root):
    pool = [N(r['quote']) for r in tsv(root, 'record', 'quotes.tsv')] + [N(r['text']) for r in tsv(root, 'record', 'posts.tsv')]
    return pool


def stop_misplaced(q, pool):
    """True if q ends in a stop inside its closing mark but the full original does not end the sentence there."""
    return q.rstrip().endswith(('.', '!', '?')) and not any(N(q.rstrip()) in p for p in pool)


def stops_check(root, texts=None):
    pool = full_sources(root); bad = []
    qs = []
    for e in elements(root):
        qs += [('card ' + e['id'], q) for q in re.findall(r'“(.+?)”', e['text'])]
    if texts:
        for f in sorted(os.listdir(texts)):
            if f.endswith('.txt'):
                qs += [(f, q) for q in re.findall(r'"([^"]+)"', open(os.path.join(texts, f), encoding='utf-8').read())]
    for w, q in qs:
        if stop_misplaced(q, pool):
            bad.append(f'{w}: ...{q[-50:]}')
    return bad, len(qs)


def run(args, cwd):
    return subprocess.run([sys.executable, '-I', '-B'] + args, cwd=cwd, capture_output=True, text=True)


def fresh(name):
    d = os.path.join(SCR, name)
    if os.path.exists(d):
        os.rename(d, d + '.old.' + str(len(os.listdir(SCR))))
    shutil.copytree(ENTRY, d, ignore=shutil.ignore_patterns('__pycache__'))
    return d


def edit(path, a, b):
    t = open(path, encoding='utf-8').read()
    if a not in t:
        raise SystemExit(f'ladder: planted fault target not found in {path}: {a}')
    open(path, 'w', encoding='utf-8').write(t.replace(a, b, 1))


def main():
    os.makedirs(SCR, exist_ok=True)
    b = static(ENTRY); ok('L0 static: manifest, forbidden strings, sizes, no cache, card shapes', not b, '; '.join(b[:4]))
    d = fresh('rebuild')
    r1 = run(['build/counts.py'], d); r2 = run(['build/build_card.py'], d)
    ok('L1 rebuild runs', r1.returncode == 0 and r2.returncode == 0, r2.stderr[-300:])
    for cd in CARDS:
        ok(f'L1 {cd} byte for byte', sha(os.path.join(d, 'cards', cd)) == sha(os.path.join(ENTRY, 'cards', cd)))
    for t in ['tables/counts.tsv'] + [f'tables/elements_{n}.tsv' for n in NAMES]:
        ok(f'L1 {t} byte for byte', sha(os.path.join(d, t)) == sha(os.path.join(ENTRY, t)))
    b = series_check(ENTRY); ok('L2 every value of series.tsv equals its printed figure', not b, '; '.join(b))
    sys.path.insert(0, os.path.join(ENTRY, 'build')); import counts as CO
    comp = [(r['measure'], r['value'], r['shown']) for r in CO.compute(CO.series(ENTRY))]
    tab = [(r['measure'], r['value'], r['shown']) for r in tsv(ENTRY, 'tables', 'counts.tsv')]
    ok(f'L2 all {len(tab)} derived numbers recomputed from series.tsv', comp == tab and len(tab) >= 15)
    T = {m: v for m, v, s in tab}
    ok('L2 the ratios the texts use: about 7.9, about 25, about 10.6 percent, about 14.6 million',
       abs(float(T['banned 2026H1 / banned 2025H2']) - 11.4 / 1.45) < 0.001 and abs(float(T['overturns 2026H1 / overturns 2025H2']) - 42 / 1.7) < 0.001
       and T['overturns as a share of appeals, 2026H1'] == '10.55' and T['banned accounts, four half-years together'] == '14640000')
    b = scale_check(ENTRY); ok('L2 every bar to scale and every figure beside it as printed', not b, '; '.join(b[:3]))
    E = {e['id']: e for e in elements(ENTRY)}
    h1 = [e for e in tsv(ENTRY, 'tables', 'elements_SF8_1_of_2.tsv') if e['id'] == 'headline'][0]['text']
    h2 = [e for e in tsv(ENTRY, 'tables', 'elements_SF8_2_of_2.tsv') if e['id'] == 'headline'][0]['text']
    ok('L2 headline 1 prints 11.4 million and 1.45 million; headline 2 stands alone: "In the first half of 2026", 42,000 and 1,700',
       '11.4 million accounts' in h1 and '1.45 million.' in h1 and '42,000 bans on appeal' in h2 and '1,700.' in h2
       and h2.startswith('In the first half of 2026 ') and 'same six months' not in h2)
    ok('L2 no sentence joins an overturn to "of the 11.4 million"', not any('of the 11.4' in e['text'] for e in E.values()))
    Q = [r['quote'] for r in tsv(ENTRY, 'record', 'quotes.tsv')]
    frags = []
    for e in E.values():
        frags += [f.rstrip(',.') for f in re.findall(r'“(.+?)”', e['text'])]
    miss = [f for f in frags if not any(N(f) in N(q) for q in Q)]
    ok(f'L3 {len(frags)} quotations on the cards found in record/quotes.tsv', frags and not miss, str(miss[:2]))
    ok('L3 control: an altered quotation is not found', not any('Some legit accounts got banned in these' in q for q in Q))
    b = hallie_check(ENTRY); ok("L3 both of Lydia Hallie's quotations on card 2 found in her post (record/posts.tsv)", not b, '; '.join(b))
    b, nq = stops_check(ENTRY, TEXTS)
    ok(f'L3 no stop inside a closing quotation mark unless the original ends the sentence there ({nq} quotations'
       + (', cards and texts)' if TEXTS else ', cards)'), not b and nq > 0, '; '.join(b[:3]))
    pool = full_sources(ENTRY)
    ok('L3 control: a misplaced stop ("Some legit accounts got caught in these.") is flagged; a true one is not',
       stop_misplaced('Some legit accounts got caught in these.', pool) and stop_misplaced('has been way too large.', pool)
       and not stop_misplaced('to request a review of our decision to ban their account.', pool))
    # 4 planted faults
    d = fresh('fault_figure'); edit(os.path.join(d, 'tables', 'series.tsv'), '\t11400000\t', '\t11500000\t')
    ok('L4 a changed figure in series.tsv is refused by the build and fails the series check', run(['build/build_card.py'], d).returncode != 0 and bool(series_check(d)))
    d = fresh('fault_derived'); edit(os.path.join(d, 'tables', 'counts.tsv'), '\t24.706\t', '\t24.900\t')
    ok('L4 a changed derived number is refused by the build', run(['build/build_card.py'], d).returncode != 0)
    d = fresh('fault_word'); edit(os.path.join(d, 'record', 'quotes.tsv'), 'Some legit accounts got caught in these', 'Some legit accounts got banned in these')
    ok('L4 a changed word in a quotation is refused by the build', run(['build/build_card.py'], d).returncode != 0)
    d = fresh('fault_hallie_post'); edit(os.path.join(d, 'record', 'posts.tsv'), 'account farms that resell access', 'account farms that sell access')
    ok("L4 a changed word in Hallie's post fails the Hallie check", bool(hallie_check(d)))
    d = fresh('fault_hallie_reason'); edit(os.path.join(d, 'record', 'quotes.tsv'), 'large-scale distillation, and cyberattacks', 'large-scale distillation and cyberattacks')
    ok("L4 a changed word in Hallie's reason row is refused by the build", run(['build/build_card.py'], d).returncode != 0)
    d = fresh('fault_stop')
    p = os.path.join(d, 'tables', 'elements_SF8_2_of_2.tsv')
    edit(p, '“Some legit accounts got caught in these”', '“Some legit accounts got caught in these.”')
    ok('L4 a stop planted inside a closing mark fails the stops check', bool(stops_check(d)[0]))
    d = fresh('fault_path')
    with open(os.path.join(d, 'README.md'), 'a', encoding='utf-8') as f:
        f.write('\nsee /' + 'home/someone/file\n')
    ok('L4 a machine path fails L0', any('forbidden' in x for x in static(d)))
    d = fresh('fault_tall'); Image.new('RGB', (3000, 3800), 'white').save(os.path.join(d, 'cards', CARDS[0]))
    ok('L4 a card too tall fails L0', any('shape' in x for x in static(d)))
    d = fresh('fault_stray'); open(os.path.join(d, 'tables', 'stray.tsv'), 'w').write('x\n')
    ok('L4 a stray file fails L0', any('manifest lists' in x for x in static(d)))
    d = fresh('fault_scale')
    p = os.path.join(d, 'tables', 'elements_SF8_1_of_2.tsv'); rows = open(p, encoding='utf-8').read().split('\n')
    for i, ln in enumerate(rows):
        if ln.startswith('bar_banned_2025H1\t'):
            c = ln.split('\t'); c[6] = str(int(c[6]) + 40); rows[i] = '\t'.join(c)
    open(p, 'w', encoding='utf-8').write('\n'.join(rows))
    ok('L4 a bar not to scale fails the scale check', bool(scale_check(d)))
    d = fresh('fault_tall_build')
    edit(os.path.join(d, 'build', 'build_card.py'), "HB = 1050;", "HB = 3050;")
    ok('L4 a panel that makes a card too tall is refused by the build', run(['build/build_card.py'], d).returncode != 0)
    f = sum(1 for _, c in RES if not c)
    print(f'checks {len(RES)} failed {f}')
    sys.exit(1 if f else 0)


if __name__ == '__main__':
    main()
