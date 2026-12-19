#!/usr/bin/env python3
"""make_inputs.py (round 3: New York shown in its two signed texts, S6953-B of 2025 and S8828 of 2026; round 2: state rows read; E2 and E5 half tests reworded): writes data/input/{elements,rows,cells,searches}.tsv from the saved pages in pages/.
Every quoted sentence is CUT FROM THE SAVED PAGE by a start phrase and an end phrase (so it is the page's own words);
the reader's judgement (mark, words, why) is typed below. Run: python3 -I -B tools/make_inputs.py [--sources <folder>]
Round 4: the essay of Dario Amodei is not in the entry (record/company_documents.tsv gives its address and sha256).
With --sources <folder> (the saved copy at <folder>/pages/essays/pace_part_2.html, its sha256 checked against the record)
the element sentences and the control counts are cut from it; without it they are kept from data/input/elements.tsv
and data/input/searches.tsv as they stand, and the tool says so.
Needs Python 3, lxml, and pdftotext (poppler) for the Illinois act."""
import csv, html, os, re, subprocess, hashlib
from lxml import etree

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = lambda *a: os.path.join(HERE, *a)


def sha(path):
    return hashlib.sha256(open(path, 'rb').read()).hexdigest()


def norm(t):
    return re.sub(r'\s+', ' ', t).strip()


def html_text(path):
    s = open(path, encoding='utf-8').read()
    s = re.sub(r'<script.*?</script>', ' ', s, flags=re.S)
    return norm(html.unescape(re.sub(r'<[^>]+>', ' ', s)))


def xml_text(path):
    root = etree.parse(path).getroot()
    body = root.find('.//legis-body')
    for q in body.iter('quote'):  # the printed bill sets a <quote> in quotation marks
        q.text = '\u201c' + (q.text or '')
        q.tail = '\u201d' + (q.tail or '')
    return norm(' '.join(body.itertext())).replace('\u201c ', '\u201c').replace(' \u201d', '\u201d')


def ca_text(path):
    """California's official XML (CAML): tags dropped, an EnSpace span is one space (as the legislature prints it)."""
    raw = open(path, encoding='utf-8').read()
    t = re.sub(r'<!--.*?-->', '', raw, flags=re.S)
    t = re.sub(r'<span class="EnSpace"/>', ' ', t)
    t = re.sub(r'</?(?:p|caml:[A-Za-z]+)(?:\s[^>]*)?/?>', ' ', t)
    t = re.sub(r'<[^>]+>', ' ', t)
    return norm(html.unescape(t))


def ny_text(path):
    """New York's printed bill: the margin line numbers and the running page heads are left out; a word broken
    at a line end ("fron-" / "tier") is joined."""
    out = subprocess.run(['pdftotext', '-layout', path, '-'], capture_output=True, text=True, check=True).stdout
    lines = []
    for ln in out.split('\n'):
        if re.match(r'^\s*S\. \d+(--\w)?\s+\d+\s*$', ln):
            continue
        lines.append(re.sub(r'^\s{0,6}\d{1,2}\s{1,4}', '', ln).strip())
    t = re.sub(r'(\w)-\n(\w)', r'\1\2', '\n'.join(lines))
    return norm(t)


IL_HEAD = re.compile(r'Public Act 104-0538\s+SB0315 Enrolled\s+LRB104 06438 SPS 16474 b')


def il_pages(path):
    out = subprocess.run(['pdftotext', path, '-'], capture_output=True, text=True, check=True).stdout
    pages = out.split('\f')
    return [norm(IL_HEAD.sub(' ', p)) for p in pages]


def cut(text, start, end):
    i = text.find(start)
    if i < 0:
        raise SystemExit('start not found: ' + start)
    j = text.find(end, i)
    if j < 0:
        raise SystemExit('end not found: ' + end)
    return text[i:j + len(end)]


ESSAY_REL = 'pages/essays/pace_part_2.html'  # its name in the sources folder, outside the entry


def company_doc(rel):
    with open(P('record', 'company_documents.tsv'), encoding='utf-8', newline='') as f:
        for d in csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE, escapechar='\\'):
            if d['kept_outside_the_entry_as'] == rel:
                return d
    raise SystemExit('not in record/company_documents.tsv: ' + rel)


def sources_arg():
    import sys
    a = sys.argv
    return a[a.index('--sources') + 1] if '--sources' in a else None


