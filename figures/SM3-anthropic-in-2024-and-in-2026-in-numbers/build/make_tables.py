# Builds every table of this entry from pages/ and the copied public tables. Run from the entry root: python3 -B -I build/make_tables.py
# Rules: in-house LD-2 expenses and outside firms' income are never summed; Tower 19 (Aquia's subcontractor) is never added to firm income;
# per registrant and period the latest-posted LD-2 counts (an amendment replaces the original); ratios are arithmetic on two printed figures,
# both periods named, never annualised.
import json, glob, csv, collections, re, sys, os

def w(path, rule, header, rows):
    with open(path, 'w') as f:
        f.write('# rule: ' + rule + '\n')
        cw = csv.writer(f, delimiter='\t', lineterminator='\n'); cw.writerow(header); cw.writerows(rows)

# ---------- federal lobbying (Senate LDA API) ----------
filings = []
for fn in sorted(glob.glob('pages/lda_api/anthropic_*_p*.json')):
    for r in json.load(open(fn))['results']:
        cl = r['client']['name'].upper()
        if 'ANTHROPIC' in cl and 'PHILANTHROPIC' not in cl:
            filings.append((fn, r))
latest = {}
for fn, r in filings:
    if r['filing_type'] in ('RR', 'RA'):
        continue
    k = (r['registrant']['name'], r['filing_year'], r['filing_period'])
    if k not in latest or r['dt_posted'] > latest[k][1]['dt_posted']:
        latest[k] = (fn, r)
QN = {'first_quarter': 'Q1', 'second_quarter': 'Q2', 'third_quarter': 'Q3', 'fourth_quarter': 'Q4'}
rows = []; by = collections.defaultdict(lambda: {'inh': 0, 'firm': 0, 'firms': set(), 'names': set(), 'codes': set(), 'q': set()})
for k, (fn, r) in sorted(latest.items(), key=lambda x: (x[0][1], x[0][2], x[0][0])):
    reg = r['registrant']['name']; y = r['filing_year']; names = set(); codes = set()
    for a in r.get('lobbying_activities') or []:
        codes.add(a['general_issue_code'])
        for l in a.get('lobbyists') or []:
            lb = l['lobbyist']
            names.add((reg, ((lb.get('first_name') or '').strip() + ' ' + (lb.get('last_name') or '').strip()).upper()))
    kind = 'in-house' if 'ANTHROPIC' in reg.upper() else ('subcontractor (not added)' if 'TOWER 19' in reg.upper() else 'outside firm')
    b = by[y]; b['q'].add(QN[r['filing_period']])
    if kind == 'in-house': b['inh'] += float(r['expenses'] or 0)
    elif kind == 'outside firm': b['firm'] += float(r['income'] or 0); b['firms'].add(reg)
    b['names'] |= names; b['codes'] |= codes
    rows.append([y, QN[r['filing_period']], reg, r['client']['name'], kind, r['filing_type'], r['dt_posted'][:10], r['income'] or '', r['expenses'] or '',
                 len(names), ','.join(sorted(codes)), r['filing_document_url'], fn])
w('tables/lda_filings.tsv', 'Senate LDA API, client name containing Anthropic (not Philanthropic); latest-posted LD-2 per registrant and quarter; registrations left out',
  ['year', 'quarter', 'registrant', 'client_as_filed', 'kind', 'filing_type', 'posted', 'income_usd', 'expenses_usd', 'lobbyists_listed', 'issue_codes', 'filing_page', 'saved_json'], rows)
yr = []
for y in sorted(by):
    b = by[y]
    yr.append([y, '+'.join(sorted(b['q'])), int(b['inh']), int(b['firm']), len(b['firms']), '; '.join(sorted(b['firms'])), len(b['names']), len(b['codes'])])
w('tables/lda_by_year.tsv', 'from tables/lda_filings.tsv; in-house expenses and outside firms income are never summed; names = distinct (registrant, name) pairs on the year\'s LD-2s, Tower 19 included',
  ['year', 'quarters_on_file', 'inhouse_expenses_usd', 'outside_firm_income_usd', 'outside_firms_n', 'outside_firms', 'lobbyist_names_n', 'issue_codes_n'], yr)
LDA = {r[0]: r for r in yr}

