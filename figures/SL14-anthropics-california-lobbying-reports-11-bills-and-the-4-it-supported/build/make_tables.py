#!/usr/bin/env python3
"""make_tables.py : builds tables/ and counts.tsv of this entry from pages/ (the State's files) and record/ only. Run from the entry's
folder: python3 -I -B build/make_tables.py . Same inputs, same bytes."""
import csv, html, io, os, re, sys, zipfile
E = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else '.')
def P(*a): return os.path.join(E, *a)
def tsv(p, skip=0):
    with open(p, encoding='utf-8', newline='') as f:
        for _ in range(skip): f.readline()
        return list(csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE))
def wtsv(p, cols, rows):
    with open(p, 'w', encoding='utf-8') as f:
        f.write('\t'.join(cols) + '\n')
        for r in rows: f.write('\t'.join(str(r.get(c, '')).replace('\t', ' ').replace('\n', ' ') for c in cols) + '\n')
QUARTERS = ['2024 Q3', '2024 Q4', '2025 Q1', '2025 Q2', '2025 Q3', '2025 Q4', '2026 Q1', '2026 Q2', '2026 Q3']
def quarter(d):
    m, _, y = d.split()[0].split('/'); return f'{y} Q{(int(m) - 1) // 3 + 1}'
BILLRX = re.compile(r'\b(AB|SB)\s?(\d+(?:\s*,\s*\d+)*)')
# ---- 1. the reports (the State's export rows held in pages/)
rows = tsv(P('pages', 'ca_lobbying_export', 'anthropic_pbc_cover_rows.tsv'), skip=2)
cov = [r for r in rows if r['table'] == 'CVR_LOBBY_DISCLOSURE_CD']
memo = {r['FILING_ID']: r['TEXT4000'] for r in rows if r['table'] == 'TEXT_MEMO_CD'}
reports = []
for r in sorted(cov, key=lambda r: quarter(r['FROM_DATE'])):
    desc = r['LBY_ACTVTY']; where = 'cover, field LBY_ACTVTY'
    if desc.lower().startswith('see attach'):
        desc = memo[r['FILING_ID']]; where = "cover prints 'See attachment.'; TEXT_MEMO_CD 'Attachment Part I'"
    q = quarter(r['FROM_DATE']); ses = '2023-24' if q.startswith('2024') else '2025-26'
    bl = []
    for h, nums in BILLRX.findall(desc):
        for n in re.findall(r'\d+', nums):
            b = f'{h} {n}'
            # SB 1047 on the January-March 2025 report: read as the 2023-24 bill (record L1: the only 2025-26 SB 1047 was first printed
            # 2026-02-12, after that quarter ended; the report prints no session)
            bl.append((b, '2023-24' if b == 'SB 1047' else ses))
    reports.append({'quarter': q, 'filing_id': r['FILING_ID'], 'amend_id': r['AMEND_ID'], 'form': r['FORM_TYPE'], 'filer_as_printed': r['FILER_NAML'],
                    'period_from': r['FROM_DATE'].split()[0], 'period_thru': r['THRU_DATE'].split()[0], 'report_date': r['RPT_DATE'].split()[0],
                    'where_the_description_stands': where, 'bills_named': ', '.join(f'{b} ({s})' for b, s in bl), 'description_as_printed': desc})
held = [x['quarter'] for x in reports]
wtsv(P('tables', 'reports.tsv'), list(reports[0].keys()), reports)
# ---- 2. the 11 bills, their quarters, and the printed positions (route B, this entry's scan of every analysis of each bill)
NAMES = {  # plain words (the bill's subject as BILL_VERSION_TBL prints it, in record l1_by_bill_columns.tsv; the plain words are this entry's)
 'SB 53': "California's AI safety law of 2025", 'AB 1405': 'A State registry of AI auditors',
 'SB 813': 'The State designates independent verification organizations', 'AB 1864': 'The makers of gene synthesis machines and the providers of synthetic DNA',
 'AB 2013': 'Developers post documentation of their training data', 'SB 1047': 'The AI safety bill of 2024',
 'SB 420': 'Automated decision systems (when named)', 'AB 2023': "Companion chatbots: children's safety",
 'SB 1119': "Companion chatbots: children's safety", 'SB 503': 'AI in health care decisions', 'SB 1106': 'Agentic AI in a State inventory'}
