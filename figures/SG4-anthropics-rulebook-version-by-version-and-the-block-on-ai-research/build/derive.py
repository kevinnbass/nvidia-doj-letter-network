"""Builds tables/ and record/ from the saved pages.
usage: python3 -B -I build/derive.py <entry_dir> <sources_dir>
<sources_dir> holds the company pages (kept outside the entry; see record/third_party_pages.tsv for each file's address and sha256).
Every count printed on a card is computed here into record/numbers.json."""
import hashlib, html, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

E, S = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
T = lambda *p: os.path.join(E, *p)

# One row per saved file. doc: UP = Usage Policy, CT = Commercial Terms (with the console Terms before them), CON = Consumer Terms (side line).
# version_key: files with the same key are one version (two captures of one text count once).
SRC = [
 # doc, version_key, file (relative to sources_dir), kind, capture date, address
 ('UP', 'UP 2023-07-08', 'wb_console_aup_20230711.txt', 'Archive capture', '2023-07-11', 'https://web.archive.org/web/20230711140126id_/https://console.anthropic.com/legal/aup'),
 ('UP', 'UP 2023-07-08', 'wb_console_aup_20230913.txt', 'Archive capture', '2023-09-13', 'https://web.archive.org/web/20230913014243id_/https://console.anthropic.com/legal/aup'),
 ('UP', 'UP 2023-09-15', 'aup_v20230915_archive', "Anthropic's legal archive", None, None),
 ('UP', 'UP 2024-06-06', 'aup_v20240606_archive', "Anthropic's legal archive", None, None),
 ('UP', 'UP 2024-06-26', 'aup_v20240626_archive', "Anthropic's legal archive", None, None),
 ('UP', 'UP 2025-09-15', 'aup_v20250915_archive', "Anthropic's legal archive", None, None),
 ('UP', 'UP 2026-11-12', 'aup_v20261112_archive', "Anthropic's legal archive", None, None),
 ('UP', 'UP 2026-12-08', 'aup_v20261208_archive', "Anthropic's legal archive", None, None),
 ('UP', 'live', 'anthropic_legal_aup_live', 'live page', None, None),
 ('CT', 'CT console 2023-06-09', 'wb_console_terms_20230609.html', 'Archive capture', '2023-06-09', 'https://web.archive.org/web/20230609055239id_/https://console.anthropic.com/legal/terms'),
 ('CT', 'CT console v4.0 2023-09-06', 'wb_console_terms_20231215.txt', 'Archive capture', '2023-12-15', 'https://web.archive.org/web/20231215131422id_/https://console.anthropic.com/legal/terms'),
 ('CT', 'CT 2024-01-03', 'ct_v20240103_archive', "Anthropic's legal archive", None, None),
 ('CT', 'CT 2024-03-04', 'ct_v20240304_archive', "Anthropic's legal archive", None, None),
 ('CT', 'CT 2024-05-01', 'ct_v20240501_archive', "Anthropic's legal archive", None, None),
 ('CT', 'CT 2024-05-14', 'ct_v20240514_archive', "Anthropic's legal archive", None, None),
 ('CT', 'CT 2025-02-24', 'ct_v20250224_archive', "Anthropic's legal archive", None, None),
 ('CT', 'CT 2025-06-17', 'ct_v20250617_archive', "Anthropic's legal archive", None, None),
 ('CT', 'live', 'anthropic_commercial_terms_live', 'live page', None, None),
] + [('CON', 'CON ' + d, f'cons_v{d.replace("-", "")}_archive', "Anthropic's legal archive", None, None)
     for d in ['2024-02-03', '2024-04-15', '2024-05-01', '2024-06-13', '2025-02-19', '2025-04-15', '2025-05-01', '2025-10-08']]
DOCNAME = {'UP': 'Usage Policy', 'CT': 'Commercial Terms', 'CON': 'Consumer Terms (side line, not counted)'}

CLASS = {
 'C1_competing': re.compile(r'compet', re.I),
 'C2_train_on_outputs': re.compile(r'train\w*\s+(an\s+)?(AI|competing AI|any artificial)|model scraping|model distillation|train any artificial', re.I),
}
# The research search: every term below is looked for in every version, in both live pages, and (control) in the Dec. 18 page.
RESEARCH_TERMS = ['pretraining', 'pre-training', 'AI research', 'LLM research', 'research and development', 'tokenizer', 'model architecture',
                  'optimizer', 'scaling', 'compute multiplier', 'frontier LLM development', 'LLM development']