def essay_text(sources):
    if not sources:
        return None
    path = os.path.join(sources, ESSAY_REL)
    if sha(path) != company_doc(ESSAY_REL)['sha256']:
        raise SystemExit('the saved essay differs from the sha256 in record/company_documents.tsv')
    return html_text(path)


ET = None
# Round 2: the HALF tests of E2 and E5 reworded as the independent check asked (one test for every row).
ELEMENTS = [
    ('E1', 'Risk Assessment Requirements', 'Risk assessment',
     ('Companies should be required to complete risk assessments', 'attributed to that model.'), None,
     'FULL: the text requires the developer to assess the risks of its model each time it starts training or internal deployment AND to disclose serious incidents publicly. HALF: it requires risk assessment that reaches internal use or training but incidents go only to a government body (or the reverse).'),
    ('E2', 'Testing and Auditing', 'Testing, with power to block',
     ('The government should have the ability to block both commercial model releases', 'secretive judgement calls.'),
     ('In addition to risk assessments by the company itself, frontier AI models should go through rigorous, mandatory testing', 'organizations they license.'),
     'FULL: the text requires mandatory testing of the model by a government agency or a third party it licenses AND gives the government power to block a release and internal training or deployment, under a set procedure. HALF: mandatory testing by government or a licensed body; or a power to block a release or training on a finding of risk, or a bar on release until the government has evaluated. A filing or registration gate does not count; an annual audit of the developer\'s own compliance does not count.'),
    ('E3', 'Embedded Evaluators with Employee-Like Access', 'Embedded evaluators',
     ('All frontier AI companies should be required to grant roughly employee-like access', 'verify that they operate as described.'), None,
     'FULL: the text requires the developer to give evaluators (government or licensed) continuous access inside the company to assess its safety practices. HALF: a licensed outside assessor with ongoing duties but access only on request. Access of a government office to one document on request does not count.'),
    ('E4', 'A Speed Limit to Prevent Full RSI', 'Waiting period before self-improvement',
     ('A promising proposal for doing so is to impose', 'future frontier AI models'), None,
     'FULL: the text forbids using a new frontier model to enhance the capabilities of future models for a set waiting period. A wait or access period BEFORE RELEASE does not count.'),
    ('E5', 'Pacing the Frontier', 'Pacing the frontier',
     ('To implement (b), legislation could direct a qualified agency', 'meet these requirements.'), None,
     'FULL: the text directs an agency to set capability thresholds and safety or security requirements AND blocks the training or deployment of models that do not meet them. HALF: safety or security requirements (or capability criteria tied to requirements) set by an agency and binding on the developer, without a block tied to them. A block on imminent risk alone belongs to element 2; thresholds the developer sets itself, or a compute figure that only decides which models are covered, do not count.'),
]

BILLS = {  # row id: (xml file, status file)
    'S5856': ('BILLS-119s5856is.xml', 'BILLSTATUS-119s5856.xml'),
    'HR9925': ('BILLS-119hr9925ih.xml', 'BILLSTATUS-119hr9925.xml'),
    'S5576': ('BILLS-119s5576is.xml', 'BILLSTATUS-119s5576.xml'),
    'HR10981': ('BILLS-119hr10981ih.xml', 'BILLSTATUS-119hr10981.xml'),
    'S2938': ('BILLS-119s2938is.xml', 'BILLSTATUS-119s2938.xml'),
    'S5061': ('BILLS-119s5061is.xml', 'BILLSTATUS-119s5061.xml'),
    'HR9965': ('BILLS-119hr9965ih.xml', 'BILLSTATUS-119hr9965.xml'),
    'HR11157': ('BILLS-119hr11157ih.xml', 'BILLSTATUS-119hr11157.xml'),
}
STATE_TEXT = {  # row id: (saved text, how read)
    'CA_SB53': ('pages/california/CA-SB53-2025-CHP.xml', "read in the legislature's official XML, not on a page image"),
    'CA_SB1047': ('pages/california/CA-SB1047-2024-ENR.xml', "read in the legislature's official XML, not on a page image"),
    'NY_RAISE': ('pages/new_york/S8828.pdf', 'read on the page images (pdftoppm, 300 dpi) and the text layer'),
    'NY_S6953B': ('pages/new_york/S6953B.pdf', 'read on the page images (pdftoppm, 300 dpi) and the text layer'),
    'IL_SB315': ('pages/illinois/public_act_104-0538.pdf', 'read on the page images (pdftoppm, 300 dpi) and the text layer'),
}
LDA = 'its lobbying report for the third quarter of 2026 lists the bill; no position printed'
NONE = 'no Anthropic page or statement names it (record A2 search of 321 saved Anthropic texts; control: SB 53 found in 22; a planted bill number in none)'
LATE = NONE + '; introduced after the last filed quarter'
HP = ('Dario Amodei, "Policy on the AI Exponential" (darioamodei.com, June 2026): "Thus, in 2025, Anthropic supported transparency legislation, '
      'helping to pass SB 53 in California, RAISE in NY, SB 315 in Illinois (in early 2026), ..."')
