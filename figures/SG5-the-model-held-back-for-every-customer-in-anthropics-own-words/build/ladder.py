"""The entry's test ladder: one command, levels in order, each with a control that must fail.
usage: python3 -B -I build/ladder.py <entry_dir> [<sources_dir>]
<sources_dir>: the company pages kept outside the entry (default: ../../sources_kept_outside_the_entry beside the entry).
In a reader's clone without them, the levels that need them say SKIPPED; the others still run."""
import csv, hashlib, json, os, re, shutil, subprocess, sys, tempfile
from PIL import Image
E = os.path.abspath(sys.argv[1])
S = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else os.path.normpath(os.path.join(E, '..', '..', 'sources_kept_outside_the_entry'))
HAVE = os.path.isdir(S)
PY = [sys.executable, '-B', '-I']; OK = []
sys.path.insert(0, os.path.join(E, 'build'))
t = tempfile.mkdtemp(prefix='sg5_', dir=os.environ.get('SG5_TMP'))


def level(name, passed, control_failed, detail=''):
    OK.append(passed and control_failed)
    print(f"{'PASS' if passed and control_failed else 'FAIL'}  {name}: check={'ok' if passed else 'FAILED'}, control={'fails as it should' if control_failed else 'DID NOT FAIL'} {detail}")


def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def norm(x): return re.sub(r'\s+', ' ', x.replace('\u2019', "'").replace('\u2018', "'").replace('\u201c', '"').replace('\u201d', '"'))
def tsv(p): return list(csv.DictReader(open(p, encoding='utf-8'), delimiter='\t'))
def derive(entry, src): return subprocess.run(PY + [os.path.join(entry, 'build', 'derive.py'), entry, src], capture_output=True, text=True)
def copy_entry(name): d = os.path.join(t, name); shutil.copytree(E, d, ignore=shutil.ignore_patterns('cards', 'views', '__pycache__')); return d


# L0 static: files, 3 squarish cards 3000 wide, views, no machine paths or account names
need = ['README.md', 'REPRODUCE.md', 'LIMITS.md', 'claims.tsv', 'tables/steps.tsv', 'tables/reserved_rights.tsv', 'tables/terms_in_every_version.tsv',
        'tables/block_sentence.tsv', 'tables/counts.tsv', 'pages/INDEX.tsv', 'record/numbers.json', 'record/third_party_pages.tsv', 'record/quotes.tsv', 'crops/CROPS_WANTED.tsv']
cards = sorted(f for f in os.listdir(os.path.join(E, 'cards')) if f.endswith('.png'))
shape = lambda p: (lambda im: im.width == 3000 and im.height <= 1.25 * im.width)(Image.open(p))
txt = [os.path.join(r, f) for r, _, fs in os.walk(E) for f in fs if f.endswith(('.md', '.tsv', '.py', '.json', '.txt', '.sha256'))]
BAD = re.compile(r'/home/|/mnt/|kevinnbass@|zuzucat|hannahcat')
paths = [p for p in txt if not p.endswith('ladder.py') and BAD.search(open(p, encoding='utf-8', errors='replace').read())]
tall = os.path.join(t, 'tall.png'); Image.new('RGB', (3000, 3800)).save(tall)
views = all(os.path.exists(os.path.join(E, 'views', c.replace('.png', f'_{w}.png'))) for c in cards for w in (390, 430))
level('L0 static (files, 3 cards 3000 wide and squarish, views at 390 and 430, no machine paths)',
      all(os.path.exists(os.path.join(E, n)) for n in need) and len(cards) == 3 and all(shape(os.path.join(E, 'cards', c)) for c in cards) and views and not paths,
      not shape(tall) and bool(BAD.search('see /home/x')), f'cards={len(cards)} paths_found={[os.path.relpath(p, E) for p in paths]}')


# L1 pages/ holds government files only (SEC EDGAR)
def gov_only(d):
    idx = {r['file']: r for r in tsv(os.path.join(d, 'INDEX.tsv'))}
    files = [f for f in os.listdir(d) if f != 'INDEX.tsv']
    return all(f in idx and re.match(r'https://www\.sec\.gov/', idx[f]['address']) and sha(os.path.join(d, f)) == idx[f]['sha256_of_this_file'] for f in files)
pd = os.path.join(t, 'pages'); shutil.copytree(os.path.join(E, 'pages'), pd); open(os.path.join(pd, 'anthropic_news.html'), 'w').write('<html>company page</html>')
level('L1 pages/ holds government files only', gov_only(os.path.join(E, 'pages')), not gov_only(pd))