def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()


from derive_text import html_text


def read(rel):
    p = os.path.join(S, rel)
    if os.path.isdir(p):
        parts = [open(os.path.join(p, f), encoding='utf-8', errors='replace').read() for f in ('text.txt', 'spans.txt') if os.path.exists(os.path.join(p, f))]
        meta = json.load(open(os.path.join(p, 'meta.json'))) if os.path.exists(os.path.join(p, 'meta.json')) else {}
        body = os.path.join(p, 'body.html')
        return '\n'.join(parts), meta, body, sha(body)
    raw = open(p, encoding='utf-8', errors='replace').read()
    txt = html_text(raw) if p.endswith('.html') else raw
    return txt, {}, p, sha(p)


def english(lines):
    # the archive pages carry translations; keep lines that read as English (ASCII letters dominate, no accented-language markers)
    return [l for l in lines if not re.search(r'[éèàùçâêîôûäöüñ¿¡«»]|\b(des|les|und|der|die|del|los|las|para|pour|nicht)\b', l)]


def effective(txt):
    m = re.search(r'Effective\s*\n?\s*([A-Z][a-z]{2,8}\.? \d{1,2}, \d{4})', txt)
    return m.group(1) if m else 'not printed on the capture'


C1_RX = [re.compile(r'To develop any products or services that (?:supplant or )?compete with our Services[^.]*\.'),
         re.compile(r'Customer may not and must not attempt to \(a\) access the Services to build a competing product or service[^;]*;')]
C2_RX = [re.compile(r'(?:Utilize|Unauthorized utilization of|Utilization of|Use) (?:prompts and results|prompts and completions|inputs and outputs|outputs) to train an AI model \(e\.g\.,[^)]*\)(?: without prior authorization from Anthropic)?')]


def flat(txt): return re.sub(r'\s+', ' ', txt)


NAMES = {'UP': ('Acceptable Use Policy', 'Usage Policy'), 'CT': ('Commercial Terms of Service', 'Terms of Service'), 'CON': ('Consumer Terms of Service', 'Terms of Service')}
def printed_name(txt, doc):
    # the name the version prints for itself: whichever of its document's names stands first in its text
    t = flat(txt); pos = [(t.find(n), n) for n in NAMES[doc] if t.find(n) >= 0]
    return min(pos)[1] if pos else 'not found in the text'


def clause_lines(txt, rxs):
    out = []
    for rx in rxs:
        for m in rx.findall(flat(txt)):
            if m not in out: out.append(m)
    return out


def research_hits(txt):
    low = txt.lower()
    return {t: low.count(t.lower()) for t in RESEARCH_TERMS}


rows, third = [], []
for doc, vkey, rel, kind, cap, addr in SRC:
    txt, meta, fpath, h = read(rel)
    cap = cap or (meta.get('fetched_utc', '')[:10] + ' (saved)')
    addr = addr or meta.get('address', '')
    eff = effective(txt)
    c1 = clause_lines(txt, C1_RX)
    c2 = clause_lines(txt, C2_RX) or [c for c in c1 if 'train' in c]   # in the Terms the training bar sits inside the competing clause
    full = txt   # the document's own text (text.txt and spans.txt of the page; the capture's text): the site's menus and scripts are not the rulebook
    rh = research_hits(full)
    # 'scaling' and 'optimizer' are generic words; a hit counts only if it is in an English line that also names AI, a model or research
    eng = '\n'.join(english(full.split('\n')))
    research_lines = [l for l in eng.split('\n') if any(t.lower() in l.lower() for t in RESEARCH_TERMS) and re.search(r'\b(AI|model|models|LLM|research)\b', l)]
    rows.append(dict(printed_name=printed_name(txt, doc), doc=doc, version_key=vkey, file=rel, kind=kind, capture=cap, address=addr, sha256=h, effective_as_printed=eff,
                     c1=c1, c2=c2, research_hits=rh, research_lines=research_lines, text=txt))
    third.append((os.path.basename(fpath) if not os.path.isdir(os.path.join(S, rel)) else rel + '/body.html', DOCNAME[doc], addr, meta.get('fetched_utc', cap), os.path.getsize(fpath), h))

