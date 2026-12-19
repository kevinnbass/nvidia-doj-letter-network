"""Builds tables/ and record/ from the saved pages.
usage: python3 -B -I build/derive.py <entry_dir> <sources_dir>
<sources_dir> holds the company pages (kept outside the entry; record/third_party_pages.tsv gives each file's address and sha256).
Every count printed on a card is computed here into record/numbers.json; every quotation is found again in its saved page here, or the build stops."""
import csv, hashlib, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from derive_text import html_text

E, S = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
T = lambda *p: os.path.join(E, *p)
os.makedirs(T('tables'), exist_ok=True); os.makedirs(T('record'), exist_ok=True)


def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def norm(t): return re.sub(r'\s+', ' ', t.replace('\u2019', "'").replace('\u2018', "'").replace('\u201c', '"').replace('\u201d', '"'))


def w(path, header, data):
    with open(T(path), 'w', encoding='utf-8') as f:
        f.write('\t'.join(header) + '\n')
        for d in data: f.write('\t'.join(str(v).replace('\t', ' ').replace('\n', ' ') for v in d) + '\n')


# ---------- the pages
DEC = os.path.join(S, 'dec18', 'body.html')
LAUNCH = os.path.join(S, 'fetch', 'fable_5_2_launch.html')
XJUNE = os.path.join(S, 'x', '2064949876463645026.json')
PROS = T('pages', 'sec_424b4_anthropic_pp148-151.txt')
dec_raw = open(DEC, encoding='utf-8').read()
dec = norm(html_text(dec_raw))
launch_raw = open(LAUNCH, encoding='utf-8').read()
launch = norm(html_text(launch_raw))
xj = json.load(open(XJUNE)); xt = xj.get('tweet', xj); xtext = norm(xt.get('text', ''))
pros = norm(open(PROS, encoding='utf-8').read())
TEXTS = {'dec18': dec, 'launch': launch, 'x_june': xtext, 'prospectus': pros}
SRCNAME = {'dec18': 'Anthropic, "Expanding our safeguards on AI research", Dec. 18, 2026 (by Sam McCandlish, Co-Founder and Responsible Scaling Officer)',
           'launch': 'Anthropic, "Introducing Claude Fable 5.2 and Claude Mythos 5.2", Nov. 9, 2026',
           'x_june': '@ClaudeDevs (Anthropic), post of June 11, 2026',
           'prospectus': 'Anthropic PBC, prospectus (Form 424B4), dated Nov. 18, 2026, p. 148 (SEC EDGAR)'}

# the page's own dates, read from the page (never typed)
dec_date = re.search(r'"datePublished":"(\d{4}-\d{2}-\d{2})', dec_raw).group(1)
launch_date = re.search(r'<time dateTime="(\d{4}-\d{2}-\d{2})">', launch_raw).group(1)
import datetime; x_date = datetime.datetime.fromtimestamp(int(xt['created_timestamp']), datetime.timezone.utc).strftime('%Y-%m-%d')
author = re.search(r'By (Sam McCandlish, Co-Founder and Responsible Scaling Officer)', dec).group(1)

