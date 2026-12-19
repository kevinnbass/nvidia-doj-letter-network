"""Builds every table of the entry from pages/ (government files), the lake rows saved in tables/lake_*.tsv,
tables/in_ca_lists_sb53.tsv, and the third-party pages kept outside the entry (named in record/third_party_pages.tsv).
usage: python3 -B -I build/derive.py <entry_dir> <folder of the third-party pages>
Writes tables/presence.tsv, presence_rule.tsv, presence_counts.tsv, people.tsv, funders.tsv, funders_totals.tsv,
funders_base_rate.tsv, own_words.tsv, timeline.tsv, ca_source_by_analysis.tsv and record/numbers.json."""
import csv, glob, html, json, os, re, sys, zipfile, collections, datetime

E, OUT = sys.argv[1], sys.argv[2]
P = lambda *p: os.path.join(E, *p)
N = {}


def rtsv(path):
    with open(path, encoding='utf-8') as f:
        lines = [l for l in f if not l.startswith('#') and not re.match(r'^\(\d+ rows?\)\s*$', l)]
    return list(csv.DictReader(lines, delimiter='\t'))


def wtsv(name, header, rows, rule):
    with open(P('tables', name), 'w', encoding='utf-8', newline='') as f:
        f.write('# ' + rule + '\n')
        w = csv.writer(f, delimiter='\t', lineterminator='\n')
        w.writerow(header)
        for r in rows: w.writerow(r)


def norm(s):
    s = (s or '').lower(); s = re.sub(r'\(.*?\)', '', s); s = re.sub(r'[^a-z0-9 ]', ' ', s)
    s = re.sub(r'\b(inc|llc|l l c|corp|corporation|pbc|the|co|company|ltd)\b', ' ', s)
    return ' '.join(s.split())


# the name rule: printed variants joined only where written here; everything else by its normalised printed name
ALIASES = [
    (r'^encode( justice| ai)?$', 'Encode'),
    (r'^secure ai project$', 'Secure AI Project'),
    (r'^economic security (california|ca) action$', 'Economic Security California Action'),
    (r'^openai( opco)?$', 'OpenAI'),
    (r'^(technet|technet technology network|technology network aka technet|technet technology network)$', 'TechNet'),
    (r'^transparency coalition( ai)?$', 'Transparency Coalition'),
    (r'^design it for us', 'Design It For Us'),
    (r'^anthropic$', 'Anthropic'),
    (r'^chamber of progress$', 'Chamber of Progress'),
    (r'^future of life institute$', 'Future of Life Institute'),
    (r'^computer and communications industry association$', 'Computer and Communications Industry Association'),
    (r'^consumer technology association$', 'Consumer Technology Association'),
    (r'^redwood research$', 'Redwood Research'),
]
NAMED = ['Economic Security California Action', 'Encode', 'Secure AI Project']


def key(name):
    n = norm(name)
    for pat, k in ALIASES:
        if re.search(pat, n): return k
    return n


# ---------- California: the 14 analyses of SB 53 ----------
def docx_paras(path):
    with zipfile.ZipFile(path) as z: x = z.read('word/document.xml').decode('utf-8')
    paras = []
    for p in re.findall(r'(?s)<w:p[ >].*?</w:p>', x):
        t = ''.join(re.findall(r'<w:t[^>]*>([^<]*)</w:t>', p))
        paras.append(' '.join(html.unescape(t).split()))
    return paras


ANALYSES = sorted(glob.glob(P('pages', 'ca', 'ANALYSIS__*.docx')))
TEXT = {os.path.basename(a)[:-5]: docx_paras(a) for a in ANALYSES}
N['ca_analyses'] = len(TEXT)
presence = []
SRC_PAT = re.compile(r'\b(sponsor|sponsors|sponsored|co-sponsor|co-sponsors|source|co-source)\b', re.I)
GROUP_PAT = {'Economic Security California Action': r'Economic Security California Action',
             'Encode': r'\bEncode\b', 'Secure AI Project': r'Secure AI Project'}
