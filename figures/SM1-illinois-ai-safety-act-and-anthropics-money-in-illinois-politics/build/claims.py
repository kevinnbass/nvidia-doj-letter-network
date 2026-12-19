"""A7: claims.tsv, every sentence a card or a text may use, each with the table and row or the page and line it rests on.
usage: python3 -B -I build/claims.py <entry_dir> [<folder of the third-party pages>]     (quotations are found again by script in the saved page; exit 1 if one is not)"""
import json, os, subprocess, sys, re, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import third_party as TP
E = sys.argv[1]
OUTSIDE = TP.find_outside(E, sys.argv[2] if len(sys.argv) > 2 else None)   # the third-party pages, kept outside the entry (absent in a reader's clone)
N = json.load(open(os.path.join(E, 'record', 'numbers.json')))
m = lambda a: f'${float(a):,.0f}'
A = N['act']
C = []
add = lambda cid, s, src, how: C.append((cid, s, src, how))
add('C01', f"Anthropic and its people gave {m(N['total'])} to Illinois political committees in 2026 ({N['gifts']} gifts, {N['committees']} committees).", 'tables/gifts.tsv, counted = yes (sum of Amount); record/numbers.json total', 'computed by build/derive.py')
add('C02', f"{m(N['after_dollars'])} of it ({N['after_gifts']} gifts) is dated after the Governor approved SB 315 on {A['governor_approved']['date']}.", f"tables/gifts.tsv RcvDate > 2026-07-06; tables/act_dates.tsv governor_approved (status page line {A['governor_approved']['line']})", 'computed')
add('C03', f"Counting the unproven second A-1 print of {m(N['possible_extra_dollars'])} as a gift too: {m(N['total_both'])} in {N['gifts_both']} gifts, {m(N['after_dollars_both'])} ({N['after_gifts_both']} gifts) after July 6.", 'tables/possible_duplicates.tsv; gifts.tsv on_cards', 'computed')
add('C04', f"Anthropic PBC itself: {N['company_gifts']} gifts, {m(N['company_dollars'])}, the first dated {N['company_first_date']}.", 'tables/gifts.tsv match_in = name', 'computed')
add('C05', f"{N['people']} people who list Anthropic as their employer: {N['people_gifts']} gifts, {m(N['people_dollars'])}; {N['people_gifts_not_IL']} of the {N['people_gifts']} print a state other than Illinois.", 'tables/gifts.tsv match_in = employer or occupation; tables/people.tsv', 'computed; one person per person_key')
add('C06', f"Before the AI text was filed on May 11, 2026: {m(N['before_dollars'])} in {N['before_gifts']} gifts; from May 11 to July 6: {m(N['between_dollars'])}.", 'tables/gifts.tsv RcvDate', 'computed')
for i, mo in enumerate(N['months']):
    add(f'C07.{i + 1:02d}', f"{mo['month']}: Anthropic PBC {m(mo['company_dollars'])} in {mo['company_gifts']} gifts; people {m(mo['people_dollars'])} in {mo['people_gifts']}.", 'tables/by_month.tsv', 'computed')
for k in ('filed', 'amendment_1_filed', 'senate_passed', 'house_passed', 'sent_to_governor', 'governor_approved', 'effective', 'public_act'):
    a = A[k]; add('C08.' + k, f"{a['date']} {a['chamber']}: {a['action']}", f"pages/ilga_sb315_status.html, tables/status_lines.tsv line {a['line']}", 'as printed')
an = [s for s in N['slips'] if s['organisation'] == 'Anthropic']
for s in an:
    add('C09.' + s['scheduled'][:10], f"Witness slip: {s['name']}, {s['firm']}, for {s['representation']}, {s['position']}, {s['committee']}, {s['scheduled']}.", f"pages/{s['export']} line {s['line']}", 'as printed')
oa = [s for s in N['slips'] if s['organisation'] == 'OpenAI']
for s in oa:
    add('C10', f"Witness slip: {s['name']}, {s['firm']}, for {s['representation']}, {s['position']}, {s['committee']}, {s['scheduled']}.", f"pages/{s['export']} line {s['line']}", 'as printed')
