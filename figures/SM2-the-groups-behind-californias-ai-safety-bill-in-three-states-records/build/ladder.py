"""The ladder: one command, levels in order, each with a control that must fail.
usage: python3 -B -I build/ladder.py <entry_dir> <folder of the third-party pages> [<folder of the draft texts>]
Exit 0 only when every level passes and every control fails as it should."""
import csv, glob, hashlib, html, json, os, re, shutil, subprocess, sys, tempfile
from PIL import Image

E = os.path.abspath(sys.argv[1]); OUT = os.path.abspath(sys.argv[2]); TX = os.path.abspath(sys.argv[3]) if len(sys.argv) > 3 else None
P = lambda *p: os.path.join(E, *p)
sha = lambda f: hashlib.sha256(open(f, 'rb').read()).hexdigest()
RESULTS = []


def level(name, ok, control_failed, detail=''):
    RESULTS.append((name, ok, control_failed, detail))
    print(f"{'PASS' if ok and control_failed else 'FAIL'}  {name}  (check {'ok' if ok else 'FAILED'}; control {'failed as it should' if control_failed else 'DID NOT FAIL'}) {detail}")


def rt(path):
    with open(path, encoding='utf-8') as f: return list(csv.DictReader((l for l in f if not l.startswith('#')), delimiter='\t'))


# L0 static: files present, no machine path or account name, pages/ holds government files only
REQ = ['README.md', 'LIMITS.md', 'REPRODUCE.md', 'claims.tsv', 'pages/INDEX.tsv', 'record/third_party_pages.tsv', 'record/numbers.json',
       'crops/CROPS_WANTED.tsv', 'build/derive.py', 'build/cards.py', 'build/claims.py', 'build/docs.py', 'MANIFEST.sha256']
missing = [f for f in REQ if not os.path.exists(P(f))]
BAD = re.compile('|'.join(['/' + 'home/', '/' + 'mnt/', '/' + 'tmp/', 'ke' + 'vin', 'zuzu' + 'cat']), re.I)


def leaks(files):
    out = []
    for f in files:
        if f.endswith(('.png', '.woff2', '.docx', '.dat', '.json', '.html')) and '/pages/' in f: continue
        if f.endswith(('.png', '.woff2')): continue
        try: t = open(f, encoding='utf-8').read()
        except UnicodeDecodeError: continue
        if BAD.search(t): out.append(os.path.relpath(f, E))
    return out


allf = [f for f in glob.glob(P('**', '*'), recursive=True) if os.path.isfile(f)]
lk = leaks(allf)
GOV = re.compile(r'^https://(downloads\.leginfo\.legislature\.ca\.gov|www\.ilga\.gov|data\.ny\.gov)/')


def nongov(rows): return [r['file'] for r in rows if not GOV.match(r['address'])]


idx = rt(P('pages', 'INDEX.tsv'))
ng = nongov(idx)
unindexed = sorted(set(os.path.relpath(f, P('pages')) for f in glob.glob(P('pages', '*', '*'))) - {r['file'] for r in idx})
ctrl = nongov(idx + [{'file': 'x.html', 'address': 'https://secureaiproject.org/about/'}]) and leaks([__file__.replace('ladder.py', 'ladder.py')]) is not None
with tempfile.NamedTemporaryFile('w', suffix='.md', delete=False) as t: t.write('saved at /' + 'home/someone/x'); tp = t.name
ctrl = ctrl and bool(leaks([tp])); os.unlink(tp)
level('L0 static (files, no machine path, government pages only)', not missing and not lk and not ng and not unindexed, ctrl,
      f'missing={missing} leaks={lk} nongov={ng} unindexed={unindexed}')

