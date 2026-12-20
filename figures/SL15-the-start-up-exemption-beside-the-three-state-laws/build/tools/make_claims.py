#!/usr/bin/env python3
"""Find every sentence the pair uses again in its saved file, with a planted control that must NOT be found;
write the pack's claims.tsv, pages/INDEX.tsv, record/company_documents.tsv, tables/the_lines.tsv,
tables/small_company_words_search.tsv.

Usage (from the round folder): python3 -I -B tools/make_claims.py PACK_DIR SOURCES_OUTSIDE_DIR
Reading: CA XML -> tags dropped, entities unescaped; PDFs -> pdftotext -layout, New York's margin line numbers and both
States' page headers dropped, a hyphen at a line's end joined; the company's HTML -> tags dropped. Compared as lower-case
letters and digits only (so print furniture and quotation-mark styles do not decide), and the planted control is the same
sentence with one word changed.
"""
import csv, hashlib, html, os, re, subprocess, sys, zipfile

SPEC = [
 # id, kind, file key, section or page, sentence
 ('L-CA-COMPUTE', 'law', 'CA', '22757.11(i)(1)', '"Frontier model" means a foundation model that was trained using a quantity of computing power greater than 10^26 integer or floating-point operations.'),
 ('L-CA-CUMULATIVE', 'law', 'CA', '22757.11(i)(2)', 'The quantity of computing power described in paragraph (1) shall include computing for the original training run and for any subsequent fine-tuning, reinforcement learning, or other material modifications the developer applies to a preceding foundation model.'),
 ('L-CA-REVENUE', 'law', 'CA', '22757.11(j)', '"Large frontier developer" means a frontier developer that together with its affiliates collectively had annual gross revenues in excess of five hundred million dollars ($500,000,000) in the preceding calendar year.'),
 ('L-NY-COMPUTE', 'law', 'NY', '1420(9)(a), page 3, lines 6 to 8', '"Frontier model" means a foundation model that was trained using a quantity of computing power greater than 10\u00ba26 integer or floating-point operations.'),
 ('L-NY-CUMULATIVE', 'law', 'NY', '1420(9)(b)', 'The quantity of computing power described in paragraph (a) of this subdivision shall include computing for the original training run and for any subsequent fine-tuning, reinforcement learning, or other material modifications the developer applies to a preceding foundation model.'),
 ('L-NY-REVENUE', 'law', 'NY', '1420(10)', '"Large frontier developer" means a frontier developer that together with its affiliates collectively had annual gross revenues in excess of five hundred million dollars in the preceding calendar year.'),
 ('L-IL-COMPUTE', 'law', 'IL', 'Sec. 5, page 4 (the 26 printed as a superscript; the text layer reads 1026)', '"Frontier model" means a foundation model that was trained using a quantity of computing power greater than 1026 integer or floating-point operations.'),
 ('L-IL-CUMULATIVE', 'law', 'IL', 'Sec. 5', 'The quantity of computing power described in this definition shall include computing for the original training run and for any subsequent fine-tuning, reinforcement learning, or other material modifications the developer applies to a preceding foundation model.'),
 ('L-IL-REVENUE', 'law', 'IL', 'Sec. 5, page 4', '"Large frontier developer" means a frontier developer that, together with its affiliates, collectively had annual gross revenues in excess of $500,000,000 in the preceding calendar year.'),
 ('P-CA-PENALTY', 'law', 'CA', '22757.15(a)', 'A large frontier developer that fails to publish or transmit a compliant document required to be published or transmitted under this chapter, makes a statement in violation of subdivision (e) of Section 22757.12, fails to report an incident as required by Section 22757.13, or fails to comply with its own frontier AI framework shall be subject to a civil penalty in an amount dependent upon the severity of the violation that does not exceed one million dollars ($1,000,000) per violation.'),
 ('P-CA-WHO-SUES', 'law', 'CA', '22757.15(b)', 'A civil penalty described in this section shall be recovered in a civil action brought only by the Attorney General.'),
 ('P-NY-PENALTY-OPEN', 'law', 'NY', '1427(1), page 8 (the sentence runs on; its opening as printed)', 'The attorney general may bring a civil action to recover a civil penalty in an amount not to exceed one million dollars for a first violation and in an amount not to exceed three million dollars per subsequent violation, determined based on the severity of the violation where a large frontier developer fails to publish or transmit'),
 ('P-IL-PENALTY-OPEN', 'law', 'IL', 'Sec. 25(a), page 22 (the sentence runs on; its opening as printed)', 'A large frontier developer that fails to publish or transmit a compliant document required to be published or transmitted under this Act'),
 ('P-NY-DAILY', 'law', 'NY', '1428(5) (opening as printed)', 'If any person develops, deploys, or operates a large frontier model in part in New York state without a current disclosure filed with the office as required by this section'),
 ('P-IL-DAILY', 'law', 'IL', 'Sec. 18(e) (opening as printed)', 'If any person develops, deploys, or operates a large frontier model in this State without a current disclosure filed with the Agency as required by this Section'),
 ('D-NY-INCIDENT', 'law', 'NY', '1422(3)(a), page 6, lines 8 to 14', '(a) Subject to paragraph (b) of this subdivision, a frontier developer shall report any critical safety incident pertaining to one or more of its frontier models to the office within seventy-two hours from a determination that a critical safety incident has occurred or within seventy-two hours of the frontier developer learning facts sufficient to establish a reasonable belief that a critical safety incident has occurred.'),
 ('D-IL-NOTICE', 'law', 'IL', 'Sec. 20(d), page 20 (opening as printed)', '(d) A frontier developer shall provide a clear notice to all covered employees of their rights and responsibilities under this Section, including by doing either of the following:'),
 ('D-IL-AUDIT', 'law', 'IL', 'Sec. 10(d), page 8', '(d) Beginning on January 1, 2028 or 90 days after a developer first qualifies as a large frontier developer, whichever is later, a large frontier developer shall annually retain a third party to perform an independent audit of compliance with the requirements of this Section.'),
 ('D-CA-INCIDENT', 'law', 'CA', '22757.13(c)(1)', 'Subject to paragraph (2), a frontier developer shall report any critical safety incident pertaining to one or more of its frontier models to the Office of Emergency Services within 15 days of discovering the critical safety incident.'),
 ('B-AB1-COMPUTE', 'bill', 'AB1', 'AB 1 as introduced Dec. 7, 2026, definition of frontier model, (1)(A)', '(A) The foundation model was trained using a quantity of computing power greater than 10^25 integer or floating-point operations.'),
 ('B-SB27-COMPUTE', 'bill', 'SB27', 'SB 27 as introduced Dec. 7, 2026, 22757.11(l)(1)', '"Frontier model" means a foundation model that was trained using a quantity of computing power greater than 10^25 integer or floating-point operations.'),
 ('Q-A0', 'law: committee analysis', 'CAAN', 'first line', 'Date of Hearing: July 16, 2025'),
 ('Q-A1p', 'law: committee analysis', 'CAAN', 'Comments, the sentence before Q-A1', 'In response to these concerns, the author has agreed to amendments that add a second threshold to better define the intended scope.'),
 ('Q-A1', 'law: committee analysis', 'CAAN', 'Comments (page 26 of the LibreOffice rendering)', 'Under the amendments, a "large developer" must also have annual gross revenues exceeding $100,000,000, a threshold recently referenced by Anthropic in its description of their transparency framework.'),
 ('Q-A2', 'law: committee analysis', 'CAAN', 'the sentence after Q-A1 (for NOTES only)', 'This change ensures that the bill\'s requirements apply only to major developers and do not place undue burdens on smaller startups.'),
 ('F1', 'company', 'FRAMEWORK2025', 'I. Scope, B, page 1', 'Should not apply to start-ups and very small companies, based on either an annual revenue or aggregate R&D expenditure threshold.'),
 ('A2', 'company', 'ESSAY', 'rendered page 4 of 7 (letter); page 3 of 6 (narrow)', 'Some worry that AI regulation may hamper smaller companies.'),
 ('A3', 'company', 'ESSAY', 'rendered page 4 of 7 (letter); page 3 of 6 (narrow)', 'This has never been our intent; the AI regulation that we have supported applies entirely or disproportionately to frontier companies, and our current advocacy is no exception.'),
 ('A-ROLE', 'company', 'ESSAY', 'the page\'s description (meta)', 'Dario Amodei is the CEO of Anthropic, a public benefit corporation'),
 ('F5', 'company', 'PBR2026', 'pages 8 to 9 (the sentence opens on page 8 "In 2025 and 2026, we"; quoted from its verb)', 'worked with lawmakers to strengthen and pass California\'s SB 53, New York\'s RAISE Act, and Illinois\'s SB 315.'),
 ('F2', 'company', 'FRAMEWORK2026', 'page 3 (the text layer prints 1025 for 10 to the 25th; the 1 after million is a footnote mark)', 'The proposed obligations apply to AI developers that meet both of the following criteria: \u2022 Develop AI models requiring more than 1025 training FLOP. \u2022 Earn more than $500 million1 in annual AI-derived revenue, or spend more than $1 billion per year on AI research and development.'),
 ('S1', 'company', 'STATEMENT', 'news page of Oct. 21, 2025, section "Our preference for a national AI standard"', 'This bill, SB 53, requires the largest AI developers to make their frontier model safety protocols public and is written to exempt any company with an annual gross revenue below $500M\u2014therefore only applying to the very largest AI companies.'),
 ('S2', 'company', 'STATEMENT', 'the next sentence after S1', 'Anthropic supported this exemption to protect startups and in fact proposed an early version of it.'),
 ('S-DATE', 'company', 'STATEMENT', 'the page\'s date as printed', 'Oct 21, 2025'),
 ('S3', 'company', 'ENDORSE', 'news page of Sept. 8, 2025', 'The bill also appropriately focuses on large companies developing the most powerful AI systems, while providing exemptions for startups and smaller companies that are less likely to develop powerful models and should not bear unnecessary regulatory burdens.'),
 ('S3-TITLE', 'company', 'ENDORSE', 'the page\'s title', 'Anthropic is endorsing SB 53'),
 ('S3-DATE', 'company', 'ENDORSE', 'the page\'s date as printed', 'Sep 8, 2025'),
 ('S4', 'company', 'COMPLIANCE', 'news page of Dec. 19, 2025, its second paragraph', 'Importantly, the law balances the need for strong safety practices, incident reporting, and whistleblower protections\u2014while preserving flexibility in how developers implement their safety measures, and exempting smaller companies from unnecessary regulatory burdens.'),
 ('S5-PREV', 'company', 'ADOLESCENCE', 'the sentence before S5 (it names "these laws")', 'California\'s SB 53 and New York\'s RAISE Act are examples of this kind of legislation, which Anthropic supported and which have successfully passed.'),
 ('S5', 'company', 'ADOLESCENCE', 'essay of January 2026 (January 2026 in the page code)', 'In supporting and helping to craft these laws, we\'ve put a particular focus on trying to minimize collateral damage, for example by exempting smaller companies unlikely to produce frontier models from the law.'),
 ('S5-NOTE19a', 'company', 'ADOLESCENCE', 'the essay\'s note 19, marked on S5 (for NOTES only)', 'SB 53 and RAISE do not apply at all to companies with under $500M in annual revenue.'),
 ('S5-NOTE19b', 'company', 'ADOLESCENCE', 'note 19, its second sentence (for NOTES only)', 'They only apply to larger, more established companies like Anthropic.'),
 ('A1', 'company', 'ESSAY', 'the sentence before A2', 'First, I\'ve used "frontier model" and "frontier AI company" throughout the above list, because I think these rules should only apply to companies which are at, or at least relatively close to, the frontier of AI capabilities.'),
 ('F-POST', 'company', 'POST2025', 'news page of July 7, 2025 (the post the framework PDF is linked from)', 'We are therefore proposing a targeted transparency framework, one that could be applied at the federal, state, or international level, and which applies only to the largest AI systems and developers while establishing clear disclosure requirements for safety practices.'),
 ('PBR-HEAD', 'company', 'PBR2026', 'page 8, the heading over F5 (bold, looked at on the rendered page)', 'Supported laws that apply to every frontier developer'),
 ('Q-S5-HEARING', 'law: committee analysis', 'CAAN0905', 'first line', 'Date of Hearing: September 11, 2025'),
 ('Q-S5-AS-AMENDED', 'law: committee analysis', 'CAAN0905', 'heading', 'As Amended Ver: September 5, 2025'),
 ('Q-S5a', 'law: committee analysis', 'CAAN0905', 'Comments, scope', 'These amendments establish a two-tiered system of requirements under the bill.'),
 ('Q-S5b', 'law: committee analysis', 'CAAN0905', 'Comments, scope', 'This tiered framework allows for the bill to place more stringent transparency obligations, outlined in the transparency section, on the better-resourced large frontier developers, while still ensuring that all frontier developers remain subject to baseline transparency and reporting requirements as well as whistleblower protections.'),
 ('D-0717-REV', 'law: print', 'P0717', '22757.11, "Large developer" (1)(A)(ii)', '(ii) The person had annual gross revenues in excess of one hundred million dollars ($100,000,000) in the preceding calendar year.'),
 ('D-0902-REV', 'law: print', 'P0902', '22757.11, "Large developer" (1)(A)(ii)', '(ii) The person had annual gross revenues in excess of five hundred million dollars ($500,000,000) in the preceding calendar year.'),
 ('D-0905-FD', 'law: print', 'P0905', '22757.11, "Frontier developer"', 'a person who has trained, or initiated the training of, a frontier model, with respect to which the person has used, or intends to use, at least as much computing power to train the frontier model as would meet the technical specifications found in subdivision (i).'),
 ('D-0905-LFD', 'law: print', 'P0905', '22757.11, "Large frontier developer"', 'a frontier developer that together with its affiliates collectively had annual gross revenues in excess of five hundred million dollars ($500,000,000) in the preceding calendar year.'),
 ('D-0905-REPORT', 'law: print', 'P0905', '22757.12(c)(1) (opening as printed)', 'Before, or concurrently with, deploying a new frontier model or a substantially modified version of an existing frontier model, a frontier developer shall clearly and conspicuously publish on its internet website a transparency report'),
]