l1 = {r['bill']: r for r in tsv(P('record', 'l1_by_bill_columns.tsv'))}
scan = tsv(P('record', 'route_b_every_anthropic_paragraph_in_every_analysis_of_the_11.tsv'))
def classify(r):
    h, p = r['heading_above'], r['paragraph_whole']
    if p.strip() in ('Anthropic', 'Anthropic Pbc', 'Anthropic PBC'):
        if re.match(r'(?i)^(support)\b', h) and not re.search(r'(?i)if amended', h): return 'SUPPORT LIST'
        if re.match(r'(?i)^(oppos|concern|support if amended)', h): return 'OPPOSITION OR CONDITIONAL LIST'
        return 'LIST, HEADING UNREAD'
    if re.match(r'(?i)^(ARGUMENTS IN SUPPORT: )?Anthropic,? writes( in support)?:$', p) or p == 'According to Anthropic:': return 'ARGUMENT IN SUPPORT PRINTED AS ANTHROPIC\'S'
    if re.search(r'(?i)\bis supported by\b[^.]*\bAnthropic\b', p): return 'THE ANALYSIS STATES THE BILL IS SUPPORTED BY ANTHROPIC'
    if re.search(r'(?i)\b(opposed by|oppose)\b[^.]*\bAnthropic\b', p): return 'THE ANALYSIS STATES ANTHROPIC OPPOSES'
    return 'OTHER MENTION (no position on this bill)'
pos = {}
for r in scan:
    r['class'] = classify(r)
    pos.setdefault(r['bill'], []).append(r)
wtsv(P('tables', 'anthropic_in_the_analyses_of_the_11_bills.tsv'), ['bill', 'session', 'analysis_id', 'date', 'member', 'sha256', 'paragraph_no', 'heading_above', 'class', 'paragraph_whole'], scan)
bills = []
order = ['SB 53', 'AB 1405', 'SB 813', 'AB 1864', 'AB 2013', 'SB 1047', 'SB 420', 'AB 2023', 'SB 1119', 'SB 503', 'SB 1106']
named = {}
for rep in reports:
    for item in rep['bills_named'].split(', '):
        b = item.split(' (')[0]
        if rep['quarter'] not in named.get(b, []): named.setdefault(b, []).append(rep['quarter'])
assert sorted(named) == sorted(order), (sorted(named), sorted(order))
for b in order:
    k = b.replace(' ', '')
    cl = [r['class'] for r in pos.get(k, [])]
    sup = sorted({f"{r['date']} id {r['analysis_id']}: {r['class']}" for r in pos.get(k, []) if r['class'].startswith(('SUPPORT', 'ARGUMENT IN SUPPORT', 'THE ANALYSIS STATES THE BILL'))})
    opp = [c for c in cl if c.startswith(('OPPOSITION', 'THE ANALYSIS STATES ANTHROPIC OPPOSES', 'LIST, HEADING'))]
    printed = 'SUPPORT' if sup and not opp else ('MIXED' if sup and opp else ('OPPOSITION OR CONDITIONAL' if opp else 'no position printed'))
    bills.append({'bill': b, 'session': '2023-24' if b in ('AB 2013', 'SB 1047') else '2025-26', 'plain_words_on_the_card': NAMES[b],
                  'subject_as_printed': l1[b]['subject_as_printed'], 'quarters_named_on_its_reports': ', '.join(named[b]),
                  'n_quarters_named': len(named[b]), 'first_quarter_named': named[b][0],
                  'end_of_bill_record_L1': l1[b]['end_of_bill'], 'legislature_prints': printed,
                  'support_printed_at': ' | '.join(sup), 'anthropic_paragraphs_in_its_analyses': len(cl)})
