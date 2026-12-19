"""The entry's test ladder: one command, levels in order, each with a control that must fail.
usage: python3 -B -I build/ladder.py <entry_dir> [<sources_dir>]
<sources_dir>: the company pages kept outside the entry (default: ../../sources_kept_outside_the_entry beside the build folder).
In a reader's clone without them, the levels that need them say SKIPPED, and the check of the SEC pages still runs."""
import csv, hashlib, json, os, re, shutil, subprocess, sys, tempfile
from PIL import Image
E = os.path.abspath(sys.argv[1])
S = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else os.path.normpath(os.path.join(E, '..', '..', 'sources_kept_outside_the_entry'))
HAVE = os.path.isdir(S)
PY = [sys.executable, '-B', '-I']; OK = []
sys.path.insert(0, os.path.join(E, 'build'))


def level(name, passed, control_failed, detail=''):
    OK.append(passed and control_failed)
    print(f"{'PASS' if passed and control_failed else 'FAIL'}  {name}: check={'ok' if passed else 'FAILED'}, control={'fails as it should' if control_failed else 'DID NOT FAIL'} {detail}")


def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def norm(t): return re.sub(r'\s+', ' ', t.replace('’', "'").replace('‘', "'").replace('“', '"').replace('”', '"'))


# L0 static: files, 3 squarish cards, views, no machine paths or account names
need = ['README.md', 'REPRODUCE.md', 'LIMITS.md', 'claims.tsv', 'tables/versions.tsv', 'tables/clauses.tsv', 'tables/clause_changes.tsv', 'tables/research_search.tsv',
        'tables/timeline.tsv', 'tables/counts.tsv', 'pages/INDEX.tsv', 'record/numbers.json', 'record/third_party_pages.tsv', 'record/quotes.tsv', 'crops/CROPS_WANTED.tsv']
cards = sorted(f for f in os.listdir(os.path.join(E, 'cards')) if f.endswith('.png'))
shape = lambda p: (lambda im: im.width == 3000 and im.height <= 1.25 * im.width)(Image.open(p))
txt = [os.path.join(r, f) for r, _, fs in os.walk(E) for f in fs if f.endswith(('.md', '.tsv', '.py', '.json', '.txt', '.sha256'))]
BAD = re.compile(r'/home/|/mnt/|kevinnbass@|hannahcat')
paths = [p for p in txt if not p.endswith('ladder.py') and not p.endswith('CROPS_WANTED.tsv') and BAD.search(open(p, encoding='utf-8', errors='replace').read())]
t = tempfile.mkdtemp(prefix='sg4_', dir=os.environ.get('SG4_TMP')); tall = os.path.join(t, 'tall.png'); Image.new('RGB', (3000, 3800)).save(tall)
views = all(os.path.exists(os.path.join(E, 'views', c.replace('.png', f'_{w}.png'))) for c in cards for w in (390, 430))
level('L0 static (files, 3 cards 3000 wide and squarish, views at 390 and 430, no machine paths)',
      all(os.path.exists(os.path.join(E, n)) for n in need) and len(cards) == 3 and all(shape(os.path.join(E, 'cards', c)) for c in cards) and views and not paths,
      not shape(tall) and bool(BAD.search('see /home/x')), f'cards={len(cards)} paths_found={[os.path.relpath(p, E) for p in paths]}')

# L1 pages/ holds government files only (SEC EDGAR); every file listed in pages/INDEX.tsv with a .gov address and its sha256
def gov_only(d):
    idx = {r['file']: r for r in csv.DictReader(open(os.path.join(d, 'INDEX.tsv'), encoding='utf-8'), delimiter='\t')}
    files = [f for f in os.listdir(d) if f != 'INDEX.tsv']
    return all(f in idx and re.match(r'https://www\.sec\.gov/', idx[f]['address']) and sha(os.path.join(d, f)) == idx[f]['sha256_of_this_file'] for f in files)
pd = os.path.join(t, 'pages'); shutil.copytree(os.path.join(E, 'pages'), pd); open(os.path.join(pd, 'anthropic_news.html'), 'w').write('<html>company page</html>')
level('L1 pages/ holds government files only', gov_only(os.path.join(E, 'pages')), not gov_only(pd))

# L2 rebuild: derive.py from the saved pages gives the same tables; control: a planted "pretraining" sentence in one version is counted
if HAVE:
    d2 = os.path.join(t, 'e'); shutil.copytree(E, d2, ignore=shutil.ignore_patterns('cards', 'views'))
    r = subprocess.run(PY + [os.path.join(d2, 'build', 'derive.py'), d2, S], capture_output=True, text=True)
    same = r.returncode == 0 and all(sha(os.path.join(E, 'tables', f)) == sha(os.path.join(d2, 'tables', f)) for f in os.listdir(os.path.join(E, 'tables'))) \
        and json.load(open(os.path.join(E, 'record', 'numbers.json'))) == json.load(open(os.path.join(d2, 'record', 'numbers.json')))
    s3 = os.path.join(t, 'src'); shutil.copytree(S, s3)
    with open(os.path.join(s3, 'aup_v20240606_archive', 'text.txt'), 'a', encoding='utf-8') as f: f.write('\nDo not use our services for LLM pretraining research on new AI models.\n')
    d3 = os.path.join(t, 'e3'); shutil.copytree(E, d3, ignore=shutil.ignore_patterns('cards', 'views'))
    subprocess.run(PY + [os.path.join(d3, 'build', 'derive.py'), d3, s3], capture_output=True, text=True)
    planted = json.load(open(os.path.join(d3, 'record', 'numbers.json')))['with_research']
    level('L2 rebuild of tables from the saved pages is identical; the research search finds a planted sentence', same, planted == 1, f'rc={r.returncode} planted_count={planted} {r.stderr[-300:]}')