src_rows = []
for a, paras in TEXT.items():
    date = a.split('__')[1]
    for g, gp in GROUP_PAT.items():
        hit = ''
        for i, p in enumerate(paras):
            if re.search(gp, p, re.I) and SRC_PAT.search(p):
                hit = f'paragraph {i + 1}: {p[:160]}'; break
            if p.strip().upper().startswith('SOURCE:'):
                block = ' '.join(paras[i:i + 4])
                if re.search(gp, block, re.I) and re.search(gp, block[:200], re.I):
                    hit = f'paragraph {i + 1} (SOURCE: block): {block[:160]}'; break
        src_rows.append([a, date, g, 'yes' if hit else 'no', hit])
        if hit:
            presence.append([g, 'CA', 'named as source or sponsor in a legislative analysis of SB 53', 'yes', g, date,
                             'source/sponsor', 'pages/ca/' + a + '.docx', hit.split(':')[0]])
wtsv('ca_source_by_analysis.tsv', ['analysis', 'date', 'group', 'named_as_source_or_sponsor', 'where'], src_rows,
     'one row per analysis of SB 53 held (pages/ca/) and named group: does a paragraph name the group with sponsor/source wording, or does a SOURCE: block list it')
for g in NAMED:
    N[f'ca_source_{g}'] = sum(1 for r in src_rows if r[2] == g and r[3] == 'yes')
N['ca_source_all_three'] = sum(1 for a in TEXT if all(any(r[0] == a and r[2] == g and r[3] == 'yes' for r in src_rows) for g in NAMED))

ca_missing = []
for r in rtsv(P('tables', 'in_ca_lists_sb53.tsv')):
    a = r['analysis_file']; nm = r['name_as_printed']
    core = re.sub(r'\s*\(.*?\)\s*', ' ', nm).strip()
    found = a in TEXT and any(core.lower() in p.lower() for p in TEXT[a])
    if not found: ca_missing.append(nm); continue
    lst = r['list']
    kind = ('listed in support in a legislative analysis of SB 53' if lst.startswith('support') and 'amended' not in lst else
            'listed in opposition in a legislative analysis of SB 53' if lst.startswith('oppos') and 'amended' not in lst else
            'listed with amendments asked (support if amended / oppose unless amended)')
    presence.append([key(nm), 'CA', kind, 'yes', nm, r['analysis_date'], lst, 'pages/ca/' + a + '.docx', 'list entry ' + r['position_in_list']])
N['ca_list_entries_not_found_in_docx'] = len(ca_missing)

for r in rtsv(P('tables', 'lake_ca_f635_rows.tsv')):
    d = datetime.datetime.strptime(r['from_date'].split(' ')[0], '%m/%d/%Y').date()
    if d < datetime.date(2025, 1, 1) or not re.search(r'SB ?53\b', r['lby_actvty'] or ''): continue
    presence.append([key(r['filer_naml']), 'CA', 'lobbying report (Cal-Access Form 635) naming SB 53', 'yes', r['filer_naml'],
                     d.isoformat(), (r['lby_actvty'] or '').strip()[:120], 'lake.ca_cal_access_cvr_lobby_disclosure_cd',
                     f"filing_id {r['filing_id']} amend {r['amend_id']}"])

# ---------- Illinois: SB 315 witness slips and the register ----------
slips = []
for f in sorted(glob.glob(P('pages', 'il', '*.dat'))):
    with open(f, encoding='utf-8-sig') as h:
        rows = list(h)
    for i, l in enumerate(rows[1:], start=2):
        p = l.rstrip('\n').split('|')
        if len(p) < 7: continue
        org = p[3] or p[2]
        slips.append((os.path.basename(f), i, p))
        presence.append([key(org), 'IL', f'witness slip on SB 315: {p[4]}', 'yes', org, p[6][:10], f'{p[1]}; {p[5]}',
                         'pages/il/' + os.path.basename(f), f'line {i}'])
