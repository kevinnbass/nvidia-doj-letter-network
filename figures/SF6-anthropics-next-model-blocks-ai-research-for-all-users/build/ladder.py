#!/usr/bin/env python3
"""The test ladder of entry SF6. Run from anywhere:
    python3 -I build/ladder.py --scratch DIR [--pages DIR2]
DIR: a folder outside the entry (the rebuild and the planted faults are made there).
DIR2 (optional): a folder holding saved copies of the page; the copy whose sha256 equals record/originals.tsv is read and every
sentence of tables/quotes.tsv must be found in it.
Levels, in order:
  0 static: required files; MANIFEST.sha256 matches and lists every file; no path of a machine and no internal word in any text file;
    no file over 6 MB; no pronoun for a named person and neither "audited" nor "verified" in the prose; no superlative on the card;
    card 3000 px wide and card and views at most 1.25 times as tall as wide.
  1 rebuild: build/build_card.py in an empty folder from tables, crops and fonts alone makes card, views and elements byte for byte.
  2 numbers: the five areas split again from sentence Q1; the count on the card; the areas on the card; every count of counts.tsv recomputed.
  3 quotes: every sentence of quotes.tsv equal to its record row with the page's sha256; words on the card inside the sentence; every
    quoted string the card prints equal to its row; every quotation in README.md and LIMITS.md inside a record sentence; each crop cut from
    the same saved page and marking the words typed above it; the two X posts' records hold the words cited.
  4 planted faults, each must make its own check fail.
Prints one line per check and "ladder: PASS (n checks)" or "ladder: FAIL (n of m)"; exit 0 only on PASS."""
import csv, hashlib, json, os, re, shutil, subprocess, sys

sys.dont_write_bytecode = True
E = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
sys.path.insert(0, os.path.join(E, 'build'))
import textfind  # noqa: E402

PROSE = ['README.md', 'LIMITS.md', 'REPRODUCE.md', 'CHECKS.md']
MADE = ['cards/card_SF6.png', 'views/card_SF6_430.png', 'views/card_SF6_390.png', 'tables/elements.tsv']
IN_TABLES = ['quotes.tsv', 'areas.tsv', 'counts.tsv']
CROPS = ['d18_block_work', 'd18_all_users', 'd18_internal_models']
REQUIRED = MADE + PROSE + ['MANIFEST.sha256', 'build/build_card.py', 'build/ladder.py', 'build/textfind.py', 'build/crops.py',
                           'build/fonts/inter.woff2', 'build/fonts/newsreader.woff2', 'record/originals.tsv',
                           'record/x_post_2134118897267728668.tsv', 'record/x_post_2134151355094782252.tsv'] \
    + [f'tables/{t}' for t in IN_TABLES] + [f'crops/{c}.{x}' for c in CROPS for x in ('png', 'json')]
TEXT_EXT = ('.md', '.tsv', '.json', '.py', '.txt', '.html', '.xml')
MACHINE = re.compile('(' + '|'.join('/' + w + '/' for w in ('ho' + 'me', 'mn' + 't', 'tm' + 'p', 'stag' + 'ing', 'vau' + 'lt')) + ')')
INTERNAL = re.compile(r'(x_pay' + r'outs|scratch' + r'pad|super' + r'visor|the de' + r'sk|\bla' + r'ne\b|\bR-\d{3}\b|[\w.]+@[\w-]+\.\w+)', re.I)
PRONOUN = re.compile(r'\b(he|she|his|her|him|hers|himself|herself)\b', re.I)
REFUSED = re.compile(r'\b(audited|verified)\b', re.I)
SUPER = re.compile(r'\b(worst|best|most|greatest|unprecedented|strongest|largest)\b', re.I)
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()


def rd(p):
    return list(csv.DictReader(open(p, encoding='utf-8'), delimiter='\t', quoting=csv.QUOTE_NONE))


def png_size(p):
    with open(p, 'rb') as f:
        h = f.read(24)
    return int.from_bytes(h[16:20], 'big'), int.from_bytes(h[20:24], 'big')