# ---------- gifts to members of Congress (the Congress study's public table, corrected Dec. 18, 2026: note PN3, employee_gifts.tsv) ----------
g = list(csv.DictReader(open('tables/congress_study_pn3_employee_gifts.tsv', encoding='utf-8'), delimiter='\t'))
gb = collections.defaultdict(lambda: [0.0, 0, set(), set(), []])
for r in g:
    b = gb[r['date'][:4]]; b[0] += float(r['usd']); b[1] += 1; b[2].add(r['name_on_cards']); b[3].add(r['member_key']); b[4].append(r['date'])
gy = [[y, f'{b[0]:.2f}', b[1], len(b[2]), len(b[3]), min(b[4]), max(b[4])] for y, b in sorted(gb.items())]
w('tables/congress_gifts_by_year.tsv', "the Congress study's public table of gifts to members of Congress, as corrected on Dec. 18, 2026 (note PN3, employee_gifts.tsv, copied whole in tables/congress_study_pn3_employee_gifts.tsv): gifts to members' committees by people who list Anthropic as their employer, as the study counts them, the givers' own money; grouped by the year of the gift date; gifts = lines; dollars = sum of usd; givers = distinct name_on_cards; members = distinct member_key",
  ['year', 'dollars', 'gifts', 'givers', 'members', 'first_date', 'last_date'], gy)
G = {r[0]: r for r in gy}
# control: the whole table equals the total its own note prints (NOTE.md: "**$7,447,047.98** in 1,358 lines")
note = ' '.join(open('tables/congress_study_pn3_NOTE.md', encoding='utf-8').read().split())
mt = re.search(r'\*\*\$([\d,]+\.\d\d)\*\* in ([\d,]+) lines', note)
assert mt, 'control: the note must print its total'
tot_usd = float(mt.group(1).replace(',', '')); tot_n = int(mt.group(2).replace(',', ''))
assert abs(sum(float(r['usd']) for r in g) - tot_usd) < 0.005 and len(g) == tot_n, ('control: the table must equal the total its note prints', len(g), tot_n, tot_usd)
assert abs(sum(float(x[1]) for x in gy) - tot_usd) < 0.005 and sum(x[2] for x in gy) == tot_n, 'control: the years must add up to the note total'

# ---------- the prospectus (SEC 424B4) ----------
T = open('pages/sec_424b4_20261119/text.txt').read().split('\n')
def page_of(i):
    # each printed page of the filing's HTML opens with its foot number, then the head line 'Table of Contents': the page is the nearest such pair BEFORE the line
    for j in range(i, max(-1, i - 200), -1):
        if re.fullmatch(r'(\d{1,3}|F-\d{1,2})', T[j].strip()) and j + 1 < len(T) and T[j + 1].strip() == 'Table of Contents': return T[j].strip()
def find(seq, start=0):
    for i in range(start, len(T) - len(seq)):
        if [t.strip() for t in T[i:i + len(seq)]] == seq: return i
    return None
hdr = find(['Results of Operations', 'The following table sets forth our consolidated statements of operations data for the periods indicated:'])
rev = find(['Revenue', '$ 41', '$ 386', '$ 4,585', '$ 2,545', '$ 33,242'], hdr)
assert hdr is not None and rev is not None and rev - hdr < 20
cust_txt = ' '.join(t.strip() for t in T)
CUST = 'to approximately 200 as of December 31, 2024, to approximately 1,500 as of December 31, 2025, and to more than 11,900 as of September 30, 2026.'
assert CUST in cust_txt
ci = next(i for i, t in enumerate(T) if 'December 31, 2023, to approximately 200 as of December 31, 2024' in t)
POL = 'We have participated in, and will likely continue to participate in, political processes, including through contributions, advocacy, or support of political organizations.'
assert POL in cust_txt
pi = next(i for i, t in enumerate(T) if 'We have participated in, and will likely continue to participate in, political processes' in t)
pr = [['revenue_row', 'Revenue $ 41 $ 386 $ 4,585 $ 2,545 $ 33,242 (in millions; years 2023, 2024, 2025; nine months to Sept. 30, 2025 and 2026)', rev + 1, page_of(rev)],
      ['customers_100k', 'The number of customers with $100,000 or more of revenue on a TTM basis grew from approximately 20 as of December 31, 2023, ' + CUST, ci + 1, page_of(ci)],
      ['political_activity', POL, pi + 1, page_of(pi)]]