PBR = 'Anthropic 2026 Public Benefit Report: "worked with lawmakers to strengthen and pass" SB 53, the RAISE Act and SB 315 (no print or date of RAISE named)'
# id, group, label, title, sponsor, introduced, status (as printed, with its page), right column (tables), right kind, card right
ROWS = [
    ('CA_SB53', 'state', 'California SB 53', 'Transparency in Frontier Artificial Intelligence Act',
     'Senator Wiener (coauthor: Senator Rubio), as the XML prints', '2025-01-07',
     'CHAPTERED 2025-09-29, chapter 138 (the official XML header); "Approved by the Governor." and "Chaptered by Secretary of State. Chapter 138, Statutes of 2025." 2025-09-29 (the legislature\'s bill history, pubinfo_2025 bulk file)',
     HP + '; Anthropic, Sept. 8, 2025: "Anthropic is endorsing SB 53"; ' + PBR, 'own',
     'Amodei: "helping to pass"; Anthropic: "endorsing"'),
    ('NY_S6953B', 'state', 'New York RAISE, signed 2025 (S6953-B)', 'RAISE Act, article 44-B as S6953-B adds it (the print signed Dec. 19, 2025, chapter 699)',
     'Sens. GOUNARDES and others (as printed)', 'S6953-B is the second amended print ("PRINT NUMBER 6953B"); the print carries "IN SENATE March 27, 2025", the bill\'s date in the Senate',
     '"12/19/2025 SIGNED CHAP.699" (Assembly page for S06953, saved Dec. 10, 2026); S8828 sec. 2: the article it added "is REPEALED and a new article 44-B is added"',
     HP + ' (no print named); ' + PBR, 'own', 'Amodei: "helping to pass" RAISE (no version named)'),
    ('NY_RAISE', 'state', 'New York RAISE, as replaced 2026 (S8828)', 'RAISE Act, article 44-B as S8828 enacts it (signed March 27, 2026, chapter 96)',
     'Sen. GOUNARDES (S8828, as printed)', 'S8828 printed "IN SENATE January 8, 2026"',
     '"03/27/2026 SIGNED CHAP.96" (Assembly page for S08828, saved Dec. 10, 2026); its summary line: "Rpld & add Art 44-B"; S8828 sec. 2: article 44-B as added "is REPEALED and a new article 44-B is added"',
     HP + ' (no print named); ' + PBR, 'own', 'Amodei: "helping to pass" RAISE (no version named)'),
    ('IL_SB315', 'state', 'Illinois SB 315', 'Artificial Intelligence Safety Measures Act (Public Act 104-0538)',
     'not printed in the saved act', '',
     'Public Act 104-0538 (the act as published); "This Act takes effect January 1, 2027." (Section 99); signing date not printed in the saved PDF',
     HP + '; ' + PBR, 'own', 'Amodei: "helping to pass"'),
    ('CA_SB1047', 'earlier', 'California SB 1047 (2024)', 'Safe and Secure Innovation for Frontier Artificial Intelligence Models Act',
     'Senator Wiener (coauthors: Senators Roth, Rubio, and Stern), as the XML prints', '2024-02-07',
     'enrolled Sept. 3, 2024 (the official XML header: its actions end PASSED_ASSEMBLY 2024-08-28, PASSED_SENATE 2024-08-29, ENROLLED 2024-09-03); vetoed Sept. 29, 2024 ("Vetoed by the Governor." 2024-09-29, the legislature\'s bill history, pubinfo_2023 bulk file)',
     'Anthropic, July 23, 2024 (letter "SUPPORT IF AMENDED"; copy read on DocumentCloud, a third party; Anthropic\'s letter of Aug. 21, 2024 calls it "a Support if Amended letter": "Anthropic submitted a Support if Amended letter regarding SB 1047, in which we suggested a series of amendments to the bill."): "Anthropic does not support SB 1047 in its current form."; Anthropic, Aug. 21, 2024 (letter to Governor Newsom, on Anthropic\'s file host): "In our assessment the new SB 1047 is substantially improved, to the point where we believe its benefits likely outweigh its costs. However, we are not certain of this, and there are still some aspects of the bill which seem concerning or ambiguous to us."; both letters predate the enrolled text (the XML header dates Assembly amendments 2024-07-03, 2024-08-19 and 2024-08-22 and enrollment 2024-09-03)',
     'own2', 'Anthropic\'s letters of 2024: below'),
    ('S5856', 'federal', 'S. 5856', 'MONITOR Act', '', '', '', LATE, 'none', 'no page or statement names it'),
    ('HR9925', 'federal', 'H.R. 9925', 'FRONTIER Act', '', '', '', LDA, 'lda', 'lobbying report lists it; no position'),
    ('S5576', 'federal', 'S. 5576', 'Artificial Intelligence Risk Management and Security Act of 2026', '', '', '', NONE, 'none', 'no page or statement names it'),
    ('HR10981', 'federal', 'H.R. 10981', 'American AI Security Act', '', '', '', LATE, 'none', 'no page or statement names it'),
    ('S2938', 'federal', 'S. 2938', 'Artificial Intelligence Risk Evaluation Act of 2025', '', '', '', NONE, 'none', 'no page or statement names it'),
    ('S5061', 'federal', 'S. 5061', 'Secure A.I. Development Act of 2026', '', '', '', LDA, 'lda', 'lobbying report lists it; no position'),
    ('HR9965', 'federal', 'H.R. 9965', 'AI Threat Output and Monitoring Incident Containment Act', '', '', '', NONE, 'none', 'no page or statement names it'),
    ('HR11157', 'federal', 'H.R. 11157', 'RSI Safety Act of 2026', '', '', '', LATE, 'none', 'no page or statement names it'),
]

