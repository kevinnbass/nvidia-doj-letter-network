#!/usr/bin/env python3
"""make_claims.py: writes claims.tsv (every mark, every quotation and every fact on the cards and in the texts, with its page).
Run after tools/make_inputs.py: python3 -I -B tools/make_claims.py [--sources <folder>]
Round 4: company documents (Anthropic's pages and letters, the essays of Dario Amodei, the post on X) are not in the entry.
A claim that quotes one carries the document's ADDRESS in its page column and the saved copy's sha256
(record/company_documents.tsv). With --sources <folder> (the saved copies under their names in the record's column
kept_outside_the_entry_as) each such passage is cut from the saved copy, whose sha256 is checked first; without it those
rows are kept from claims.tsv as they stand and the tool says so. Government documents are cut from pages/ as before."""
import csv, hashlib, os, re, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, 'tools'))
import make_inputs as mi

P = lambda *a: os.path.join(HERE, *a)
sha = lambda p: hashlib.sha256(open(P(p), 'rb').read()).hexdigest()


def tsv(p):
    with open(P(p), encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE, escapechar='\\'))


# (id, kind, claim text, page, start phrase, end phrase) : the quoted passage is cut from the page by script
FACTS = [
    ('Q01', 'quotation', 'The list opens', 'pages/essays/pace_part_2.html', 'I believe that effective AI safety legislation should have at least 5 central elements:', 'central elements:'),
    ('Q02', 'quotation', 'Essay title and printed date', 'pages/essays/pace_part_2.html', 'We Must Pace the Frontier, Part 2 November 2026', 'November 2026'),
    ('Q03', 'quotation', 'Helping to pass (June 2026 essay)', 'pages/essays/policy_on_the_ai_exponential.html', 'Thus, in 2025, Anthropic supported transparency legislation', 'at the federal level .'),
    ('Q04', 'quotation', 'Beyond transparency (June 2026 essay)', 'pages/essays/policy_on_the_ai_exponential.html', 'It is time to go beyond transparency to more serious and binding regulation of AI.', 'regulation of AI.'),
    ('Q05', 'quotation', 'June 2026 printed date', 'pages/essays/policy_on_the_ai_exponential.html', 'June 2026', 'June 2026'),
    ('Q06', 'quotation', 'Dec. 18 page: voluntary', 'pages/anthropic/expanding_safeguards_dec18.html', 'These steps are voluntary.', 'block training runs or model releases.'),
    ('Q07', 'quotation', 'Dec. 18 page date', 'pages/anthropic/expanding_safeguards_dec18.html', 'Published Dec 18, 2026', 'Dec 18, 2026'),
    ('Q08', 'quotation', 'SB 53 endorsed (disclosure requirements)', 'pages/anthropic/endorsing_sb53.html', 'Anthropic is endorsing SB 53 , the California bill', 'like Anthropic.'),
    ('Q09', 'quotation', 'SB 53 page on disclosure', 'pages/anthropic/endorsing_sb53.html', 'through disclosure requirements rather than the prescriptive technical mandates', "last year's efforts."),
    ('Q10', 'quotation', 'Some implemented in state laws (essay, element 1)', 'pages/essays/pace_part_2.html', 'Some of these have been implemented in state laws in 2025 and 2026.', 'in 2025 and 2026.'),
    ('Q11', 'quotation', 'Illinois: incidents within 72 hours', 'pages/illinois/public_act_104-0538.pdf', 'the Agency and the Attorney General within 72 hours', 'within 72 hours'),
    ('Q12', 'quotation', 'Illinois: annual third-party audit', 'pages/illinois/public_act_104-0538.pdf', 'a large frontier developer shall annually retain a third party to perform an independent audit', 'the requirements of this Section.'),
    ('Q13', 'quotation', 'Illinois: short title', 'pages/illinois/public_act_104-0538.pdf', 'This Act may be cited as the Artificial Intelligence Safety Measures Act.', 'Safety Measures Act.'),
    ('Q14', 'quotation', 'S. 5856: halt training (emergency order)', 'pages/bills/BILLS-119s5856is.xml', 'halt or limit training, testing, internal use, or deployment of an artificial intelligence model;', 'artificial intelligence model;'),
    ('Q15', 'quotation', 'S. 5856: hearing before an administrative law judge', 'pages/bills/BILLS-119s5856is.xml', 'the frontier developer may request a hearing before an administrative law judge', 'administrative law judge'),
    ('Q16', 'quotation', 'S. 5856: emergency order expires 90 days after service', 'pages/bills/BILLS-119s5856is.xml', 'expire 90 days after such service', '90 days after such service'),
    ('Q17', 'quotation', 'Lobbying report lists S.5061 and H.R.9925 (third quarter 2026, posted 2026-10-20)', 'pages/lobbying/lda_d0b9f104_api.json', 'S.5061', 'S.5061'),
    ('Q18', 'quotation', 'Lobbying report lists H.R.9925', 'pages/lobbying/lda_d0b9f104_api.json', 'H.R.9925', 'H.R.9925'),
    ('Q19', 'quotation', 'Dec. 18 page: including us', 'pages/anthropic/expanding_safeguards_dec18.html', 'we support laws that would apply to every frontier developer, including us', 'including us'),
    ('Q20', 'quotation', 'SB 1047 letter of July 23, 2024 (copy on DocumentCloud, a third party host)', 'pages/anthropic/sb1047_letter_20240723__documentcloud_copy.pdf', 'Anthropic does not support SB 1047 in its current form.', 'in its current form.'),
    ('Q21', 'quotation', 'SB 1047 letter to Gov. Newsom, Aug. 21, 2024', 'pages/anthropic/letter_newsom_20240821.pdf', 'In our assessment the new SB 1047 is substantially improved', 'outweigh its costs.'),
    ('Q22', 'quotation', "Anthropic's framework page (June 2026 framework): block or deter", 'pages/anthropic/policy_on_the_ai_exponential_framework.html', 'When a model poses risks of this kind, the government should have the legal authority', 'escalate with repeated violations.'),
    ('Q23', 'quotation', "Elon Musk's reply of Dec. 18, 2026 (the planned quote target; saved post record)", 'pages/x/elon_reply_2134151355094782252.json', 'blast radius', 'blast radius'),
    ('Q24', 'quotation', "Anthropic's letter of Aug. 21, 2024 confirms the July letter (support if amended)", 'pages/anthropic/letter_newsom_20240821.pdf', 'Anthropic submitted a Support if Amended letter regarding SB 1047', 'amendments to the bill.'),
    ('Q25', 'quotation', 'Anthropic 2026 Public Benefit Report: worked with lawmakers (the page footer "8 Our assessment" sits between "we" and "worked" in the text layer)', 'pages/anthropic/public_benefit_report_2026.pdf', 'worked with lawmakers to strengthen and pass', "Illinois\u2019s SB 315."),
    ('Q26', 'status', 'New York S6953-B (A06453): signed Dec. 19, 2025, chapter 699 (Assembly bill page for A06453, fetched 2026-12-10T08:20:35Z)', 'pages/new_york/assembly_A06453_bill_page.html', '12/19/2025 SIGNED CHAP.699', 'SIGNED CHAP.699'),
    ('Q27', 'quotation', 'H.R. 9925 sec. 9 heading', 'pages/bills/BILLS-119hr9925ih.xml', 'Relationship to State laws', 'Relationship to State laws'),
    ('Q28', 'quotation', 'Essay: an early outline (the sentence goes on: "focused on five principles: ...")', 'pages/essays/pace_part_2.html', 'In this essay, I suggest an early outline of possible frontier AI legislation', 'pacing the frontier of AI.'),
    ('Q29', 'quotation', 'New York S6953-B sec. 1421(2): the bar on deployment (PDF page 4, read on the page image)', 'pages/new_york/S6953B.pdf', 'A large developer shall not deploy a frontier model if doing so', 'unreasonable risk of critical harm.'),
    ('Q30', 'quotation', 'New York S8828 sec. 2: the repeal and the new article (PDF page 2, read on the page image)', 'pages/new_york/S8828.pdf', 'Article 44-B of the general business law, as added by a chapter', 'is added to read as follows:'),
    ('Q31', 'status', 'New York S6953-B: the bill\'s date in the Senate, as the second amended print carries it (the date the bill was introduced in the Senate, not a date of printing)', 'pages/new_york/S6953B.pdf', 'IN SENATE March 27, 2025', 'March 27, 2025'),
    ('Q32', 'status', 'New York S8828: the bill\'s date in the Senate, as its print carries it', 'pages/new_york/S8828.pdf', 'IN SENATE January 8, 2026', 'January 8, 2026'),
    ('Q33', 'status', 'California SB 1047: vetoed (the legislature\'s bill history, pubinfo_2023 bulk file: line 37 of the saved extract; 34 is its action sequence)', 'pages/california/BILL_HISTORY_TBL__SB1047_rows.tsv', '2024-09-29 00:00:00 Vetoed by the Governor.', 'Vetoed by the Governor.'),
    ('Q34', 'status', 'California SB 53: chapter 138, chaptered 2025-09-29 (official XML header)', 'pages/california/CA-SB53-2025-CHP.xml', '<caml:ChapterNum>138</caml:ChapterNum>', '<caml:ChapterNum>138</caml:ChapterNum>'),
    ('Q35', 'status', 'California SB 53: the CHAPTERED action and date (official XML header)', 'pages/california/CA-SB53-2025-CHP.xml', '<caml:ActionText>CHAPTERED</caml:ActionText><caml:ActionDate>2025-09-29</caml:ActionDate>', '2025-09-29</caml:ActionDate>'),
    ('Q36', 'status', 'California SB 1047: the ENROLLED text (official XML header)', 'pages/california/CA-SB1047-2024-ENR.xml', '<caml:MeasureState>ENR</caml:MeasureState>', 'ENR</caml:MeasureState>'),
    ('Q37', 'quotation', 'Illinois Public Act 104-0538, Section 99', 'pages/illinois/public_act_104-0538.pdf', 'This Act takes effect January 1, 2027.', 'January 1, 2027.'),
    ('Q38', 'quotation', 'Essay: the element-2 testing sentence', 'pages/essays/pace_part_2.html', 'In addition to risk assessments by the company itself', 'organizations they license.'),
    ('Q39', 'quotation', 'S. 5856 sec. 10(c): the emergency order, from the start of its sentence', 'pages/bills/BILLS-119s5856is.xml', 'In exercising the authority granted under subsection (b), the Director may issue an emergency order to', 'artificial intelligence model;'),
    ('Q40', 'quotation', 'S. 5856 sec. 9(f)(2)(A): a restriction names the standard', 'pages/bills/BILLS-119s5856is.xml', 'the applicable standard that the proposed deployment fails to satisfy', 'fails to satisfy'),
    ('Q41', 'quotation', 'Governor of New York page, Dec. 19, 2025 (fetched 2026-12-10): chapter amendments named', 'pages/new_york/governor_raise_signing_page.html', 'The agreed-upon chapter amendments to the RAISE Act (S6953B/A6453B)', 'within 72 hours of determining that an incident occurred.'),
    ('Q42', 'status', 'New York S06953, official Assembly history: the first amended print', 'pages/new_york/NY-S6953B-history.html', 'PRINT NUMBER 6953A', 'PRINT NUMBER 6953A'),
    ('Q43', 'status', 'New York S06953, official Assembly history: the second amended print, S6953-B', 'pages/new_york/NY-S6953B-history.html', 'PRINT NUMBER 6953B', 'PRINT NUMBER 6953B'),
    ('Q44', 'status', 'New York S06953, official Assembly history: passed the Senate', 'pages/new_york/NY-S6953B-history.html', 'PASSED SENATE', 'PASSED SENATE'),
    ('Q45', 'status', 'New York S06953, official Assembly history: delivered to the Governor', 'pages/new_york/NY-S6953B-history.html', 'DELIVERED TO GOVERNOR', 'DELIVERED TO GOVERNOR'),
    ('Q46', 'status', 'New York S06953 (S6953-B), official Assembly history: signed Dec. 19, 2025, chapter 699', 'pages/new_york/NY-S6953B-history.html', '12/19/2025 SIGNED CHAP.699', 'SIGNED CHAP.699'),
    ('Q47', 'status', 'New York S08828, official Assembly history, summary line: repeals and adds article 44-B', 'pages/new_york/NY-S8828-history.html', 'Rpld & add Art 44-B', 'Rpld & add Art 44-B'),
    ('Q48', 'status', 'New York S08828, official Assembly history: signed March 27, 2026, chapter 96', 'pages/new_york/NY-S8828-history.html', '03/27/2026 SIGNED CHAP.96', 'SIGNED CHAP.96'),
    ('Q49', 'status', 'California SB 53, the legislature\'s bill history (pubinfo_2025 bulk file, action 36, 2025-09-29)', 'pages/california/CA-SB53-history.dat', '2025-09-29 00:00:00 `Approved by the Governor.`', 'Approved by the Governor.'),
    ('Q50', 'status', 'California SB 53, the legislature\'s bill history (pubinfo_2025 bulk file, action 37, 2025-09-29)', 'pages/california/CA-SB53-history.dat', 'Chaptered by Secretary of State. Chapter 138, Statutes of 2025.', 'Statutes of 2025.'),
    ('Q51', 'status', 'California SB 1047, the legislature\'s bill history (pubinfo_2023 bulk file, action 34, 2024-09-29)', 'pages/california/CA-SB1047-history.dat', '2024-09-29 00:00:00 `Vetoed by the Governor.`', 'Vetoed by the Governor.'),
    ('Q52', 'quotation', 'SB 1047 letter to Gov. Newsom, Aug. 21, 2024: the sentence after "benefits likely outweigh its costs" (PDF page 1)', 'pages/anthropic/letter_newsom_20240821.pdf', 'However, we are not certain of this', 'concerning or ambiguous to us.'),
    ('Q53', 'quotation', 'Dec. 18 page: the limits on Anthropic\'s own work that "These steps" refers to (the two sentences before "These steps are voluntary.")', 'pages/anthropic/expanding_safeguards_dec18.html', 'We delayed our next major pretraining run by at least six weeks', 'check our safety and security work.'),
    ('Q55', 'quotation', 'Essay: the waiting period of element 4, its length', 'pages/essays/pace_part_2.html', 'set at perhaps 60 to 90 days initially', '60 to 90 days initially'),
    ('Q56', 'quotation', 'SB 1047 letter to Gov. Newsom, Aug. 21, 2024: the two sentences together, as the grid\'s note on the letters and NOTES quote them (PDF page 1)', 'pages/anthropic/letter_newsom_20240821.pdf', 'In our assessment the new SB 1047 is substantially improved', 'concerning or ambiguous to us.'),
    ('Q54', 'quotation', 'Dec. 18 page: the whole sentence after the limits Anthropic lists ("These steps" are those limits)', 'pages/anthropic/expanding_safeguards_dec18.html', 'These steps are voluntary.', 'These steps are voluntary.'),
    ('Q57', 'quotation', 'New York S8828 sec. 1428(1): the filing gate, the whole sentence (PDF page 8, lines 24 to 28, read on the page image). S8828 holds no bar tied to risk; its sec. 1428(1) bars developing, deploying or operating a frontier model without a current disclosure statement on file.', 'pages/new_york/S8828.pdf', 'Except as otherwise provided in this section, no large frontier developer may develop', 'paying the required share.'),
]
RAW = {'Q34', 'Q35', 'Q36'}
COMPANY = ('pages/anthropic/', 'pages/essays/', 'pages/x/')