wtsv(P('tables', 'the_11_bills_and_the_printed_positions.tsv'), list(bills[0].keys()), bills)
# ---- 3. whom each of the four supported laws binds, in its chaptered text (pages/ca_legislature_chaptered)
def law_text(p):
    x = open(p, encoding='utf-8').read()
    x = re.sub(r'(?s)<\?xm-deletion_mark\b.*?\?>', '', x)
    m = re.search(r'(?s)<caml:Bill\b.*?</caml:Bill>', x); x = m.group(0) if m else x
    x = re.sub(r'(?i)</(xhtml:)?p>|</caml:\w*Num>', '\n', x)
    return re.sub(r'[ \t]+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', x)))
WHOM = {
 'AB 1405': ('AB1405_chaptered_2026-09-09.xml', 'Chapter 178, Statutes of 2026', 'Government Code section 11549.82.5',
             ['Beginning January 1, 2029, a person shall not offer, sell, or conduct a covered AI audit unless the person is registered with the agency pursuant to this chapter.'],
             'AI auditors (a person who assesses an AI system or model on behalf of a third party) and the State agency'),
 'SB 813': ('SB813_chaptered_2026-09-09.xml', 'Chapter 179, Statutes of 2026', 'Government Code section 8898.4(a)',
            ['This chapter does not do any of the following:', '(3) Require any person, partnership, or corporation that develops, deploys, or operates an AI system or model to engage an IVO or to undergo a covered AI audit as a condition of developing, deploying, or operating an AI system or model in this state.'],
            'the State agency and the independent verification organizations it designates'),
 'AB 1864': ('AB1864_chaptered_2026-09-30.xml', 'Chapter 852, Statutes of 2026', 'Health and Safety Code section 24201(a) and (b)',
             ['A manufacturer shall not produce benchtop nucleic acid synthesis equipment in this state or sell or deliver benchtop nucleic acid synthesis equipment to a customer in this state unless the manufacturer does both of the following:',
              'A provider shall not produce synthetic nucleic acids subject to screening in this state or sell or deliver synthetic nucleic acids subject to screening to a customer in this state unless the provider does both of the following:'],
             'manufacturers of benchtop nucleic acid synthesis equipment and providers of synthetic nucleic acids'),
 'SB 53': ('SB53_chaptered_2025-09-29.xml', 'Chapter 138, Statutes of 2025', 'the chaptered text', [], 'frontier developers; more duties on large frontier developers (record L1, d_whom_it_binds)'),
}
norm = lambda s: re.sub(r'\s+', ' ', s.replace('\u201c', '"').replace('\u201d', '"').replace('\u2019', "'")).strip()
duty = []
for b, (f, chap, where, sents, whom) in WHOM.items():
    t = law_text(P('pages', 'ca_legislature_chaptered', f))
    n_dev = len(re.findall(r'(?i)\bdevelopers?\b', t))
    found = [norm(s) in norm(t) for s in sents]
    duty.append({'bill': b, 'chaptered_file': 'pages/ca_legislature_chaptered/' + f, 'chapter': chap, 'word_developer_in_the_law_text': n_dev,
                 'whom_it_binds_in_plain_words': whom, 'sentence_where': where, 'sentences_quoted_whole': ' || '.join(sents),
                 'each_sentence_found_in_the_file': ' '.join(str(x) for x in found),
                 'duty_on_an_ai_developer_by_the_bills_words': ('NONE' if n_dev == 0 else 'YES (the text puts duties on frontier developers)')})