N['il_slip_rows'] = len(slips)
for r in rtsv(P('tables', 'lake_il_register_rows.tsv')):
    org = r['client_name'] or r['ent_name']
    presence.append([key(org), 'IL', 'lobbying registration (no bill printed)', 'no', org, r['ent_reg_year'],
                     f"{r['ent_name']}{' for ' + r['client_name'] if r['client_name'] else ' (in-house)'}; {r['lobbyist_lname']}, {r['lobbyist_fname']}",
                     'lake.qd_il_lobby_9xbi_x7x8', f"lobbyist_id {r['lobbyist_id']}"])

# ---------- New York: bi-monthly reports naming the RAISE numbers, and the register ----------
RA = re.compile(r'^(A6453|S6953|A9449|S8828)(-?[A-C])?$|^(THE )?RAISE( ACT)?$')
ny_seen = set()
for f in ['state_t9kf_2025_bills_grouped.json', 'state_t9kf_2026_bills_grouped.json']:
    for i, r in enumerate(json.load(open(P('pages', 'ny', f), encoding='utf-8'))):
        fin = (r.get('focus_identifying_number') or '').strip().upper()
        if not RA.match(fin): continue
        if fin in ('A9449', 'S8828') and r['reporting_year'] == '2025': continue
        k = (r['form_submission_id'], fin)
        if k in ny_seen: continue
        ny_seen.add(k)
        firm = r['principal_lobbyist_name']; cl = r['contractual_client_name']
        presence.append([key(cl), 'NY', 'lobbying report (bi-monthly) naming the RAISE Act', 'yes', cl,
                         f"{r['reporting_year']} {r['reporting_period']}", f"{fin}; {'in-house' if norm(firm) == norm(cl) else firm}",
                         'pages/ny/' + f, f"form_submission_id {r['form_submission_id']} (array item {i})"])
for r in rtsv(P('tables', 'lake_ny_register_rows.tsv')):
    cl = r['contractual_client_name']
    presence.append([key(cl), 'NY', 'lobbying registration (no bill printed)', 'no', cl, r['contract_start_date'][:10],
                     f"{r['principal_lobbyist_name']}; {r['focus_identifying_number']}", 'lake.ny_lobby_se5j_cmbb', r['unique_id'][:40]])

wtsv('presence.tsv', ['organisation', 'state', 'kind_of_record', 'names_the_bill', 'name_as_printed', 'date_or_period', 'detail', 'source', 'line_or_id'],
     presence, 'one row per organisation, State and record line, as printed; organisation = the name rule of tables/presence_rule.tsv')

rule = [
    ['in_a_States_record', 'An organisation is in a State\'s record when at least one row of tables/presence.tsv puts it there, from: CA the 14 analyses of SB 53 held in pages/ca/ (source, sponsor or list entry) and Cal-Access Form 635 reports of 2025-26 naming SB 53; IL the five SB 315 witness-slip exports in pages/il/ and the lobbyist register of 2025-26; NY the State\'s bi-monthly lobbying reports naming A6453, S6953 (any letter), RAISE or (2026 only) A9449 or S8828, in pages/ny/, and the register of 2025-26.'],
    ['names_the_bill', 'A row names the bill when the record prints the bill\'s number or name: the analyses (they are about SB 53), the Form 635 activity line, the witness slip (filed on SB 315), the NY report\'s focus number. A registration prints no bill and counts as presence only.'],
    ['name_rule', 'Printed names are lower-cased, stripped of punctuation, of words in brackets and of inc/llc/corp/corporation/pbc/the/co/company/ltd; then joined only by the aliases in build/derive.py ALIASES (Encode = Encode, Encode Justice, Encode AI, Encode AI Corporation; OpenAI = OpenAI, OpenAI OpCo; TechNet = TechNet, Technology Network aka TechNet). Economic Security Project Action, Economic Security Project, Inc. and Transparency Coalition Action Fund are kept apart from Economic Security California Action and Transparency Coalition: different printed names.'],
    ['firms', 'A lobbying firm\'s row counts for its client, never for the firm.'],
    ['what_it_does_not_count', 'A row shows presence in a record. No record read prints who wrote any text.'],
]
wtsv('presence_rule.tsv', ['rule', 'text'], rule, 'the rule a reader applies to tables/presence.tsv to get tables/presence_counts.tsv')

