#!/usr/bin/env python3
"""make_tables.py : from data/input/ (the lobbying tables as read, the position excerpts as read) writes tables/ and counts.tsv.
Run from the entry's folder: python3 -I -B build/make_tables.py .  Same inputs, same bytes.
RULE FOR THE CARD'S KINDS (fixed before the count; one reader): a bill or rule is
  CHIPS if the dig's kind is CHIPS; else PREEMPTION if the dig's kind is PREEMPTION;
  else FRONTIER AI SAFETY AND TRANSPARENCY if the dig's kind is PUBLISH AND REPORT or OUTSIDE CHECK, or its name holds "AI Safety";
  else LIABILITY CLAUSE if its own text holds a liability clause (data/input/LIABILITY_BILLS.tsv, the six);
  else OTHER."""
import csv, os, sys, collections
E = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else '.')
def P(*a): return os.path.join(E, *a)
def tsv(p):
    with open(p, encoding='utf-8', newline='') as f:
        return list(csv.DictReader([l for l in f if not l.startswith('#')], delimiter='\t', quoting=csv.QUOTE_NONE))
def write(p, head, rows):
    with open(p, 'w', encoding='utf-8', newline='') as f:
        f.write('\t'.join(head) + '\n')
        for r in rows: f.write('\t'.join(str(r[h]) for h in head) + '\n')
QORD = {'first_quarter': 1, 'second_quarter': 2, 'third_quarter': 3, 'fourth_quarter': 4}
QUARTERS = [f'{y} Q{q}' for y in range(2023, 2027) for q in range(1, 5) if not (y == 2026 and q == 4)]
mbr = tsv(P('data', 'input', 'measures_by_report.tsv'))
groups = tsv(P('data', 'input', 'bill_groups.tsv'))
filings = tsv(P('data', 'input', 'filings.tsv'))
liab = tsv(P('data', 'input', 'LIABILITY_BILLS.tsv'))
pos = tsv(P('data', 'input', 'positions_as_read.tsv'))
SIX = sorted({r['bill'].split(' ')[0] for r in liab if r['jurisdiction'] == 'federal'})
m2g = {m.strip(): g['bill_group'] for g in groups for m in g['members'].split(';')}
gq = collections.defaultdict(set); grep_ = collections.defaultdict(set); greg = collections.defaultdict(set)
for r in mbr:
    g = m2g[r['measure']]; gq[g].add(f"{r['year']} Q{QORD[r['period']]}"); grep_[g].add(r['filing_uuid']); greg[g].add(r['registrant'])
def kind(g):
    k = g['b2_kind']; n = g['bill_group']
    if k == 'CHIPS': return 'CHIPS'
    if k == 'PREEMPTION': return 'PREEMPTION'
    if k in ('PUBLISH AND REPORT', 'OUTSIDE CHECK') or 'AI Safety' in n: return 'FRONTIER AI SAFETY AND TRANSPARENCY'
    if n in SIX: return 'LIABILITY CLAUSE'
    return 'OTHER'
by_group = {p['group']: p for p in pos}
assert len(by_group) == len(pos) and set(by_group) <= gq.keys()
assert set(m2g) == {r['measure'] for r in mbr}
assert sum(len(r['members'].split(';')) for r in groups)==len(m2g)
assert all((g['printed_position_classes'] == by_group[g['bill_group']]['scope']) if g['bill_group'] in by_group
           else g['printed_position_classes']=='no match in the sources read' for g in groups)
assert all(p['card_kind']==kind(next(g for g in groups if g['bill_group']==p['group'])) for p in pos)
FR = tsv(P('pages', 'lda_filings_rows.tsv'))
filing_key = lambda r: (r['filing_uuid'],r['issue_code'])
issue_lines = {filing_key(r):i for i,r in enumerate(FR,2)}
assert len(issue_lines)==len(FR)
links=collections.defaultdict(set)
for r in mbr:
    number=issue_lines[filing_key(r)]
    record=FR[number-2]
    assert all(record[k]==r[k] for k in ('year','registrant','type'))
    assert record['quarter']=='Q'+str(QORD[r['period']])
    links[m2g[r['measure']]].add(number)
def recnos(n): return ';'.join(str(i) for i in sorted(links[n]))
rows = []
for g in groups:
    n = g['bill_group']; qs = sorted(gq[n], key=QUARTERS.index)
    rows.append({'bill_or_rule': n, 'members_as_named': g['members'], 'kind_on_card': kind(g), 'kind_of_the_dig': g['b2_kind'],
                 'liability_clause_in_own_text': 'yes' if n in SIX else 'no', 'quarters_named': ';'.join(qs), 'first_quarter': qs[0],
                 'quarterly_reports_naming_it': len(grep_[n]), 'registrants': ';'.join(sorted(greg[n])),
                 'position_found_in_print': 'yes' if n in by_group else 'not found in what was read',
                 'position_scope': g['printed_position_classes'],
                 'claim_id': by_group.get(n,{}).get('claim_id',''), 'position_source':by_group.get(n,{}).get('source_type',''),
                 'issue_lines_in_lda_filings_rows_tsv':recnos(n),
                 'filing_uuids':';'.join(sorted(grep_[n]))})