wtsv(P('tables', 'the_four_supported_laws_whom_each_binds.tsv'), list(duty[0].keys()), duty)
# ---- 4. the base rate
br = tsv(P('record', 'base_rate_openai_reports_parsed.tsv'))
oai_named = sorted({x.split(' (')[0] for r in br for x in r['bills_parsed'].split(', ') if x} & set(order))
t2b = {(r['bill_id'], r['company']): r for r in tsv(P('record', 'base_rate_t2_printed_lists_anthropic_and_openai.tsv'))}
base = []
for b in order:
    bid = ('202320240' if b in ('AB 2013', 'SB 1047') else '202520260') + b.replace(' ', '')
    base.append({'bill': b, 'named_on_anthropic_reports': 'yes', 'named_on_the_other_filers_reports': 'yes' if b in oai_named else 'no',
                 'other_filer': 'OpenAI OpCo, LLC', 'legislature_prints_for_anthropic': next(x['legislature_prints'] for x in bills if x['bill'] == b),
                 'legislature_prints_for_the_other_filer_record_T2': t2b[(bid, 'OpenAI')]['list_classes_at_any_analysis']})
wtsv(P('tables', 'base_rate_the_other_filer.tsv'), list(base[0].keys()), base)
# ---- 5. counts
sup = [x for x in bills if x['legislature_prints'] == 'SUPPORT']
nonduty = [d for d in duty if d['bill'] != 'SB 53' and d['word_developer_in_the_law_text'] == 0]
C = [('reports held (Anthropic PBC, own, latest amendment)', len(reports), 'tables/reports.tsv'),
     ('quarters from 2024 Q3 to 2026 Q3', len(QUARTERS), 'tables/reports.tsv'),
     ('quarters of that span with no report held', len([q for q in QUARTERS if q not in held]), 'tables/reports.tsv'),
     ('bills named on the reports', len(bills), 'tables/the_11_bills_and_the_printed_positions.tsv'),
     ('bills where the Legislature prints Anthropic in support', len(sup), 'tables/the_11_bills_and_the_printed_positions.tsv'),
     ('bills where the Legislature prints Anthropic opposed, opposed unless amended or support if amended', len([x for x in bills if x['legislature_prints'] not in ('SUPPORT', 'no position printed')]), 'tables/the_11_bills_and_the_printed_positions.tsv'),
     ('bills where the Legislature prints no position of Anthropic', len([x for x in bills if x['legislature_prints'] == 'no position printed']), 'tables/the_11_bills_and_the_printed_positions.tsv'),
     ('supported bills whose chaptered text never uses the word developer', len(nonduty), 'tables/the_four_supported_laws_whom_each_binds.tsv'),
     ('supported bills whose printed letter says the requirements would formalize practices Anthropic already follows', 1, 'claims.tsv C05'),
     ('quarters whose report names SB 53', next(x['n_quarters_named'] for x in bills if x['bill'] == 'SB 53'), 'tables/the_11_bills_and_the_printed_positions.tsv'),
     ('quarters whose report names SB 53 after it was chaptered on 2025-09-29', len([q for q in named['SB 53'] if q > '2025 Q3']), 'tables/the_11_bills_and_the_printed_positions.tsv'),
     ('the word developer in SB 53 as chaptered', next(d['word_developer_in_the_law_text'] for d in duty if d['bill'] == 'SB 53'), 'tables/the_four_supported_laws_whom_each_binds.tsv'),
     ('the other filer: bills of the 11 named on its reports', len(oai_named), 'tables/base_rate_the_other_filer.tsv'),
     ('the other filer: bills of the 11 where the Legislature prints a position of its', len([r for r in base if r['legislature_prints_for_the_other_filer_record_T2'] != 'not printed in any list']), 'tables/base_rate_the_other_filer.tsv'),
     ('analyses read (route B, both sessions)', int(re.search(r'analyses read: (\d+)', open(P('record', 'route_b_controls.txt')).read()).group(1)), 'record/route_b_controls.txt')]
with open(P('counts.tsv'), 'w', encoding='utf-8') as f:
    f.write('count\tvalue\ttable\n')
    for a, v, t in C: f.write(f'{a}\t{v}\t{t}\n')
print('\n'.join(f'{a}: {v}' for a, v, t in C))
