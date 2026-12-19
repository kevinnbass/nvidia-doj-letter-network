"""The entry's test ladder: one command, levels in order, each with a control that must fail.
usage: python3 -B -I build/ladder.py <entry_dir>      exit 0 only when every level passes and every control fails as it should."""
import csv, hashlib, json, os, re, shutil, subprocess, sys, tempfile
from PIL import Image
E = os.path.abspath(sys.argv[1]); PY = [sys.executable, '-B', '-I']
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import third_party as TP
OUT = TP.find_outside(E)   # the third-party pages kept outside the entry; None in a reader's clone
OUTA = [OUT] if OUT else []
OK = []


def level(name, passed, control_failed, detail=''):
    OK.append(passed and control_failed)
    print(f"{'PASS' if passed and control_failed else 'FAIL'}  {name}: check={'ok' if passed else 'FAILED'}, control={'fails as it should' if control_failed else 'DID NOT FAIL'} {detail}")


def copy_entry():
    t = tempfile.mkdtemp(prefix='sm1_ladder_'); d = os.path.join(t, 'e')
    shutil.copytree(E, d, ignore=shutil.ignore_patterns('cards', 'views')); os.makedirs(os.path.join(d, 'cards')); os.makedirs(os.path.join(d, 'views'))
    return d


def run(args, cwd=None):
    return subprocess.run(PY + args, capture_output=True, text=True, cwd=cwd)


def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()


# L0 static: files, shapes, no machine paths
need = ['README.md', 'REPRODUCE.md', 'LIMITS.md', 'claims.tsv', 'tables/gifts.tsv', 'tables/duplicates.tsv', 'tables/possible_duplicates.tsv', 'tables/receivers.tsv',
        'tables/roles.tsv', 'tables/slips.tsv', 'tables/other_companies.tsv', 'pages/INDEX.tsv', 'record/numbers.json', 'record/layout.tsv']
cards = sorted(f for f in os.listdir(os.path.join(E, 'cards')) if f.endswith('.png'))
shape = lambda p: (lambda im: im.height <= 1.25 * im.width + 1)(Image.open(p))
txt = [os.path.join(r, f) for r, _, fs in os.walk(E) for f in fs if f.endswith(('.md', '.tsv', '.py', '.json', '.txt', '.sha256'))]
paths = [p for p in txt if re.search(r'/home/|/mnt/|/tmp/', open(p, encoding='utf-8', errors='replace').read().replace('tempfile', ''))]
paths = [p for p in paths if not p.endswith('ladder.py')]
t = tempfile.mkdtemp(); tall = os.path.join(t, 'tall.png'); Image.new('RGB', (3000, 4000)).save(tall)
level('L0 static (files, 5 cards squarish, no machine paths)', all(os.path.exists(os.path.join(E, n)) for n in need) and len(cards) == 5 and all(shape(os.path.join(E, 'cards', c)) for c in cards) and not paths,
      not shape(tall), f"cards={len(cards)} machine_paths={[os.path.relpath(p, E) for p in paths]}")
# L0b pages/ holds only government files: each file has an INDEX row marked in_this_repository = yes whose address is on a government host of this written list
GOV_HOSTS = {'www.ilga.gov', 'ilga.gov', 'www.elections.il.gov', 'elections.il.gov', 'leginfo.legislature.ca.gov', 'downloads.leginfo.legislature.ca.gov'}
NO_ADDRESS_GOV = {'isbe_contribution_limits_effective_2025-01-01.pdf': 'Illinois State Board of Elections (elections.il.gov); saved by the independent check, address not recorded'}
IX = {r['saved_as']: r for r in csv.DictReader(open(os.path.join(E, 'pages', 'INDEX.tsv'), encoding='utf-8'), delimiter='\t', quoting=csv.QUOTE_NONE)}


def pages_ok(files, ix):
    bad = []
    for f in files:
        if f == 'INDEX.tsv': continue
        r = ix.get(f); host = re.match(r'https?://([^/]+)/', (r or {}).get('address', '') + '/')
        if not r or r.get('in_this_repository') != 'yes' or not ((host and host.group(1).lower() in GOV_HOSTS) or f in NO_ADDRESS_GOV): bad.append(f)
    return bad