FILES = {
 'CA': ('pages/california/CA-SB53-2025-CHP.xml', 'https://downloads.leginfo.legislature.ca.gov/pubinfo_2025.zip (member BILL_VERSION_TBL_8965.lob)', "California SB 53 as chaptered (Chapter 138, Statutes of 2025), the Legislature's bulk XML", 'pack'),
 'NY': ('pages/new_york/S8828.pdf', 'https://legislation.nysenate.gov/pdf/bills/2025/S8828', 'New York S8828 as the Senate prints it; the text signed March 27, 2026 (the history page: 03/27/2026 SIGNED CHAP.96)', 'pack'),
 'NYH': ('pages/new_york/NY-S8828-history.html', 'https://nyassembly.gov/leg/?default_fld=&leg_video=&bn=S08828&term=2025&Summary=Y&Actions=Y', 'New York Assembly page of S8828, actions', 'pack'),
 'IL': ('pages/illinois/IL-PA-104-0538.pdf', 'https://www.ilga.gov/Documents/Legislation/PublicActs/104/PDF/104-0538.pdf', 'Illinois Public Act 104-0538 (SB 315), as the General Assembly prints it', 'pack'),
 'AB1': ('pages/california_bills_2027/AB1_PRINT__2026-12-07__Introduced.xml', 'https://downloads.leginfo.legislature.ca.gov/pubinfo_2027.zip (the 2027-28 bulk file, read 2026-12-19T20:01:15Z)', 'California AB 1 (2027-28), print of Dec. 7, 2026, Introduced', 'pack'),
 'SB27': ('pages/california_bills_2027/SB27_PRINT__2026-12-07__Introduced.xml', 'https://downloads.leginfo.legislature.ca.gov/pubinfo_2027.zip (the 2027-28 bulk file, read 2026-12-19T20:01:15Z)', 'California SB 27 (2027-28), print of Dec. 7, 2026, Introduced', 'pack'),
 'CAAN': ('pages/california/sb53_prints_2025/ANALYSIS__2025-07-08__Assembly_Privacy_and_Consumer_Protection__id_390563.docx', 'https://downloads.leginfo.legislature.ca.gov/pubinfo_2025.zip (member BILL_ANALYSIS_TBL_8265.lob)', 'California Assembly Privacy and Consumer Protection Committee, analysis of SB 53 for the hearing of July 16, 2025 (second copy, id 390563)', 'pack'),
 'P0708': ('pages/california/sb53_prints_2025/PRINT__2025-07-08__Amended_Assembly__version_95.xml', 'https://downloads.leginfo.legislature.ca.gov/pubinfo_2025.zip (member BILL_VERSION_TBL_6563.lob)', 'California SB 53, print amended in the Assembly July 8, 2025', 'pack'),
 'P0717': ('pages/california/sb53_prints_2025/PRINT__2025-07-17__Amended_Assembly__version_94.xml', 'https://downloads.leginfo.legislature.ca.gov/pubinfo_2025.zip (member BILL_VERSION_TBL_7139.lob)', 'California SB 53, print amended in the Assembly July 17, 2025', 'pack'),
 'P0902': ('pages/california/sb53_prints_2025/PRINT__2025-09-02__Amended_Assembly__version_93.xml', 'https://downloads.leginfo.legislature.ca.gov/pubinfo_2025.zip (member BILL_VERSION_TBL_7772.lob)', 'California SB 53, print amended in the Assembly Sept. 2, 2025', 'pack'),
 'P0905': ('pages/california/sb53_prints_2025/PRINT__2025-09-05__Amended_Assembly__version_92.xml', 'https://downloads.leginfo.legislature.ca.gov/pubinfo_2025.zip', 'California SB 53, print amended in the Assembly Sept. 5, 2025', 'pack'),
 'FRAMEWORK2025': ('pages/anthropic/transparency_framework_20250707.pdf', 'https://assets.claude.com/19cc4bf9eb6a94f9762ac67368f3322cf82b09fe.pdf', 'Anthropic, Proposed Frontier Model Transparency Framework (PDF linked from its post dated July 7, 2025)', 'outside'),
 'ESSAY': ('pages/anthropic/pace_part_2.html', 'https://darioamodei.com/post/we-must-pace-the-frontier-part-2', 'Dario Amodei, We Must Pace the Frontier, Part 2, November 2026 (page date 2026-11-30)', 'outside'),
 'PBR2026': ('pages/anthropic/public_benefit_report_2026.pdf', 'https://assets.claude.com/a9ceec76a54d28d27affffcdab6faf7c142cd587.pdf', 'Anthropic, 2026 Public Benefit Report', 'outside'),
 'FRAMEWORK2026': ('pages/anthropic/advanced_ai_framework_full_pdf.pdf', 'https://assets.claude.com/0a58d567024a8b448ff15158ebc3625328dfcc1f.pdf', 'Anthropic, Advanced AI Framework (full PDF, June 2026)', 'outside'),
 'CAAN0905': ('pages/california/sb53_prints_2025/ANALYSIS__2025-09-05__Assembly_Privacy_and_Consumer_Protection__id_393225.docx', 'https://downloads.leginfo.legislature.ca.gov/pubinfo_2025.zip', 'California Assembly Privacy and Consumer Protection Committee, analysis of SB 53 for the hearing of Sept. 11, 2025, the bill as amended Sept. 5, 2025 (id 393225)', 'pack'),
 'STATEMENT': ('pages/anthropic/statement_20251021.html', 'https://www.anthropic.com/news/statement-dario-amodei-american-ai-leadership', "Anthropic, A statement from Dario Amodei on Anthropic's commitment to American AI leadership (news page, Oct. 21, 2025)", 'outside'),
 'ENDORSE': ('pages/anthropic/endorsing_sb53_20250908.html', 'https://www.anthropic.com/news/anthropic-is-endorsing-sb-53', 'Anthropic, Anthropic is endorsing SB 53 (news page, Sept. 8, 2025)', 'outside'),
 'COMPLIANCE': ('pages/anthropic/compliance_sb53_20251219.html', 'https://www.anthropic.com/news/compliance-framework-SB53', "Anthropic, its news page on its compliance framework for California's SB 53 (Dec. 19, 2025)", 'outside'),
 'ADOLESCENCE': ('pages/anthropic/adolescence_202601.html', 'https://darioamodei.com/essay/the-adolescence-of-technology', 'Dario Amodei, The Adolescence of Technology (essay, January 2026)', 'outside'),
 'POST2025': ('pages/anthropic/transparency_20250707.html', 'https://www.anthropic.com/news/the-need-for-transparency-in-frontier-ai', 'Anthropic, The need for transparency in frontier AI (news page, July 7, 2025)', 'outside'),
}