def level0(R):
    res = []
    missing = [f for f in REQUIRED if not os.path.exists(os.path.join(R, f))]
    res.append(('0 required files present', not missing, missing))
    man = os.path.join(R, 'MANIFEST.sha256')
    bad, listed = [], set()
    for line in open(man, encoding='utf-8'):
        h, rel = line.rstrip('\n').split('  ', 1); listed.add(rel)
        p = os.path.join(R, rel)
        if not os.path.exists(p) or sha(p) != h:
            bad.append(rel)
    extra, paths, internal, big = [], [], [], []
    for d, _, fs in os.walk(R):
        for f in fs:
            p = os.path.join(d, f); rel = os.path.relpath(p, R)
            if rel != 'MANIFEST.sha256' and rel not in listed:
                extra.append(rel)
            if os.path.getsize(p) > 6 * 1024 * 1024:
                big.append(rel)
            if f.endswith(TEXT_EXT):
                t = open(p, encoding='utf-8', errors='replace').read()
                if MACHINE.search(t):
                    paths.append(rel)
                if rel != 'build/ladder.py':
                    internal += [f'{rel}: {m}' for m in INTERNAL.findall(t)]
    res.append(('0 MANIFEST.sha256 matches every file, and lists every file', not bad and not extra, bad + extra))
    res.append(('0 no path of a machine in any text file', not paths, paths))
    res.append(('0 no internal word, request number or e-mail address in any text file', not internal, internal[:5]))
    res.append(('0 no file over 6 MB', not big, big))
    pr, rf = [], []
    for f in PROSE:
        t = open(os.path.join(R, f), encoding='utf-8').read()
        pr += [f'{f}: {m}' for m in PRONOUN.findall(t)]
        rf += [f'{f}: {m}' for m in REFUSED.findall(t)]
    res.append(('0 no pronoun for a named person in the prose', not pr, pr))
    res.append(('0 neither "audited" nor "verified" in the prose', not rf, rf))
    el = ' '.join(r['text'] for r in rd(os.path.join(R, 'tables', 'elements.tsv')))
    sp = SUPER.findall(el)
    res.append(('0 no superlative on the card', not sp, sp))
    shapes = []
    for f in MADE[:3]:
        w, h = png_size(os.path.join(R, f))
        if h > 1.25 * w + 1:
            shapes.append(f'{f} {w}x{h}')
    res.append(('0 card and views at most 1.25 times as tall as wide', not shapes, shapes))
    w, _ = png_size(os.path.join(R, MADE[0]))
    res.append(('0 card is 3000 px wide', w == 3000, w))
    return res


def level1(R, scratch):
    S = os.path.join(scratch, 'rebuild')
    if os.path.exists(S):
        shutil.move(S, S + f'.old{len(os.listdir(scratch))}')
    os.makedirs(os.path.join(S, 'tables'))
    shutil.copytree(os.path.join(R, 'build'), os.path.join(S, 'build'), ignore=shutil.ignore_patterns('__pycache__'))
    shutil.copytree(os.path.join(R, 'crops'), os.path.join(S, 'crops'))
    for t in IN_TABLES:
        shutil.copy2(os.path.join(R, 'tables', t), os.path.join(S, 'tables', t))
    p = subprocess.run([sys.executable, '-I', 'build/build_card.py'], cwd=S, capture_output=True, text=True)
    res = [('1 the build runs in an empty folder', p.returncode == 0, (p.stdout + p.stderr)[-300:])]
    diff = [f for f in MADE if not os.path.exists(os.path.join(S, f)) or sha(os.path.join(S, f)) != sha(os.path.join(R, f))]
    res.append(("1 card, views and elements byte for byte the entry's", not diff, diff))
    return res


