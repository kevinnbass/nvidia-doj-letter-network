"""Step A1, A2, A6: the gift tables from the State Board of Elections' bulk files.
usage: python3 -B -I build/make_gifts.py <scan_dir> <FiledDocs.txt> <Committees.txt> <CmteCandidateLinks.txt> <Candidates.txt> <tables_dir>
<scan_dir> is the output of build/scan.py over Receipts.txt.
Writes in <tables_dir>: gifts.tsv, duplicates.tsv, possible_duplicates.tsv, near_misses.tsv, gifts_by_year.tsv,
other_companies.tsv, committees.tsv, senator_committees_control.tsv, filed_docs.tsv
"""
import csv, sys, collections, os
csv.field_size_limit(10**9)
scan, FD, CM, LK, CA, out = sys.argv[1:7]
LOAD = lambda p: list(csv.DictReader(open(p, encoding='latin-1', newline=''), delimiter='\t', quoting=csv.QUOTE_NONE))
rows = LOAD(os.path.join(scan, 'anthropic_rows_raw.tsv'))
import re
OCC = re.compile(r'\banthropic\b', re.I)
for r in rows:
    if r['match_in'] == 'other_column' and OCC.search(r['Occupation']): r['match_in'] = 'occupation'
inrule = [r for r in rows if r['match_in'] in ('name', 'employer', 'occupation')]
near = [r for r in rows if r['match_in'] == 'other_column']
need = {r['FiledDocID'] for r in rows}
fd = {}
with open(FD, encoding='latin-1', newline='') as f:
    for d in csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE):
        if d['ID'] in need: fd[d['ID']] = d
cm = {d['ID']: d for d in LOAD(CM)}
links = collections.defaultdict(list)
for d in LOAD(LK): links[d['CommitteeID']].append(d)
ca = {d['ID']: d for d in LOAD(CA)}


def W(name, head, rows_, rule):
    with open(os.path.join(out, name), 'w', encoding='utf-8') as g:
        g.write('# ' + rule + '\n' + '\t'.join(head) + '\n')
        for x in rows_: g.write('\t'.join(str(x.get(h, '')).replace('\t', ' ') for h in head) + '\n')


DOC = ['FiledDocType', 'DocName', 'Amend', 'RptPdBegDate', 'RptPdEndDate', 'RcvdDateTime', 'Archived']
key = lambda r: (r['CommitteeID'], r['RcvDate'][:10], ' '.join((r['LastOnlyName'] + ' ' + r['FirstName']).lower().split()), r['Amount'])
for r in rows:
    d = fd.get(r['FiledDocID'], {})
    for c in DOC: r['doc_' + c] = d.get(c, '').strip()
    r['committee_name'] = cm.get(r['CommitteeID'], {}).get('Name', '').strip()
    r['giver_kind'] = 'Anthropic PBC itself' if r['match_in'] == 'name' else ('person listing Anthropic as employer' if r['match_in'] == 'employer' else ('person listing Anthropic (Occupation column)' if r['match_in'] == 'occupation' else 'outside the rule'))