assert [x[3] for x in pr] == ['153', '148', '51'], ('control: pages as read at the filing', [x[3] for x in pr])
w('tables/prospectus_lines.tsv', 'found by script in pages/sec_424b4_20261119/text.txt (the text of the saved filing); page = the printed page number that opens the page block holding the line (the filing sets each page as one block that opens with its foot number, then Table of Contents)',
  ['item', 'text_as_printed', 'text_line', 'printed_page'], pr)

# ---------- then and now ----------
def usd(x): return '${:,.0f}'.format(float(x))
TN = []
TN.append(['M01', 'Revenue', '$386 million', 'year 2024', 'reported', '$33,242 million', 'nine months to Sept. 30, 2026', 'reported',
           f'386/33242 as printed, prospectus line {rev + 1}', round(33242 / 386, 1), 'prospectus 424B4, Results of Operations, row Revenue'])
TN.append(['M02', 'Customers with $100,000 or more of revenue (trailing twelve months)', 'about 200', 'as of Dec. 31, 2024', 'reported', 'more than 11,900', 'as of Sept. 30, 2026', 'reported',
           f'prospectus line {ci + 1}', round(11900 / 200, 1), 'prospectus 424B4 ("approximately 200"; "more than 11,900")'])
TN.append(['M03', 'In-house federal lobbying expenses', usd(LDA[2024][2]), f'year 2024 ({LDA[2024][1]})', 'registered (LD-2)', usd(LDA[2026][2]), f'2026, {LDA[2026][1]} (Q4 not yet due)', 'registered (LD-2)',
           'tables/lda_by_year.tsv', round(LDA[2026][2] / LDA[2024][2], 1), 'Senate LDA, registrant ANTHROPIC'])
TN.append(['M04', 'Federal lobbyists named on its LD-2s', str(LDA[2024][6]), f'year 2024 ({LDA[2024][1]})', 'registered (LD-2)', str(LDA[2026][6]), f'2026, {LDA[2026][1]}', 'registered (LD-2)',
           'tables/lda_by_year.tsv', round(LDA[2026][6] / LDA[2024][6], 1), 'Senate LDA, in-house, outside firms and subcontractor'])
TN.append(['M05', 'Outside federal lobbying firms with Anthropic as client', str(LDA[2024][4]), f'year 2024 ({LDA[2024][1]})', 'registered (LD-2)', str(LDA[2026][4]), f'2026, {LDA[2026][1]}', 'registered (LD-2)',
           'tables/lda_by_year.tsv', round(LDA[2026][4] / LDA[2024][4], 1), 'Senate LDA; their income is never added to the in-house expenses'])
TN.append(['M06', 'Gifts to members of Congress from people who list Anthropic as their employer, as the study counts them', usd(G['2024'][1]), f"year 2024 ({G['2024'][2]:,} gifts, {G['2024'][3]:,} givers)", "the givers' own, as reported to the FEC",
           usd(G['2026'][1]), f"{G['2026'][5]} to {G['2026'][6]} ({G['2026'][2]:,} gifts, {G['2026'][3]:,} givers)", "the givers' own, as reported to the FEC",
           'tables/congress_gifts_by_year.tsv', '', "the Congress study's table of gifts to members, corrected Dec. 18, 2026 (note PN3); no multiple: the two figures side by side"])
TN.append(['M07', 'Public First Action, a 501(c)(4)', 'not on record (the Feb. 12, 2026 page calls it "a new bipartisan 501(c)(4)")', '2024', '-', '$40 million', 'announced by Jul. 21, 2026 ($20 million on Feb. 12, 2026)', 'announced',
           'record/third_party_pages.tsv', '', "Anthropic's pages of Feb. 12 and Jul. 21, 2026; restricted, per the July page, to public education and policy"])
w('tables/then_and_now.tsv', 'one row per measure; both figures as printed by their source, each with its period and label; ratio = the later printed figure over the earlier, arithmetic only, never annualised; the gifts row (M06) carries no ratio, its two figures stand side by side; a measure whose 2024 or 2026 figure is not held is left out (states, AnthroPAC: see LIMITS.md)',
  ['id', 'measure', 'figure_2024', 'period_2024', 'label_2024', 'figure_2026', 'period_2026', 'label_2026', 'source_line', 'ratio_2026_over_2024', 'source'], TN)
print('tables built:', len(TN), 'measures; gifts control (PN3 note total) PASS;', 'LDA years', sorted(LDA))