# ---------- counts ----------
by = collections.defaultdict(lambda: collections.defaultdict(set))
for r in presence: by[r[0]][r[1]].add((r[2], r[3]))
counts = []
for org, st in by.items():
    bill_states = [s for s in ('CA', 'IL', 'NY') if any(nb == 'yes' for _, nb in st.get(s, ()))]
    any_states = [s for s in ('CA', 'IL', 'NY') if s in st]
    kinds = {s: '; '.join(sorted({k for k, _ in st[s]})) for s in st}
    counts.append([org, len(bill_states), '+'.join(bill_states), len(any_states), '+'.join(any_states),
                   'yes' if org in NAMED else 'no', kinds.get('CA', ''), kinds.get('IL', ''), kinds.get('NY', '')])
counts.sort(key=lambda r: (-r[3], -r[1], r[5] != 'yes', r[0]))
wtsv('presence_counts.tsv', ['organisation', 'n_states_naming_the_bill', 'states_naming_the_bill', 'n_states_any_record', 'states_any_record',
                             'named_as_source_in_CA', 'CA_kinds', 'IL_kinds', 'NY_kinds'], counts,
     'counts of tables/presence.tsv by organisation under tables/presence_rule.tsv')
N['orgs_total'] = len(counts)
N['orgs_three_any'] = sum(1 for r in counts if r[3] == 3)
N['orgs_two_any'] = sum(1 for r in counts if r[3] == 2)
N['orgs_one_any'] = sum(1 for r in counts if r[3] == 1)
N['orgs_three_bill'] = sum(1 for r in counts if r[1] == 3)
N['orgs_two_bill'] = sum(1 for r in counts if r[1] == 2)
N['orgs_three_bill_names'] = [r[0] for r in counts if r[1] == 3]
N['orgs_three_any_names'] = [r[0] for r in counts if r[3] == 3]
N['orgs_two_any_names'] = [r[0] for r in counts if r[3] == 2]
N['named_three_bill'] = [r[0] for r in counts if r[1] == 3 and r[5] == 'yes']
N['named_states'] = {r[0]: r[4] for r in counts if r[5] == 'yes'}
N['named_bill_states'] = {r[0]: r[2] for r in counts if r[5] == 'yes'}

# ---------- people ----------
il_people = collections.defaultdict(list)
for r in rtsv(P('tables', 'lake_il_register_rows.tsv')):
    if r['client_name']: continue  # firm lobbyists: employer is the firm
    nm = norm(f"{r['lobbyist_lname']} {r['lobbyist_fname']}")
    il_people[(nm, key(r['ent_name']))].append(f"IL register {r['ent_reg_year']}: {r['ent_name']}, {r['lobbyist_lname']}, {r['lobbyist_fname']}, lobbyist_id {r['lobbyist_id']}, {r['lobbyist_status']}")
ny_people = collections.defaultdict(list)
for r in rtsv(P('tables', 'lake_ny_register_rows.tsv')):
    if norm(r['principal_lobbyist_name']) != norm(r['contractual_client_name']): continue
    for person in (r['individual_lobbyist_s'] or '').split(';'):
        if ',' not in person: continue
        last, first = [x.strip() for x in person.split(',', 1)]
        ny_people[(norm(f'{last} {first}'), key(r['contractual_client_name']))].append(
            f"NY register {r['reporting_year']} ({r['filing_type']}, contract from {r['contract_start_date'][:10]}): {r['contractual_client_name']} in-house, \"{person.strip()}\", unique_id {r['unique_id'][:24]}")