# A2: proven duplicates: an A-1 row whose own Archived flag is True, and a Quarterly row of the same committee, giver, date and
# amount, both filed documents covering the same report period that holds the date. The quarterly row is counted.
g = collections.defaultdict(list)
for r in inrule: g[key(r)].append(r)
dups, poss = [], []
for k, v in g.items():
    if len(v) < 2: continue
    a1 = [r for r in v if r['doc_DocName'] == 'A-1']
    q = [r for r in v if r['doc_DocName'] == 'Quarterly']
    paired = set()
    for x in a1:
        m = [y for y in q if y['ID'] not in paired and x['Archived'] == 'True' and y['doc_RptPdBegDate'] == x['doc_RptPdBegDate']
             and y['doc_RptPdEndDate'] == x['doc_RptPdEndDate'] and y['doc_RptPdBegDate'][:10] <= k[1] <= y['doc_RptPdEndDate'][:10]]
        if len(m) == 1:
            y = m[0]; paired.add(y['ID']); x['counted'] = 'no: printed again, row ' + y['ID']
            dups.append(dict(committee_id=k[0], rcv_date=k[1], giver=k[2], amount=k[3], a1_row_id=x['ID'], a1_filed_doc=x['FiledDocID'],
                             a1_doc_name=x['doc_DocName'], a1_row_archived=x['Archived'], a1_period=x['doc_RptPdBegDate'][:10] + ' to ' + x['doc_RptPdEndDate'][:10],
                             a1_doc_received=x['doc_RcvdDateTime'][:19], q_row_id=y['ID'], q_filed_doc=y['FiledDocID'], q_doc_name=y['doc_DocName'],
                             q_doc_amend=y['doc_Amend'], q_period=y['doc_RptPdBegDate'][:10] + ' to ' + y['doc_RptPdEndDate'][:10], q_doc_received=y['doc_RcvdDateTime'][:19]))
    left = [r for r in v if 'counted' not in r]
    if len(left) > 1:
        for r in left:
            poss.append(dict(committee_id=k[0], rcv_date=k[1], giver=k[2], amount=k[3], row_id=r['ID'], filed_doc=r['FiledDocID'], doc_name=r['doc_DocName'],
                             doc_amend=r['doc_Amend'], doc_received=r['doc_RcvdDateTime'][:19], row_archived=r['Archived'], group=' '.join(k)))
for r in inrule: r.setdefault('counted', 'yes')
for r in inrule:
    r['on_cards'] = 'yes' if r['counted'] == 'yes' else 'no'
    r['person_key'] = '' if r['match_in'] == 'name' else r['LastOnlyName'].strip().lower() + ' | ' + (r['FirstName'].split() or [''])[0].lower()
for k, v in g.items():
    left = sorted([r for r in v if r['counted'] == 'yes'], key=lambda r: int(r['ID']))
    if len(left) > 1:
        for r in left[1:]: r['on_cards'] = 'no: unproven second print of row ' + left[0]['ID'] + ' (counted in the both-prints total only)'
for r in near: r['counted'] = 'no: outside the rule'
hdr = [h for h in rows[0].keys()]
first = ['ID', 'file_line', 'match_in', 'giver_kind', 'counted', 'on_cards', 'person_key', 'CommitteeID', 'committee_name', 'RcvDate', 'Amount', 'LastOnlyName', 'FirstName', 'Employer', 'Occupation', 'D2Part', 'FiledDocID']
H = first + [h for h in hdr if h not in first]
inrule.sort(key=lambda r: (r['RcvDate'], int(r['ID'])))
RULE = ('rows of the State Board of Elections bulk file Receipts.txt (all years in the file) whose contributor name (LastOnlyName + FirstName) or Employer '
        'holds the word ANTHROPIC (word-bounded, any case), or whose Occupation column does (the state printed it there once); every column as the state prints it; file_line = line of the row in Receipts.txt (header = 1); '
        'doc_* = the filed document (FiledDocs.txt) the row belongs to; counted = no where tables/duplicates.tsv proves the row printed again; on_cards = the floor the cards print (an unproven second print is left out); person_key = LastOnlyName | first word of FirstName: rows with one key are held to be one person (tables/people.tsv)')
W('gifts.tsv', H, inrule, RULE)
pp = collections.defaultdict(list)
for r in inrule:
    if r['person_key']: pp[r['person_key']].append(r)
W('people.tsv', ['person_key', 'names_as_printed', 'employer_or_occupation_as_printed', 'distinct_address1_strings', 'rows'],
  [dict(person_key=k, names_as_printed=' / '.join(sorted({(r['LastOnlyName'] + ' ' + r['FirstName']).strip() for r in v})), employer_or_occupation_as_printed=' / '.join(sorted({(r['Employer'] if r['match_in'] == 'employer' else r['Occupation']).strip() for r in v})),
        distinct_address1_strings=len({r['Address1'].strip().lower() for r in v}), rows=len(v)) for k, v in sorted(pp.items())],
  'people who list Anthropic: held to be one person when the last name and the first word of the first name are the same and the employer (or occupation) column names Anthropic; "Ziegler Daniel" and "Ziegler Daniel M" print the same street address on rows of both spellings (address columns in gifts.tsv); a person whose rows print more than one Address1 string is listed with the count')