# ---------- every quotation used (id, quote, page, used on). Curly apostrophes normalised; printed straight.
Q = [
 ('S1a', "in June, we launched a safeguard that weakened Claude's responses without telling users when it affected their requests.", 'dec18', 'card 1 (crop K5); texts'),
 ('S1b', 'triggering the safeguard invisibly was the wrong choice.', 'dec18', 'card 1 (crop N7); texts'),
 ('S1c', 'We quickly updated it to visibly fall back to an earlier model', 'dec18', 'LIMITS.md'),
 ('S1x', 'Starting this week, flagged requests will visibly fall back to Opus 4.8', 'x_june', 'tables/steps.tsv (exact day of the visible fallback); LIMITS.md'),
 ('S2a', "Since launching Claude Fable 5.2, we've also made targeted changes to how we train publicly released models, in order to slow how quickly each new model improves at LLM research and development.", 'dec18', 'card 1 (crop N1); card 2; texts'),
 ('S2b', "They're part of the model itself, so they're always there.", 'dec18', 'card 2 (crop N4); texts'),
 ('S2c', 'when we disclosed them with the launch of Fable 5.2 in November', 'dec18', 'card 1 (crop N5); texts'),
 ('S2d', "I recognize we didn't go into detail on our training changes when we disclosed them with the launch of Fable 5.2 in November", 'dec18', 'texts'),
 ('S2L', "during the model's training, we took steps to limit advances in the specific research capabilities that could most directly accelerate AI development.", 'launch', 'tables/steps.tsv (exact day of step 2); texts'),
 ('S2L2', 'Fable 5.2 and Claude Mythos 5.2 perform at about the level of Opus 5.5.', 'launch', 'texts; LIMITS.md'),
 ('S2L3', 'We do not alter these capabilities as the model is being served to users (that is, at inference time).', 'launch', 'LIMITS.md'),
 ('S3a', "Starting with our next Opus model, we'll block work on LLM pretraining data, tokenizers, model architectures, optimizers, and scaling, at all model sizes.", 'dec18', 'card 1 (crop K3); texts'),
 ('S3b', 'The blocks will apply to all users by default', 'dec18', 'card 3 (crop K4); texts'),
 ('S3c', 'we expect to add more blocks to future models, possibly including on RL work.', 'dec18', 'card 2; texts'),
 ('C1', 'Both measures are designed to keep these models from advancing substantially beyond the capabilities of Claude Opus 5.5 in this area.', 'dec18', 'card 2 (crop N2); texts'),
 ('T1', 'Our internal research models do not have these limits', 'dec18', 'cards 1 and 2 (crop N3); texts'),
 ('T2', "our research models don't have the limits described above, so people might reasonably object that we're keeping a capability for ourselves.", 'dec18', 'card 2 (crop N6); texts'),
 ('P1', 'approximately 40 million customers, each with less than $100,000 of revenue on a TTM basis', 'prospectus', 'card 3 (crop P1); texts'),
 ('P2', 'and to more than 11,900 as of September 30, 2026', 'prospectus', 'card 3; texts'),
 ('L1', "Any blocks will be visible to the user, and when they're applied, users can continue blocked work on an earlier Claude model.", 'dec18', 'LIMITS.md'),
 ('L2', 'they come with commercial costs: they stop us from serving use cases that customers value.', 'dec18', 'LIMITS.md'),
 ('L3', "We aren't blocking all AI research.", 'dec18', 'LIMITS.md'),
 ('L4', 'When our models help us find a compute multiplier, we can guard it, test the models we build with it, and slow down if we need to.', 'dec18', 'LIMITS.md'),
 ('L5', "When a released model helps someone else find one, we can't do any of that.", 'dec18', 'LIMITS.md'),
 ('L6', 'we support laws that would apply to every frontier developer, including us, with waiting periods of perhaps 60–90 days and government power to block training runs or model releases.', 'dec18', 'LIMITS.md'),
 ('L7', "The blocks will apply to all users by default, partly because we often can't tell who's behind a request, and partly because compute multipliers spread quickly.", 'dec18', 'LIMITS.md'),
 ('L8', 'Most reinforcement learning (RL) and kernel work won\'t be blocked on our next Opus model', 'dec18', 'LIMITS.md'),
]
qrows = []
for qid, q, src, used in Q:
    i = TEXTS[src].find(norm(q))
    if i < 0: raise SystemExit(f'QUOTATION NOT FOUND in {src}: {q}')
    qrows.append((qid, q, src, SRCNAME[src], f'character {i} of the page text (build/derive_text.py)', 'yes', used))
w('record/quotes.tsv', ['id', 'quote', 'source', 'source_name', 'locator', 'found_by_script', 'used_on'], qrows)
QT = {r[0]: r[1] for r in qrows}

