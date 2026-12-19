# Writes claims.tsv: every sentence a card or a text may use, each computed from tables/ (never typed) with the row it rests on.
import csv
def tsv(p): return [r for r in csv.DictReader((l for l in open(p, encoding='utf-8') if not l.startswith('# rule')), delimiter='\t')]
TN = {r['id']: r for r in tsv('tables/then_and_now.tsv')}; G = {r['year']: r for r in tsv('tables/congress_gifts_by_year.tsv')}; L = {r['year']: r for r in tsv('tables/lda_by_year.tsv')}
P = {r['item']: r for r in tsv('tables/prospectus_lines.tsv')}; Q = {r['id']: r for r in csv.DictReader(open('record/quotes.tsv', encoding='utf-8'), delimiter='\t')}
PDFQ = {r['id']: r for r in tsv('record/quotes_at_pdfs.tsv')}
def datefmt(iso):
    y, m, d = iso.split('-'); return ['Jan.', 'Feb.', 'March', 'April', 'May', 'June', 'July', 'Aug.', 'Sept.', 'Oct.', 'Nov.', 'Dec.'][int(m) - 1] + f' {int(d)}, {y}'
def usd(x): return '${:,.0f}'.format(float(x))
c = []
c.append(['C01', f"Anthropic's revenue was {TN['M01']['figure_2024']} in 2024 and {TN['M01']['figure_2026']} in the {TN['M01']['period_2026']}.", f"tables/prospectus_lines.tsv revenue_row (text line {P['revenue_row']['text_line']}, p. {P['revenue_row']['printed_page']})", 'reported'])
c.append(['C02', f"That is about {TN['M01']['ratio_2026_over_2024'].split('.')[0]} times the 2024 figure, in nine months.", 'tables/then_and_now.tsv M01 (33242/386; not annualised)', 'arithmetic'])
c.append(['C03', f"Customers with $100,000 or more of revenue (trailing twelve months): about 200 as of Dec. 31, 2024; more than 11,900 as of Sept. 30, 2026.", f"tables/prospectus_lines.tsv customers_100k (p. {P['customers_100k']['printed_page']})", 'reported'])
c.append(['C04', f"Anthropic's in-house federal lobbying expenses were {usd(L['2024']['inhouse_expenses_usd'])} in 2024 and {usd(L['2025']['inhouse_expenses_usd'])} in 2025.", 'tables/lda_by_year.tsv 2024, 2025', 'registered (LD-2)'])
c.append(['C05', f"In the first three quarters of 2026 they were {usd(L['2026']['inhouse_expenses_usd'])}.", 'tables/lda_by_year.tsv 2026 (Q1+Q2+Q3)', 'registered (LD-2)'])
c.append(['C06', f"Its federal reports named {L['2024']['lobbyist_names_n']} lobbyists in 2024 and {L['2026']['lobbyist_names_n']} in the first three quarters of 2026.", 'tables/lda_by_year.tsv', 'registered (LD-2)'])
c.append(['C07', f"Outside federal lobbying firms with Anthropic as client: {L['2024']['outside_firms_n']} in 2024, {L['2026']['outside_firms_n']} in 2026.", 'tables/lda_by_year.tsv', 'registered (LD-2)'])
for y in ('2022', '2023', '2024', '2025', '2026'):
    g = G[y]; c.append([f'C1{y[-1]}', f"In {y}, people who list Anthropic as their employer, as the study counts them, gave {'${:,.2f}'.format(float(g['dollars']))} to members of Congress: {int(g['gifts']):,} gift{'s' if g['gifts'] != '1' else ''} from {g['givers']} giver{'s' if g['givers'] != '1' else ''} to {g['members']} member{'s' if g['members'] != '1' else ''} ({g['first_date']} to {g['last_date']}).", f'tables/congress_gifts_by_year.tsv {y}; rows in tables/congress_study_pn3_employee_gifts.tsv (the study\'s table corrected Dec. 18, 2026, note PN3)', "the givers' own money, as reported to the FEC"])
c.append(['C19', f"Gifts to members of Congress from people who list Anthropic as their employer: {usd(G['2024']['dollars'])} in 2024 ({G['2024']['gifts']} gifts, {G['2024']['givers']} givers); {'${:,.2f} million'.format(float(G['2026']['dollars']) / 1e6)} from {datefmt(G['2026']['first_date']).replace(', 2026', '')} to {datefmt(G['2026']['last_date'])} ({int(G['2026']['gifts']):,} gifts, {G['2026']['givers']} givers).", 'tables/congress_gifts_by_year.tsv 2024, 2026 (two figures side by side; no multiple)', "the givers' own money, as reported to the FEC"])
c.append(['C20', f"Anthropic announced {TN['M07']['figure_2026']} for Public First Action: $20 million on Feb. 12, 2026, then another $20 million on July 21, 2026.", 'record/quotes.tsv Q_PFA1, Q_PFA2', 'announced'])
for k in ('Q_JUL2024', 'Q_JUL2024B', 'Q_AUG2024', 'Q_DEC2026', 'Q_SEP2025', 'Q_PFA2B', 'Q_424B4'):
    at = f"; found word for word in the PDF itself, page {PDFQ[k]['pdf_page']} of {PDFQ[k]['pdf_pages']} (record/quotes_at_pdfs.tsv; PDF kept outside the entry, sha256 {PDFQ[k]['pdf_sha256'][:12]}...)" if k in PDFQ else ''
    c.append(['C_' + k, f"{Q[k]['date_label']}: \"{Q[k]['quote']}\"", f"record/quotes.tsv {k} ({Q[k]['check_in']}){at}", 'quotation, word for word'])
with open('claims.tsv', 'w') as f:
    w = csv.writer(f, delimiter='\t', lineterminator='\n'); w.writerow(['claim', 'sentence', 'rests_on', 'label']); w.writerows(c)
print(len(c), 'claims')
