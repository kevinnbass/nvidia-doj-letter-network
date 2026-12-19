#!/usr/bin/env python3
"""The test ladder of this entry (card SG2 or SG3; the entry's own folder name says which). Run from the entry's folder:
    python3 -I build/ladder.py --scratch DIR [--pages DIR2]
DIR: an empty or new folder outside the entry (the rebuild and the planted faults are made there).
DIR2 (optional): a folder holding the saved pages of anthropic.com; a page whose sha256 equals a record row's is read and
the row's sentence must be found in it.
Levels, in order:
  0 static: the files the entry must hold; MANIFEST.sha256 matches; no path of a machine in any text file; no pronoun
    for a named person and neither "audited" nor "verified" in the entry's prose; the card and its views at most 1.25
    times as tall as wide; on SG2 no superlative ("strongest", "furthest", "most") in any card element or prose file;
    on SG3 none in any card element.
  1 rebuild: build/build_cards.py, run in an empty folder from the entry's tables, crops and fonts alone, makes the card,
    its two views and tables/elements.tsv byte for byte.
  2 numbers: every figure of the card and of README.md and LIMITS.md recomputed by this file's own code from the held
    files (SG2: the span from the two dates; SG3: the three lines from the Congress study's published tables in
    inputs/repo/, equal to the keeper's recount; the rank among all members; the report's bill numbers and spending
    from its API page; the bills too late for a filed report).
  3 quotes: every quoted sentence of the card found word for word in its held original (testimony PDF, bill PDF and
    XML, the filing's print page and API page) or in its one-row record table; every held original's sha256 equal to
    record/originals.tsv; each crop's source sha256 equal to its original's.
  4 planted faults, each must make its level fail: a changed word in a quotation; a changed dollar figure; the word
    "strongest" put back into the card; a path of a machine in README.md; a card made too tall.
Prints one line per check and "ladder: PASS (n checks)" or "ladder: FAIL (n)"; exit 0 only on PASS."""
import csv, hashlib, os, re, shutil, subprocess, sys
from datetime import date
from decimal import Decimal as D

E = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
CARD = 'SG2' if os.path.basename(E).startswith('SG2') else 'SG3'
sys.dont_write_bytecode = True   # leave no cache in the entry
sys.path.insert(0, os.path.join(E, 'build'))
import textfind  # noqa: E402

TEXT_EXT = ('.md', '.tsv', '.json', '.py', '.txt', '.html', '.xml')
PROSE = ['README.md', 'LIMITS.md', 'REPRODUCE.md', 'CHECKS.md']
MADE = [f'cards/card_{CARD}.png', f'views/card_{CARD}_430.png', f'views/card_{CARD}_390.png', 'tables/elements.tsv']
IN_TABLES = {'SG2': ['steps.tsv', 'counts.tsv'], 'SG3': ['bill.tsv', 'filing.tsv', 'money.tsv', 'counts.tsv']}[CARD]
REQUIRED = MADE + PROSE + ['MANIFEST.sha256', 'build/build_cards.py', 'build/ladder.py', 'build/textfind.py', 'build/crops.py',
                           'build/fonts/inter.woff2', 'build/fonts/newsreader.woff2', 'record/originals.tsv'] + [f'tables/{t}' for t in IN_TABLES]
REQUIRED += {'SG2': ['originals/amodei_testimony_2023-07-25.pdf', 'record/quote_2025-07-07_the_need_for_transparency.tsv',
                     'record/quote_2026-12-18_expanding_safeguards.tsv', 'record/quote_2025-09-08_endorsing_sb_53.tsv',
                     'record/x_post_2134151355094782252.tsv'],
             'SG3': ['originals/BILLS-119s5061is.pdf', 'originals/BILLS-119s5061is.xml', 'originals/lda_d0b9f104_print.html',
                     'originals/lda_d0b9f104_api.json', 'inputs/repo/SOURCES.tsv', 'inputs/keeper/sg1_money_12.tsv',
                     'inputs/keeper/sg1_mirror.tsv', 'tables/six_bills.tsv']}[CARD]
