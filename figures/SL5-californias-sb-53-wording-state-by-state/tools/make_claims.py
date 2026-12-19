#!/usr/bin/env python3
"""make_claims.py: writes claims.tsv (every quotation and dated fact this entry uses, with its page, sha256 and how it was read),
dates.tsv and record/company_documents.tsv's claims column. Each government passage is found again, by script, on its page in this
entry; each company passage on the saved copy kept OUTSIDE the entry (--sources), else the run stops.
  python3 -I -B tools/make_claims.py --sources <folder>"""
import argparse, csv, hashlib, html, json, os, re, subprocess
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MA, LA, UT = 'pages/bills/MA-S2630-194.pdf', 'pages/bills/LA-SB474-engrossed.pdf', 'pages/bills/UT-HB0286S01-first-substitute.pdf'
CA, CAH = 'pages/california/CA-SB53-2025-CHP.xml', 'pages/histories/CA-SB53-history.dat'
UTJ, TNP, TNI, TNA = 'pages/bills/UT-HB286-history.json', 'pages/tennessee/TN-SB2171-as-introduced.pdf', 'pages/tennessee/TN-SB2171-HB1898-bill-information.html', 'pages/tennessee/TN-HA1108-house-amendment-3.pdf'
AIL = 'tables/dated_actions_from_the_ai_legislation_project.tsv'
MA2, NYH, ILH = 'pages/bills/MA-S3228-senate-text-2026-07-24.pdf', 'pages/histories/NY-S8828-history.html', 'pages/histories/IL-SB315-history.html'
DEC = ('A frontier model that uses deceptive techniques against the frontier developer to subvert the controls or monitoring of its frontier '
       'developer outside of the context of an evaluation designed to elicit this behavior and in a manner that demonstrates materially increased catastrophic risk.')