# versions: distinct version keys of UP and CT, live pages excluded (each compared with its last version below)
counted = [r for r in rows if r['doc'] in ('UP', 'CT') and r['version_key'] != 'live']
vkeys = list(dict.fromkeys(r['version_key'] for r in counted))
dup_caps = {k: [r['file'] for r in counted if r['version_key'] == k] for k in vkeys}
two_caps = {k: v for k, v in dup_caps.items() if len(v) > 1}
# two captures of one version must hold the same clauses to count once
for k, files in two_caps.items():
    rr = [r for r in counted if r['version_key'] == k]
    assert all(r['c1'] == rr[0]['c1'] and r['c2'] == rr[0]['c2'] and r['effective_as_printed'] == rr[0]['effective_as_printed'] for r in rr), k

os.makedirs(T('tables'), exist_ok=True); os.makedirs(T('record'), exist_ok=True)


def cell(x): return ' || '.join(x) if x else 'none in text'


def w(path, header, data):
    with open(T(path), 'w', encoding='utf-8') as f:
        f.write('\t'.join(header) + '\n')
        for d in data: f.write('\t'.join(str(v).replace('\t', ' ').replace('\n', ' ') for v in d) + '\n')

# A1 versions.tsv
vrows = []
for r in rows:
    counted_as = ('counted' if r['version_key'] in vkeys and r['file'] == dup_caps[r['version_key']][0] else
                  'same version as the row above (second capture; counted once)' if r['version_key'] in vkeys else
                  'live page of Dec. 19, 2026 (compared with the last version; not counted)' if r['version_key'] == 'live' else 'side line, not counted')
    vrows.append((DOCNAME[r['doc']], r['version_key'], r['printed_name'], r['effective_as_printed'], r['kind'], r['capture'], r['address'], r['sha256'], counted_as))
w('tables/versions.tsv', ['document', 'version', 'name_the_version_prints', 'effective_as_the_page_prints_it', 'kind', 'capture_or_saved_date', 'address', 'sha256_of_saved_file', 'counted_as'], vrows)

# A2 clauses.tsv: per version, the clause word for word; status against the previous version of the same document
crows, changes = [], []
prev = {}
for r in rows:
    for cls, key in (('competing', 'c1'), ('training on outputs', 'c2')):
        cur = r[key]; p = prev.get((r['doc'], cls))
        status = 'first held' if p is None else ('same' if cur == p[0] else 'CHANGED')
        if r['version_key'] == 'live': status = 'live page: ' + ('same as last version' if cur == p[0] else 'DIFFERS from last version')
        if status == 'CHANGED' and r['doc'] in ('UP', 'CT'):
            changes.append((DOCNAME[r['doc']], cls, p[1], cell(p[0]), r['version_key'], cell(cur)))
        crows.append((DOCNAME[r['doc']], r['version_key'], r['effective_as_printed'], cls, status, cell(cur)))
        if r['version_key'] != 'live': prev[(r['doc'], cls)] = (cur, r['version_key'])
    hits = sum(r['research_hits'].values())
    crows.append((DOCNAME[r['doc']], r['version_key'], r['effective_as_printed'], 'AI research (search)', f'{len(r["research_lines"])} lines on AI research; raw term counts ' +
                  ', '.join(f'{k}={v}' for k, v in r['research_hits'].items() if v), cell(r['research_lines'])))
w('tables/clauses.tsv', ['document', 'version', 'effective_as_printed', 'clause', 'status', 'wording_word_for_word'], crows)
w('tables/clause_changes.tsv', ['document', 'clause', 'version_before', 'wording_before', 'version_after', 'wording_after'], changes)

# research search with its control
dec = read('dec18')
dec_txt = dec[0]
dec_hits = research_hits(dec_txt)
srows = [(DOCNAME[r['doc']], r['version_key'], ';'.join(RESEARCH_TERMS), len(r['research_lines']), cell(r['research_lines'])) for r in rows]
srows.append(('CONTROL: Anthropic, Dec. 18, 2026 page', 'Dec. 18, 2026', ';'.join(RESEARCH_TERMS), sum(1 for t, v in dec_hits.items() if v), ', '.join(f'{k}={v}' for k, v in dec_hits.items() if v)))
w('tables/research_search.tsv', ['document', 'version', 'terms_searched', 'lines_on_ai_research (control: terms found)', 'lines_or_counts'], srows)
third.append(('dec18/body.html', 'Anthropic news page', 'https://www.anthropic.com/news/expanding-safeguards-ai-research', '2026-12-18', os.path.getsize(dec[2]), dec[3]))
xp = os.path.join(S, 'x', '2064949876463645026.json')
xj = json.load(open(xp)); xt = xj.get('tweet', xj)
third.append(('x/2064949876463645026.json', 'X post by @ClaudeDevs (FxTwitter JSON)', 'https://x.com/ClaudeDevs/status/2064949876463645026', '2026-12-19T05:42:35Z', os.path.getsize(xp), sha(xp)))