def company():
    return {d['kept_outside_the_entry_as']: d for d in tsv('record/company_documents.tsv')}


def sources_arg():
    a = sys.argv
    return a[a.index('--sources') + 1] if '--sources' in a else None  # read in the raw XML header (the header is not part of the law's text)


def page_text(path, raw=False, outside=False):
    if outside:  # a saved company copy outside the entry, given by its full path
        if path.endswith('.html'):
            return mi.html_text(path)
        if path.endswith('.pdf'):
            return ' '.join(mi.il_pages(path))
        return open(path, encoding='utf-8').read()
    if raw:
        return open(P(path), encoding='utf-8').read()
    if path.startswith('pages/new_york/') and path.endswith('.pdf'):
        return mi.ny_text(P(path))
    if path.startswith('pages/new_york/') and path.endswith('.html'):
        return mi.html_text(P(path))
    if path.startswith('pages/california/') and path.endswith('.xml'):
        return mi.ca_text(P(path))
    if path.endswith(('.tsv', '.dat')):
        return ' '.join(open(P(path), encoding='utf-8').read().split())
    if path.endswith('.html'):
        return mi.html_text(P(path))
    if path.endswith('.xml'):
        return mi.xml_text(P(path))
    if path.endswith('.pdf'):
        return ' '.join(mi.il_pages(P(path)))  # works for any PDF; the header it strips is the Illinois act's
    return open(P(path), encoding='utf-8').read()