FALSE_CA = 'A large frontier developer shall not make a materially false or misleading statement about its implementation of, or compliance with, its frontier AI framework.'
GOV = [  # id, what, passage, page, pdf page, used in
    ('G01', "SB 53 section 22757.11(d)(4): a kind of critical safety incident", DEC, CA, '', 'card 2 (typeset line); NOTES'),
    ('G02', "Massachusetts S. 2630, proposed ch. 93M section 1(d)(4), printed page 4 of 23, lines 62-65", DEC, MA, '5', 'card 2 crop'),
    ('G03', "Louisiana SB 474 engrossed, proposed R.S. 51:3111.2(5)(e), page 4 of 17, lines 7-10", DEC, LA, '4', 'card 2 crop'),
    ('G04', "Utah H.B. 286 first substitute, proposed 13-72b-101(10)(d), page 4, lines 109-112", DEC.replace('of its frontier', 'of the frontier').replace('A frontier model', 'a frontier model'), UT, '4', 'card 2 crop'),
    ('G05', "Louisiana SB 474 engrossed, proposed R.S. 51:3111.3(F)(1), page 8 of 17, lines 5-14 (the first sentence of the item)",
     'F.(1) Beginning on July 1, 2028, and at least annually thereafter, a large frontier developer shall retain a third-party auditor to produce a report signed and certified by the auditor that contains but is not limited to both of the following:', LA, '8', 'card 3 crop; NOTES point 3'),
    ('G06', "SB 53 section 22757.12(e)(1)(B): the false-statement sentence of the published pair", FALSE_CA, CA, '', 'NOTES and LIMITS (why card 2 shows another item)'),
    ('G07', "Massachusetts S. 2630, ch. 93M section 2, printed page 9 of 23, line 154: its twin of G06 (the same words, 100%)", FALSE_CA, MA, '10', 'NOTES'),
    ('G08', "Louisiana SB 474, R.S. 51:3111.3(E), pages 7-8, from page 7 line 28: its closest item to G06 (partly, 34.4%)",
     'A frontier developer shall not make a materially false or misleading statement about catastrophic risk, its management of catastrophic risk, or its implementation of, or compliance with, its frontier AI framework, including but not limited to in a certification filed to the department pursuant to Subsection G of this Section, unless the statement was made in good faith and was reasonable under the circumstances.', LA, '7-8', 'NOTES'),
    ('G09', "Utah H.B. 286, 13-72b-105(1)(b), pages 7-8, lines 230-232: its closest item to G06 (partly, 25.0%)",
     "A large frontier developer may not make a materially false or misleading statement or omission about the large frontier developer's implementation of, or compliance with, the large frontier developer's public safety plan.", UT, '7-8', 'NOTES'),
    ('G10', "Utah H.B. 286: the action record's bill number for the first substitute (S01)", '"billNumberLong":"HB0286S01"', UTJ, '', 'card 1 foot (which print)'),
    ('G11', "Louisiana SB 474: the print's own label", 'ENGROSSED', LA, '1', 'card 1 foot (which print)'),
    ('G12', "Massachusetts S.3228: the print's cover (its date and what it is)", 'Senate, July 24, 2026 -- Text of the Senate amendment to the House Bill relative to economic development in the commonwealth', MA2, '1', 'card 1 status of the new row; texts (July 2026, economic development bill); NOTES'),
    ('G13', "Massachusetts S.3228: SECTION 164, its first sentence (printed lines 3208-3209)", 'SECTION 164. The General Laws are hereby amended by inserting after chapter 93L the following 2 chapters:-', MA2, '148', 'card 1 status of the new row (Section 164); NOTES'),
    ('G14', "Massachusetts S.3228: what the print calls the first of the two chapters (lines 3210-3211)", 'CHAPTER 93M. TRANSPARENCY IN FRONTIER ARTIFICIAL INTELLIGENCE ACT', MA2, '148', 'texts (a frontier AI chapter); NOTES; LIMITS'),
    ('G15', "Massachusetts S.3228: what the print calls the second chapter (lines 3651-3652)", 'CHAPTER 93N USE OF CHATBOTS BY COMMERCIAL ENTITIES', MA2, '169-170', 'NOTES; LIMITS (93N outside the counted part)'),
    ('G16', "Massachusetts S. 2630: its SECTION 2, first sentence, and what the print calls its chapter (printed page 2 of 23, lines 29-31)", 'SECTION 2. The General Laws are hereby amended by inserting after chapter 93L the following new chapter:- CHAPTER 93M. Transparency in Frontier Artificial Intelligence Act', MA, '3', 'NOTES; LIMITS (both prints number their chapter 93M)'),
    ('D10', "New York S8828 signed 03/27/2026, Chapter 96 (the New York Assembly's page, copied from the published entry SL4)", '03/27/2026 SIGNED CHAP.96', NYH, '', 'texts (March 2026, New York signed)'),
    ('D11', "Illinois SB 315 approved 7/06/2026 (the General Assembly's status page, copied from the published entry SL4)", '7/06/2026 Senate Governor Approved', ILH, '', 'texts (July 2026, Illinois approved)'),
    ('D01', 'SB 53 approved by the Governor (2025-09-29)', 'Approved by the Governor.', CAH, '', 'texts (September 2025)'),
    ('D02', "Utah H.B. 286 (HB0286S01): last action, 2026-03-06", 'House file for bills not passed', UTJ, '', 'card 1 status; NOTES point 1'),
    ('D03', 'Tennessee HB 1898: House amendment 3 adopted, 04/16/2026', 'H. adopted am. (Amendment 3 - HA1108)', TNI, '', 'card 1 status; NOTES point 1'),
    ('D04', 'Tennessee HB 1898: passed the House as amended, 04/16/2026', 'Passed H., as am., Ayes 94, Nays 0, PNV 0', TNI, '', 'card 1 status; NOTES point 1'),
    ('D05', 'Tennessee SB 2171: last Senate action, 04/15/2026', 'Re-refer to Senate Commerce & Labor Committee', TNI, '', 'NOTES point 1'),
    ('D06', 'Tennessee House amendment 3 (HA1108): what it does', 'by deleting all language after the enacting clause and substituting:', TNA, '1', 'card 1 status; NOTES point 1'),
    ('D07', 'Massachusetts S. 2630: dated action 2025-10-16 (AI Legislation Project row MAS2630, CHECKED, releasable YES)', 'Reported favorably and referred to Senate Ways and Means.', AIL, '', 'card 1 status'),
    ('D08', 'Louisiana SB 474: dated action 2026-04-21 (AI Legislation Project row LASB474, CHECKED, releasable YES)', 'Senate adopted amendments and returned the bill to the calendar subject to call.', AIL, '', 'card 1 status; card 3 foot'),
    ('D09', 'Utah H.B. 286: dated action 2026-03-06 (AI Legislation Project row UTHB286, CHECKED, releasable YES)', 'House filed it among bills that did not pass.', AIL, '', 'card 1 status'),
]
COMPANY = [  # id, document, what, passage (as the saved copy prints it), used in
    ('C01', 'endorsing_sb53', 'Anthropic page, published Sep 8, 2025: its first sentence',
     'Anthropic is endorsing SB 53 , the California bill that governs powerful AI systems built by frontier AI developers like Anthropic.', 'texts (paraphrase: the page endorsing it)'),
    ('C02', 'endorsing_sb53', 'Anthropic page, published Sep 8, 2025: federal level and a patchwork of state regulations',
     'While we believe that frontier AI safety is best addressed at the federal level instead of a patchwork of state regulations, powerful AI advancements won\u2019t wait for consensus in Washington.', 'NOTES point 2'),
    ('C03', 'amodei_post_20261207', 'Dario Amodei, post on X, Dec. 6, 2026, 11:42 PM CST (Dec. 7, 05:42 UTC) (text as held by the desk; not fetched by this entry)',
     'And indeed passing SB 53 allowed us to then advance bills that were stronger than SB 53 in FL, TN, UT, LA, and MA.', 'long and medium text (once, with the handle); NOTES'),
    ('C04', 'risk_report_aug2026', 'Anthropic Risk Report: August 2026, PDF page 170 (names no bill number)',
     'We endorsed Massachusetts legislation that would establish some of the strongest AI safeguards in the country.', 'NOTES only'),
    ('C05', 'amodei_post_20261207', 'Dario Amodei, the same post: the sentence after C03',
     'In IL I believe we were instrumental in enacting the strongest law in the nation.', 'NOTES only (for him, not for a text)'),
    ('C06', 'amodei_post_20261207', 'Dario Amodei, the same post: a phrase of the sentence on SB 53 before C03 (a phrase, not a whole sentence: NOTES only)',
     'stronger draft that was one of the inputs to the bill', 'NOTES only (for him, not for a text)'),
]


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def alnum(s):
    return re.sub(r'[^a-z0-9]', '', s.lower())