N = json.load(open(os.path.join(E, 'record', 'numbers.json')))
# L2 rebuild from the saved pages gives the same tables and numbers; control: a planted reserved-right sentence in one Commercial Terms version is counted
if HAVE:
    d2 = copy_entry('e2'); r = derive(d2, S)
    same = r.returncode == 0 and all(sha(os.path.join(E, 'tables', f)) == sha(os.path.join(d2, 'tables', f)) for f in os.listdir(os.path.join(E, 'tables'))) \
        and json.load(open(os.path.join(d2, 'record', 'numbers.json'))) == N and sha(os.path.join(E, 'record', 'quotes.tsv')) == sha(os.path.join(d2, 'record', 'quotes.tsv'))
    s3 = os.path.join(t, 'src'); shutil.copytree(S, s3)
    with open(os.path.join(s3, 'ct_v20250617_archive', 'text.txt'), 'a', encoding='utf-8') as f:
        f.write('\nAnthropic may modify or degrade the Services and the models at any time. We may also restrict AI research on the models.\n')
    d3 = copy_entry('e3'); derive(d3, s3); N3 = json.load(open(os.path.join(d3, 'record', 'numbers.json')))
    level('L2 rebuild of tables from the saved pages is identical; a planted reserved-right sentence is counted', same,
          N3['reserved_rights_sentences'] == N['reserved_rights_sentences'] + 2, f"rc={r.returncode} planted: {N['reserved_rights_sentences']} -> {N3['reserved_rights_sentences']} {r.stderr[-300:]}")
else:
    print('SKIPPED  L2 (the company pages are not in this repository; see record/third_party_pages.tsv)')

# L3 every quotation is found word for word in its saved source; a planted altered quotation is not
if HAVE:
    import derive_text
    SRCF = {'dec18': os.path.join(S, 'dec18', 'body.html'), 'launch': os.path.join(S, 'fetch', 'fable_5_2_launch.html'), 'x_june': os.path.join(S, 'x', '2064949876463645026.json'),
            'prospectus': os.path.join(E, 'pages', 'sec_424b4_anthropic_pp148-151.txt')}
    def text_of(k):
        p = SRCF[k]; raw = open(p, encoding='utf-8').read()
        if p.endswith('.html'): return norm(derive_text.html_text(raw))
        if p.endswith('.json'): j = json.loads(raw); return norm(j.get('tweet', j).get('text', ''))
        return norm(raw)
    TX = {k: text_of(k) for k in SRCF}
    Q = tsv(os.path.join(E, 'record', 'quotes.tsv'))
    miss = [q['id'] for q in Q if norm(q['quote']) not in TX[q['source']]]
    alt = [norm(x) in TX['dec18'] for x in ('The blocks will apply to some users by default', 'Our internal research models do have these limits',
                                            "in May, we launched a safeguard that weakened Claude's responses without telling users when it affected their requests.")]
    alt.append(norm('approximately 50 million customers, each with less than $100,000 of revenue on a TTM basis') in TX['prospectus'])
    level('L3 quotations found word for word in the saved pages', not miss and len(Q) > 0, not any(alt), f'checked={len(Q)} missing={miss}')
else:
    print('SKIPPED  L3 (the company pages are not in this repository)')


# L4 the steps and the months: recount from tables/steps.tsv by the written rule; controls: a fourth released step gives 4, a step moved to May gives 7
MON = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']
def count(rows):
    ok = [r for r in rows if r['models'] == 'released' and re.match(r'[A-Z][a-z]+ \d{4}$', r['month_as_anthropic_prints_it'])]
    ms = sorted((int(r['month_as_anthropic_prints_it'].split()[1]), MON.index(r['month_as_anthropic_prints_it'].split()[0])) for r in ok)
    return len(ok), (ms[-1][0] - ms[0][0]) * 12 + ms[-1][1] - ms[0][1]
STR = tsv(os.path.join(E, 'tables', 'steps.tsv'))
c = count(STR)
plus = STR + [dict(STR[0], step='4', month_as_anthropic_prints_it='December 2026')]
moved = [dict(r, month_as_anthropic_prints_it='May 2026') if r['step'] == '1' else r for r in STR]
level('L4 steps and months recounted from tables/steps.tsv equal the cards\' numbers', c == (N['steps'], N['months']) and N['steps_word'] in ('Three',) + (N['steps_word'],),
      count(plus)[0] == N['steps'] + 1 and count(moved)[1] == N['months'] + 1, f'steps={c[0]} months={c[1]}')