MACHINE = re.compile('(' + '|'.join('/' + w + '/' for w in ('ho' + 'me', 'mn' + 't', 'tm' + 'p', 'stag' + 'ing', 'vau' + 'lt')) + ')')
PRONOUN = re.compile(r'\b(he|she|his|her|him|hers|himself|herself)\b', re.I)
REFUSED = re.compile(r'\b(audited|verified)\b', re.I)
SUPER = re.compile(r'\b(strongest|furthest|most)\b', re.I)
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()


def rd(p):
    return list(csv.DictReader(open(p, encoding='utf-8'), delimiter='\t', quoting=csv.QUOTE_NONE))


def png_size(p):
    with open(p, 'rb') as f:
        h = f.read(24)
    return int.from_bytes(h[16:20], 'big'), int.from_bytes(h[20:24], 'big')


def norm(s):
    return textfind.norm(s)


# ---------------- level 0
def level0(R):
    res = []
    missing = [f for f in REQUIRED if not os.path.exists(os.path.join(R, f))]
    res.append(('0 required files present', not missing, missing))
    bad = []
    for line in open(os.path.join(R, 'MANIFEST.sha256'), encoding='utf-8'):
        h, rel = line.rstrip('\n').split('  ', 1)
        p = os.path.join(R, rel)
        if not os.path.exists(p) or sha(p) != h:
            bad.append(rel)
    listed = {l.split('  ', 1)[1].rstrip('\n') for l in open(os.path.join(R, 'MANIFEST.sha256'), encoding='utf-8')}
    extra = []
    for d, _, fs in os.walk(R):
        for f in fs:
            rel = os.path.relpath(os.path.join(d, f), R)
            if rel not in listed and rel not in ('MANIFEST.sha256', 'LADDER_RUNS.txt') and '__pycache__' not in rel:
                extra.append(rel)
    res.append(('0 MANIFEST.sha256 matches every file, and lists every file', not bad and not extra, bad + extra))
    paths = []
    for d, _, fs in os.walk(R):
        for f in fs:
            p = os.path.join(d, f)
            if f.endswith(TEXT_EXT) and '__pycache__' not in p:
                if MACHINE.search(open(p, encoding='utf-8', errors='replace').read()):
                    paths.append(os.path.relpath(p, R))
    res.append(('0 no path of a machine in any text file', not paths, paths))
    pr, rf, sp = [], [], []
    for f in PROSE:
        t = open(os.path.join(R, f), encoding='utf-8').read()
        pr += [f'{f}: {m}' for m in PRONOUN.findall(t)]
        rf += [f'{f}: {m}' for m in REFUSED.findall(t)]
        if CARD == 'SG2':
            sp += [f'{f}: {m}' for m in SUPER.findall(t)]
    res.append(('0 no pronoun for a named person in the prose', not pr, pr))
    res.append(('0 neither "audited" nor "verified" in the prose', not rf, rf))
    el = ' '.join(r['text'] for r in rd(os.path.join(R, 'tables', 'elements.tsv')))
    sp += [f'card: {m}' for m in SUPER.findall(el)]
    res.append((f'0 no superlative on the card{" or in the prose" if CARD == "SG2" else ""}', not sp, sp))
    shapes = []
    for f in MADE[:3]:
        w, h = png_size(os.path.join(R, f))
        if h > 1.25 * w + 1:
            shapes.append(f'{f} {w}x{h}')
    res.append(('0 card and views at most 1.25 times as tall as wide', not shapes, shapes))
    w, _ = png_size(os.path.join(R, MADE[0]))
    res.append(('0 card is 3000 px wide', w == 3000, w))
    return res


# ---------------- level 1
def level1(R, scratch):
    S = os.path.join(scratch, 'rebuild')
    if os.path.exists(S):
        shutil.move(S, S + f'.old{len(os.listdir(scratch))}')
    os.makedirs(os.path.join(S, 'tables'))
    shutil.copytree(os.path.join(R, 'build'), os.path.join(S, 'build'), ignore=shutil.ignore_patterns('__pycache__'))
    shutil.copytree(os.path.join(R, 'crops'), os.path.join(S, 'crops'))
    for t in IN_TABLES:
        shutil.copy2(os.path.join(R, 'tables', t), os.path.join(S, 'tables', t))
    p = subprocess.run([sys.executable, '-I', 'build/build_cards.py', CARD, '--entry'], cwd=S, capture_output=True, text=True)
    res = [('1 the build runs in an empty folder', p.returncode == 0, (p.stdout + p.stderr)[-300:])]
    diff = [f for f in MADE if not os.path.exists(os.path.join(S, f)) or sha(os.path.join(S, f)) != sha(os.path.join(R, f))]
    res.append(('1 card, views and elements byte for byte the entry\'s', not diff, diff))
    return res