def level2(R):
    res = []
    q = {r['qid']: r for r in rd(os.path.join(R, 'tables', 'quotes.tsv'))}
    el = {r['id']: r['text'] for r in rd(os.path.join(R, 'tables', 'elements.tsv'))}
    cn = {r['measure']: r['value'] for r in rd(os.path.join(R, 'tables', 'counts.tsv'))}
    m = re.search(r'block work on (.+?), at all model sizes', q['Q1']['full_sentence'])
    areas = [a.strip() for a in re.split(r',\s*(?:and\s+)?', m.group(1))] if m else []
    tab = [r['area_as_the_page_lists_it'] for r in rd(os.path.join(R, 'tables', 'areas.tsv'))]
    res.append(('2 the areas split again from Q1 equal areas.tsv', areas == tab, areas))
    res.append(('2 counts.tsv: areas recomputed', cn['areas of LLM work the next Opus model blocks'] == str(len(areas)), len(areas)))
    res.append(('2 the count on the card is the recomputed count', el.get('count') == str(len(areas)), el.get('count')))
    res.append(('2 each area on the card is its row', [el.get(f'area{i}') for i in range(1, len(tab) + 1)] == tab and f'area{len(tab) + 1}' not in el, ''))
    printed = [k for k, r in q.items() if any(s and '“' + s + '”' in el.values() for s in (r['on_card'], r['marked']))]
    want = int(cn['sentences of the page quoted on the card, whole or by their marked words'])
    res.append(('2 counts.tsv: sentences quoted on the card recomputed from the card', len(printed) == want, sorted(printed)))
    crops = [r for r in q.values() if r['crop']]
    res.append(('2 counts.tsv: crops recomputed', len(crops) == int(cn['crops of the page on the card']) == sum(1 for k in el if re.fullmatch(r'crop\d', k)), len(crops)))
    return res


def strip_stop(s):
    return s[:-1] if s[-1:] in '.,' else s