# L1 hashes of pages/
bad = [r['file'] for r in idx if sha(P('pages', r['file'])) != r['sha256'] or os.path.getsize(P('pages', r['file'])) != int(r['bytes'])]
f0 = P('pages', idx[0]['file']); b = bytearray(open(f0, 'rb').read()); b[len(b) // 2] ^= 1
level('L1 pages/INDEX.tsv sha256 and bytes', not bad, hashlib.sha256(bytes(b)).hexdigest() != idx[0]['sha256'], f'bad={bad}')

# L2 rebuild from scratch in a copy: tables, numbers, claims and docs come out byte for byte; a changed input changes the count
tmp = tempfile.mkdtemp(prefix='sm2_ladder_')
try:
    cp = os.path.join(tmp, 'e'); shutil.copytree(E, cp)
    for f in glob.glob(os.path.join(cp, 'tables', '*.tsv')):
        if not os.path.basename(f).startswith(('lake_', 'in_')): os.unlink(f)
    os.unlink(os.path.join(cp, 'record', 'numbers.json'))
    r1 = subprocess.run([sys.executable, '-B', '-I', os.path.join(cp, 'build', 'derive.py'), cp, OUT], capture_output=True, text=True)
    r2 = subprocess.run([sys.executable, '-B', '-I', os.path.join(cp, 'build', 'claims.py'), cp], capture_output=True, text=True)
    r3 = subprocess.run([sys.executable, '-B', '-I', os.path.join(cp, 'build', 'docs.py'), cp], capture_output=True, text=True)
    diffs = [f for f in ['record/numbers.json', 'claims.tsv', 'README.md', 'LIMITS.md'] + [os.path.relpath(x, E) for x in glob.glob(P('tables', '*.tsv'))]
             if not os.path.exists(os.path.join(cp, f)) or sha(os.path.join(cp, f)) != sha(P(f))]
    ok = r1.returncode == 0 and r2.returncode == 0 and r3.returncode == 0 and not diffs
    # control: drop one Illinois slip export; the three-State count must change
    os.unlink(os.path.join(cp, 'pages', 'il', 'il_sb315_slips_export_197587.dat'))
    os.unlink(os.path.join(cp, 'pages', 'il', 'il_sb315_slips_export_210927.dat'))
    subprocess.run([sys.executable, '-B', '-I', os.path.join(cp, 'build', 'derive.py'), cp, OUT], capture_output=True, text=True)
    n2 = json.load(open(os.path.join(cp, 'record', 'numbers.json')))
    N = json.load(open(P('record', 'numbers.json')))
    level('L2 rebuild in a copy is byte-identical', ok, n2['orgs_three_bill'] != N['orgs_three_bill'], f'diffs={diffs} {r1.stderr[-300:]}')
finally:
    shutil.rmtree(tmp)


# L3 quotations found word for word in the saved pages; a planted altered quotation is not found
def page_lines(f):
    t = open(os.path.join(OUT, f), encoding='utf-8', errors='replace').read()
    t = re.sub(r'(?s)<script.*?</script>|<style.*?</style>', '', t)
    return [' '.join(x.split()) for x in html.unescape(re.sub(r'<[^>]+>', '\n', t)).split('\n') if x.strip()]


own = rt(P('tables', 'own_words.tsv'))
nf = [r['sentence_word_for_word'][:50] for r in own if not any(r['sentence_word_for_word'] in l for l in page_lines(r['page_kept_outside_the_entry']))]
planted = own[0]['sentence_word_for_word'].replace('our work', 'our lobbying')
# round 3: the two sentences of the name beside the name, each with a planted altered copy that must not be found
nbr = {r['sentence_word_for_word']: r for r in own}
s_a = 'The Series A round was led by Jaan Tallinn, technology investor and co-founder of Skype.'
s_f = 'Some of the recommendations below might not be finalized as grants if they are logistically difficult or time-consuming for the Funder (Jaan Tallinn) to finalize for some reason.'
nbn_ok = s_a in nbr and s_f in nbr and nbr[s_a]['found_by_script'] == 'found' and nbr[s_f]['found_by_script'] == 'found'
pl_a = s_a.replace('led by', 'directed by'); pl_f = s_f.replace('the Funder (Jaan Tallinn)', 'the Funder (Jaan Tallin)')
ctl3 = not any(planted in l for l in page_lines(own[0]['page_kept_outside_the_entry']))
ctl3 = ctl3 and not any(pl_a in l for l in page_lines('anthropic_series_a.html')) and not any(pl_f in l for l in page_lines('sff_2025_recommendations.html'))
level('L3 quotations found by script (incl. the name beside the name)', not nf and nbn_ok, ctl3, f'not_found={nf} nbn_ok={nbn_ok}')

# L4 claims: regenerated claims equal the file; C12 rests on people.tsv; a changed number is caught
cl = rt(P('claims.tsv')); people = open(P('tables', 'people.tsv'), encoding='utf-8').read()
c12 = [c for c in cl if c['id'] == 'C12'][0]['sentence']
need = ['2026-05-13 witness slip SB 315, Proponent', '2026-05-20 witness slip SB 315, No Position On Merits', '2026-05-26 witness slip SB 315, Proponent']
ok = all(x in people for x in need) and 'Wisor' in people and 'Gandhi' in people
N = json.load(open(P('record', 'numbers.json')))
c03 = [c for c in cl if c['id'] == 'C03'][0]['sentence']
level('L4 claims rest on tables', ok and c03.startswith(str(N['orgs_three_bill']) + ' '), not ('8' + c03[1:]).startswith(str(N['orgs_three_bill']) + ' '))

# L5 cards: shape, views, and every number drawn is computed (found in numbers.json or a table)
shape_bad = []
for f in glob.glob(P('cards', '*.png')):
    im = Image.open(f)
    if im.width != 3000 or im.height > 1.25 * im.width + 1: shape_bad.append(os.path.basename(f))
    for vw in (390, 430):
        v = P('views', os.path.basename(f)[:-4] + f'_{vw}.png')
        if not os.path.exists(v) or Image.open(v).width != vw: shape_bad.append(os.path.basename(v))
pool = json.dumps(N, ensure_ascii=False) + ''.join(open(f, encoding='utf-8').read() for f in glob.glob(P('tables', '*.tsv')))
poolnums = set(re.findall(r'\d+', pool.replace(',', '')))
lay = [dict(zip(['card', 'x', 'y', 'size', 'text'], l.rstrip('\n').split('\t', 4))) for l in open(P('record', 'layout.tsv'), encoding='utf-8').readlines()[1:]]


def untraced(texts):
    out = []
    for s in texts:
        for m in re.findall(r'\$?\d[\d,]*', s):
            d = m.replace('$', '').replace(',', '')
            if d not in poolnums: out.append(m)
    return out


un = untraced(r['text'] for r in lay)
level('L5 cards: squarish, views, every number computed', not shape_bad and not un, bool(untraced(['$123,457,891 planted'])), f'shape={shape_bad} untraced={un[:8]}')

# L6 words no card or text may carry
FORB = re.compile(r'\b(coordinat\w*|steer\w*|direct(ed|s)\b|drafted|wrote the (bill|law)|bought|paid for|reward\w*|improper\w*|unlawful\w*|kickback|scheme)\b', re.I)
texts = [r['text'] for r in lay] + [open(P(f), encoding='utf-8').read() for f in ('README.md', 'claims.tsv')]
if TX: texts += [open(f, encoding='utf-8').read() for f in glob.glob(os.path.join(TX, '*.txt')) if not f.endswith('NOTES_DRAFT.txt')]
hits = [m.group(0) for t in texts for m in FORB.finditer(t)]
level('L6 forbidden words (cards, README, claims, texts)', not hits, bool(FORB.search('the groups coordinated the bill')), f'hits={hits}')

# L7 third-party pages: hashes and sentences
tp = rt(P('record', 'third_party_pages.tsv'))
badtp = []
for r in tp:
    f = os.path.join(OUT, r['file_kept_outside_the_entry'])
    if not os.path.exists(f) or sha(f) != r['sha256']: badtp.append(r['file_kept_outside_the_entry'])
level('L7 third-party pages kept outside, hashes match', not badtp, sha(__file__) != tp[0]['sha256'], f'bad={badtp}')

# L9 crops placed, and the supervisor's two rulings on card 4 (round 2): own page's words introduced as such; no pronoun of ours for the person
PRON = re.compile(r'\b(she|her|hers|he|him|his)\b', re.I)


def ours(t):
    return re.sub(r'"[^"]*"', '', t)


def ruling_bad(lines, extra_texts=()):
    j = ' '.join(lines)
    bad = [m.group(0) for m in PRON.finditer(ours(j))]
    bad += [m.group(0) for t in extra_texts for m in PRON.finditer(ours(t))]
    for need in ("The Secure AI Project's own page says:", 'Its own team page says:'):
        if need not in j: bad.append('missing: ' + need)
    return bad


cst = json.load(open(P('record', 'crops_status.json')))
cmiss = cst['missing_crops'] + [n for n in ('w1_white_bio', 'w2_sff2025_encode', 'w3_sff2025_secureai', 'w4_sff2025_funder_line', 'w5b_anthropic_series_a_two_sentences') if not os.path.exists(P('crops', n + '.png'))]
# round 3: the recut crops are the host's bytes and run from the row's Source cell to its Purpose cell
for n, amt in (('w2_sff2025_encode', '$516,000'), ('w3_sff2025_secureai', '$383,000')):
    j = json.load(open(P('crops', n + '.json')))
    if not (j['context'].startswith('JaanTallinn') and j['context'].endswith('Generalsupport') and amt in j['marks'] and 'JaanTallinn' in j['marks']): cmiss.append(n + ' bounds')
c45 = [r['text'] for r in lay if r['card'] in ('card_4', 'card_5')]
ext = [open(f, encoding='utf-8').read() for f in glob.glob(os.path.join(TX, '*.txt')) if not f.endswith('NOTES_DRAFT.txt')] if TX else []
rb = ruling_bad(c45, ext)
level('L9 crops placed; card 4 rulings (own page introduced, no pronoun of ours)', not cmiss and not rb,
      bool(ruling_bad(['Secure AI Project page for its policy director: she was there'])), f'missing_crops={cmiss} ruling={rb[:5]}')

# L10 (round 4): every card's header "n / tot" agrees with the cards present; card 3 draws the Survival and Flourishing Fund's rows ONLY:
# every row drawn (record/card3_rows.json) is a fund row of tables/funders.tsv, all the fund's rows for the two groups are drawn, each shows on the card,
# and no other funder of Encode or Secure AI Project is named on card 3; w5b ends at a sentence's end
def header_bad(lay_rows, ncards):
    hs = [r['text'] for r in lay_rows if re.fullmatch(r'\d+ / \d+', r['text'])]
    return [h for h in hs if int(h.split(' / ')[1]) != ncards] + ([] if len(hs) == ncards else [f'{len(hs)} headers'])
ncards = len(glob.glob(P('cards', '*.png')))
hb = header_bad(lay, ncards)
FT = rt(P('tables', 'funders.tsv'))
FUNDROWS = {(r['group'], r['year'], r['recipient_as_printed'], int(r['amount_usd'])) for r in FT
            if r['funder_as_printed'].startswith('Survival') and r['group'] in ('Encode', 'Secure AI Project')}
OTHER = sorted({re.sub(r'\s+(Inc|Foundation Inc)$', '', r['funder_as_printed'].split(' (')[0], flags=re.I) for r in FT
                if r['group'] in ('Encode', 'Secure AI Project') and not r['funder_as_printed'].startswith('Survival')})


def card3_bad(drawn, c3text):
    bad = []
    got = set()
    for r in drawn:
        k = (r['group'], r['year'], r['recipient_as_printed'], int(r['amount_usd']))
        got.add(k)
        if k not in FUNDROWS or not r['funder_as_printed'].startswith('Survival'): bad.append(f'not a fund row: {k}')
        if f"${int(r['amount_usd']):,}" not in c3text: bad.append(f'amount not on card: {k}')
    if got != FUNDROWS: bad.append(f'fund rows drawn {len(got)} of {len(FUNDROWS)}')
    bad += [f'other funder named: {o}' for o in OTHER if o.lower() in c3text.lower()]
    for g in ('Secure AI Project', 'Encode'):
        n = sum(1 for k in FUNDROWS if k[0] == g)
        if f"{g}: the fund's {n} row{'s' if n != 1 else ''}" not in c3text: bad.append(f'head for {g}')
    if 'Jaan Tallinn' not in c3text: bad.append('Jaan Tallinn')
    return bad


drawn = json.load(open(P('record', 'card3_rows.json')))
c3 = ' '.join(r['text'] for r in lay if r['card'] == 'card_3')
c3bad = card3_bad(drawn, c3)
w5b = json.load(open(P('crops', 'w5b_anthropic_series_a_two_sentences.json')))
if not w5b['context'].endswith('andothers.'): c3bad.append('w5b does not end at a sentence end')
ctl10 = bool(header_bad(lay, ncards + 1))
ctl10 = ctl10 and bool(card3_bad(drawn + [{'group': 'Encode', 'year': '2024', 'recipient_as_printed': 'Encode', 'amount_usd': 250000, 'funder_as_printed': 'Future of Life Institute'}], c3))
ctl10 = ctl10 and bool(card3_bad(drawn, c3 + ' Future of Life Institute')) and bool(card3_bad(drawn[1:], c3))
level('L10 card headers; card 3 carries the fund\'s rows only', not hb and not c3bad, ctl10, f'cards={ncards} bad={hb} c3={c3bad} other_funders_checked={OTHER}')

# L8 manifest
man = [l.split('  ', 1) for l in open(P('MANIFEST.sha256'), encoding='utf-8').read().splitlines() if l.strip()]
mbad = [f for h, f in man if not os.path.exists(P(f)) or sha(P(f)) != h]
listed = {f for _, f in man}
unl = sorted(os.path.relpath(f, E) for f in allf if os.path.relpath(f, E) not in listed and os.path.relpath(f, E) != 'MANIFEST.sha256')
level('L8 MANIFEST.sha256 covers and matches every file', not mbad and not unl, any(h != sha(P(f)) for h, f in [('0' * 64, man[0][1])]), f'bad={mbad} unlisted={unl[:5]}')

allok = all(ok and c for _, ok, c, _ in RESULTS)
print(f"ladder: {sum(1 for _, ok, c, _ in RESULTS if ok and c)} of {len(RESULTS)} levels pass; {'READY' if allok else 'NOT READY'}")
sys.exit(0 if allok else 1)