W('duplicates.tsv', list(dups[0].keys()) if dups else ['none'], dups, 'one row per proven pair: the A-1 row (its own Archived flag True) and the Quarterly row of the same committee, giver, date and amount, both documents covering the same report period that holds the date; the Quarterly row is the one counted')
W('possible_duplicates.tsv', list(poss[0].keys()) if poss else ['none'], poss, 'rows equal in committee, date, giver and amount that the file does not prove to be one gift: BOTH stay in the count; LIMITS.md gives the total both ways')
W('near_misses.tsv', H, near, 'rows holding the word ANTHROPIC only in another column (here: Occupation), outside the rule and not counted')
# gifts_by_year: Anthropic (in rule) and a control employer string with rows in earlier years
yc = LOAD(os.path.join(scan, 'year_counts.tsv'))
yrows = [dict(company=r['company'], match_in=r['match_in'], year=r['year'], rows=r['rows'], dollars=r['dollars']) for r in yc if r['company'] in ('Anthropic', 'Google')]
W('gifts_by_year.tsv', ['company', 'match_in', 'year', 'rows', 'dollars'], yrows, 'raw rows (double prints not removed) per year of RcvDate, ALL years in Receipts.txt; Anthropic by the rule of gifts.tsv; control: the Google rule (google|alphabet|deepmind, word-bounded) of other_companies.tsv, which has rows in earlier years')
# other companies (A6): raw rows from 2025-01-01, plus Anthropic raw rows the same way
co = LOAD(os.path.join(scan, 'company_rows_raw.tsv'))
counted = [r for r in inrule if r['counted'] == 'yes']
top_ids = [c for c, _ in sorted(collections.Counter({}).items())]
recv = collections.defaultdict(float)
for r in counted: recv[r['CommitteeID']] += float(r['Amount'])
order = sorted(recv.items(), key=lambda x: -x[1])
cut = order[4][1] if len(order) >= 5 else 0
top5 = {c for c, a in order if a >= cut}
agg = collections.defaultdict(lambda: [0, 0.0, 0, 0.0])
for r in co + [dict(r, company='Anthropic') for r in inrule]:
    if r['RcvDate'][:10] < '2025-01-01': continue
    nm = (r['LastOnlyName'] + ' ' + r['FirstName'])
    k = (r['company'], ('name match that is not the company (PAC, fund, bond)' if re.search(r'\bpac\b|political|stakeholders|\d%|employees', nm, re.I) else 'the company itself (contributor name)') if r['match_in'] == 'name' else 'people listing it as employer')
    a = float(r['Amount']); agg[k][0] += 1; agg[k][1] += a
    if r['CommitteeID'] in top5: agg[k][2] += 1; agg[k][3] += a
orows = []
for comp in ['Anthropic', 'OpenAI', 'Google', 'Microsoft', 'Meta', 'Amazon', 'Nvidia', 'xAI']:
    for kind in ('the company itself (contributor name)', 'people listing it as employer', 'name match that is not the company (PAC, fund, bond)'):
        v = agg.get((comp, kind), [0, 0.0, 0, 0.0])
        orows.append(dict(company=comp, giver=kind, rows_statewide=v[0], dollars_statewide=f'{v[1]:.2f}', rows_to_top5=v[2], dollars_to_top5=f'{v[3]:.2f}'))
W('other_companies.tsv', ['company', 'giver', 'rows_statewide', 'dollars_statewide', 'rows_to_top5', 'dollars_to_top5'], orows,
  'RAW rows of Receipts.txt with RcvDate 2025-01-01 to the file date (double prints NOT removed, for every company alike, Anthropic included); rules, word-bounded, any case, on the contributor name or the Employer: '
  'OpenAI open ?ai; Google google|alphabet|deepmind; Microsoft microsoft; Meta a name or employer that is exactly Meta / Meta Platforms (Inc), or holds facebook; Amazon amazon; Nvidia nvidia; xAI xai|x.ai. '
  'A company-name row can be a refund or a payment back to a committee (see D2Part in company_rows.tsv); top5 = the five largest receivers of tables/receivers.tsv')