# ---------- the steps: the written rule. A STEP is a row that (1) names an action Anthropic took or announced on its RELEASED models,
# (2) carries a month or day printed by Anthropic itself, and (3) whose quotation was found above. Its own research models are not a step (they are the exempt tier).
MON = {m: i for i, m in enumerate(['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'], 1)}
month_june = re.search(r"in (June), we launched a safeguard", dec).group(1)
month_nov = re.search(r'launch of Fable 5\.2 in (November)', dec).group(1)
STEPS = [
 # step, label (what was done to the released model), month as the Dec. 18 page prints it, exact day where Anthropic's own page prints it, quotation ids, crops
 (1, 'Weakened without telling users', f'{month_june} 2026', f'not printed for the launch; the visible fallback: "Starting this week" in the post of {x_date}', ['S1a', 'S1b'], ['K5_dec18_june', 'N7_dec18_wrong_choice'], 'released'),
 (2, 'Trained to improve more slowly at AI research', f'{month_nov} 2026', launch_date, ['S2a', 'S2c', 'S2L'], ['N1_dec18_training_change', 'N5_dec18_november'], 'released'),
 (3, 'Next Opus: work on building LLMs blocked for all users', 'December 2026', dec_date, ['S3a', 'S3b'], ['K3_dec18_block', 'K4_dec18_all_users'], 'released'),
 (0, 'Exempt: its internal research models', 'December 2026', dec_date, ['T1', 'T2'], ['N3_dec18_internal_models', 'N6_dec18_keeping_a_capability'], 'internal (not a step)'),
]
srows = []
for st, lab, mon, day, qids, crops, which in STEPS:
    srows.append((st, lab, mon, day, which, ' | '.join(QT[q] for q in qids), ' '.join(qids), ' '.join(crops)))
w('tables/steps.tsv', ['step', 'label', 'month_as_anthropic_prints_it', 'exact_day_where_printed', 'models', 'quotations_word_for_word', 'quote_ids', 'crops'], srows)


def count_steps(rows):
    # the rule, applied to the table: models == released, a month printed, every quotation id present in record/quotes.tsv
    ok = [r for r in rows if r['models'] == 'released' and re.match(r'[A-Z][a-z]+ \d{4}$', r['month_as_anthropic_prints_it'])]
    months = [(int(r['month_as_anthropic_prints_it'].split()[1]), MON[r['month_as_anthropic_prints_it'].split()[0]]) for r in ok]
    span = (max(months)[0] - min(months)[0]) * 12 + max(months)[1] - min(months)[1] if months else 0
    return len(ok), span, ok


rows_read = list(csv.DictReader(open(T('tables', 'steps.tsv'), encoding='utf-8'), delimiter='\t'))
n_steps, span, ok = count_steps(rows_read)

# ---------- the rulebook: every version of the Usage Policy, the Commercial Terms and the Consumer Terms
SRC = [('Usage Policy', 'wb_console_aup_20230711.txt', 'Acceptable Use Policy v1.3, effective July 8, 2023 (capture of July 11, 2023)'),
       ('Usage Policy', 'aup_v20230915_archive', None), ('Usage Policy', 'aup_v20240606_archive', None), ('Usage Policy', 'aup_v20240626_archive', None),
       ('Usage Policy', 'aup_v20250915_archive', None), ('Usage Policy', 'aup_v20261112_archive', None), ('Usage Policy', 'aup_v20261208_archive', None),
       ('Commercial Terms', 'wb_console_terms_20230609.html', 'console Terms (capture of June 9, 2023)'),
       ('Commercial Terms', 'wb_console_terms_20231215.txt', 'console Terms v4.0, effective Sept. 6, 2023 (capture of Dec. 15, 2023)'),
       ] + [('Commercial Terms', f'ct_v{d}_archive', None) for d in ['20240103', '20240304', '20240501', '20240514', '20250224', '20250617']] \
    + [('Consumer Terms', f'cons_v{d}_archive', None) for d in ['20240203', '20240415', '20240501', '20240613', '20250219', '20250415', '20250501', '20251008']] \
    + [('Usage Policy', 'anthropic_legal_aup_live', 'live page saved Dec. 19, 2026'), ('Commercial Terms', 'anthropic_commercial_terms_live', 'live page saved Dec. 19, 2026')]


def read_version(rel):
    p = os.path.join(S, rel)
    if os.path.isdir(p):
        t = '\n'.join(open(os.path.join(p, f), encoding='utf-8', errors='replace').read() for f in ('text.txt',) if os.path.exists(os.path.join(p, f)))
        return t, os.path.join(p, 'body.html'), json.load(open(os.path.join(p, 'meta.json'))) if os.path.exists(os.path.join(p, 'meta.json')) else {}
    raw = open(p, encoding='utf-8', errors='replace').read()
    return (html_text(raw) if p.endswith('.html') else raw), p, {}


def effective(t):
    m = re.search(r'Effective\s*([A-Z][a-z]{2,8}\.? \d{1,2}, \d{4})', t)
    return m.group(1) if m else None