rows.sort(key=lambda r: (QUARTERS.index(r['first_quarter']), r['bill_or_rule']))
os.makedirs(P('tables'), exist_ok=True)
write(P('tables', 'the_52_bills_rules_executive_orders_and_other_measures_on_its_reports.tsv'), list(rows[0].keys()), rows)
# the rule by quarter: each quarterly report (or amendment) that names BIS-2025-0001, with the words it prints
import datetime, re
def unesc(s): return re.sub(r'\\\\(.)', lambda m: {'t': '\t', 'n': '\n', 'r': '\r', '\\\\': '\\\\'}[m.group(1)], s)
QEND = {1: (3, 31), 2: (6, 30), 3: (9, 30), 4: (12, 31)}
ANN = datetime.date(2025, 5, 13); PAGE = datetime.date(2025, 4, 30); COMPLY = datetime.date(2025, 5, 15); PUB = datetime.date(2025, 1, 15)
rq = []
for q in sorted(gq['BIS-2025-0001'], key=QUARTERS.index):
    y, n = int(q[:4]), int(q[-1]); end = datetime.date(y, *QEND[n]); start = datetime.date(y, 3 * n - 2, 1)
    ids = sorted({r['filing_uuid'] for r in mbr if m2g[r['measure']] == 'BIS-2025-0001' and f"{r['year']} Q{QORD[r['period']]}" == q})
    words = sorted({m.group(0) for r in FR if r['filing_uuid'] in ids for m in re.finditer(r'BIS-2025-0001: [A-Za-z ]*?Export Controls|(?<!: )Artificial Intelligence Diffusion Rule(?! and)', unesc(r['issue_line_whole']))})
    assert ids and all(any(r['filing_uuid']==i and 'BIS-2025-0001: Artificial Intelligence Diffusion Rule and Export Controls' in r['issue_line_whole'] for r in FR) for i in ids)
    rq.append({'quarter': q, 'quarter_starts': start.isoformat(), 'quarter_ends': end.isoformat(),
               'against_the_announcement_of_2025_05_13': 'ends before' if end < ANN else ('holds it' if start <= ANN else 'starts after'),
               'reports_naming_it': ';'.join(i[:8] + ' ' + next(r['type'] for r in FR if r['filing_uuid'] == i) for i in ids),
               'registrants': ';'.join(sorted({r['registrant'] for r in FR if r['filing_uuid'] in ids})),
               'issue_lines_in_lda_filings_rows_tsv':';'.join(str(i) for i in sorted(links['BIS-2025-0001']) if FR[i-2]['filing_uuid'] in ids),
               'words_as_printed': ' | '.join(words), 'public_pages': ';'.join(f'https://lda.gov/filings/public/filing/{i}/print/' for i in ids)})
write(P('tables', 'the_rule_by_quarter_with_the_words_each_report_prints.tsv'), list(rq[0].keys()), rq)
prow = []
for p in pos:
    r = dict(p); r['quarters_named'] = ';'.join(sorted(gq[p['group']], key=QUARTERS.index)); r['kind_on_card'] = kind([g for g in groups if g['bill_group'] == p['group']][0]); r['issue_lines_in_lda_filings_rows_tsv']=recnos(p['group']); prow.append(r)