people = []
for k in sorted(set(il_people) & set(ny_people), key=lambda k: (k[1], k[0])):
    nm, emp = k
    acts = []
    for f, i, p in slips:
        if norm(p[1]) == ' '.join(reversed(nm.split(' ', 1))) or norm(' '.join(reversed(p[1].split(' ', 1)))) == nm:
            acts.append(f"{p[6][:10]} witness slip SB 315, {p[4]}, {p[5]} (pages/il/{f} line {i})")
    printed = re.search(r'"([^"]+)"', sorted(set(ny_people[k]))[0]).group(1)
    people.append([printed, emp, sorted(set(il_people[k]))[0], sorted(set(ny_people[k]))[0], len(set(il_people[k])), len(set(ny_people[k])), ' | '.join(sorted(acts))])
wtsv('people.tsv', ['person', 'employer', 'il_register_row', 'ny_register_row', 'il_rows', 'ny_rows', 'dated_acts_printed'], people,
     'every person printed in-house for the same employer on both the IL register (lake.qd_il_lobby_9xbi_x7x8, 2025-26) and the NY register (lake.ny_lobby_se5j_cmbb, 2025-26): same name, same employer, both rows given; dated acts = SB 315 witness slips signed by that name')
N['people_both'] = len(people)
N['people_by_employer'] = dict(collections.Counter(r[1] for r in people))
N['people_with_slips'] = sum(1 for r in people if r[6])
# base rate: in-house persons on each register per employer, and how many of them are on both
base = []
for emp in sorted({k[1] for k in il_people} | {k[1] for k in ny_people}):
    a = {k[0] for k in il_people if k[1] == emp}; b = {k[0] for k in ny_people if k[1] == emp}
    base.append([emp, len(a), len(b), len(a & b)])
wtsv('people_base_rate.tsv', ['employer', 'in_house_names_IL', 'in_house_names_NY', 'on_both'], base,
     'in-house persons per employer on each register (the employers queried in tables/lake_*_register_rows.tsv)')


# ---------- funders ----------
def page_lines(f):
    t = open(os.path.join(OUT, f), encoding='utf-8', errors='replace').read()
    t = re.sub(r'(?s)<script.*?</script>|<style.*?</style>', '', t)
    return [' '.join(x.split()) for x in html.unescape(re.sub(r'<[^>]+>', '\n', t)).split('\n') if x.strip()]


funders, base_rate = [], []
for yr, f in (('2024', 'sff_2024_recommendations.html'), ('2025', 'sff_2025_recommendations.html')):
    L = page_lines(f); n = 0; tot = 0
    for i in range(len(L) - 4):
        m24 = re.fullmatch(r'\$([\d,]+) \(\$[\d,]+\)\u2020?', L[i])
        if (re.fullmatch(r'\$[\d,]+', L[i]) and L[i + 1].startswith('Speculation')) or m24:
            if m24:
                amt = int(m24.group(1).replace(',', '')); legal, purpose, rec = L[i + 1], L[i + 2], L[i + 3]
            else:
                amt = int(L[i][1:].replace(',', '')); legal, purpose, rec = L[i + 2], L[i + 3], L[i + 4]
            n += 1; tot += amt
            if re.search(r'encode|secure ai project|economic security', legal + ' ' + purpose, re.I):
                rk = 'Encode' if re.search('encode', legal + purpose, re.I) else 'Secure AI Project' if 'Secure AI' in legal else 'Economic Security California Action'
                funders.append(['Survival and Flourishing Fund (recommender as printed: ' + rec + ')', legal, rk, yr, amt,
                                'recommended (S-process; payment not printed)', purpose, f'{f} (kept outside the entry)', f'text line {i + 1}: {L[i]}' + ('' if m24 else f' / {L[i + 1]}')])
    base_rate.append(['Survival and Flourishing Fund', yr, n, tot, 'rows with a printed recommendation on the round page; sum of the printed amounts'])