# ---------------- level 2
def usd(x):
    return '$' + f'{round(D(x)):,}'


def dollars_in(t):
    return set(re.findall(r'\$[\d,]+(?:\.\d\d)?', t))


def level2(R):
    res = []
    el = {r['id']: r['text'] for r in rd(os.path.join(R, 'tables', 'elements.tsv'))}
    prose = open(os.path.join(R, 'README.md'), encoding='utf-8').read() + open(os.path.join(R, 'LIMITS.md'), encoding='utf-8').read()
    cnt = {r['measure']: r['value'] for r in rd(os.path.join(R, 'tables', 'counts.tsv'))}
    if CARD == 'SG2':
        st = rd(os.path.join(R, 'tables', 'steps.tsv'))
        a, b = date.fromisoformat(st[0]['date']), date.fromisoformat(st[-1]['date'])
        mo = (b.year - a.year) * 12 + (b.month - a.month) - (1 if b.day < a.day else 0)
        span = f'{mo // 12} years, {mo % 12} months'
        res.append(('2 span recomputed from the two dates equals counts.tsv', cnt['whole years and months from the first sentence to the last'] == span, span))
        res.append(('2 days recomputed equal counts.tsv', int(cnt['days from the first sentence (2023-07-25) to the last (2026-12-18)']) == (b - a).days, (b - a).days))
        res.append(('2 the count line on the card is the recomputed span', el['count'] == f'{span} from the first sentence to the last', el['count']))
        res.append(('2 three steps on the card', len(st) == 3 == int(cnt['steps on the card']) and all(f'date{k}' in el for k in (1, 2, 3)), len(st)))
        ok_dates = all(el[f'date{i + 1}'] == s['date_shown'].upper() for i, s in enumerate(st))
        res.append(('2 each date on the card is its step\'s', ok_dates, [el.get(f'date{k}') for k in (1, 2, 3)]))
        nums = set(re.findall(r'\b\d[\d,]*\b', prose)) - {'1', '2', '3'}
        known = {'2023', '2025', '2026', '25', '7', '18', '8', '9', '60', '90', '1242', '1,242', '4', '5', '6', '390', '430', '3000',
                 '1.25', '29', '25', '5', '0', '53', '09'}   # 53: the state bill SB 53; 09: the month in a record file's name
        res.append(('2 every number in README.md and LIMITS.md is a date, a count of counts.tsv or a size', not (nums - known), sorted(nums - known)))
        return res
    # SG3
    rp = os.path.join(R, 'inputs', 'repo')
    src = rd(os.path.join(rp, 'SOURCES.tsv'))
    bad = [s['file'] for s in src if sha(os.path.join(rp, s['file'])) != s['sha256']]
    res.append(('2 inputs/repo files equal their SOURCES.tsv sha256', not bad and len(src) >= 4, bad))
    lines = {}
    def add(g, i, v):
        lines.setdefault(g, [D(0), D(0), D(0)])[i] += D(v)
    for r in rd(os.path.join(rp, 'employee_gifts.tsv')):
        if r['date'][:4] >= '2025':
            add(r['bioguide'], 0, r['usd'])
    for r in rd(os.path.join(rp, 'anthropac_gifts.tsv')):
        if r['date'][:4] >= '2025' and r['member_bioguide']:
            add(r['member_bioguide'], 1, r['amount'])
    for r in rd(os.path.join(rp, 'anthropic_lobbyist_gifts.tsv')):
        if r['date'][:4] >= '2025':
            add(r['bioguide'], 2, r['amount_usd'])
    mem = {r['bioguide']: r for r in rd(os.path.join(rp, 'members.tsv'))}
    mo = rd(os.path.join(R, 'tables', 'money.tsv'))[0]
    g = mo['bioguide']; w = lines[g]
    tab = [D(mo['employees']), D(mo['anthropic_pac']), D(mo['lobbyists'])]
    res.append(('2 the three lines recomputed from inputs/repo equal money.tsv', w == tab and sum(w) == D(mo['total']), [str(x) for x in w]))
    kp = [r for r in rd(os.path.join(R, 'inputs', 'keeper', 'sg1_money_12.tsv')) if r['bioguide'] == g][0]
    res.append(('2 equal to the keeper\'s recount', [D(kp['employees_since_2025_corrected']), D(kp['anthropac']), D(kp['lobbyists_since_2025'])] == w
                and D(kp['three_lines_since_2025']) == sum(w), kp['three_lines_since_2025']))
    res.append(('2 the big number on the card is the recomputed total', el['total'] == usd(sum(w)), el['total']))
    res.append(('2 the three lines on the card', [el['val0'], el['val1'], el['val2']] == [usd(x) for x in w], [el['val0'], el['val1'], el['val2']]))
    tot = sorted(((sum(v), k) for k, v in lines.items() if k in mem), reverse=True)
    allm = len(mem); rank = 1 + sum(1 for t, k in tot if t > sum(w))
    top_t, top_g = tot[0]
    res.append(('2 rank among all members recomputed (counts.tsv)', str(rank) == cnt["Mark R. Warner's rank by money from Anthropic's side since 2025 among members in the study table"]
                and str(allm) == cnt['members in the study table'], f'{rank} of {allm}'))
    res.append(('2 largest recipient recomputed', mem[top_g]['member_key'] in cnt['largest recipient of all members (on none of the six bills)'], f"{mem[top_g]['name']} {top_t}"))
    import json
    fj = json.load(open(os.path.join(R, 'originals', 'lda_d0b9f104_api.json'), encoding='utf-8'))
    desc = ' '.join(x['description'] for x in fj['lobbying_activities'])
    nums = sorted(set(re.findall(r'\b(H\.R\.\s?\d+|S\.\s?\d+)\b', desc)))
    res.append(('2 bill numbers in the report recomputed from its API page', str(len(nums)) == cnt['bill numbers named in the report (H.R. and S.)'], len(nums)))
    res.append(("2 the quarter's spending from the API page", D(fj['expenses']) == D(cnt["the report's spending for the whole quarter, dollars"]), fj['expenses']))
    six = rd(os.path.join(R, 'tables', 'six_bills.tsv'))
    late = [b['bill'] for b in six if b['introduced'] >= '2026-10-01']
    res.append(('2 bills of the six too late for a filed report recomputed', len(six) == 6 and str(len(late)) == cnt[
        'of the six bills, introduced in the fourth quarter of 2026, when no filed report could yet name them'], late))
    known = {usd(sum(w)), *(usd(x) for x in w), usd(fj['expenses']), usd(top_t), f"${D(fj['expenses']):,.2f}"}
    bad = sorted(dollars_in(prose) - known)
    res.append(('2 every dollar figure in README.md and LIMITS.md recomputed', not bad, bad))
    return res