write(P('tables', 'the_11_positions_found_in_print.tsv'), list(prow[0].keys()), prow)
rep = sorted({r['filing_uuid'] for r in filings if r['type'] not in ('RR', 'RA')})
kinds = collections.Counter(r['kind_on_card'] for r in rows)
kinds_with_position = collections.Counter(r['kind_on_card'] for r in prow)
chipq = max(len(gq[g['bill_group']]) for g in groups if kind(g) == 'CHIPS' and g['bill_group'] != 'BIS-2025-0001')
otherq = max(len(gq[g['bill_group']]) for g in groups if g['bill_group'] != 'BIS-2025-0001')
rep_with = {r['filing_uuid'] for r in mbr}
labels = {r['measure'] for r in mbr}
numbered_labels = {m for m in labels if re.match(r'^(?:H\.R\.|S\.|BIS-|E\.O\.|P\.L\.)',m)}
sources = collections.Counter(p['source_type'] for p in pos)
C = [('measures_named', len(rows), 'tables/the_52_bills_rules_executive_orders_and_other_measures_on_its_reports.tsv rows'),
     ('measures_before_companions_joined', len({r['measure'] for r in mbr}), 'data/input/measures_by_report.tsv distinct measure'),
     ('numbered_labels', len(numbered_labels), 'measure begins with a House, Senate, amendment, rule, executive order or public law identifier'),
     ('named_labels', len(labels-numbered_labels), 'measure begins with a name, including names followed by a number'),
     ('positions_company_publications', sources['company publication'], 'public statements on the company site'),
     ('positions_ceo_essay', sources['CEO essay'], 'the three House links in one November 2026 essay'),
     ('positions_sponsor_release', sources['sponsor release'], 'a bill sponsor names the company as an endorser'),
     ('rule_reports_including_amendments', len(grep_['BIS-2025-0001']), 'unique filings with the rule, including the 2025 Q2 amendment'),
     ('filings_held', len(filings), 'data/input/filings.tsv rows'),
     ('quarterly_reports_and_amendments', len(rep), 'data/input/filings.tsv type not RR or RA'),
     ('registrations', len(filings) - len(rep), 'data/input/filings.tsv type RR or RA'),
     ('positions_found_in_print', len(prow), 'tables/the_11_positions_found_in_print.tsv rows'),
     ('named_without_a_position_found', len(rows) - len(prow), 'measures_named minus positions_found_in_print'),
     ('reports_naming_at_least_one_measure', len(rep_with & set(rep)), 'quarterly reports and amendments with a row in measures_by_report.tsv'),
     ('reports_naming_no_measure', len(set(rep) - rep_with), 'quarterly reports and amendments with no row in measures_by_report.tsv'),
     ('chip_rules_with_a_position', kinds_with_position['CHIPS'], 'positions, kind CHIPS'),
     ('bills_urged_to_pass', sum(1 for p in prow if p['verb_on_card'] == 'urged Congress to pass'), 'positions, verb urged Congress to pass'),
     ('moratorium_oppositions', sum(1 for p in prow if p['verb_on_card'] in ('respectfully disagreed', 'continue to oppose')), 'positions, verbs respectfully disagreed or continue to oppose'),
     ('preemption_with_a_position', kinds_with_position['PREEMPTION'], 'positions, kind PREEMPTION'),
     ('liability_clause_bills', len(SIX), 'data/input/LIABILITY_BILLS.tsv, federal bills'),
     ('liability_clause_bills_with_a_position', sum(1 for r in rows if r['liability_clause_in_own_text'] == 'yes' and r['position_found_in_print'] == 'yes'), 'all six bills, before assigning mutually exclusive chart rows'),
     ('diffusion_rule_quarters_named', len(gq['BIS-2025-0001']), 'tables, BIS-2025-0001 quarters'),
     ('quarters_in_period', len(QUARTERS), '2023 Q1 to 2026 Q3'),
     ('rule_quarters_named', len(rq), 'tables/the_rule_by_quarter_with_the_words_each_report_prints.tsv rows (2025 Q1 to 2026 Q3, in a row)'),
     ('rule_quarters_ending_after_the_announcement', sum(1 for r in rq if r['quarter_ends'] > ANN.isoformat()), 'rows whose quarter ends after 2025-05-13: 2025 Q2 (it holds the announcement; its report covers April to June) to 2026 Q3'),
     ('rule_quarters_starting_after_the_announcement', sum(1 for r in rq if r['quarter_starts'] > ANN.isoformat()), 'rows whose quarter starts after 2025-05-13: 2025 Q3 to 2026 Q3'),
     ('rule_quarters_named_in_a_row', len(rq) if all(QUARTERS.index(rq[i + 1]['quarter']) == QUARTERS.index(rq[i]['quarter']) + 1 for i in range(len(rq) - 1)) else 0, 'the rows are consecutive quarters'),
     ('most_quarters_any_chip_bill', chipq, 'the chip bills other than the rule: most quarters named'),
     ('most_quarters_any_other_measure', otherq, 'every measure other than the rule: most quarters named'),
     ('days_page_to_announcement', (ANN - PAGE).days, '2025-04-30 to 2025-05-13'),
     ('days_announcement_to_compliance_date', (COMPLY - ANN).days, '2025-05-13 to 2025-05-15'),
     ('days_publication_to_compliance_date', (COMPLY - PUB).days, '2025-01-15 to 2025-05-15')]
for k in ['CHIPS', 'PREEMPTION', 'FRONTIER AI SAFETY AND TRANSPARENCY', 'LIABILITY CLAUSE', 'OTHER']:
    key='kind_'+k.lower().replace(' ','_')
    C.append((key,kinds[k],'tables, kind_on_card'))
    C.append((key+'_with_position',kinds_with_position[k],'positions, kind_on_card'))
with open(P('counts.tsv'), 'w', encoding='utf-8') as f:
    f.write('count\tvalue\thow\n')
    for a, b, c in C: f.write(f'{a}\t{b}\t{c}\n')
print(dict(C and {a: b for a, b, c in C}))