# A3 timeline: each dated fact with its source and line
def find_line(txt, s):
    for probe in (s, s[:40], s[:25]):
        for i, l in enumerate(txt.split('\n'), 1):
            if probe in re.sub(r'\s+', ' ', l): return i
    raise SystemExit(f'NOT FOUND: {s[:60]}')

R = {r['version_key']: r for r in rows if r['version_key'] != 'live'}
def first(doc, cls):
    for r in rows:
        if r['doc'] == doc and r[cls]: return r
pros = open(T('pages', 'sec_424b4_anthropic_pp148-151.txt'), encoding='utf-8').read()
DEC_BLOCK = 'Starting with our next Opus model, we’ll block work on LLM pretraining data, tokenizers, model architectures, optimizers, and scaling, at all model sizes.'
DEC_ALL = 'The blocks will apply to all users by default'
DEC_JUNE = 'in June, we launched a safeguard that weakened Claude’s responses without telling users when it affected their requests.'
X_INVIS = 'We went with invisible safeguards for this reason—and that was the wrong tradeoff.'
X_VIS = 'We’re rolling out changes to make Fable 5’s safeguards for frontier LLM development visible.'
AU1 = 'encountering a block does not by itself indicate a violation of the Usage Policy'
P40 = 'approximately 40 million customers, each with less than $100,000 of revenue on a'
P119 = 'and to more than 11,900 as of September 30, 2026'
P57 = 'approximately 5% to 7% of our revenue for the nine months ended'
xtext = xt.get('text', '')
for s in (X_INVIS, X_VIS): assert s in xtext, s
tl = []
def add(date, fact, src, line): tl.append((date, fact, src, line))
r0 = first('CT', 'c1'); add('2023-06-09', 'Console Terms (capture): ' + r0['c1'][0], r0['address'], 'clause line in saved file sha256 ' + r0['sha256'][:12])
r0 = R['UP 2023-07-08']; add('2023-07-08', f'Usage Policy v1.3 effective {r0["effective_as_printed"]}: ' + r0['c2'][0], r0['address'], 'line ' + str(find_line(r0['text'], r0['c2'][0])))
for ch in changes:
    add(R[ch[4]]['version_key'].split()[-1] if ch[4] in R else ch[4], f'{ch[0]}, {ch[1]} clause changed: "{ch[3]}" -> "{ch[5]}"', R[ch[4]]['address'], 'line ' + str(find_line(R[ch[4]]['text'], ch[5].split(' || ')[0])))
add('2026-06-11', '@ClaudeDevs: "' + X_VIS + '"', 'https://x.com/ClaudeDevs/status/2064949876463645026', 'post text')
add('2026-06-11', '@ClaudeDevs: "' + X_INVIS + '"', 'https://x.com/ClaudeDevs/status/2064949876463645026', 'post text')
r0 = R['UP 2026-11-12']; add('2026-11-12', 'Usage Policy: "' + AU1 + '"', r0['address'], 'line ' + str(find_line(r0['text'], AU1)))
add('2026-11-18', 'Prospectus (dated Nov. 18, 2026), p. 148: "' + P40 + ' TTM basis" (as of Sept. 30, 2026); and "' + P119 + '" (customers with $100,000 or more)', 'SEC EDGAR 424B4, pages/sec_424b4_anthropic_pp148-151.txt', f'lines {find_line(pros, P40)} and {find_line(pros, P119)}')
add('2026-11-18', 'Prospectus, p. 150: revenue from customers later found in violation of "our usage policy or commercial terms": "' + P57 + ' September 30, 2026"', 'SEC EDGAR 424B4, pages/sec_424b4_anthropic_pp148-151.txt', f'line {find_line(pros, P57)}')
add('2026-12-18', 'Anthropic page: "' + DEC_JUNE + '"', 'https://www.anthropic.com/news/expanding-safeguards-ai-research', 'line ' + str(find_line(dec_txt, DEC_JUNE)))
add('2026-12-18', 'Anthropic page: "' + DEC_BLOCK + '"', 'https://www.anthropic.com/news/expanding-safeguards-ai-research', 'line ' + str(find_line(dec_txt, DEC_BLOCK)))
add('2026-12-18', 'Anthropic page: "' + DEC_ALL + '"', 'https://www.anthropic.com/news/expanding-safeguards-ai-research', 'line ' + str(find_line(dec_txt, DEC_ALL)))
tl.sort(key=lambda x: x[0])
w('tables/timeline.tsv', ['date', 'fact_word_for_word', 'source', 'where'], tl)