ag = [s for s in N['slips'] if 'Attorney General' in s['organisation']]
for s in ag:
    add('C11', f"Witness slip: {s['name']}, {s['firm']}, for {s['representation']}, {s['position']}, {s['committee']}, {s['scheduled']}.", f"pages/{s['export']} line {s['line']}", 'as printed')
for i, r in enumerate(N['top'], 1):
    add(f'C12.{i}', f"{r['committee_name']} ({r['candidates'].split(' | ')[-1]}): {m(r['dollars'])} in {r['gifts']} gift" + ('s' if int(r['gifts']) != 1 else '') + ".", f"tables/receivers.tsv rank {r['rank']}; tables/committees.tsv {r['committee_id']}", 'computed; candidate and office as the Candidates file prints them')
for r in N['roles']:
    add('C13.' + r['committee_id'], f"{r['person']}: {r['role_as_printed']} {r['date']}".strip(), f"tables/roles.tsv; status_lines.tsv line {r['line'] or '(none: no role printed)'}", 'as printed')
add('C14', f"The other {N['rest_committees']} committees: {m(N['rest_dollars'])} in {N['rest_gifts']} gifts.", 'tables/receivers.tsv in_top = no', 'computed')
add('C15', f"Sen. Mary Edly-Allen's two committees (34639, 40822): {m(N['senator_dollars'])} from these givers.", 'tables/gifts.tsv; tables/senator_committees_control.tsv (control: the same rows print other employers)', 'computed')
pro = [s for s in N['slips'] if s['position'] == 'Proponent']; opp = [s for s in N['slips'] if s['position'] == 'Opponent']
add('C16', f"At the hearings, {len(pro)} slips were filed in favour and {len(opp)} against; {len(N['slips']) - len(pro) - len(opp)} with no position on the merits.", 'tables/slips.tsv', 'computed')
add('C17', 'The 2026 General Election is to be held on November 3, 2026.', 'pages/isbe_2026_abbreviated_election_calendar.pdf (text: "The following dates are for the 2026 General Election to be held on November 3, 2026.")', 'found by script')
QUOTE = 'In the past six months, we were the first frontier developer to endorse Illinois’s SB 315, signed in July.'
add('C18', QUOTE, 'record/third_party_pages.tsv row anthropic_risk_report_aug2026_pdf_page_170.pdf (Anthropic, Risk Report, August 2026, PDF page 170; address and sha256, the page not in this repository); its marked crop crops/b_risk_report_p170.png (card 4)', "found by script in the saved page when it stands beside the entry (build/third_party.py); Anthropic's own account")
oc = {(r['company'], r['giver'][:5]): r for r in N['other_companies']}
add('C19', 'Same file, same rule, Jan. 1, 2025 on, raw rows from the companies themselves: ' + '; '.join(f"{k} {m(oc[(k, 'the c')]['dollars_statewide'])} in {oc[(k, 'the c')]['rows_statewide']} rows" for k in ('Meta', 'Google', 'Amazon', 'Anthropic', 'Microsoft', 'OpenAI', 'Nvidia', 'xAI')) + '.', 'tables/other_companies.tsv', 'computed (raw rows: double prints not removed for any company)')
CA = 'The bill is sponsored by Encode, Secure AI Project, and Economic Security California Action.'
add('C21', CA, 'pages/ca_sb53_analysis_2025-03-27_senate_judiciary.docx (California Senate Judiciary analysis of SB 53, print of March 27, 2025)', 'found by script (build/docx_find.py); control: the sentence with Anthropic planted for Encode is not found')
S25B = 'A civil penalty described in this Section shall be recovered in a civil action brought exclusively by the Attorney General.'
add('C22', 'Public Act 104-0538, Section 25(b): ' + S25B, 'pages/ilga_public_act_104_0538_pdf_page_22.pdf', 'found by script (line numbers of the print skipped)')
S25A = 'For a subsequent violation, the civil penalty may not exceed $3,000,000 per violation.'
add('C23', 'Public Act 104-0538, Section 25(a): ' + S25A, 'pages/ilga_public_act_104_0538_pdf_page_22.pdf', 'found by script (line numbers of the print skipped)')
for s_ in [x for x in N['slips'] if x['group'] == 'state offices']:
    add('C24.' + s_['export'][-10:-4] + '.' + str(s_['line']), f"Witness slip: {s_['name']}, {s_['firm']}, for {s_['organisation']}, {s_['position']}, on {s_['document']}, {s_['committee']}, {s_['scheduled']}.", f"pages/{s_['export']} line {s_['line']}; document label: pages/ilga_sb315_witness_slips_index.html", 'as printed')