HEADER = re.compile(r'^\s*(S\.\s*8828\s+\d+|Public Act 104-0538|SB0315 Enrolled.*|LRB\d+.*|\d{1,3}|EXPLANATION--.*)\s*$')


def text_of(path):
    if path.endswith('.pdf'):
        t = subprocess.run(['pdftotext', '-layout', path, '-'], capture_output=True, text=True, check=True).stdout
        out = []
        for ln in t.splitlines():
            if HEADER.match(ln):
                continue
            ln = re.sub(r'^\s{0,3}\d{1,2}\s{2,}', ' ', ln)
            out.append(ln.strip())
        s = '\n'.join(out)
        s = re.sub(r'-\n(?=[a-z])', '', s)
        return s
    if path.endswith('.docx'):
        s = zipfile.ZipFile(path).read('word/document.xml').decode('utf-8')
        s = re.sub(r'<w:instrText[^>]*>.*?</w:instrText>', '', s, flags=re.S)
        s = re.sub(r'</w:p>', '\n', s)
        s = re.sub(r'<[^>]+>', '', s)
        return html.unescape(s)
    s = open(path, encoding='utf-8').read()
    s = re.sub(r'<[^>]+>', ' ', s)
    return html.unescape(s)


def key(s):
    s = s.replace('\u2019', "'").replace('\u201c', '"').replace('\u201d', '"').replace('\u200b', '')
    return re.sub(r'[^0-9a-z]', '', s.lower())