# ---------------- level 3
def level3(R, pages=None):
    res = []
    org = rd(os.path.join(R, 'record', 'originals.tsv'))
    bad = [o['file'] for o in org if sha(os.path.join(R, o['file'])) != o['sha256']]
    res.append(('3 every held original equals record/originals.tsv', not bad, bad))
    el = {r['id']: r['text'] for r in rd(os.path.join(R, 'tables', 'elements.tsv'))}
    import json
    if CARD == 'SG2':
        st = rd(os.path.join(R, 'tables', 'steps.tsv'))
        pdf = os.path.join(R, 'originals', 'amodei_testimony_2023-07-25.pdf')
        res.append(('3 step 1, card and full sentence, in the testimony PDF', textfind.found(pdf, st[0]['quote_on_card']) and textfind.found(pdf, st[0]['full_sentence']), st[0]['quote_on_card'][:50]))
        for i, fn in ((1, 'quote_2025-07-07_the_need_for_transparency.tsv'), (2, 'quote_2026-12-18_expanding_safeguards.tsv')):
            rec = rd(os.path.join(R, 'record', fn))[0]
            parts = [norm(p) for p in st[i]['quote_on_card'].split(' ... ')]
            ok = norm(rec['sentence']) == norm(st[i]['full_sentence']) and all(p in norm(rec['sentence']) for p in parts) \
                and rec['saved_page_sha256'] == st[i]['saved_sha256'] and rec['address'] == st[i]['address']
            res.append((f'3 step {i + 1} in its one-row record table', ok, st[i]['quote_on_card'][:50]))
        for i, s in enumerate(st):
            res.append((f'3 the card prints step {i + 1} word for word', el[f'quote{i + 1}'] == '“' + s['quote_on_card'] + '”', el[f'quote{i + 1}'][:40]))
            for m in s['marked'].split('|'):
                if m not in s['quote_on_card']:
                    res.append((f'3 marked words inside step {i + 1}', False, m))
        sb = rd(os.path.join(R, 'record', 'quote_2025-09-08_endorsing_sb_53.tsv'))[0]
        lim = open(os.path.join(R, 'LIMITS.md'), encoding='utf-8').read()
        qs = [q for line in lim.splitlines() for q in re.findall(r'"([^"]*)"', line) if len(q) >= 20]
        recs = ' '.join(norm(rd(os.path.join(R, 'record', f))[0].get('sentence', '')) for f in os.listdir(os.path.join(R, 'record')) if f.startswith('quote_'))
        recs += ' ' + ' '.join(norm(s['full_sentence']) for s in st)
        miss = [q for q in qs if any(norm(p) not in recs for p in q.split(' ... '))]
        res.append(('3 every quotation in LIMITS.md is in a record table', bool(qs) and not miss, miss))
        mu = rd(os.path.join(R, 'record', 'x_post_2134151355094782252.tsv'))[0]
        musk = "In the past, the blast radius of these 'safeguards' has been way too large, creating issues even for AI or other work that is not directly competitive with Anthropic."
        q1 = lambda t: norm(t).replace('"', "'")   # the post prints its inner quotation marks curly and double
        res.append(("3 Musk's sentence in the post's record", q1(musk) in q1(mu['text_as_returned_json']), mu['address']))
        for c in ('sg2_2023_amodei', 'sg2_2025_anthropic_jul7', 'sg2_2026_anthropic_dec18'):
            j = json.load(open(os.path.join(R, 'crops', c + '.json'), encoding='utf-8'))
            h = j.get('source_sha256') or j.get('page_sha256')
            want = {'sg2_2023_amodei': org[0]['sha256'], 'sg2_2025_anthropic_jul7': st[1]['saved_sha256'], 'sg2_2026_anthropic_dec18': st[2]['saved_sha256']}[c]
            res.append((f'3 crop {c} cut from the page of its step', h == want, h))
        if pages:
            have = {}
            for d, _, fs in os.walk(pages):
                for f in fs:
                    if f.endswith(('.html', '.htm')):
                        have[sha(os.path.join(d, f))] = os.path.join(d, f)
            for fn in sorted(os.listdir(os.path.join(R, 'record'))):
                if fn.startswith('quote_'):
                    rec = rd(os.path.join(R, 'record', fn))[0]
                    p = have.get(rec['saved_page_sha256'])
                    res.append((f'3 --pages: {fn} sentence in the saved page', bool(p) and textfind.found(p, rec['sentence']), bool(p)))
        return res
    b = rd(os.path.join(R, 'tables', 'bill.tsv'))[0]; fl = rd(os.path.join(R, 'tables', 'filing.tsv'))[0]
    pdf, xml = os.path.join(R, 'originals', 'BILLS-119s5061is.pdf'), os.path.join(R, 'originals', 'BILLS-119s5061is.xml')
    res.append(('3 the duty in the printed bill (PDF)', textfind.found(pdf, b['duty_on_card']), b['duty_on_card'][:40]))
    xt = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', open(xml, encoding='utf-8').read()))
    res.append(('3 the duty in the bill text (XML)', all(p in xt for p in b['duty_on_card'].split(' ... ')), ''))
    res.append(('3 the card prints the duty word for word', el['duty'] == '“' + b['duty_on_card'] + '”', el['duty'][:40]))
    pp = os.path.join(R, 'originals', 'lda_d0b9f104_print.html')
    fj = json.load(open(os.path.join(R, 'originals', 'lda_d0b9f104_api.json'), encoding='utf-8'))
    desc = ' '.join(x['description'] for x in fj['lobbying_activities'])
    res.append(("3 the report's line in its print page and API page", textfind.found(pp, fl['line_on_card']) and fl['line_on_card'] in desc, fl['line_on_card']))
    res.append(("3 the card prints the report's line", el['report_line'] == fl['line_on_card'], el['report_line']))
    res.append(('3 the report is Anthropic\'s, third quarter of 2026', fj['client']['name'].upper().startswith('ANTHROPIC') and fj['filing_period_display'].lower().startswith('3rd')
                and fj['filing_year'] == 2026 and fj['dt_posted'][:10] == '2026-10-20', (fj['client']['name'], fj['filing_period_display'], fj['dt_posted'][:10])))
    for c, f in (('sg3_bill_s5061', 'originals/BILLS-119s5061is.pdf'), ('sg3_lda_report', 'originals/lda_d0b9f104_print.html')):
        j = json.load(open(os.path.join(R, 'crops', c + '.json'), encoding='utf-8'))
        res.append((f'3 crop {c} cut from its held original', j['source_sha256'] == sha(os.path.join(R, f)), j['source_sha256'][:12]))
    return res