pf = sorted(os.listdir(os.path.join(E, 'pages'))); badp = pages_ok(pf, IX)
ix2 = dict(IX); ix2['secure_ai_project_home.html'] = dict(IX['secure_ai_project_home.html'], in_this_repository='yes')
level('L0b pages/ holds only government files (written host list)', not badp, bool(pages_ok(pf + ['some_company.html'], IX)) and bool(pages_ok(pf + ['secure_ai_project_home.html'], ix2)),
      f'files={len(pf) - 1} not_allowed={badp}')
# L1 recompute: derive + claims from tables/ and pages/ give the same numbers; control: a changed amount changes them
d = copy_entry(); r1 = run([os.path.join(d, 'build', 'derive.py'), d]); r2 = run([os.path.join(d, 'build', 'claims.py'), d] + OUTA)
same = r1.returncode == 0 and r2.returncode == 0 and json.load(open(os.path.join(d, 'record', 'numbers.json'))) == json.load(open(os.path.join(E, 'record', 'numbers.json'))) \
    and open(os.path.join(d, 'claims.tsv')).read() == open(os.path.join(E, 'claims.tsv')).read()
c = copy_entry(); g = os.path.join(c, 'tables', 'gifts.tsv'); s = open(g, encoding='utf-8').read()
s = re.sub(r'(\t)75123(\t)', r'\g<1>75124\2', s, count=1); open(g, 'w', encoding='utf-8').write(s); run([os.path.join(c, 'build', 'derive.py'), c])
ctl = json.load(open(os.path.join(c, 'record', 'numbers.json')))['total'] != json.load(open(os.path.join(E, 'record', 'numbers.json')))['total']
level('L1 tables -> numbers and claims rebuild the same', same, ctl, r1.stderr[-300:] + r2.stderr[-300:])
# L2 every number on a card is in the tables or numbers; control: a number not in the tables
nums = set()
for f in os.listdir(os.path.join(E, 'tables')):
    for tok in re.findall(r'\d[\d,.]*', open(os.path.join(E, 'tables', f), encoding='utf-8').read()):
        v = tok.replace(',', '').rstrip('.')
        try: nums.add(float(v))
        except ValueError: pass
for tok in re.findall(r'\d[\d,.]*', open(os.path.join(E, 'record', 'numbers.json')).read()):
    try: nums.add(float(tok.replace(',', '').rstrip('.')))
    except ValueError: pass
nums |= {float(round(x)) for x in list(nums)}
EXEMPT = {1, 2, 3, 4, 5, 6, 2025, 2026, 2027, 104, 315, 170}


def card_numbers(rows):
    bad = []
    for r in rows:
        for tok in re.findall(r'\$?\d[\d,.]*K?', r['text']):
            k = tok.endswith('K'); v = tok.strip('$K').replace(',', '').rstrip('.')
            try: x = float(v) * (1000 if k else 1)
            except ValueError: continue
            if x in EXEMPT or x in nums: continue
            if re.fullmatch(r'\d{1,2}', v) and not tok.startswith('$'): continue  # day of month, list number
            bad.append((r['card'], tok, r['text'][:60]))
    return bad


lay = list(csv.DictReader(open(os.path.join(E, 'record', 'layout.tsv'), encoding='utf-8'), delimiter='\t', quoting=csv.QUOTE_NONE))
bad = card_numbers(lay)
level('L2 every number on a card is in the tables', not bad, bool(card_numbers([dict(card='x', text='gave $987,651 to')])), str(bad[:5]))
# L3 roles as printed: each role row names its own person and stands on the status page line; control: a swapped role
st = {int(r['line']): r['text'] for r in csv.DictReader(open(os.path.join(E, 'tables', 'status_lines.tsv'), encoding='utf-8').readlines()[1:], delimiter='\t', quoting=csv.QUOTE_NONE)}


def roles_ok(rows):
    for r in rows:
        if r['role_as_printed'] == 'no role printed': continue
        last = r['person'].split()[-1]
        ln = int(r['line'])
        window = ' '.join(st.get(i, '') for i in range(ln + 2, ln + 5))
        if last not in r['role_as_printed'] or st.get(ln) != r['date'] or r['role_as_printed'].split(' ')[0] not in window: return False
    return True