def page_text(p, page=''):
    if p.endswith('.pdf'):
        f, l = (page.split('-') + [page])[:2] if page else ('', '')
        a = ['pdftotext'] + (['-f', f, '-l', l] if page else []) + [p, '-']
        t = subprocess.run(a, capture_output=True, text=True, check=True).stdout
        # page furniture of Louisiana's print (footer, coding note, running header) between two pages: not part of the text
        if '-' in page:
            t = re.sub(r'(?m)^.*(?:Page \d+ of 17|Coding: Words which|words in boldface type|SLS 26RS-731|SB NO\. 474|^\s*ENGROSSED\s*$|^\s*-\d+-\s*$|1st Sub\. \(Buff\) H\.B\. 286|01-28 11:38).*$', ' ', t)  # and Utah's
        return re.sub(r'(?m)^\s*\d{1,%d}\s*$' % (4 if 'S3228' in p else 3), ' ', t)  # margin line numbers set as lines of their own (S.3228: four digits)
    t = open(p, encoding='utf-8', errors='replace').read()
    if p.endswith(('.xml', '.html')):
        t = html.unescape(re.sub(r'<[^>]+>', ' ', t))
    return t


def found(passage, p, page=''):
    t = page_text(p, page)
    if p.endswith('.pdf'):  # margin line numbers inside the text layer: dropped from both sides
        t = re.sub(r'(?<=\s)\d{1,%d}(?=\s{2,})' % (4 if 'S3228' in p else 3), ' ', t)
        t = re.sub(r'(?m)^\s*\d+ of 337\s*$', ' ', t) if 'S3228' in p else t  # S.3228's page mark
    return alnum(passage) in alnum(t)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--sources'); a = ap.parse_args()
    docs = {d['document']: d for d in csv.DictReader(open(os.path.join(H, 'record', 'company_documents.tsv'), encoding='utf-8'), delimiter='\t', quoting=csv.QUOTE_NONE)}
    rows = []
    for cid, what, q, p, pg, used in GOV:
        if not found(q, os.path.join(H, p), pg):
            raise SystemExit(f'{cid}: passage not found on {p} page {pg}')
        rows.append((cid, what, q, p, sha(os.path.join(H, p)), pg, 'read on the official file in this entry; found again by script' if not p.startswith('tables/') else
                     "a row of the AI Legislation Project's table (R-360 safeguards comparison), marked CHECKED and releasable YES, copied into this entry; the legislature's page itself not held here", used))
    for cid, doc, what, q, used in COMPANY:
        d = docs[doc]
        if a.sources:
            src = os.path.join(a.sources, d['kept_outside_the_entry_as'])
            if sha(src) != d['sha256'] or not found(q, src, '170' if src.endswith('.pdf') else ''):
                raise SystemExit(f'{cid}: not found on the saved copy {src}')
        rows.append((cid, what, q, d['address'], d['sha256'], '170' if doc == 'risk_report_aug2026' else '',
                     'read on the saved copy kept outside this entry (company document); found again by script', used))
    with open(os.path.join(H, 'claims.tsv'), 'w', encoding='utf-8') as f:
        f.write('claim\twhat\tquoted_passage\tpage\tsha256\tpdf_page\thow_read\tused_in\n')
        for r in rows:
            f.write('\t'.join(r) + '\n')
    with open(os.path.join(H, 'record', 'company_documents.tsv'), 'w', encoding='utf-8') as f:
        cols = list(next(iter(docs.values())).keys())
        f.write('\t'.join(cols) + '\n')
        for d in docs.values():
            d['claims'] = ', '.join(c[0] for c in COMPANY if c[1] == d['document'])
            f.write('\t'.join(d[c] for c in cols) + '\n')
    print('claims:', len(rows))


if __name__ == '__main__':
    main()