# (row, element, mark, words beside a mark, section, start phrase, end phrase, why)
CELLS = [
    ('S5856', 'E1', 'half', 'incidents to the government', 'sec. 5(b)(2)(D)',
     'Reviewing assessments and adequacy of mitigations as part of any decision', 'deployment of an artificial intelligence model.',
     'The filed plan must cover assessments at any decision to deploy or use a model internally (and sec. 5(f) binds the developer to its plan); critical safety incidents go to the Director (sec. 6(b)), not to the public: half.'),
    ('S5856', 'E2', 'full', '', 'sec. 9(a); sec. 10(c)(1)',
     'Beginning on the later of the date that is 180 days after the date of enactment of this Act or the date on which the Director publishes the criteria', 'may materially increase risk of severe harm.',
     'Mandatory evaluation by a federally licensed organization or the Office before deployment, and the Director\'s approval (sec. 9(a)); and, by emergency order, on a finding of imminent risk of severe harm (sec. 10(b)(1)), an order to "halt or limit training, testing, internal use, or deployment" (sec. 10(c)(1)), with notice unless the risk is too imminent and an administrative hearing (sec. 10(b)); the order runs 90 days and may be continued: both parts.'),
    ('S5856', 'E3', 'full', '', 'sec. 8(a)(1); sec. 8(a)(3)(A); sec. 8(b)',
     'Each frontier developer shall be subject to continuous embedded monitoring', 'throughout frontier development activity.',
     'Continuous embedded monitoring by an assigned monitor (a federally licensed organization or the Office); a resident monitoring team of at least 2 people continuously assigned to the developer with a regular physical presence "to the extent reasonably necessary" (sec. 8(a)(3)(A)); continuous access (sec. 8(b)) to models, personnel, records, training systems and logs.'),
    ('S5856', 'E5', 'full', 'for deployment, not training', 'sec. 4(a); sec. 9(d)(1)(A); sec. 9(f)(2)(A)',
     'The Director, with technical support from CAISSI, shall promulgate minimum safety and security standards', 'frontier development activity.',
     'FOR DEPLOYMENT, NOT TRAINING. An agency sets safety and security standards (sec. 4(a)) and criteria to classify frontier models (sec. 3(b)(2)(A)); deployment waits for the Director\'s approval, which turns on whether the model satisfies the requirements for deployment (sec. 9(d)(1)(A)), and a restriction must name "the applicable standard that the proposed deployment fails to satisfy" (sec. 9(f)(2)(A)). Training is reached only by emergency order on imminent risk (sec. 10(b)(1), 10(c)(1)); the element reads "training or deployment".'),
    ('HR9925', 'E1', 'half', 'incidents to the government', 'sec. 4(a)(2)(C)',
     'Assessing whether, based upon such thresholds, each model has a capability', 'could pose a catastrophic risk.',
     'The published framework must cover assessing each frontier model; sec. 5(b) reaches internal use for the largest developers; incidents go to the Under Secretary (sec. 4(h)), not the public: half.'),
    ('HR9925', 'E2', 'half', 'emergency order only', 'sec. 8(a)(1)',
     'The Secretary may issue an emergency order suspending or restricting', 'presents an imminent catastrophic risk.',
     'A power to suspend development, deployment or internal use on an imminent catastrophic risk; the licensed organization of sec. 5(b) assesses the framework, governance and mitigation, not a mandated test of the model (a reader who counts that assessment as licensed testing would mark this full): one part.'),
    ('HR9925', 'E3', 'half', 'licensed assessor, access on request', 'sec. 5(b)',
     'Not later than one year after the date on which the Under Secretary first licenses an IVO', 'acceptable levels of catastrophic risk mitigation.',
     'Ongoing assessment by a licensed organization, but access is "timely access upon request" (sec. 5(e)(1)), not continuous presence: half.'),
    ('S5576', 'E1', 'half', 'incidents to the government', 'sec. 4(a); sec. 4(b)(2)',
     'Each developer shall develop, publish, and follow a safety plan', 'training or evaluation of other artificial intelligence models.',
     'The safety plan, with the developer\'s own risk assessment (sec. 4(b)(2)), covers a model the developer uses in training other models; incidents are reported to the Director of NIST (sec. 5(a)(3)(A)), who keeps a public, anonymized incident database (sec. 5(a)(2)(A)); the developer does not disclose publicly itself: half.'),
    ('S5576', 'E5', 'half', 'agency standards, no block', 'sec. 3(c)',
     'Each developer shall comply with each standard adopted under subsection (b)(2)', 'applicable to the developer.',
     'The Board develops evaluations of the capabilities that pose a serious risk and technical standards (sec. 3(a)(6)(A)); the Secretary adopts standards by rule (sec. 3(b)(2)(A)); developers must comply (sec. 3(c)); no block of training or deployment is tied to them: half (marked at the independent check\'s reading).'),
    ('HR10981', 'E2', 'half', 'release only', 'sec. 2(a)(3)',
     'Prohibit a developer of a covered foundation model from deploying', 'any of the following conditions is satisfied:',
     'Rules must bar deployment until the NSA has evaluated the model and the developer has carried out its recommendations (or the NSA misses its deadline, sec. 2(a)(3)(B)); nothing reaches training or internal deployment: half.'),
    ('HR10981', 'E5', 'half', 'deployment waits for the NSA recommendations', 'sec. 2(a)(3)',
     'Prohibit a developer of a covered foundation model from deploying', 'and the developer has implemented such recommendations.',
     'The half rests on sec. 2(a)(3): deployment waits until the NSA has evaluated the model and developed recommendations and the developer has implemented them (sec. 2(a)(3)(A)), a block that lapses if the NSA misses its deadline (sec. 2(a)(3)(B)); the rules of sec. 2(a)(1) only identify covered models (a parameter threshold and capabilities), which the test excludes; no standing standards: half (marked at the first independent check\'s reading; the quotation is sec. 2(a)(3), as the second check asked).'),
    ('S2938', 'E2', 'half', 'testing program; deploy bar', 'sec. 4(b)',
     'No person may deploy an advanced artificial intelligence system', 'in compliance with subsection (a).',
     'Mandatory participation in the Energy Department\'s testing program and a bar on deployment without it; the bar turns on taking part, not on a finding of risk, and reaches no training run: half.'),
    ('HR9965', 'E2', 'half', 'testing program', 'sec. 2(b)',
     'Large advanced artificial intelligence developers shall participate', 'in the Program.',
     'Mandatory participation in an Energy Department testing program with secure access to the model (sec. 2(c)(5)); no tie to release and no power to block: half.'),
    ('IL_SB315', 'E1', 'half', 'incidents to the state', 'Section 10(a)(10)',
     'assessing and managing catastrophic risk resulting from the internal use', 'circumventing oversight mechanisms.',
     'The published framework must describe assessing risk from internal use (and assessments are summarised before deployment, Section 10(c)(2)); critical safety incidents go to the Agency and the Attorney General within 72 hours (Section 15(c)), not the public; Section 15(g) adds an annual anonymized, aggregated report to the General Assembly and the Governor: half.'),
    ('CA_SB53', 'E1', 'half', 'incidents to the state', 'Bus. & Prof. Code 22757.12(d)',
     'A large frontier developer shall transmit to the Office of Emergency Services a summary of any assessment', 'with written updates, as appropriate.',
     'The large developer\'s published framework covers risk from internal use (22757.12(a)(10)) and summaries of internal-use assessments go to the Office of Emergency Services every three months; critical safety incidents go to that Office within 15 days (22757.13(c)), not the public: half.'),
    ('NY_RAISE', 'E1', 'half', 'incidents to the state', 'S8828, sec. 1422(2)(a)',
     'A large frontier developer shall transmit to the office a summary of any assessment of catastrophic risk', 'and agreed upon by the office.',
     'Summaries of internal-use risk assessments go to the office in the Department of Financial Services every three months; critical safety incidents go to the office within 72 hours (sec. 1422), not the public: half.'),
    ('NY_S6953B', 'E1', 'half', 'incidents to the state', 'S6953-B, sec. 1421(1)',
     'Before deploying a frontier model, the large developer of such frontier model shall do all of the following:', 'Implement a written safety and security protocol;',
     'Before deploying, the developer must implement a written safety and security protocol that describes "in detail the testing procedure" for an unreasonable risk of critical harm (sec. 1420(12)(c)) and record "the specific tests and test results used in any assessment of the frontier model" (sec. 1421(1)(d)); "deploy" includes using the model, except for training, developing or evaluating it (sec. 1420(5)), so this comes before internal use; safety incidents go to the Attorney General and the Division of Homeland Security and Emergency Services within seventy-two hours (sec. 1421(4)), not the public: half.'),
    ('NY_S6953B', 'E2', 'half', "the act's own bar; a court, on the Attorney General's action", 'S6953-B, sec. 1421(2)',
     'A large developer shall not deploy a frontier model if doing so', 'unreasonable risk of critical harm.',
     'The act bars deployment that would create an unreasonable risk of critical harm, and the Attorney General may bring a civil action for "injunctive or declaratory relief" (sec. 1422(1)(b)): a court, not an agency, would decide; no testing by government or a licensed body; training is outside "deploy" (sec. 1420(5)): half.'),
    ('CA_SB1047', 'E1', 'half', 'incidents to the state', 'Bus. & Prof. Code 22603(b)',
     'Before using a covered model or covered model derivative for a purpose not exclusively related to the training', 'materially enabling a critical harm.',
     'An assessment of critical-harm capability before use beyond training and evaluation, or before release; safety incidents go to the Attorney General within 72 hours (22603(g)), not the public: half.'),
    ('CA_SB1047', 'E2', 'half', "the bill's own bar; a court, on the Attorney General's action", 'Bus. & Prof. Code 22603(c)',
     'A developer shall not use a covered model or covered model derivative for a purpose not exclusively related to the training', 'cause or materially enable a critical harm.',
     'The bill bars use beyond training and evaluation, and release, at an unreasonable risk of critical harm; the Attorney General may seek "Injunctive or declaratory relief." (22606(a)(4)): a court, not an agency; the annual third-party audit (22603(e)) is of compliance and the auditor is not licensed by the government; no mandatory government testing: half.'),
]