def plant(s):
    for a, b in (('shall', 'may'), ('frontier', 'border'), ('Should', 'Must'), ('never', 'always'), ('worked', 'refused'), ('worry', 'hope'), ('CEO', 'founder'), ('both', 'either')):
        if a in s:
            return s.replace(a, b, 1)
    return s + ' planted'


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def main(pack, outside):
    root = {'pack': pack, 'outside': outside}
    cache = {}
    W = lambda p: csv.writer(open(p, 'w', encoding='utf-8', newline=''), delimiter='\t', lineterminator='\n')
    w = W(os.path.join(pack, 'claims.tsv'))
    w.writerow(['id', 'kind', 'document', 'section_or_page', 'sentence_whole_as_used', 'saved_copy', 'where_kept', 'address', 'sha256', 'found_again', 'planted_control_found'])
    bad = 0
    for cid, kind, fk, sec, sent in SPEC:
        rel, addr, doc, where = FILES[fk]
        p = os.path.join(root[where], rel)
        if p not in cache:
            cache[p] = key(text_of(p))
        f = key(sent) in cache[p]
        c = key(plant(sent)) in cache[p]
        bad += (not f) + c
        w.writerow([cid, kind, doc, sec, sent, rel, 'pack' if where == 'pack' else 'sources_kept_outside_the_entry (not in the entry)', addr, sha(p), 'yes' if f else 'NO', 'yes' if c else 'no'])
    # the both-readers rows: every sentence found again in its print
    law_file = {'CA': 'CA', 'NY': 'NY', 'IL': 'IL'}
    for r in csv.DictReader(open(os.path.join(pack, 'tables/matched_rows.tsv'), encoding='utf-8'), delimiter='\t'):
        if r['both_agree'] != 'yes' or r['x1_class'] not in ('EVERY', 'ONLY_LARGE'):
            continue
        rel, addr, doc, where = FILES[law_file[r['law']]]
        p = os.path.join(root[where], rel)
        if p not in cache:
            cache[p] = key(text_of(p))
        sent = r['sentence_as_x2_holds_it']
        f = key(sent) in cache[p]
        c = key(plant(sent)) in cache[p]
        bad += (not f) + c
        w.writerow(['R-%s-%s' % (r['law'], r['x2_row']), 'law: duty sentence, both readers ' + r['x1_class'], doc, r['x2_section'], sent, rel, 'pack', addr, sha(p), 'yes' if f else 'NO', 'yes' if c else 'no'])
    # the small-company word search, rerun, with its control
    w2 = W(os.path.join(pack, 'tables/small_company_words_search.tsv'))
    w2.writerow(['law', 'saved_copy', 'start-up', 'startup', 'start up', 'small business', 'smaller compan', 'small compan', 'very small', 'control: frontier developer', 'planted: startup exemption'])
    for fk in ('CA', 'NY', 'IL'):
        rel = FILES[fk][0]
        t = re.sub(r'\s+', ' ', text_of(os.path.join(pack, rel)).lower())
        w2.writerow([fk, rel] + [t.count(k) for k in ('start-up', 'startup', 'start up', 'small business', 'smaller compan', 'small compan', 'very small', 'frontier developer', 'startup exemption')])
    # the revenue line print by print (search counts with a control and a planted string)
    w5 = W(os.path.join(pack, 'tables/revenue_line_print_by_print.tsv'))
    w5.writerow(['print', 'saved_copy', 'annual gross revenues', '($100,000,000)', '($500,000,000)', 'control: frontier', 'planted: ($700,000,000)'])
    for fk in ('P0708', 'P0717', 'P0902', 'P0905', 'CA'):
        rel, addr, doc, where = FILES[fk]
        t = re.sub(r'\s+', ' ', text_of(os.path.join(pack, rel)))
        t = re.sub(r'<[^>]+>', ' ', t)
        w5.writerow([doc, rel] + [t.count(k) for k in ('annual gross revenues', '($100,000,000)', '($500,000,000)', 'frontier', '($700,000,000)')])
    # pages index and company documents
    w3 = W(os.path.join(pack, 'pages/INDEX.tsv'))
    w3.writerow(['saved_as', 'address', 'what', 'sha256', 'bytes', 'how_held'])
    w4 = W(os.path.join(pack, 'record/company_documents.tsv'))
    w4.writerow(['key', 'document', 'address', 'sha256', 'bytes', 'kept', 'claims'])
    for fk, (rel, addr, doc, where) in FILES.items():
        p = os.path.join(root[where], rel)
        if where == 'pack':
            w3.writerow([rel[len('pages/'):], addr, doc, sha(p), os.path.getsize(p), 'copy of the copy read by the record helpers (equal sha256)'])
        else:
            w4.writerow([fk, doc, addr, sha(p), os.path.getsize(p), 'outside the entry: <round folder>/sources_kept_outside_the_entry/' + rel, ' '.join(c[0] for c in SPEC if c[2] == fk)])
    print('claims written; not found or control found:', bad)
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main(*sys.argv[1:3])