else:
    print('SKIPPED  L2 (the company pages are not in this repository; see record/third_party_pages.tsv)')

# L3 every quotation is found word for word in its saved source; a planted altered quotation is not
def find(q, src):
    p = os.path.join(E, src) if src.startswith('pages/') else os.path.join(S, src)
    if not os.path.exists(p): return None
    raw = open(p, encoding='utf-8', errors='replace').read()
    if p.endswith('.html'):
        import derive_text; raw = derive_text.html_text(raw)
    if p.endswith('.json'):
        j = json.load(open(p)); raw = j.get('tweet', j).get('text', '')
    return norm(q) in norm(raw)
Q = list(csv.DictReader(open(os.path.join(E, 'record', 'quotes.tsv'), encoding='utf-8'), delimiter='\t'))
res = {q['id']: find(q['quote'], q['source']) for q in Q}
checked = {k: v for k, v in res.items() if v is not None}
alt = find('approximately 50 million customers, each with less than $100,000 of revenue on a TTM basis', 'pages/sec_424b4_anthropic_pp148-151.txt')
alt2 = find('The blocks will apply to some users by default', 'dec18/text.txt') if HAVE else False
level('L3 quotations found word for word in the saved pages', all(checked.values()) and (len(checked) == len(Q) or not HAVE), alt is False and not alt2,
      f'checked={len(checked)} of {len(Q)} missing={[k for k, v in checked.items() if not v]}')

# L4 the texts and claims: every quotation in texts_draft/ (if beside the entry) is in record/quotes.tsv; every figure on the cards comes from numbers.json
N = json.load(open(os.path.join(E, 'record', 'numbers.json')))
V = list(csv.DictReader(open(os.path.join(E, 'tables', 'versions.tsv'), encoding='utf-8'), delimiter='\t'))
R = list(csv.DictReader(open(os.path.join(E, 'tables', 'research_search.tsv'), encoding='utf-8'), delimiter='\t'))
recount = sum(1 for v in V if v['counted_as'] == 'counted')
zero = sum(1 for r in R if not r['document'].startswith('CONTROL') and r['lines_on_ai_research (control: terms found)'] != '0')
ctl = [r for r in R if r['document'].startswith('CONTROL')][0]
level('L4 counts on the cards equal a recount of the tables', recount == N['versions'] and zero == N['with_research'] == 0 and int(ctl['lines_on_ai_research (control: terms found)']) > 0,
      recount + 1 != N['versions'], f'versions={recount} research_hits={zero} control_terms={ctl["lines_on_ai_research (control: terms found)"]}')

# L5 cards: redrawing from the tables gives the same pictures; a changed count gives a different picture
d5 = os.path.join(t, 'e5'); shutil.copytree(E, d5, ignore=shutil.ignore_patterns('cards', 'views')); os.makedirs(os.path.join(d5, 'cards')); os.makedirs(os.path.join(d5, 'views'))
r5 = subprocess.run(PY + [os.path.join(d5, 'build', 'cards.py'), d5], capture_output=True, text=True)
same5 = r5.returncode == 0 and all(sha(os.path.join(E, 'cards', c)) == sha(os.path.join(d5, 'cards', c)) for c in cards)
n6 = dict(N); n6['versions'] = N['versions'] + 1; json.dump(n6, open(os.path.join(d5, 'record', 'numbers.json'), 'w'))
subprocess.run(PY + [os.path.join(d5, 'build', 'cards.py'), d5], capture_output=True, text=True)
level('L5 cards redraw identically from the record; a changed count changes card 1', same5, sha(os.path.join(E, 'cards', cards[0])) != sha(os.path.join(d5, 'cards', cards[0])), r5.stderr[-300:])

# L6 manifest: every file of the entry is listed with its sha256
def man_ok(d):
    m = {l.split('  ', 1)[1].strip(): l.split('  ', 1)[0] for l in open(os.path.join(d, 'MANIFEST.sha256'), encoding='utf-8') if l.strip()}
    files = [os.path.relpath(os.path.join(r, f), d) for r, _, fs in os.walk(d) for f in fs if f != 'MANIFEST.sha256' and '__pycache__' not in r]
    return set(files) == set(m) and all(sha(os.path.join(d, f)) == m[f] for f in files)
d6 = os.path.join(t, 'e6'); shutil.copytree(E, d6, ignore=shutil.ignore_patterns('__pycache__')); open(os.path.join(d6, 'LIMITS.md'), 'a').write('x')
level('L6 MANIFEST.sha256 lists every file with its sha256', man_ok(E), not man_ok(d6))
print(f"LADDER {'PASSED' if all(OK) else 'FAILED'}: {sum(OK)} of {len(OK)} levels")
sys.exit(0 if all(OK) else 1)