# Why an empty cell is empty where a reader of the text could look twice (written into cells.tsv)
EMPTY_WHY = {
    ('HR9925', 'E5'): 'Arguable. Sec. 3(b)(1) requires "regulations establishing minimum requirements for frontier AI frameworks": requirements for the developer\'s own framework, not safety requirements for models; the only block (sec. 8(a)(1)) is on imminent risk, which belongs to element 2. Empty by the test.',
    ('CA_SB1047', 'E3'): 'The annual third-party auditor (Bus. & Prof. Code 22603(e)) is retained by the developer once a year and holds no licence; the Government Operations Agency issues "binding auditing requirements" for those audits (Gov. Code 11547.6(e)(1)) but licenses no one; no continuous access: empty by the test (the closest call; the California reader marked part).',
    ('CA_SB1047', 'E5'): 'The Government Operations Agency updates the compute thresholds that decide which models are covered (Gov. Code 11547.6(d)(1)) and "shall issue guidance for preventing unreasonable risks" (Gov. Code 11547.6(f)(1)), which the developer "shall consider" (Bus. & Prof. Code 22603(i)): guidance, not binding requirements; the safety duties are the bill\'s own, not an agency\'s: empty by the test (the California reader marked part, for the bill\'s own bar, which is marked under element 2 here).',
    ('NY_RAISE', 'E5'): 'The thresholds are the developer\'s own, described in its framework (sec. 1421(1)(b)); sec. 1429 lets the office "adopt rules and regulations to implement the provisions of this article" and consider "additional reporting or publication requirements": reporting rules, not safety requirements; no agency sets thresholds and nothing blocks on them: empty by the test (the New York reader marked part).',
    ('NY_RAISE', 'E2'): 'A filing gate does not count: S8828 holds no bar tied to risk; its sec. 1428(1) bars developing, deploying or operating a frontier model without a current disclosure statement on file (claim Q57). No testing by government or a licensed body: empty by the test.',
    ('NY_S6953B', 'E3'): 'The Attorney General and the Division may have access to the safety and security protocol "upon request" (sec. 1421(1)(c)(ii)): one document, not an evaluator: empty by the test (the New York reader marked part).',
    ('IL_SB315', 'E2'): 'Section 10(d): an annual third-party audit "of compliance with the requirements of this Section" (all of Section 10), not a test of models by a licensed evaluator; Section 18(a) is a filing gate: empty by the test.',
    ('IL_SB315', 'E3'): 'The Section 10(d) auditor audits compliance once a year; no continuous access: empty by the test.',
    ('S5576', 'E2'): 'Sec. 3(f): the developer must give the Board access to the model 45 calendar days before it introduces the model into commerce; the text names no test by the Board, no power to stop a release and no bar until an evaluation: empty by the test (round 2 marked part; the second independent check: by the letter of the test the mark falls, and the test is not loosened to keep it).',
    ('S5061', 'E2'): 'Sec. 3(c): the provider must give the NSA\'s Artificial Intelligence Security Center access to the model 21 calendar days before it introduces the model into commerce; the text names no test by the Center, no power to stop a release and no bar until an evaluation; the registry of sec. 3(d)(3) is a filing gate and does not count: empty by the test (round 2 marked part; the second independent check: by the letter of the test the mark falls, and the test is not loosened to keep it).',
    ('S5061', 'E5'): 'The Board develops evaluations and best practices; no sentence makes them binding on the developer: empty by the test.',
}