W('company_rows.tsv', ['company', 'file_line', 'match_in', 'ID', 'CommitteeID', 'RcvDate', 'Amount', 'LastOnlyName', 'FirstName', 'Employer', 'D2Part', 'Description'], co, 'the rows behind other_companies.tsv (person rows without address columns; the full rows are in Receipts.txt at file_line)')
# committees and their candidates
crow = []
for c in sorted({r['CommitteeID'] for r in inrule} | {'34639', '40822'}):
    d = cm.get(c, {})
    cands = [ca.get(l['CandidateID'], {}) for l in links.get(c, [])]
    crow.append(dict(committee_id=c, committee_name=d.get('Name', '').strip(), type_of_committee=d.get('TypeOfCommittee', '').strip(), party_affiliation=d.get('PartyAffiliation', '').strip(),
                     status=d.get('Status', '').strip(), link_row_ids=' '.join(l['ID'] for l in links.get(c, [])),
                     candidates=' | '.join(f"{x.get('FirstName', '').strip()} {x.get('LastName', '').strip()}, {x.get('Office', '').strip()} {x.get('District', '').strip()}".strip() for x in cands),
                     candidate_ids=' '.join(l['CandidateID'] for l in links.get(c, []))))
W('committees.tsv', ['committee_id', 'committee_name', 'type_of_committee', 'party_affiliation', 'status', 'link_row_ids', 'candidate_ids', 'candidates'], crow,
  'each committee in gifts.tsv and the two committees of the senator who filed the AI text: Committees.txt (ID, Name, TypeOfCommittee, PartyAffiliation, Status) and CmteCandidateLinks.txt rows (ID) to Candidates.txt (FirstName LastName, Office District)')
# A3 control: the senator's committees
mrows = LOAD(os.path.join(scan, 'cmte_rows_raw.tsv'))
ctl = collections.defaultdict(lambda: [0, 0.0])
for r in mrows:
    e = r['Employer'].strip().upper()
    if e: ctl[(r['CommitteeID'], e)][0] += 1; ctl[(r['CommitteeID'], e)][1] += float(r['Amount'])
srows = [dict(committee_id=c, employer_as_printed=e, rows=v[0], dollars=f'{v[1]:.2f}') for (c, e), v in sorted(ctl.items(), key=lambda x: -x[1][1])]
srows.insert(0, dict(committee_id='34639 and 40822', employer_as_printed='(ANTHROPIC rows in gifts.tsv)', rows=sum(1 for r in inrule if r['CommitteeID'] in ('34639', '40822')), dollars='0' if not any(r['CommitteeID'] in ('34639', '40822') for r in inrule) else 'see gifts.tsv'))
srows.insert(1, dict(committee_id='34639 and 40822', employer_as_printed='(all rows from 2025-01-01)', rows=len(mrows), dollars=f"{sum(float(r['Amount']) for r in mrows):.2f}"))
W('senator_committees_control.tsv', ['committee_id', 'employer_as_printed', 'rows', 'dollars'], srows,
  'Mary for Illinois (34639) and Mary for 10th Central Committee (40822), every Receipts.txt row from 2025-01-01: the Anthropic rows, and the control: every other employer the same rows print (raw rows)')
W('filed_docs.tsv', ['ID', 'CommitteeID'] + DOC, [dict(fd[i], **{c: fd[i][c].strip() for c in DOC}) for i in sorted(fd, key=int)], 'the FiledDocs.txt rows of every filed document a row of gifts.tsv or near_misses.tsv belongs to')
print('in_rule', len(inrule), 'counted', len(counted), 'dollars', sum(float(r['Amount']) for r in counted), 'proven_pairs', len(dups), 'possible_rows', len(poss), 'near', len(near))