def main():
    out = []
    src = sources_arg()
    docs = company()
    old = {c['claim']: c for c in tsv('claims.tsv')} if os.path.exists(P('claims.tsv')) else {}
    if not src:
        print('make_claims: sources not given (--sources): quotations of company documents kept from claims.tsv as they stand, not checked here')
    for f in FACTS:
        if f[3].startswith(COMPANY):
            d = docs[f[3]]
            if src:
                path = os.path.join(src, f[3])
                if hashlib.sha256(open(path, 'rb').read()).hexdigest() != d['sha256']:
                    raise SystemExit('saved copy differs from record/company_documents.tsv: ' + f[3])
                t = page_text(path, False, outside=True)
                passage = mi.cut(t, f[4], f[5])
            else:
                passage = old[f[0]]['quoted_passage']
            out.append([f[0], f[1], f[2], passage, d['address'], d['sha256'],
                        'cut from the saved copy by script; the company page is not in this entry (record/company_documents.tsv)'])
            continue
        t = page_text(f[3], f[0] in RAW)
        out.append([f[0], f[1], f[2], mi.cut(t, f[4], f[5]), f[3], sha(f[3]), 'cut from the saved page by script'])
    el = {e['element']: e for e in tsv('data/input/elements.tsv')}
    for e in el.values():
        out.append(['E-' + e['element'], 'element', e['head'] + ' (test: ' + e['test'] + ')', e['sentence'], e['page'], e['sha256'],
                    'cut from the saved copy by script (tools/make_inputs.py); the essay is not in this entry (record/company_documents.tsv)'])
    for c in tsv('data/input/cells.tsv'):
        if c['mark'] in ('full', 'half'):
            out.append([f"M-{c['row']}-{c['element']}", 'mark:' + c['mark'],
                        f"{c['row']} {c['section']}: {c['why']}" + (f" [{c['words']}]" if c['words'] else ''),
                        c['sentence'], c['page'], sha(c['page']), 'cut from the saved page by script' + (f"; PDF page {c['pdf_page']}" if c['pdf_page'] else '')])
    for r in tsv('data/input/rows.tsv'):
        if r['row'] in mi.BILLS:
            out.append([f"S-{r['row']}", 'status', f"{r['label']} {r['title']}: sponsor {r['sponsor']}; introduced {r['introduced']}; latest action {r['status_as_printed']}",
                        '', 'pages/status/BILLSTATUS-119' + r['row'].lower().replace('hr', 'hr') + '.xml', '', 'read from the bill status file'])
    # the negative of the New York scene: S8828 holds no bar tied to risk (its filing gate, sec. 1428(1), is claim Q57); control: the same words in S6953-B
    s88, s69 = mi.ny_text(P('pages/new_york/S8828.pdf')).lower(), mi.ny_text(P('pages/new_york/S6953B.pdf')).lower()
    words = ['shall not deploy', 'not deploy', 'unreasonable risk']
    out.append(['N01', 'negative', 'S8828 holds no bar tied to risk; its sec. 1428(1) bars developing, deploying or operating a frontier model without a current disclosure statement on file (claim Q57). Search of S8828: ' + '; '.join(f'{w}={s88.count(w)}' for w in words)
                + ' (control, S6953-B: ' + '; '.join(f'{w}={s69.count(w)}' for w in words) + f'; planted phrase {mi.PLANTED!r}: {s88.count(mi.PLANTED)})',
                '', 'pages/new_york/S8828.pdf', sha('pages/new_york/S8828.pdf'), 'searched in the text layer by script; the 9 page images read'])
    for o in out:
        if o[4].startswith('pages/status/'):
            o[5] = sha(o[4])
    with open(P('claims.tsv'), 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, delimiter='\t', quoting=csv.QUOTE_NONE, escapechar='\\', lineterminator='\n')
        w.writerow(['claim', 'kind', 'claim_text', 'quoted_passage', 'page', 'sha256', 'how_read'])
        for o in out:
            w.writerow([str(x).replace('\t', ' ') for x in o])
    # the record of company documents: which claims quote each
    rec = tsv('record/company_documents.tsv')
    by_addr = {}
    for o in out:
        by_addr.setdefault(o[4], []).append(o[0])
    for d in rec:
        d['claims'] = ', '.join(by_addr.get(d['address'], [])) or ('none; the crops in crops/ are cut from this rendering' if 'rendered' in d['document'] else 'none (held as read)')
    with open(P('record/company_documents.tsv'), 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, delimiter='\t', quoting=csv.QUOTE_NONE, escapechar='\\', lineterminator='\n')
        w.writerow(list(rec[0].keys()))
        for d in rec:
            w.writerow(list(d.values()))


if __name__ == '__main__':
    main()