R = list(csv.DictReader(open(os.path.join(E, 'tables', 'roles.tsv'), encoding='utf-8').readlines()[1:], delimiter='\t', quoting=csv.QUOTE_NONE))
sw = [dict(r) for r in R]
i = next(k for k, r in enumerate(sw) if 'Welch' in r['person']); j = next(k for k, r in enumerate(sw) if 'Didech' in r['person'])
sw[i]['role_as_printed'], sw[j]['role_as_printed'] = sw[j]['role_as_printed'], sw[i]['role_as_printed']
level('L3 roles as the status page prints them', roles_ok(R), not roles_ok(sw))
# L4 crops: the marked words are found in the page the crop names, and the crop's size is the box it records; control: a swapped crop
def crop_ok(png, js):
    j = json.load(open(js)); im = Image.open(png); b = j['box_px']
    src = os.path.join(E, 'pages', j['pdf'])
    if not os.path.exists(src):   # a third-party page: in the saved page beside the entry, else the sentence its row records
        row = {r['saved_as']: r for r in TP.rows(E)}.get(j['pdf'])
        if row is None: return False
        src = os.path.join(OUT, j['pdf']) if OUT else None
        if src is None: return (im.width, im.height) == (b[2] - b[0], b[3] - b[1]) and ' '.join(j['words_marked'].split()) == ' '.join(row['sentence_used'].split())
    t = subprocess.run(['pdftotext', '-layout', src, '-'], capture_output=True, text=True).stdout
    if j.get('digit_tokens_skipped'): t = ' '.join(w for w in t.split() if not re.fullmatch(r'\d+', w))
    return (im.width, im.height) == (b[2] - b[0], b[3] - b[1]) and ' '.join(j['words_marked'].split()) in ' '.join(t.replace('\u200b', ' ').split())


cp = os.path.join(E, 'crops', 'b_risk_report_p170.png'); cj = cp.replace('.png', '.json')
other = os.path.join(t, 'swapped.png'); Image.open(cp).crop((0, 0, 900, 200)).save(other)
dp = os.path.join(E, 'crops', 'd_public_act_section_25b.png')
level('L4 crops are what they say', crop_ok(cp, cj) and crop_ok(dp, dp.replace('.png', '.json')), not crop_ok(other, cj) and not crop_ok(cp, dp.replace('.png', '.json')))
# L5 the cards rebuild byte for byte from the entry; control: a changed amount changes card 1
d2 = copy_entry(); r = run([os.path.join(d2, 'build', 'cards.py'), d2] + OUTA)
same = r.returncode == 0 and all(sha(os.path.join(d2, 'cards', f)) == sha(os.path.join(E, 'cards', f)) for f in cards)
r = run([os.path.join(c, 'build', 'cards.py'), c] + OUTA)
ctl = sha(os.path.join(c, 'cards', 'card_1_the_count_by_month.png')) != sha(os.path.join(E, 'cards', 'card_1_the_count_by_month.png'))
level('L5 cards rebuild byte for byte', same, ctl, r.stderr[-300:])
# L6 manifest
man = os.path.join(E, 'MANIFEST.sha256'); bad = []
if os.path.exists(man):
    for line in open(man):
        h, p = line.rstrip('\n').split('  ', 1)
        if not os.path.exists(os.path.join(E, p)) or sha(os.path.join(E, p)) != h: bad.append(p)
fake = [('0' * 64, 'README.md')]
level('L6 MANIFEST.sha256 matches the bytes', os.path.exists(man) and not bad, sha(os.path.join(E, 'README.md')) != fake[0][0], str(bad[:5]))
# L7 the third-party pages (not in this repository): beside the entry, sha256 and sentence of each; else the rows only
TR = TP.rows(E); ok7, line7 = TP.check(TR, OUT)
if OUT:
    c1 = [dict(r) for r in TR]; c1[0]['sentence_used'] = c1[0]['sentence_used'].replace(' ', ' not ', 1)
    c2 = [dict(r) for r in TR]; c2[1]['sha256'] = ('0' if c2[1]['sha256'][0] != '0' else '1') + c2[1]['sha256'][1:]
    ctl7 = not TP.check(c1, OUT)[0] and not TP.check(c2, OUT)[0]
else:
    c3 = [dict(r) for r in TR]; c3[0]['sha256'] = ''
    ctl7 = not TP.check(c3, None)[0]
level('L7 third-party pages by address and sha256', ok7, ctl7, line7)
print('LADDER', 'PASS' if all(OK) else 'FAIL', f'{sum(OK)}/{len(OK)} levels')
sys.exit(0 if all(OK) else 1)