L = page_lines('fli_2024_grants.html')
for i in range(len(L) - 2):
    if L[i] == 'Encode' and L[i + 1] == 'Amount recommended':
        funders.append(['Future of Life Institute', 'Encode', 'Encode', '2024', int(float(L[i + 2].replace('$', '').replace(',', ''))),
                        'recommended (the page\'s own field: "Amount recommended")', L[i + 5][:120], 'fli_2024_grants.html (kept outside the entry)', f'text line {i + 1}'])
fli = [L[i + 2] for i in range(len(L) - 2) if L[i + 1] == 'Amount recommended' and re.fullmatch(r'\$[\d,]+\.\d\d', L[i + 2])]
base_rate.append(['Future of Life Institute', '2024', len(fli), int(sum(float(x[1:].replace(',', '')) for x in fli)), '"Amount recommended" rows on its 2024 grants page; sum of those amounts'])
for r in rtsv(P('tables', 'lake_990_grants_to_the_groups.tsv')):
    rn, pu = r['recipient_name'], r['purpose']
    if not (re.search(r'^encode|encode justice', rn, re.I) or re.search('encode', pu, re.I) or re.search('economic security', rn, re.I) or re.search('secure ai', rn, re.I)):
        continue
    rk = 'Encode' if re.search('encode', rn + pu, re.I) else 'Economic Security (Project Action, as printed)' if re.search('economic security', rn, re.I) else 'Secure AI Project'
    funders.append([r['filer_name'], rn, rk, r['tax_year'], int(float(r['grant_amount'])), 'grant paid (Form 990 Schedule I / 990-PF Part XV)',
                    pu, 'lake.irs_990_grants_canonical', f"object_id {r['object_id']}"])
wtsv('funders.tsv', ['funder_as_printed', 'recipient_as_printed', 'group', 'year', 'amount_usd', 'label_as_printed', 'purpose_as_printed', 'source', 'line_or_id'],
     funders, 'every grant to the named groups (and to bodies printed as carrying Encode Justice) found in the SFF 2024 and 2025 round pages, FLI\'s 2024 grants page, and the IRS grant rows of the lake; labels as the source prints them; never summed across labels')
tot = collections.defaultdict(int); cnt = collections.Counter()
for r in funders:
    lab = r[5].split(' (')[0]
    tot[(r[0].split(' (')[0], r[2], lab)] += r[4]; cnt[(r[0].split(' (')[0], r[2], lab)] += 1
wtsv('funders_totals.tsv', ['funder', 'group', 'label', 'rows', 'sum_usd'], [[*k, cnt[k], v] for k, v in sorted(tot.items(), key=lambda x: -x[1])],
     'sums of tables/funders.tsv by funder, group and label (only within one label)')
wtsv('funders_base_rate.tsv', ['funder', 'year', 'rows', 'sum_usd', 'what'], base_rate, 'the same funders\' rows to all bodies in the same pages')
N['sff_named'] = {f"{r[2]}|{r[3]}": r[4] for r in funders if r[0].startswith('Survival')}
N['sff_named_sum'] = sum(r[4] for r in funders if r[0].startswith('Survival'))
N['sff_named_sum_2025_sap_encode'] = sum(r[4] for r in funders if r[0].startswith('Survival') and r[3] == '2025')
N['sff_base'] = {r[1]: [r[2], r[3]] for r in base_rate if r[0].startswith('Survival')}
N['fli_base'] = [r[2:4] for r in base_rate if r[0].startswith('Future')][0]
N['funders_rows'] = len(funders)