def level3(R, pages=None):
    res = []
    q = {r['qid']: r for r in rd(os.path.join(R, 'tables', 'quotes.tsv'))}
    org = rd(os.path.join(R, 'record', 'originals.tsv'))[0]
    el = {r['id']: r['text'] for r in rd(os.path.join(R, 'tables', 'elements.tsv'))}
    recs = {}
    bad = []
    for k, r in q.items():
        p = os.path.join(R, 'record', f'quote_2026-12-18_{k}.tsv')
        rec = rd(p)[0] if os.path.exists(p) else {}
        recs[k] = rec.get('sentence', '')
        if rec.get('sentence') != r['full_sentence'] or rec.get('saved_page_sha256') != org['sha256'] or r['saved_sha256'] != org['sha256'] \
                or rec.get('address') != org['address']:
            bad.append(k)
    res.append(('3 every sentence of quotes.tsv equals its record row, with the saved page sha256', not bad, bad))
    inside = [k for k, r in q.items() if (r['on_card'] and r['on_card'] not in r['full_sentence']) or (r['marked'] and r['marked'] not in r['on_card'])]
    res.append(('3 words on the card and marked words inside their sentence', not inside, inside))
    exp = {'train': '“' + q['Q17']['on_card'] + '”', 'legit': '“' + q['Q3']['on_card'] + '”', 'right_q': '“' + q['Q5']['on_card'] + '”',
           'quote1': '“' + q['Q1']['marked'] + '”', 'quote2': '“' + q['Q2']['marked'] + '”', 'quote3': '“' + q['Q4']['marked'] + '”'}
    diff = [k for k, v in exp.items() if el.get(k) != v]
    res.append(('3 every quoted sentence the card prints equals its row', not diff, diff))
    small = [('right_big', 'do not have these limits', 'Q4'), ('count_label', 'at all model sizes', 'Q1'), ('count_label', 'all users by default', 'Q2'),
             ('headline', 'Our internal research models do not have these limits', 'Q4'), ('headline', 'all users by default', 'Q2'),
             ('headline', 'block research on', 'Q19'), ('headline', 'pretraining', 'Q19'), ('headline', 'next Opus model', 'Q1'),
             ('flow_to', 'an earlier Claude model', 'Q7'), ('flow_from', 'Blocked work', 'Q7')]
    miss = [f'{e}:{w}' for e, w, k in small if w not in el.get(e, '') or w not in q[k]['full_sentence']]
    res.append(('3 the short quotations and the headline\'s words are in their sentences', not miss, miss))
    alls = ' '.join(textfind.norm(s) for s in recs.values())
    qs = []
    for f in ('README.md', 'LIMITS.md'):
        for line in open(os.path.join(R, f), encoding='utf-8'):
            qs += [x for x in re.findall(r'"([^"]+)"', line) if len(x) >= 12]
    fixed = {"Anthropic's next Opus model will block research on LLM pretraining for all users by default. The same page: “Our internal research models do not have these limits.”",
             'Expanding our safeguards on AI research,', 'Blocked work → an earlier Claude model', 'falls back to'}
    heads = {'What about our own work?', 'What we’re doing'}   # section names: found in the saved page under --pages
    fixed |= heads
    missq = [x for x in qs if x not in fixed and all(textfind.norm(p) not in alls for p in (x, strip_stop(x), *[s for s in x.split(', ...') if s]))]
    res.append(('3 every quotation in README.md and LIMITS.md is in a record sentence', bool(qs) and not missq, missq))
    hl = [x for x in qs if x in fixed and x.startswith("Anthropic's next")]
    res.append(('3 the headline quoted in README.md is the card\'s', all(x == el['headline'] for x in hl) and bool(hl), ''))
    for c, k in zip(CROPS, ('Q1', 'Q2', 'Q4')):
        j = json.load(open(os.path.join(R, 'crops', c + '.json'), encoding='utf-8'))
        ok = j['source_sha256'] == org['sha256'] and textfind.norm(q[k]['marked']) in textfind.norm(j['marked']) and q[k]['crop'] == f'crops/{c}.png' \
            and textfind.norm(j['marked']) in textfind.norm(q[k]['full_sentence'])
        res.append((f'3 crop {c}: cut from the same saved page, marks the words typed above it', ok, j['source_sha256'][:12]))
    mu = rd(os.path.join(R, 'record', 'x_post_2134151355094782252.tsv'))[0]
    t = textfind.norm(json.loads(mu['text_as_returned_json']))
    res.append(("3 Musk's post record: reply to McCandlish's post, holds the words cited", 'the blast radius of these "safeguards" has been way too large' in t
                and mu['in_reply_to_id'] == '2134118897267728668' and mu['author_handle'] == 'elonmusk', mu['address']))
    mc = rd(os.path.join(R, 'record', 'x_post_2134118897267728668.tsv'))[0]
    t = textfind.norm(json.loads(mc['text_as_returned_json']))
    res.append(("3 McCandlish's post record holds its own wording", "Our own research models don't have these limits." in t and mc['author_handle'] == 'Sam_McCandlish', mc['address']))
    if pages:
        have = {}
        for d, _, fs in os.walk(pages):
            for f in fs:
                if f.endswith(('.html', '.htm')):
                    have[sha(os.path.join(d, f))] = os.path.join(d, f)
        p = have.get(org['sha256'])
        res.append(('3 --pages: the saved page with the recorded sha256 is there', bool(p), org['sha256'][:12]))
        if p:
            nf = [k for k, r in q.items() if not textfind.found(p, r['full_sentence'])]
            res.append(('3 --pages: every sentence of quotes.tsv found in the saved page', not nf, nf))
            nh = [h for h in heads if not textfind.found(p, h)]
            res.append(('3 --pages: the section names README.md quotes are on the page', not nh, nh))
            ctl = textfind.found(p, 'Our internal research models do have these limits, for reasons I explain below.')
            res.append(('3 --pages control: a one-word change is not found', not ctl, ctl))
    return res


def fails(res):
    return [r for r in res if not r[1]]