# Searches behind every empty cell (words, case-insensitive). Control: the essay page holds a hit for each.
SEARCH = {
    'E1': ['risk assessment', 'assess', 'catastrophic risk'],
    'E2': ['may not deploy', 'shall not deploy', 'prohibit', 'suspend', 'halt', 'block', 'evaluation'],
    'E3': ['embedded', 'resident', 'continuous access', 'employee-like', 'on-site', 'ongoing assessment'],
    'E4': ['waiting period', 'enhance the capabilities', 'capabilities of future', 'improve the capabilities of'],
    'E5': ['capability threshold', 'capability thresholds', 'block the training', 'may not train', 'prohibit the training'],
}
PLANTED = 'zq-planted-phrase-7731'


def row_text(rid):
    if rid in BILLS:
        return xml_text(P('pages', 'bills', BILLS[rid][0]))
    path = STATE_TEXT[rid][0]
    if rid == 'IL_SB315':
        return ' '.join(il_pages(P(path)))
    if path.endswith('.xml'):
        return ca_text(P(path))
    return ny_text(P(path))


def row_page(rid):
    return ('pages/bills/' + BILLS[rid][0]) if rid in BILLS else STATE_TEXT[rid][0]


def pdf_page_of(pdf, phrase):
    """1-based PDF page whose text layer holds the phrase (margin line numbers and line-end breaks ignored)."""
    out = subprocess.run(['pdftotext', '-layout', pdf, '-'], capture_output=True, text=True, check=True).stdout
    key = re.sub(r'[^a-z]', '', phrase.lower())
    for k, pg in enumerate(out.split('\f')):
        if key in re.sub(r'[^a-z]', '', re.sub(r'(?m)^\s{0,6}\d{1,2}\s', ' ', pg).lower()):
            return str(k + 1)
    return ''