# ---------- own words ----------
OWN = [
    ('Secure AI Project', 'secureai_about.html', 'Thanks in part to our work and the work of many others, they are now required to publish such protocols and to follow them if they operate in California, Illinois, or New York.'),
    ('Secure AI Project', 'secureai_about.html', 'Our work is funded by individual donors and nonprofit institutions who believe in our mission.'),
    ('Secure AI Project', 'secureai_about.html', 'We do not accept corporate funding or funds from foreign governments.'),
    ('Encode', 'encode_home.html', 'Encode advocates for laws, builds coalitions, and influences leaders to ensure AI is a force for good.'),
    ('Encode', 'encode_who.html', 'Encode has a strict policy against accepting funding from corporations, foreign governments, or executives at frontier AI companies.'),
    ('Encode', 'encode_who.html', 'Our funders include foundations like the Responsible Technology Youth Power Fund, the Heising-Simons Foundation, the Survival and Flourishing Fund, the Archewell Foundation, the We Are Family Foundation, the Future of Life Institute, and America’s Promise Alliance as well as private donors including rank-and-file employees at the frontier AI companies.'),
    ('Economic Security California Action', 'esca_home.html', 'We’re working to build an inclusive and resilient economy so all Californians can thrive.'),
    ('Secure AI Project (its page for Becky White)', 'becky-white.html', 'She previously served as the Legislative Director for New York State Senator Andrew Gounardes'),
    ('Secure AI Project (its page for Becky White)', 'becky-white.html', 'passing the RAISE Act with former Assemblymember Alex Bores in 2025'),
    ('Survival and Flourishing Fund (its 2025 recommendations page)', 'sff_2025_recommendations.html', 'Some of the recommendations below might not be finalized as grants if they are logistically difficult or time-consuming for the Funder (Jaan Tallinn) to finalize for some reason.'),
    ('Anthropic (its news page of May 28, 2021)', 'anthropic_series_a.html', 'The Series A round was led by Jaan Tallinn, technology investor and co-founder of Skype.'),
]
own = []
for who, f, s in OWN:
    L = page_lines(f); hit = [i + 1 for i, x in enumerate(L) if s in x]
    own.append([who, s, f, hit[0] if hit else '', 'found' if hit else 'NOT FOUND'])
wtsv('own_words.tsv', ['who', 'sentence_word_for_word', 'page_kept_outside_the_entry', 'text_line', 'found_by_script'], own,
     'each group\'s own words, found again by script in the saved page (record/third_party_pages.tsv)')
N['own_words_not_found'] = sum(1 for r in own if r[4] != 'found')

# ---------- a name beside a name (two pages; nothing joins them but their place on card 4) ----------
nbn = []
for body, f, doc, date_pat, saved, addr, s in [
        ('Survival and Flourishing Fund', 'sff_2025_recommendations.html', 'SFF-2025 S-Process Recommendations Announcement', r'SFF-2025', '2026-12-19T19:51:44Z',
         'https://survivalandflourishing.fund/2025/recommendations', OWN[-2][2]),
        ('Anthropic', 'anthropic_series_a.html', 'Anthropic raises $124 million Series A', r'^[A-Z][a-z]{2} \d{1,2}, \d{4}$', '2026-11-30T02:02:49Z',
         'https://www.anthropic.com/news/anthropic-raises-124-million-to-build-more-reliable-general-ai-systems', OWN[-1][2])]:
    L = page_lines(f); hit = [i + 1 for i, x in enumerate(L) if s in x]
    dl = [x for x in L if re.search(date_pat, x)]
    nbn.append([body, doc, dl[0] if dl else 'NOT FOUND', saved, addr, s, hit[0] if hit else 'NOT FOUND'])
wtsv('name_beside_name.tsv', ['body', 'document', 'printed_on_the_page', 'saved_utc', 'address', 'sentence_word_for_word', 'text_line'], nbn,
     'two pages that print the same name, each found again by script; nothing joins them but their place on card 4')