def level4(R, scratch):
    res = []

    def plant(name, edit, level, expect):
        P = os.path.join(scratch, 'plant_' + re.sub(r'\W+', '_', name))
        if os.path.exists(P):
            shutil.move(P, P + f'.old{len(os.listdir(scratch))}')
        shutil.copytree(R, P, ignore=shutil.ignore_patterns('__pycache__'))
        edit(P)
        hit = [r[0] for r in fails(level(P))]
        res.append((f'4 planted: {name} -> "{expect}" fails', any(expect in h for h in hit), hit[:3]))

    def sub(rel, a, b):
        def f(P):
            p = os.path.join(P, rel); t = open(p, encoding='utf-8').read()
            assert a in t, (rel, a)
            open(p, 'w', encoding='utf-8').write(t.replace(a, b, 1))
        return f
    plant('changed word in a quotation (quotes.tsv)', sub('tables/quotes.tsv', 'Our internal research models do not have', 'Our internal research models do have'), level3, 'equals its record row')
    plant('changed word in a record row', sub('record/quote_2026-12-18_Q2.tsv', 'apply to all users', 'apply to some users'), level3, 'equals its record row')
    plant('changed word on the card', sub('tables/elements.tsv', 'some legitimate research will be blocked', 'some research will be blocked'), level3, 'card prints equals its row')
    plant('changed count (counts.tsv)', sub('tables/counts.tsv', 'blocks\t5\t', 'blocks\t6\t'), level2, 'areas recomputed')
    plant('changed count (the card)', sub('tables/elements.tsv', 'count\ttext\t5\t', 'count\ttext\t6\t'), level2, 'count on the card')
    plant('a quotation in LIMITS.md not on the page', sub('LIMITS.md', 'they stop us from serving use cases', 'they stop us from serving all use cases'), level3, 'README.md and LIMITS.md')
    plant('a path of a machine in README.md', lambda P: open(os.path.join(P, 'README.md'), 'a', encoding='utf-8').write('\n/' + 'ho' + 'me/someone/x\n'), level0, 'no path of a machine')
    plant('an internal word in README.md', lambda P: open(os.path.join(P, 'README.md'), 'a', encoding='utf-8').write('\nsee the super' + 'visor\n'), level0, 'no internal word')
    plant('"most" put on the card', sub('tables/elements.tsv', 'THE MODELS YOU CAN USE', 'THE MOST MODELS YOU CAN USE'), level0, 'no superlative')

    def tall(P):
        from PIL import Image
        p = os.path.join(P, MADE[0]); im = Image.open(p)
        Image.new('RGB', (im.width, round(im.width * 1.3)), 'white').save(p)
    plant('a card made too tall', tall, level0, 'at most 1.25')
    plant('a stray file not in the MANIFEST', lambda P: open(os.path.join(P, 'tables', 'stray.tsv'), 'w').write('x\n'), level0, 'MANIFEST.sha256 matches')
    plant('a crop swapped for another', lambda P: shutil.copy2(os.path.join(P, 'crops', 'd18_all_users.json'), os.path.join(P, 'crops', 'd18_internal_models.json')), level3, 'crop d18_internal_models')
    return res


def main():
    a = sys.argv[1:]
    if '--scratch' not in a:
        raise SystemExit(__doc__)
    scratch = os.path.abspath(a[a.index('--scratch') + 1])
    if scratch == E or scratch.startswith(E + os.sep):
        raise SystemExit('the scratch folder must be outside the entry')
    pages = a[a.index('--pages') + 1] if '--pages' in a else None
    os.makedirs(scratch, exist_ok=True)
    res = level0(E) + level1(E, scratch) + level2(E) + level3(E, pages) + level4(E, scratch)
    for name, ok, detail in res:
        print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else f'  {detail}'))
    f = fails(res)
    print(f'ladder: PASS ({len(res)} checks)' if not f else f'ladder: FAIL ({len(f)} of {len(res)})')
    sys.exit(0 if not f else 1)


if __name__ == '__main__':
    main()