# third-party pages: one row each, sentence used
USED = {'wb_console_aup_20230711.txt': ('Utilize prompts and results to train an AI model (e.g., “model scraping”).', 'card 1, card 2 crop K1'),
        'aup_v20250915_archive/body.html': ('Utilization of inputs and outputs to train an AI model (e.g., “model scraping” or “model distillation”) without prior authorization from Anthropic', 'card 1, card 2 crop K2'),
        'aup_v20261112_archive/body.html': (AU1, 'LIMITS.md; card 1 (clause row)'),
        'dec18/body.html': (DEC_BLOCK + ' | ' + DEC_ALL + ' | ' + DEC_JUNE, 'cards 1-3, crops K3 K4 K5'),
        'x/2064949876463645026.json': (X_INVIS, 'tables/timeline.tsv; texts')}
w('record/third_party_pages.tsv', ['saved_as', 'body', 'address', 'saved_utc', 'bytes', 'sha256', 'sentence_used', 'used_in', 'in_this_repository'],
  [(a, b, c, d, e, f, USED.get(a, ('the clause lines of tables/clauses.tsv for this version', 'card 1 count'))[0], USED.get(a, ('', 'card 1; tables/clauses.tsv'))[1],
    "not in this repository: the page is its owner's; fetch it from the address and compare the sha256") for a, b, c, d, e, f in third])

# numbers for the cards (computed, never typed)
up = [k for k in vkeys if k.startswith('UP')]; ct = [k for k in vkeys if k.startswith('CT')]
first_of = lambda k: next(r for r in counted if r['version_key'] == k)
n = dict(
    versions=len(vkeys), up_versions=len(up), ct_versions=len(ct), captures_counted_once=sum(len(v) - 1 for v in two_caps.values()),
    with_competing=sum(1 for k in vkeys if first_of(k)['c1']), with_training=sum(1 for k in vkeys if first_of(k)['c2']),
    with_either=sum(1 for k in vkeys if first_of(k)['c1'] or first_of(k)['c2']),
    with_research=sum(1 for k in vkeys if first_of(k)['research_lines']),
    live_with_research=sum(1 for r in rows if r['version_key'] == 'live' and r['research_lines']),
    control_terms_found_dec18=sum(1 for v in dec_hits.values() if v), control_pretraining_count_dec18=dec_hits['pretraining'],
    changes_training=sum(1 for c in changes if c[1] == 'training on outputs'), changes_competing=sum(1 for c in changes if c[1] == 'competing'),
    first_year=min(first_of(k)['version_key'].split()[-1][:4] for k in vkeys),
    customers_40m=re.search(r'approximately (\d+) million customers', pros).group(1) + ' million',
    customers_100k=re.search(r'more than ([\d,]+) as of September 30, 2026', pros).group(1),
    up_names=sorted({r['printed_name'] for r in counted if r['doc'] == 'UP'}),
    up_first_name=next(r['printed_name'] for r in counted if r['doc'] == 'UP'),
    pct_violation=re.search(r'approximately (\d+% to \d+%) of our revenue', pros).group(1),
)
n['marks'] = [dict(version=first_of(k)['version_key'], doc=first_of(k)['doc'], date=first_of(k)['version_key'].split()[-1],
                   c1=bool(first_of(k)['c1']), c2=bool(first_of(k)['c2']), research=bool(first_of(k)['research_lines']),
                   c1_changed=any(c[4] == k and c[1] == 'competing' for c in changes), c2_changed=any(c[4] == k and c[1] == 'training on outputs' for c in changes))
              for k in vkeys]
json.dump(n, open(T('record', 'numbers.json'), 'w'), indent=1)
w('tables/counts.tsv', ['count', 'value', 'computed_from'], [(k, v, 'build/derive.py over tables/versions.tsv and tables/clauses.tsv') for k, v in n.items() if k != 'marks'])
print(json.dumps({k: v for k, v in n.items() if k != 'marks'}))