import csv as _csv
for r in list(_csv.DictReader(open(os.path.join(E, 'tables', 'secure_ai_project_totals.tsv')).readlines()[1:], delimiter='\t')):
    add('C25.' + r['committee_id'], f"Secure AI Project, rows to committee {r['committee_id']}: {r['rows']} rows, {m(r['dollars'])} ({r['first_date']} to {r['last_date']}, {r['doc']}); {r['rows_if_equal_rows_were_one']} rows, {m(r['dollars_if_equal_rows_were_one'])} if equal rows were one item (not proven). Not part of the gift count.", 'tables/secure_ai_project_in_kind.tsv, secure_ai_project_totals.tsv', 'computed')
LIM = ['$7,300 from an individual', '$14,600 from a corporation, labor organization or association']
add('C26', 'The Board\'s limits sheet (Effective 1/1/25), Candidate Political Committee: ' + '; '.join(LIM) + '.', 'pages/isbe_contribution_limits_effective_2025-01-01.pdf', 'found by script')
OFF = ['Don Harmon Senate State Senator 39 Limits Off for Race', 'Emanuel "Chris" Welch Representative State Representative 7 Limits Off for Race', 'Kwame Raoul Statewide Attorney General Illinois IE Committee Disclosure']
add('C27', 'The Board\'s Contribution Limits Off list, 2026 General Election, prints: ' + '; '.join(OFF) + '.', 'pages/isbe_limits_off_list_2026_general_election.html', 'found by script (visible text)')
# find quotations again
def pdftext(p):
    return subprocess.run(['pdftotext', '-layout', p, '-'], capture_output=True, text=True).stdout
norm = lambda s: ' '.join(s.replace('\u200b', ' ').split())
bad = 0
for cid, s, src, how in C:
    if cid == 'C17' and 'The following dates are for the 2026 General Election to be held on November 3, 2026.' not in norm(pdftext(os.path.join(E, 'pages', 'isbe_2026_abbreviated_election_calendar.pdf'))): bad += 1; print('NOT FOUND', cid)
dt = lambda p: ' '.join(w for w in pdftext(p).split() if not re.fullmatch(r'\d+', w))
if S25B not in dt(os.path.join(E, 'pages', 'ilga_public_act_104_0538_pdf_page_22.pdf')): bad += 1; print('NOT FOUND C22')
if S25A not in dt(os.path.join(E, 'pages', 'ilga_public_act_104_0538_pdf_page_22.pdf')): bad += 1; print('NOT FOUND C23')
if subprocess.run([sys.executable, '-B', '-I', os.path.join(E, 'build', 'docx_find.py'), os.path.join(E, 'pages', 'ca_sb53_analysis_2025-03-27_senate_judiciary.docx'), CA], capture_output=True).returncode != 0: bad += 1; print('NOT FOUND C21')
if subprocess.run([sys.executable, '-B', '-I', os.path.join(E, 'build', 'docx_find.py'), os.path.join(E, 'pages', 'ca_sb53_analysis_2025-03-27_senate_judiciary.docx'), CA.replace('Encode', 'Anthropic')], capture_output=True).returncode == 0: bad += 1; print('CONTROL FAILED C21')
lt = ' '.join(pdftext(os.path.join(E, 'pages', 'isbe_contribution_limits_effective_2025-01-01.pdf')).split())
for x in LIM + ['(Effective 1/1/25)']:
    if x not in lt: bad += 1; print('NOT FOUND C26', x)
import html as _h
ot = ' '.join(_h.unescape(re.sub(r'<[^>]+>', ' ', open(os.path.join(E, 'pages', 'isbe_limits_off_list_2026_general_election.html'), encoding='utf-8', errors='replace').read())).split())
for x in OFF:
    if x not in ot: bad += 1; print('NOT FOUND C27', x)