def fails(res):
    return [r for r in res if not r[1]]


# ---------------- level 4
def level4(R, scratch):
    res = []
    def plant(name, edit, level, expect):
        P = os.path.join(scratch, 'plant_' + name)
        if os.path.exists(P):
            shutil.move(P, P + f'.old{len(os.listdir(scratch))}')
        shutil.copytree(R, P, ignore=shutil.ignore_patterns('__pycache__'))
        edit(P)
        got = level(P)
        hit = [r[0] for r in fails(got)]
        res.append((f'4 planted: {name} -> "{expect}" fails', any(expect in h for h in hit), hit[:3]))
    def sub(rel, a, b):
        def f(P):
            p = os.path.join(P, rel); t = open(p, encoding='utf-8').read()
            assert a in t, (rel, a)
            open(p, 'w', encoding='utf-8').write(t.replace(a, b, 1))
        return f
    if CARD == 'SG2':
        plant('changed word in a quotation', sub('tables/steps.tsv', 'mandating these tests for all models and requiring', 'mandating these tests for some models and requiring'), level3, 'step 1, card and full sentence')
        plant('changed word in a record table', sub('record/quote_2026-12-18_expanding_safeguards.tsv', 'government power to block', 'government power to review'), level3, 'step 3 in its one-row record table')
        plant('changed figure (the span)', sub('tables/counts.tsv', '3 years, 4 months', '3 years, 5 months'), level2, 'span recomputed')
        plant('"strongest" put back into the card', sub('tables/elements.tsv', 'On Dec. 18, 2026 Anthropic said it supports', 'On Dec. 18, 2026 Anthropic asked for the strongest yet: it supports'), level0, 'no superlative')
    else:
        plant('changed word in a quotation', sub('tables/bill.tsv', 'Not later than 21 calendar days', 'Not later than 12 calendar days'), level3, 'the duty in the printed bill')
        plant('changed dollar figure (money.tsv)', sub('tables/money.tsv', '133100', '134100'), level2, 'three lines recomputed')
        plant('changed dollar figure (the card)', sub('tables/elements.tsv', '$137,600', '$138,600'), level2, 'big number on the card')
        plant('changed dollar figure (README.md)', sub('README.md', '$137,600', '$173,600'), level2, 'every dollar figure in README')
        plant('"strongest" put back into the card', sub('tables/elements.tsv', "Anthropic's own lobbying report names", "Anthropic's own lobbying report names the strongest bill, Sen."), level0, 'no superlative')
    plant('a path of a machine in README.md', lambda P: open(os.path.join(P, 'README.md'), 'a', encoding='utf-8').write('\n/' + 'ho' + 'me/someone/x\n'), level0, 'no path of a machine')
    def tall(P):
        from PIL import Image
        p = os.path.join(P, MADE[0]); im = Image.open(p)
        Image.new('RGB', (im.width, round(im.width * 1.3)), 'white').save(p)
    plant('a card made too tall', tall, level0, 'at most 1.25')
    plant('a stray file not in the MANIFEST', lambda P: open(os.path.join(P, 'tables', 'stray.tsv'), 'w').write('x\n'), level0, 'MANIFEST.sha256 matches')
    return res


def main():
    a = sys.argv[1:]
    if '--scratch' not in a:
        raise SystemExit(__doc__)
    scratch = os.path.abspath(a[a.index('--scratch') + 1])
    if scratch.startswith(E + os.sep) or scratch == E:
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