# a reserved right: a sentence in which Anthropic ("we", "Anthropic") gives itself power to change, limit, block, stop or degrade
# the Services, features, outputs, the model, or access to them. Classed by WHAT it acts on.
VERB = r"(modify|change|suspend|discontinue|limit|throttle|block|remove|stop offering|decrease|degrade|deprecate|restrict)"
RR = re.compile(r"\b(we|Anthropic|our products)\b(?:(?!\.\s)[^.]){0,80}?\b(may|reserve the right to|will)\b(?:(?!\.\s)[^.]){0,60}?\b" + VERB + r"\b", re.I)
NOT_RR = re.compile(r'modifications made by Customer|report information|negotiate in good faith|Version history|If you continue to access|We will not be liable', re.I)


def sentences(t):
    t = norm(t)
    return [s.strip() for s in re.split(r'(?<=[.;])\s+(?=[A-Z(])', t)]


def classify(s):
    if re.search(r'\bfees?\b', s, re.I): return 'fees'
    if 'Third-Party Content' in s: return 'content of third parties'
    if re.search(r'\b(your|Customer.s) access\b', s, re.I) and not re.search(r'modify, suspend, or discontinue the Services or your access', s, re.I):
        return 'access of a user or customer (conduct or account)'
    if re.search(r'\boutputs?\b', s, re.I): return 'outputs'
    return 'the Services or their features (for every user)'


rr_rows, vers = [], []
for doc, rel, name in SRC:
    t, fpath, meta = read_version(rel)
    eff = effective(norm(t)) or name
    if eff and re.match(r'[A-Z][a-z]{2} \d', eff) and eff[:3] not in ('May',):
        eff = {'Jan': 'Jan.', 'Feb': 'Feb.', 'Mar': 'March', 'Apr': 'April', 'Jun': 'June', 'Jul': 'July', 'Aug': 'Aug.', 'Sep': 'Sept.', 'Oct': 'Oct.', 'Nov': 'Nov.', 'Dec': 'Dec.'}[eff[:3]] + eff[3:]
    label = name or f'effective {eff}'
    vers.append((doc, rel, label, t, fpath, meta))
    seen = set()
    for s in sentences(t):
        if len(s) > 600 or NOT_RR.search(s) or not RR.search(s): continue
        if re.search(r'[éèàùçâêîôûäöüñ]|\b(des|und|der|para|pour)\b', s): continue
        if s in seen: continue
        seen.add(s)
        rr_rows.append((doc, label, classify(s), s))
w('tables/reserved_rights.tsv', ['document', 'version', 'acts_on', 'sentence_word_for_word'], rr_rows)

# the terms a card may call absent from every version; control: the same search in the Dec. 18 page
ABSENT = ['internal research model', 'research model', 'pretraining', 'LLM research', 'AI research', 'improve more slowly', 'slow how quickly', 'capabilities of',
          'weaken', 'degrade the model', 'train publicly released models']
arows = []
for term in ABSENT:
    hits = [v[2] + ' (' + v[0] + ')' for v in vers if term.lower() in norm(v[3]).lower()]
    arows.append((term, len(vers), len(hits), '; '.join(hits) or 'none', 'yes' if term.lower() in dec.lower() else 'no'))
w('tables/terms_in_every_version.tsv', ['term', 'versions_searched', 'versions_holding_it', 'which', 'control_found_in_dec18_page'], arows)

# the Usage Policy's own sentence on blocks
AU = 'Our products also include real-time safeguards that may block or limit certain outputs, but encountering a block does not by itself indicate a violation of the Usage Policy.'
au_in = [(v[0], v[2]) for v in vers if norm(AU) in norm(v[3])]
au_first = next(v for v in vers if v[1] == 'aup_v20261112_archive')
assert norm(AU) in norm(au_first[3]), 'the Usage Policy sentence on blocks is not in the version of Nov. 12, 2026 as quoted'
au_name = re.search(r'Legal center (Usage Policy)', norm(au_first[3])).group(1)
w('tables/block_sentence.tsv', ['document', 'version', 'sentence_word_for_word'], [(d, l, AU) for d, l in au_in])