def old_tsv(name):
    with open(P('data', 'input', name), encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE, escapechar='\\'))


def main():
    global ET
    os.makedirs(P('data', 'input'), exist_ok=True)
    w = lambda name, hdr, rows: _w(P('data', 'input', name), hdr, rows)
    ET = essay_text(sources_arg())
    doc = company_doc(ESSAY_REL)
    if ET is None:
        print('make_inputs: essay not given (--sources): element sentences and control counts kept from data/input/ as they stand, not checked here')
        old_el = {x['element']: x for x in old_tsv('elements.tsv')}
        old_ctl = {x['element']: x['control_hits_in_essay'] for x in old_tsv('searches.tsv')}
    el = []
    for eid, head, short, (a, b), lead, test in ELEMENTS:
        if ET is None:
            sent, lead_s = old_el[eid]['sentence'], old_el[eid]['sentence_before']
        else:
            sent = re.sub(r'\s+\)', ')', cut(ET, a, b))  # "(such as CAISSI )": the space is the text extraction's, not the page's
            lead_s = cut(ET, *lead) if lead else ''
        el.append([eid, head, short, sent, lead_s, test, doc['address'], doc['sha256']])
    w('elements.tsv', ['element', 'head', 'short_head', 'sentence', 'sentence_before', 'test', 'page', 'sha256'], el)

    texts = {rid: row_text(rid) for rid, *_ in ROWS}
    rows = []
    for i, (rid, grp, label, title, spons, intro, status, right, kind, card_right) in enumerate(ROWS):
        how = STATE_TEXT[rid][1] if rid in STATE_TEXT else 'read in the govinfo XML; crops from the printed PDF where drawn'
        if rid in BILLS:
            st = open(P('pages', 'status', BILLS[rid][1]), encoding='utf-8').read()
            spons = re.search(r'<sponsors>\s*<item>.*?<fullName>(.*?)</fullName>', st, re.S).group(1)
            intro = re.search(r'<introducedDate>(.*?)</introducedDate>', st).group(1)
            la = re.search(r'<latestAction>\s*<actionDate>(.*?)</actionDate>\s*<text>(.*?)</text>', st, re.S)
            status = la.group(1) + ': ' + norm(la.group(2)) + ' (BILLSTATUS file)'
        rows.append([rid, grp, label, title, spons, intro, status, right, kind, card_right, row_page(rid), sha(P(row_page(rid))), how, i + 1])
    w('rows.tsv', ['row', 'group', 'label', 'title', 'sponsor', 'introduced', 'status_as_printed', 'anthropic_by_document', 'anthropic_kind',
                   'card_right', 'text_page', 'text_sha256', 'how_read', 'order'], rows)

    marked = {(c[0], c[1]): c for c in CELLS}
    cells, searches = [], []
    for rid, *_ in ROWS:
        src = row_page(rid)
        for eid, *_r in ELEMENTS:
            if (rid, eid) in marked:
                _, _, mark, words, sec, a, b, why = marked[(rid, eid)]
                sent = cut(texts[rid], a, b)
                page = pdf_page_of(P(src), sent[:120]) if src.endswith('.pdf') else ''
                cells.append([rid, eid, mark, words, sec, sent, src, why, page])
            else:
                low = texts[rid].lower()
                hits = {wd: low.count(wd) for wd in SEARCH[eid]}
                ctl_hits = sum(ET.lower().count(wd) for wd in SEARCH[eid]) if ET is not None else old_ctl[eid]
                planted = low.count(PLANTED)
                searches.append([rid, eid, '; '.join(SEARCH[eid]), '; '.join(f'{k}={v}' for k, v in hits.items()), ctl_hits, planted, src])
                why = EMPTY_WHY.get((rid, eid), 'no sentence does what the element asks; search in searches.tsv (hits read, none qualifies)')
                cells.append([rid, eid, 'empty', '', '', '', src, why, ''])
    w('cells.tsv', ['row', 'element', 'mark', 'words', 'section', 'sentence', 'page', 'why', 'pdf_page'], cells)
    w('searches.tsv', ['row', 'element', 'words', 'hits_in_text', 'control_hits_in_essay', 'planted_phrase_hits', 'page'], searches)


def _w(path, hdr, rows):
    with open(path, 'w', encoding='utf-8', newline='') as f:
        wr = csv.writer(f, delimiter='\t', quoting=csv.QUOTE_NONE, escapechar='\\', lineterminator='\n')
        wr.writerow(hdr)
        for r in rows:
            wr.writerow([str(x).replace('\t', ' ') for x in r])


if __name__ == '__main__':
    main()