# L5 the reserved rights and the absent terms: counts equal a recount of the tables; each term called absent is absent from every version
#    and found in the Dec. 18 page (the control that the search can hit); control: a term planted in one version is no longer absent
RR = tsv(os.path.join(E, 'tables', 'reserved_rights.tsv')); TV = tsv(os.path.join(E, 'tables', 'terms_in_every_version.tsv'))
rec = (len(RR), len({(r['document'], r['version']) for r in RR if r['acts_on'].startswith('the Services') and 'live' not in r['version']}))
absent = [r['term'] for r in TV if r['versions_holding_it'] == '0' and r['control_found_in_dec18_page'] == 'yes']
ok5 = rec == (N['reserved_rights_sentences'], N['versions_with_services_change']) and absent == N['absent_terms'] and 'AI research' in absent and 'pretraining' in absent
ctl5 = False
if HAVE:
    N3t = tsv(os.path.join(d3, 'tables', 'terms_in_every_version.tsv'))
    ctl5 = [r for r in N3t if r['term'] == 'AI research'][0]['versions_holding_it'] == '1'
level('L5 reserved rights and absent terms equal a recount; each absent term has a control hit', ok5, ctl5 or not HAVE,
      f'rows={rec[0]} services_versions={rec[1]} absent={len(absent)}')

# L6 cards: redrawing from the record gives the same pictures; a changed step count changes card 1
d6 = copy_entry('e6'); os.makedirs(os.path.join(d6, 'cards')); os.makedirs(os.path.join(d6, 'views'))
r6 = subprocess.run(PY + [os.path.join(d6, 'build', 'cards.py'), d6], capture_output=True, text=True)
same6 = r6.returncode == 0 and all(sha(os.path.join(E, 'cards', x)) == sha(os.path.join(d6, 'cards', x)) for x in cards)
n6 = dict(N); n6['steps_word'] = 'Four'; n6['months_word'] = 'seven'; json.dump(n6, open(os.path.join(d6, 'record', 'numbers.json'), 'w'))
subprocess.run(PY + [os.path.join(d6, 'build', 'cards.py'), d6], capture_output=True, text=True)
c1 = [x for x in cards if x.startswith('card_1')][0]
level('L6 cards redraw identically from the record; a changed count changes card 1', same6, sha(os.path.join(E, 'cards', c1)) != sha(os.path.join(d6, 'cards', c1)), r6.stderr[-300:])

# L7 no file of the entry says what this entry may not say (a motive, a lie, an appeal, banned accounts, a rule missing from the rulebook)
FORBID = re.compile(r"\b(lied|lying|lie to|motive|deceiv\w*|cover[- ]up|where do you appeal|appeal against|banned accounts?|not in the rulebook|coordinat\w+|steered)\b", re.I)
own = [p for p in txt if not p.endswith(('ladder.py',)) and '/record/' not in p and '/tables/' not in p]
hits = [os.path.relpath(p, E) for p in own if FORBID.search(open(p, encoding='utf-8', errors='replace').read())]
level('L7 no forbidden claim in the entry\'s own prose (README, LIMITS, REPRODUCE, claims)', not hits, bool(FORBID.search('If the rule is not in the rulebook, where do you appeal?')), f'hits={hits}')


# L8 manifest: every file of the entry is listed with its sha256
def man_ok(d):
    m = {l.split('  ', 1)[1].strip(): l.split('  ', 1)[0] for l in open(os.path.join(d, 'MANIFEST.sha256'), encoding='utf-8') if l.strip()}
    files = [os.path.relpath(os.path.join(r, f), d) for r, _, fs in os.walk(d) for f in fs if f != 'MANIFEST.sha256' and '__pycache__' not in r]
    return set(files) == set(m) and all(sha(os.path.join(d, f)) == m[f] for f in files)
d8 = os.path.join(t, 'e8'); shutil.copytree(E, d8, ignore=shutil.ignore_patterns('__pycache__')); open(os.path.join(d8, 'LIMITS.md'), 'a').write('x')
level('L8 MANIFEST.sha256 lists every file with its sha256', man_ok(E), not man_ok(d8))
print(f"LADDER {'PASSED' if all(OK) else 'FAILED'}: {sum(OK)} of {len(OK)} levels")
sys.exit(0 if all(OK) else 1)