# ---------- third-party pages (one row each; the page stays outside the entry)
third = [
 ('dec18/body.html', 'Anthropic news page', 'https://www.anthropic.com/news/expanding-safeguards-ai-research', '2026-12-19 (saved; page dated ' + dec_date + ')', os.path.getsize(DEC), sha(DEC),
  ' | '.join(QT[k] for k in ('S1a', 'S2a', 'S3a', 'S3b', 'C1', 'T1')), 'cards 1-3; crops K3 K4 K5 N1-N8; record/quotes.tsv'),
 ('fetch/fable_5_2_launch.html', 'Anthropic launch page', 'https://www.anthropic.com/claude-fable-and-mythos-5-2', '2026-12-19T22:01:16Z (page dated ' + launch_date + ')', os.path.getsize(LAUNCH), sha(LAUNCH),
  QT['S2L'], 'tables/steps.tsv (the day of step 2); LIMITS.md'),
 ('x/2064949876463645026.json', 'X post by @ClaudeDevs (FxTwitter JSON)', 'https://x.com/ClaudeDevs/status/2064949876463645026', '2026-12-19T05:42:35Z (post of ' + x_date + ')', os.path.getsize(XJUNE), sha(XJUNE),
  QT['S1x'], 'tables/steps.tsv; LIMITS.md'),
]
for doc, rel, label, t, fpath, meta in vers:
    third.append((os.path.relpath(fpath, S), f'Anthropic {doc}', meta.get('address', 'see the saved file'), meta.get('fetched_utc', label), os.path.getsize(fpath), sha(fpath),
                   AU if rel == 'aup_v20261112_archive' else 'reserved-rights sentences of tables/reserved_rights.tsv for this version', 'card 3 band; tables/reserved_rights.tsv'))
w('record/third_party_pages.tsv', ['saved_as', 'body', 'address', 'saved_utc', 'bytes', 'sha256', 'sentence_used', 'used_in', 'in_this_repository'],
  [r + ("not in this repository: the page is its owner's; fetch it from the address and compare the sha256",) for r in third])

# ---------- numbers (computed, never typed)
NUMW = {1: 'One', 2: 'Two', 3: 'Three', 4: 'Four', 5: 'Five', 6: 'Six', 7: 'Seven', 8: 'Eight', 9: 'Nine', 10: 'Ten', 11: 'Eleven', 12: 'Twelve'}
rr_versions = sorted({(r[0], r[1]) for r in rr_rows})
svc = [r for r in rr_rows if r[2].startswith('the Services')]
n = dict(
    steps=n_steps, steps_word=NUMW.get(n_steps, str(n_steps)), months=span, months_word=NUMW.get(span, str(span)).lower(),
    step_months=[r['month_as_anthropic_prints_it'] for r in ok], step_days=[r['exact_day_where_printed'] for r in ok], step_labels=[r['label'] for r in ok],
    dec_date=dec_date, launch_date=launch_date, x_date=x_date, author=author,
    customers=re.search(r'approximately (\d+) million customers', pros).group(1) + ' million',
    customers_100k=re.search(r'more than ([\d,]+) as of September 30, 2026', pros).group(1),
    versions_searched=len(vers), versions_not_live=sum(1 for v in vers if 'live' not in v[2]), live_pages=sum(1 for v in vers if 'live' in v[2]), reserved_rights_sentences=len(rr_rows), reserved_rights_distinct=len({r[3] for r in rr_rows}),
    versions_with_reserved_right=len(rr_versions),
    services_change_sentences=len(svc), versions_with_services_change=len({(r[0], r[1]) for r in svc if 'live' not in r[1]}), services_change_docs=sorted({r[0] for r in svc}),
    absent_terms=[a[0] for a in arows if a[2] == 0 and a[4] == 'yes'], present_terms=[a[0] for a in arows if a[2] > 0],
    block_sentence_versions=len(au_in), block_sentence_first=au_first[2], block_sentence_doc=au_name,
)
json.dump(n, open(T('record', 'numbers.json'), 'w'), indent=1)
w('tables/counts.tsv', ['count', 'value', 'computed_from'], [(k, v, 'build/derive.py') for k, v in n.items()])
print(json.dumps({k: n[k] for k in ('steps', 'months', 'versions_searched', 'reserved_rights_sentences', 'versions_with_reserved_right', 'services_change_sentences', 'absent_terms', 'present_terms', 'block_sentence_versions')}))