# round 2: the offices from the House's own transcript, and the AI-safety bodies in their own words (each found again by script, each with a planted control)
TR = os.path.join(E, 'pages', 'il_house_transcript_20260527.pdf')
tpage = lambda n: norm(subprocess.run(['pdftotext', '-layout', '-f', str(n), '-l', str(n), TR, '-'], capture_output=True, text=True).stdout)
OFFR = [r for r in _csv.DictReader(open(os.path.join(E, 'tables', 'offices.tsv'), encoding='utf-8').readlines()[1:], delimiter='\t', quoting=_csv.QUOTE_NONE)]
for r in OFFR:
    if r['pdf_page']:
        add('C28.' + r['committee_id'], f"{r['person']}: {r['office_on_card']}. The House transcript of 5/27/2026, PDF page {r['pdf_page']}, prints: \"{r['words_found']}\"", f"pages/il_house_transcript_20260527.pdf page {r['pdf_page']}", 'found by script; control: a planted office is not found')
        if norm(r['words_found']) not in tpage(int(r['pdf_page'])): bad += 1; print('NOT FOUND C28', r['person'])
    else:
        add('C28.' + r['committee_id'], f"{r['person']}: {r['office_on_card']} (the Candidates file prints \"{r['words_found']}\").", 'tables/committees.tsv', 'as printed')
for n_, w_ in ((1, 'Speaker Welch: "The House will be in order.'), (3, 'President Harmon: "Thank you, Mr. Speaker.')):
    add('C28.p%d' % n_, f'The House transcript of 5/27/2026, PDF page {n_}, prints: {w_}', f'pages/il_house_transcript_20260527.pdf page {n_}', 'found by script')
    if norm(w_) not in tpage(n_): bad += 1; print('NOT FOUND C28 p', n_)
if norm('Speaker Welch, Senate President Kwame Raoul') in tpage(21): bad += 1; print('CONTROL FAILED C28')
OWN = [r for r in _csv.DictReader(open(os.path.join(E, 'tables', 'own_words.tsv'), encoding='utf-8').readlines()[1:], delimiter='\t', quoting=_csv.QUOTE_NONE)]
def page_text(p_):
    t_ = re.sub(r'(?s)<(script|style)[^>]*>.*?</\1>', ' ', open(p_, encoding='utf-8', errors='replace').read())
    return norm(_h.unescape(re.sub(r'<[^>]+>', ' ', t_)).replace('\u2019', "'"))
for r in OWN:
    add('C29.' + r['body'].replace(' ', '_'), f"{r['body']}, in its own words: \"{r['sentence']}\"", r['page'] + ' (its own site; address and sha256, the page not in this repository)', 'found by script in the saved page when it stands beside the entry (build/third_party.py); control: a planted sentence is not found')
# the third-party pages (C18, C29): sentences and sha256 checked in the saved pages beside the entry, or only the rows in a reader's clone
TPR = TP.rows(E); ok_, line_ = TP.check(TPR, OUTSIDE); print(line_)
if not ok_: bad += 1; print('THIRD-PARTY CHECK FAILED')
byname = {r['saved_as']: r for r in TPR}
for r in OWN:
    if r['sentence'] != byname[r['page'].split(': ', 1)[1]]['sentence_used']: bad += 1; print('OWN WORDS ROW DIFFERS FROM RECORD', r['body'])
if byname['anthropic_risk_report_aug2026_pdf_page_170.pdf']['sentence_used'] != QUOTE: bad += 1; print('C18 DIFFERS FROM RECORD')
if OUTSIDE and 'We develop and advocate for pragmatic policies to reduce risks of severe harm from social media.' in TP.text_of(os.path.join(OUTSIDE, 'secure_ai_project_home.html')): bad += 1; print('CONTROL FAILED C29')
with open(os.path.join(E, 'claims.tsv'), 'w', encoding='utf-8') as g:
    g.write('claim_id\tsentence\trests_on\thow\n')
    for r in C: g.write('\t'.join(r) + '\n')
print('claims', len(C), 'quotes not found', bad)
sys.exit(1 if bad else 0)