N['nbn_not_found'] = sum(1 for r in nbn if 'NOT FOUND' in (r[2], r[6]))

# ---------- timeline ----------
tl = [
    ['2025-01-07', 'CA', 'SB 53 introduced', 'SL8 entry dates.tsv (print of 2025-01-07)'],
    ['2025-01-24', 'IL', 'SB 315 filed in the Illinois Senate', 'SM1 entry act_dates.tsv'],
    ['2025-09-29', 'CA', 'SB 53 approved by the Governor (Chapter 138, Statutes of 2025)', 'SL8 entry dates.tsv'],
    ['2026-05-21', 'IL', 'SB 315 passed the Senate, 52-5', 'SM1 entry act_dates.tsv'],
    ['2026-05-27', 'IL', 'SB 315 passed the House, 110-0', 'SM1 entry act_dates.tsv'],
    ['2026-07-06', 'IL', 'SB 315 approved by the Governor (Public Act 104-0538)', 'SM1 entry act_dates.tsv'],
]
first = {}
for r in presence:
    if r[0] not in NAMED: continue
    d = r[5]
    m = re.match(r'(\d{4}) (Jan|Mar|May|July|Sep|Nov)', d)
    if m: d = f"{m.group(1)}-{ {'Jan': '01', 'Mar': '03', 'May': '05', 'July': '07', 'Sep': '09', 'Nov': '11'}[m.group(2)] }-01"
    if re.fullmatch(r'\d{4}', d): d = d + '-01-01'
    k = (r[0], r[1], r[3])
    if k not in first or d < first[k][0]: first[k] = (d, r)
for (g, s, nb), (d, r) in sorted(first.items(), key=lambda x: x[1][0]):
    tl.append([d, s, f"{g}: first printed {'record naming the bill' if nb == 'yes' else 'registration'} ({r[2]}; {r[6][:60]})", f'{r[7]} {r[8]}'])
tl.sort()
wtsv('timeline.tsv', ['date', 'state', 'what', 'source'], tl, 'dated facts in order; a period is dated by its first day; a register year by Jan. 1 of that year')

json.dump(N, open(P('record', 'numbers.json'), 'w'), indent=1, ensure_ascii=False)
print(json.dumps(N, indent=1, ensure_ascii=False))
if ca_missing: print('CA list entries not found in their docx:', ca_missing[:20])

# ---------- extra counts for the texts (from the NY State service rows) ----------
per = collections.defaultdict(set); lobbied = collections.defaultdict(set)
for f in ['state_t9kf_2025_bills_grouped.json', 'state_t9kf_2026_bills_grouped.json']:
    for r in json.load(open(P('pages', 'ny', f), encoding='utf-8')):
        fin = (r.get('focus_identifying_number') or '').strip().upper()
        if not RA.match(fin) or (fin in ('A9449', 'S8828') and r['reporting_year'] == '2025'): continue
        k = key(r['contractual_client_name'])
        if k in NAMED:
            per[(k, r['reporting_year'])].add(r['reporting_period']); lobbied[k].add(r.get('party_name') or '')
N['ny_periods'] = {f'{k}|{y}': sorted(v) for (k, y), v in per.items()}
N['ny_gounardes_named'] = {k: any('Gounardes' in p for p in v) for k, v in lobbied.items()}
N['ny_bores_named'] = {k: any('Bores' in p for p in v) for k, v in lobbied.items()}
json.dump(N, open(P('record', 'numbers.json'), 'w'), indent=1, ensure_ascii=False)
names_1416323 = sorted({r['filer_naml'].strip() for r in rtsv(P('tables', 'lake_ca_f635_rows.tsv')) if r['filer_id'] == '1416323'})
N['calaccess_1416323_names'] = names_1416323
json.dump(N, open(P('record', 'numbers.json'), 'w'), indent=1, ensure_ascii=False)
