#!/usr/bin/env python3
"""make_claims.py: writes claims.tsv (every sentence, name and date the cards and texts draw on, each found again by script in
its saved file) and pages/INDEX.tsv (the government documents held whole in this entry).
  python3 -I -B tools/make_claims.py [--sources <folder of the company copies kept outside the entry>]
Without --sources the company claims are written from the last run's rows and marked "not checked here"."""
import argparse, csv, hashlib, os, sys
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(H, 'tools'))
import textlib as T  # noqa: E402

AB1 = 'pages/ca_202720280AB1_from_bulk_2027/PRINT__2026-12-07__Introduced__version_99.xml'
SB27 = 'pages/ca_202720280SB27_from_bulk_2027/PRINT__2026-12-07__Introduced__version_99.xml'
SB53 = 'pages/CA-SB53-2025-CHP.xml'
A1405 = 'pages/ca_20252026_from_bulk_2025/AB1405_PRINT__2026-09-09__Chaptered__version_94.xml'
AN401958 = 'pages/ca_20252026_from_bulk_2025/SB813_analysis_401958_2026-06-30_assembly_privacy_and_consumer_protection.docx'
AN405897 = 'pages/ca_20252026_from_bulk_2025/AB1405_analysis_405897_2026-08-30_assembly_floor.docx'
AN405655 = 'pages/ca_20252026_from_bulk_2025/AB1405_analysis_405655_2026-08-27_senate_floor.docx'
GOVROWS = 'pages/ca_20252026_from_bulk_2025/ANALYSIS_ROWS.dat'
LOBCVR = 'pages/calaccess_bulk_20261209_rows/CVR_LOBBY_DISCLOSURE_CD__ROWS.dat'
LOBMEMO = 'pages/calaccess_bulk_20261209_rows/TEXT_MEMO_CD__ROWS.dat'
GOV = [  # id, what it is used for, file, part, the passage whole
    ('B01', 'AB 1: evaluator access (card 2)', AB1, 'bill', '(b) (1) (A) Except as otherwise specified by this chapter or required by state or federal law, a large frontier developer shall provide its assigned embedded evaluator with timely access to information, personnel, computing resources, facilities, and frontier models under the large frontier developer\'s control that is reasonably necessary to perform the evaluator\'s duties pursuant to this section, including by performing evaluations at the embedded evaluator\'s direction.'),
    ('B02', 'AB 1: no use or release until an evaluator has reported (card 2; long text)', AB1, 'bill', '(4) A large frontier developer shall not use or release a frontier model in a manner that could foreseeably affect a third party until an embedded evaluator has completed an evaluation and submitted a report pursuant to this subdivision.'),
    ('B03', 'AB 1: the State assigns evaluators (long text: "assign")', AB1, 'bill', '(4) Within 30 days after receiving notice pursuant to this subdivision, the office shall, in consultation with the Government Operations Agency, assign one or more embedded evaluators to the large frontier developer.'),
    ('B04', 'AB 1: emergency order (NOTES, leads for another pair only; not on a card or in a text)', AB1, 'bill', '(a) (1) If the office determines that immediate action is necessary to reduce the likelihood or severity of a critical safety incident, the office may issue an emergency order to prevent, halt, or mitigate the critical safety incident or harms associated with the critical safety incident pursuant to Article 13 (commencing with Section 11460.10) of Chapter 4.5 of Part 1 of Division 3 of Title 2 of the Government Code, notwithstanding subdivision (c) of Section 11460.20 of the Government Code.'),
    ('B05', 'AB 1: what an order may require (round 1; not on a card or in a text)', AB1, 'bill', '(b) An emergency order issued under subdivision (a) may require a person to take any action reasonably necessary to reduce the likelihood or severity of a critical safety incident, including, but not limited to, requiring the frontier developer to do any of the following:'),
    ('B06', 'AB 1: Cease (NOTES, leads for another pair only; not on a card or in a text)', AB1, 'bill', '(1) Cease research, development, assessment, use, or release of a frontier model under the developer\'s control.'),
    ('B07', 'AB 1: its author as printed', AB1, 'whole', 'Introduced by Assembly Member Bauer-Kahan'),
    ('B08', 'SB 27: its author as printed', SB27, 'whole', 'Introduced by Senator Becker'),
    ('B09', 'SB 27: limit on computing power (NOTES and tables only)', SB27, 'bill', '(a) (1) Beginning April 1, 2027, a very large frontier developer shall not use more than ____ percent of the total computing power described in subparagraph (C) of paragraph (1) of subdivision (a) of Section 22757.20 for the activities described in subclause (III) of clause (i) of subparagraph (C) of paragraph (1) of subdivision (a) of Section 22757.20.'),
    ('B10', 'SB 27: the subclause the limit points to ("AI research")', SB27, 'bill', '(III) Covered research and development.'),
    ('B11', 'SB 27: waiting period (NOTES and tables only)', SB27, 'bill', '(b) Beginning April 1, 2027, or beginning on the first day of the second calendar month after qualifying as a very large frontier developer, whichever is later, a very large frontier developer shall not do any of the following with respect to a frontier model during the first ____ days after its model weights were last changed:'),
    ('B12', 'AB 1: "the largest developers" is its "large frontier developer"', AB1, 'bill', '"Large frontier developer" means a frontier developer that, collectively with its affiliates, incurred more than one hundred million dollars ($100,000,000) in expenditures that contributed to the research or development of frontier models in the preceding 12 months.'),
    ('B13', 'AB 1: 24 hours (card 4)', AB1, 'bill', '(c) (1) Subject to paragraph (2), a frontier developer or an embedded evaluator shall report any critical safety incident pertaining to one or more of the frontier developer\'s frontier models to the office within 24 hours of the frontier developer learning facts sufficient to establish a reasonable belief that a critical safety incident has occurred.'),
    ('B14', 'SB 53: 15 days (card 4)', SB53, 'bill', '(c) (1) Subject to paragraph (2), a frontier developer shall report any critical safety incident pertaining to one or more of its frontier models to the Office of Emergency Services within 15 days of discovering the critical safety incident.'),
    ('B15', 'AB 1: contractors are covered employees (card 4)', AB1, 'bill', '(a) "Covered employee" means an employee, former employee, contractor, subcontractor, unpaid advisor, board member, or corporate officer of a frontier developer.'),
    ('B16', 'AB 1: a State center (card 4)', AB1, 'bill', '(b) On or before January 1, 2028, the Office of Emergency Services shall establish and lead the California Frontier AI Preparedness Center.'),
    ('B17', 'AB 1: penalty for any failure to comply (card 4)', AB1, 'bill', '22757.15. (a) A frontier developer that fails to comply with this chapter shall be subject to a civil penalty in an amount dependent upon the severity of the violation that does not exceed the greater of one million dollars ($1,000,000) or ____ percent of the frontier developer\'s global annual revenue in the most recent fiscal year, per violation per day that the violation occurs.'),
    ('B18', 'SB 27: its one "embedded evaluators" (LIMITS)', SB27, 'bill', 'It is the intent of the Legislature to enact legislation that would require a very large frontier developer to have embedded evaluators verify its frontier visibility reports required by Section 22757.20'),
    ('B19', 'AB 1: its digest on perjury (NOTES)', AB1, 'digest', 'By expanding the scope of the crime of perjury, this bill would impose a state-mandated local program.'),
    ('B20', 'SB 53 approved (card 1)', SB53, 'raw', '<caml:ActionText>APPROVED</caml:ActionText><caml:ActionDate>2025-09-29</caml:ActionDate>'),
    ('B21', 'AB 1 introduced (cards; texts)', AB1, 'raw', '<caml:ActionText>INTRODUCED</caml:ActionText><caml:ActionDate>2026-12-07</caml:ActionDate>'),
    ('B22', 'SB 27 introduced (cards; texts)', SB27, 'raw', '<caml:ActionText>INTRODUCED</caml:ActionText><caml:ActionDate>2026-12-07</caml:ActionDate>'),
    ('B23', 'AB 1 status: Pending Referral (bulk-file bill row)', 'pages/ca_202720280AB1_from_bulk_2027/BILL_ROW.dat', 'raw', '`Pending Referral`'),
    ('B24', 'SB 27 status: Pending Referral (bulk-file bill row)', 'pages/ca_202720280SB27_from_bulk_2027/BILL_ROW.dat', 'raw', '`Pending Referral`'),
    ('B25', 'AB 1: who may be an embedded evaluator from Dec. 1, 2027 (card 2; card 3 row tells it; NOTES)', AB1, 'bill', '(2) Beginning December 1, 2027, an AI auditor registered with the Government Operations Agency.'),
    ('B33', 'AB 1: the lead-in of the definition of embedded evaluator (card 3 row tells it)', AB1, 'bill', '(i) "Embedded evaluator" means either of the following entities assigned to a frontier developer by the office pursuant to this chapter:'),
    ('B26', 'AB 1: who may be one before Dec. 1, 2027 (NOTES; LIMITS)', AB1, 'bill', '(1) Before December 1, 2027, an entity with substantial professional expertise and a demonstrated track record in assessing catastrophic risks that meets the independence and integrity standards applicable to registered AI auditors.'),
    ('B27', 'AB 1405 as chaptered: its author as printed (card 3; long text "the author")', A1405, 'whole', 'Introduced by Assembly Member Bauer-Kahan'),
    ('B28', 'AB 1405: Chapter 178 (card 3)', A1405, 'raw', '<caml:ChapterNum>178</caml:ChapterNum>'),
    ('B29', 'AB 1405: approved 2026-09-09 (card 3; long text "by then law")', A1405, 'raw', '<caml:ActionText>APPROVED</caml:ActionText><caml:ActionDate>2026-09-09</caml:ActionDate>'),
    ('B30', 'AB 1405: introduced 2025-02-21 (NOTES)', A1405, 'raw', '<caml:ActionText>INTRODUCED</caml:ActionText><caml:ActionDate>2025-02-21</caml:ActionDate>'),
    ('B31', 'AB 1405 as chaptered: the registry date (NOTES; LIMITS)', A1405, 'bill', '(a) No later than January 1, 2029, the agency shall do all of the following:'),
    ('B32', 'AB 1405 as chaptered: no unregistered audits from 2029 (NOTES)', A1405, 'bill', 'Beginning January 1, 2029, a person shall not offer, sell, or conduct a covered AI audit unless the person is registered with'),
    ('G01', 'the committee as printed at the head of analysis 401958 (card 0; texts "a committee of California\'s Assembly")', AN401958, 'docx', 'ASSEMBLY COMMITTEE ON PRIVACY AND CONSUMER PROTECTION'),
    ('G02', 'analysis 401958: its hearing date as printed (LIMITS: the table dates it 2026-06-30)', AN401958, 'docx', 'Date of Hearing: July 1, 2026'),
    ('G03', 'analysis 401958: what it analyses (card 0)', AN401958, 'docx', 'SB 813 Author:(McNerney)'),
    ('G04', 'analysis 401958: the committee\'s comment heading', AN401958, 'docx', 'AI auditing. Auditing may evoke visions'),
    ('G05', 'analysis 401958: THE COMMITTEE\'S sentence (card 0 crop; long text; release B)', AN401958, 'docx', 'Anthropic\'s position has since shifted toward calling for mandatory, binding pre-deployment testing and auditing for frontier models.'),
    ('G06', 'analysis 401958: the sentence after it (NOTES ii: "clearly here")', AN401958, 'docx', 'In an essay published earlier this month, Anthropic CEO Dario Amodei argued these previously abstract risks are now "clearly here":'),
    ('G07', 'analysis 401958: Anthropic in 2024 as the analysis quotes it (NOTES i; source not held)', AN401958, 'docx', 'We expect that ultimately some form of third-party testing will be a legal requirement for widely deploying AI models'),
    ('G08', 'analysis 401958: the committee\'s lead-in to that quotation (NOTES i)', AN401958, 'docx', 'In 2024, Anthropic, a major developer of large language models and frequent advocate for safety-oriented AI development, argued that independent third-party testing and auditing should become a central feature of frontier AI governance'),
    ('G09', 'analysis 401958: the committee chair as printed (NOTES)', AN401958, 'docx', 'Rebecca Bauer-Kahan, Chair'),
    ('G10', 'floor analysis 405897: its lead-in (card 3 crop)', AN405897, 'docx', 'Arguments in Support According to Anthropic:'),
    ('G11', 'floor analysis 405897: Anthropic\'s first sentence as printed (card 3 crop; long text)', AN405897, 'docx', 'There is more work to be done to ensure AI developers are required to put safe guardrails in place that are evaluated by independent third party experts.'),
    ('G12', 'floor analysis 405897: Anthropic\'s second sentence as printed (card 3 crop)', AN405897, 'docx', 'We stand ready to collaborate with policymakers to get this right.'),
    ('G13', 'floor analysis 405897: the third sentence of the paragraph (card 3 crop, unshaded)', AN405897, 'docx', 'We strongly support California taking this simple but important step to designate AI auditors and thereby help to create an ecosystem of qualified organizations to perform AI audits that assess compliance with state law.'),
    ('G14', 'floor analysis 405897: its author line (card 3)', AN405897, 'docx', 'AB 1405 Author:(Bauer-Kahan)'),
    ('G15', 'floor analysis 405897: the analysis on who supports audits (NOTES iv)', AN405897, 'docx', 'Civil society, industry, and governmental groups all have expressed support for independent third-party audits of AI systems'),
    ('G16', 'Senate floor analysis 405655: Anthropic on the support list "Verified 8/25/26" (card 3)', AN405655, 'docx', 'SUPPORT: (Verified 8/25/26) A-LIGN Anthropic'),
    ('G17', 'Senate floor analysis 405655: the bill as author-sponsored (NOTES iv)', AN405655, 'docx', 'This bill is author-sponsored and supported by Oakland Privacy and Transparency Coalition.ai.'),
    ('G24', 'analysis 401958: the line after the chief executive\'s June 2026 essay, on the framework (NOTES E; round 3)', AN401958, 'docx', 'Alongside this essay, Anthropic released an "advanced AI framework" that included a requirement for developers of advanced AI systems to partner with independent evaluators.'),
    ('G18', 'the analysis table row of 401958: dated 2026-06-30 (its last column; 405897 and 405655 in the same file)', GOVROWS, 'raw', '2026-06-30 12:44:09'),
    ('G19', 'lobbying report 3177089 (Anthropic PBC, Form 635, April 1 to June 30, 2026): its description as printed names AB 1405 (card 3)', LOBCVR, 'raw', 'AB 1405, 1864, 2023; SB 53, 813, 1119; Legislature re:'),
    ('G20', 'lobbying report 3177089: its period and report date as the cover row prints them (card 3)', LOBCVR, 'raw', '7/30/2026 12:00:00 AM\\t4/1/2026 12:00:00 AM\\t6/30/2026 12:00:00 AM'),
    ('G21', 'lobbying report 3224307 (July 1 to Sept. 30, 2026): its description, in the attachment, names AB 1405 (card 3)', LOBMEMO, 'raw', 'Attachment Part I\\tAB 1405, 1864, 2023; SB 53, 503, 813, 1106, 1119; Legislature re:'),
    ('G22', 'lobbying report 3224307: the subject "Independent Evaluations/ Audits" as printed (card 3)', LOBMEMO, 'raw', 'Independent Evaluations/ Audits'),
    ('G23', 'lobbying report 3224307: its period and report date as the cover row prints them; the cover prints "See attachment." (card 3)', LOBCVR, 'raw', '10/30/2026 12:00:00 AM\\t7/1/2026 12:00:00 AM\\t9/30/2026 12:00:00 AM'),
]
CO = [  # id, use, document key (record/company_documents.tsv), passage
    ('Q01', 'essay title and printed date (cards 1 to 4; texts)', 'pace_part_2', 'We Must Pace the Frontier, Part 2 November 2026'),
    ('Q02', 'essay: five elements (texts: "five")', 'pace_part_2', 'I believe that effective AI safety legislation should have at least 5 central elements:'),
    ('Q03', 'essay element 3 (card 2 crop; long text quotes it up to "embedded evaluators", the sentence goes on)', 'pace_part_2', 'All frontier AI companies should be required to grant roughly employee-like access to embedded evaluators who can independently assess whether the company\'s safety practices and risk controls are adequate, and verify that they operate as described.'),
    ('Q04', 'essay element 2 (card 4 grid)', 'pace_part_2', 'The government should have the ability to block both commercial model releases and internal frontier training/deployments if they present an unacceptable risk to the public, although such decisions should be subject to a well-defined administrative process to avoid arbitrary, secretive judgement calls.'),
    ('Q05', 'essay element 4 (card 4 grid, labelled "A speed limit")', 'pace_part_2', 'A promising proposal for doing so is to impose a "waiting period" - set at perhaps 60 to 90 days initially, with discretion for a qualified agency (see below) to increase it substantially - during which a frontier AI model with significantly greater capabilities cannot be used to enhance the capabilities of future frontier AI models'),
    ('Q06', 'essay on a compute limit (NOTES point 5)', 'pace_part_2', 'Although I remain open to both, I am currently more enthusiastic about (b), because it more directly incentivizes making models safer, rather than merely slowing the development of models that may or may not be safe.'),
    ('Q07', 'Dec. 18 page: printed date (card 1; NOTES xi)', 'expanding_safeguards_dec18', 'Expanding our safeguards on AI research Published Dec 18, 2026'),
    ('Q08', 'Dec. 18 page (NOTES xi; not in the texts)', 'expanding_safeguards_dec18', 'These steps are voluntary.'),
    ('Q09', 'Dec. 18 page (NOTES xi; not in the texts)', 'expanding_safeguards_dec18', 'We would prefer them not to be: we support laws that would apply to every frontier developer, including us, with waiting periods of perhaps 60-90 days and government power to block training runs or model releases.'),
    ('Q10', 'Dec. 18 page: what "These steps" are (the three sentences before it)', 'expanding_safeguards_dec18', 'We delayed our next major pretraining run by at least six weeks, primarily to improve model-weight security and alignment, and we\'re testing a 14-day waiting period before we use new frontier models on capabilities research. We also give external evaluators employee-like access to our systems, so they can check our safety and security work.'),
    ('Q11', '2026 public benefit report, page 9: its one "embedded evaluators" (card 1 row; LIMITS)', 'public_benefit_report_2026', 'Among our recommendations, we advocated that AI companies bring in embedded evaluators to verify safety practices.'),
    ('Q12', '2026 public benefit report, page 9: "September 2026" as the report gives it (card 1 row)', 'public_benefit_report_2026', 'In September 2026, we called on the AI ecosystem to pace the frontier.'),
    ('Q13', '2026 public benefit report, page 9: the METR partnership (card 1 report row; NOTES viii; not in the texts)', 'public_benefit_report_2026', 'We have committed to doing this ourselves, and have since announced an initial embedded evaluation partnership with METR and are exploring a partnership with Accenture.'),
    ('Q14', 'letter of July 23, 2024, p. 6: the testing line (card 0 crop; long text; texts)', 'sb1047_letter_20240723__documentcloud_copy', 'Lowering the expectations for completely precise and independently reproducible testing procedures.'),
    ('Q15', 'letter p. 6: the reason that follows (card 0 crop, unshaded; NOTES i)', 'sb1047_letter_20240723__documentcloud_copy', 'Our experience is that policies like SSPs are wet clay and companies are still learning and iterating rapidly on them - if we are overly prescriptive now, we risk "locking the industry in" to poor practices for the long-term.'),
    ('Q16', 'letter p. 6: the lead-in, "minor changes" (card 0 crop)', 'sb1047_letter_20240723__documentcloud_copy', 'We also call for a number of minor changes, such as:'),
    ('Q17', 'letter p. 6: the catch-22 line (NOTES i)', 'sb1047_letter_20240723__documentcloud_copy', 'Removing a potential catch-22 where existing bill text could be interpreted as preventing external testing of a model before a model was tested.'),
    ('Q18', 'essay: "already begun" (card 0 crop; long text; texts)', 'pace_part_2', 'Embedded Evaluators with Employee-Like Access. Anthropic has already begun the work of granting embedded evaluators employee-like access.'),
    ('Q19', 'essay: footnote 4 (NOTES vii)', 'pace_part_2', 'To be clear, the principles laid out above are intended to be applicable to not only US federal legislation, but also state legislation and legislation outside the US'),
    ('Q21', 'letter p. 6: the reason\'s second sentence (card 0 crop (a), unshaded; NOTES C; round 3)', 'sb1047_letter_20240723__documentcloud_copy', 'As frontier model training runs may last several months, it is also impractical to state comprehensively and reproducibly the details of all predeployment tests that will be run before initiating a months-long training run.'),
    ('Q22', 'letter p. 3: the ask on "Broad pre-harm enforcement" (NOTES D; round 3)', 'sb1047_letter_20240723__documentcloud_copy', 'Broad pre-harm enforcement. The current bill requires AI companies to design and implement SSPs that meet certain standards - for example they must include testing sufficient to provide a "reasonable assurance" that the AI system will not cause a catastrophe, and must "consider" yet-to-be-written guidance from state agencies.'),
    ('Q23', 'letter p. 1: its addressee (long text: "a California Assembly committee"; round 3)', 'sb1047_letter_20240723__documentcloud_copy', 'Honorable Buffy Wicks Chair, California Assembly Appropriations Committee'),
    ('Q20', 'Dec. 18 page: external evaluators (NOTES xi; check of "what it already does"; NOT in the texts)', 'expanding_safeguards_dec18', 'We also give external evaluators employee-like access to our systems, so they can check our safety and security work.'),
]


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--sources')
    a = ap.parse_args()
    rows = []
    for cid, use, f, part, passage in GOV:
        p = os.path.join(H, f)
        t = open(p, encoding='utf-8').read() if part == 'raw' else (T.straight(T.flat_docx(p)) if part == 'docx' else T.flat_xml(p, part))
        ok = (passage.replace('\\t', '\t') in t) if part == 'raw' else T.found(passage, t)
        if not ok:
            raise SystemExit(f'{cid} not found in {f}')
        rows.append({'claim': cid, 'used_for': use, 'passage': passage, 'document': f, 'sha256': sha(p),
                     'how_read': 'found again by script in the official file held in this entry (' + part + ')'})
    docs = {d['document']: d for d in csv.DictReader(open(os.path.join(H, 'record', 'company_documents.tsv'), encoding='utf-8', newline=''), delimiter='\t', quoting=csv.QUOTE_NONE)}
    for cid, use, key, passage in CO:
        d = docs[key]
        how = 'not checked here (the company copy is kept outside the entry)'
        if a.sources:
            p = os.path.join(a.sources, d['kept_outside_the_entry_as'])
            if sha(p) != d['sha256']:
                raise SystemExit('sha256 differs: ' + p)
            t = T.flat_pdf(p) if p.endswith('.pdf') else T.flat_html(p)
            if not T.found(passage, t):
                raise SystemExit(f'{cid} not found in {key}')
            how = 'found again by script in the saved copy (kept outside the entry; sha256 as given)'
        rows.append({'claim': cid, 'used_for': use, 'passage': passage, 'document': d['title'] + ' | ' + d['address'] + ' | ' + d['date_as_printed'],
                     'sha256': d['sha256'], 'how_read': how})
    cols = ['claim', 'used_for', 'passage', 'document', 'sha256', 'how_read']
    with open(os.path.join(H, 'claims.tsv'), 'w', encoding='utf-8') as fh:
        fh.write('\t'.join(cols) + '\n')
        for r in rows:
            fh.write('\t'.join(r[c].replace('\t', ' ') for c in cols) + '\n')
    idx = []
    for root, ds, fs in os.walk(os.path.join(H, 'pages')):
        for fn in sorted(fs):
            if fn == 'INDEX.tsv':
                continue
            p = os.path.join(root, fn)
            idx.append((os.path.relpath(p, H), os.path.getsize(p), sha(p)))
    with open(os.path.join(H, 'pages', 'INDEX.tsv'), 'w', encoding='utf-8') as fh:
        fh.write('path\tbytes\tsha256\tsource\n')
        for p, n, h in sorted(idx):
            src = ('https://downloads.leginfo.legislature.ca.gov/pubinfo_2025.zip (the 2025-26 bulk file, 1,292,419,663 bytes, Last-Modified Mon, 30 Nov 2026 05:26:04 GMT, read 2026-12-19T19:23:04Z, sha256 304e9725c914388236ca04dc5ca3428789720996cef5f798a7029240bd096c7a; members in SOURCE.tsv beside it)'
                   if 'ca_20252026_from_bulk_2025' in p else 'https://downloads.leginfo.legislature.ca.gov/pubinfo_2027.zip (the 2027-28 bulk file, 134,272,327 bytes, Last-Modified Mon, 14 Dec 2026 05:22:27 GMT, read 2026-12-19T20:01:15Z, sha256 0d1459ab1ba68b440dc49b20d393703a7cb8a29660898c9ac03988355543707d; member and table row in SOURCE.tsv beside it)'
                   if '2027' in p else 'https://campaignfinance.cdn.sos.ca.gov/dbwebexport.zip (the California Secretary of State\'s CAL-ACCESS raw data export, Last-Modified Wed, 09 Dec 2026 09:52:42 GMT, read 2026-12-10T09:24:56Z; members CalAccess/DATA/CVR_LOBBY_DISCLOSURE_CD.TSV and TEXT_MEMO_CD.TSV; the rows copied from saved extracts, each with its sha256, in SOURCE.tsv beside it)'
                   if 'calaccess_bulk' in p else 'https://downloads.leginfo.legislature.ca.gov/pubinfo_2025.zip (BILL_VERSION_TBL_8965.lob; Last-Modified Mon, 30 Nov 2026 05:26:04 GMT)')
            fh.write(f'{p}\t{n}\t{h}\t{src}\n')
    print('claims:', len(rows), 'pages indexed:', len(idx))


if __name__ == '__main__':
    main()
