#!/usr/bin/env python3
"""make_claims.py: re-finds every fact of this entry on its saved page and writes the tables.
  python3 -I -B tools/make_claims.py [--sources <folder>] [--gov <folder>]
Government pages are read from pages/ (copied in whole by --gov <folder> when given; INDEX.tsv lists them).
Company documents (Anthropic's pages and reports, the chief executive's essay) are NOT in this entry: with --sources <folder>
(saved copies under the names in record/company_documents.tsv) every company quotation is re-found in its saved copy;
without it, the company rows of claims.tsv are kept as last written and marked not re-read here.
A quotation that is not found word for word (whitespace collapsed; curly marks kept) stops the run (exit 2).
Writes: claims.tsv, counts.tsv, tables/dates.tsv, tables/memo_names.tsv, record/company_documents.tsv, pages/INDEX.tsv."""
import argparse, csv, datetime as dt, hashlib, html, os, re, shutil, subprocess, sys

K = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def norm(s):
    return re.sub(r'\s+', ' ', s.replace('\xa0', ' ')).strip()


def html_text(p, br=True):
    t = open(p, encoding='utf-8', errors='replace').read()
    t = re.sub(r'(?is)<(script|style)\b.*?</\1>', ' ', t)
    if br:
        t = re.sub(r'(?i)<br\s*/?>', '\n', t)
    return norm(html.unescape(re.sub(r'<[^>]+>', ' ', t)))


def pdf_text(p, first=None, last=None):
    """The text layer; across a page break the running foot of the report ("8   Our assessment") is left out."""
    a = ['pdftotext']
    if first:
        a += ['-f', str(first), '-l', str(last or first)]
    t = subprocess.run(a + [p, '-'], capture_output=True, text=True, check=True).stdout
    t = re.sub(r'(?m)^\s*\d+\s+Our assessment\s*$', ' ', t).replace('\f', ' ')
    return norm(t)


def write_tsv(path, cols, rows):
    os.makedirs(os.path.dirname(os.path.join(K, path)) or K, exist_ok=True)
    with open(os.path.join(K, path), 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, delimiter='\t', quoting=csv.QUOTE_NONE, escapechar='\\', lineterminator='\n')
        w.writerow(cols)
        for r in rows:
            w.writerow([r.get(c, '') for c in cols])


def read_tsv(path):
    with open(os.path.join(K, path), encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE, escapechar='\\'))


# ---------------------------------------------------------------- government pages (whole, in pages/)
GOV = [  # pack path, source path under the co-lane pages folder, address, read time UTC, status, what it is
    ('pages/new_york/assembly_A06453_summary_actions_memo.html', 'ny_assembly_a6453_summary_actions_memo/body.html',
     'https://nyassembly.gov/leg/?default_fld=&leg_video=&bn=A06453&term=2025&Summary=Y&Actions=Y&Memo=Y', '2026-12-19T16:44:17Z', '200',
     'New York State Assembly, public page of A6453-B (Summary, Actions, Memorandum in Support, sponsor Bores, REVISED 6/12/25)'),
    ('pages/new_york/assembly_A09449_summary_actions_memo.html', 'ny_assembly_a9449_summary_actions_memo/body.html',
     'https://nyassembly.gov/leg/?default_fld=&leg_video=&bn=A09449&term=2025&Summary=Y&Actions=Y&Memo=Y', '2026-12-19T16:44:13Z', '200',
     'New York State Assembly, public page of A9449 (Summary, Actions, Memorandum in Support, sponsor Bores; S8828 substituted for it)'),
    ('pages/new_york/assembly_S06953_summary_actions_memo.html', 'ny_assembly_s6953_summary_actions_memo/body.html',
     'https://nyassembly.gov/leg/?default_fld=&leg_video=&bn=S06953&term=2025&Summary=Y&Actions=Y&Memo=Y', '2026-12-19T16:44:01Z', '200',
     'New York State Assembly, public page of S6953-B (prints Memo not available)'),
    ('pages/new_york/assembly_S08828_summary_actions_memo.html', 'ny_assembly_s8828_summary_actions_memo/body.html',
     'https://nyassembly.gov/leg/?default_fld=&leg_video=&bn=S08828&term=2025&Summary=Y&Actions=Y&Memo=Y', '2026-12-19T16:43:57Z', '200',
     'New York State Assembly, public page of S8828 (prints Memo not available)'),
    ('pages/new_york/S6953B.pdf', 'ny_s6953b_pdf/body.pdf', 'https://legislation.nysenate.gov/pdf/bills/2025/S6953B',
     '2026-12-19T07:51:20Z', '200', 'New York S6953-B, the bill print (the text signed Dec. 19, 2025, Chapter 699, by the Assembly page)'),
    ('pages/new_york/S8828.pdf', 'ny_s8828_pdf/body.pdf', 'https://legislation.nysenate.gov/pdf/bills/2025/S8828',
     '2026-12-19T07:51:27Z', '200', 'New York S8828, the bill print (signed March 27, 2026, Chapter 96, by the Assembly page)'),
    ('pages/histories/CA-SB53-history.dat', 'official_histories_from_the_ai_legislation_project/CA-SB53-history.dat',
     'https://leginfo.legislature.ca.gov/faces/billHistoryClient.xhtml?bill_id=202520260SB53', 'as copied (HISTORY.tsv)', 'copy',
     'California SB 53 history: unedited records of the Legislature bulk file pubinfo_2025.zip (BILL_HISTORY_TBL.dat), action_sequence 36-37'),
    ('pages/histories/IL-SB315-history.html', 'official_histories_from_the_ai_legislation_project/IL-SB315-history.html',
     'https://www.ilga.gov/Legislation/BillStatus?GAID=18&DocNum=315&DocTypeID=SB&LegId=0&SessionID=114', 'as copied', 'copy',
     'Illinois General Assembly, Bill Status of SB0315 (the address is the one the saved page links to itself; HISTORY.tsv carries no row for it)'),
    ('pages/histories/NY-S6953B-history.html', 'official_histories_from_the_ai_legislation_project/NY-S6953B-history.html',
     'https://nyassembly.gov/leg/?default_fld=&leg_video=&bn=S06953&term=2025&Summary=Y&Actions=Y', '2026-12-10T08:20:38Z', 'copy',
     'New York State Assembly, S6953-B Actions (an earlier capture)'),
    ('pages/histories/NY-S8828-history.html', 'official_histories_from_the_ai_legislation_project/NY-S8828-history.html',
     'https://nyassembly.gov/leg/?default_fld=&leg_video=&bn=S08828&term=2025&Summary=Y&Actions=Y', '2026-12-10T08:21:10Z', 'copy',
     'New York State Assembly, S8828 Actions (an earlier capture)'),
    ('pages/histories/HISTORY.tsv', 'official_histories_from_the_ai_legislation_project/HISTORY.tsv', '', '', 'copy',
     'the history files table as the AI Legislation Project gave it (credit: "AI Legislation Project, R-360 safeguards comparison")'),
    ('pages/california/CA-SB53-2025-CHP.xml', 'ca_official_bulk_prints/CA-SB53-2025-CHP.xml',
     'https://downloads.leginfo.legislature.ca.gov/pubinfo_2025.zip (member BILL_VERSION_TBL_8965.lob)', '2026-12-19T07:54:52Z', 'copy',
     'California SB 53 as chaptered (CHP 138), unmodified member of the Legislature official bulk file'),
    ('pages/illinois/public_act_104-0538.pdf', 'ilga_public_act_104_0538/body.pdf',
     'https://www.ilga.gov/Documents/Legislation/PublicActs/104/PDF/104-0538.pdf', '2026-12-19T07:21:00Z', '200',
     'Illinois Public Act 104-0538 (SB 315)'),
    ('pages/new_york/assembly_member_page_alex_bores.html', 'ny_assembly_member_page_bores/body.html',
     'https://nyassembly.gov/mem/Alex-Bores', '2026-12-19T17:29:54Z', '200',
     'New York State Assembly, member page of Assemblymember Alex Bores, Assembly District 73'),
    ('pages/rendering/ny_assembly_a6453.pdf', None, '(made here: headless Chrome print of the saved A06453 page, network blocked)', '', 'made',
     'the rendering the memo crops are cut from (shared with the supervisor: same bytes as the co-supervisor rendering)'),
]
GOV_SHA = {  # what the task and the lanes recorded; a different file stops the run
    'pages/new_york/assembly_A06453_summary_actions_memo.html': '90097c2918ad2601bad29ff2a7aad4596947bbb9fd6980902ef51ee2b5fafc38',
    'pages/new_york/assembly_A09449_summary_actions_memo.html': '0041705fba14f0c67938f3df6c14d081b21897ee999d63d3d7998fc0057bcb04',
    'pages/new_york/S6953B.pdf': 'b86253154bfd1e37773a9c3ffa49106f141ebe60ba8ba6ca6ece2b35bf1c5367',
    'pages/new_york/S8828.pdf': '28fd1308dfae93ece389b411fda528871bc0b9aaba3b3c7d94e5aed192bb0a4e',
    'pages/histories/CA-SB53-history.dat': '41f60ed2742eff337b1ca865023bd12d24e16bd17d2c9974ca1202683ea3f13d',
    'pages/histories/IL-SB315-history.html': 'cf733752caa614dd2f7d5018aeeeb680e2aad3613edc61d15e5787101ff9b200',
    'pages/california/CA-SB53-2025-CHP.xml': '20c44f4865db314fae2747d998189d47e70bf4cafb4add7be2294d0a73562b3c',
    'pages/illinois/public_act_104-0538.pdf': 'f10cd7d854d5a6e1ab2c5e982e458d744abbfbdafde97f897ae03d1d8069f71f',
    'pages/new_york/assembly_member_page_alex_bores.html': '8102f3f051e3e4cebf609c2cca13dbec18f0adac54730e4fa2c60370623ded3a',
    'pages/rendering/ny_assembly_a6453.pdf': 'c28fc8fe26b528e7a5385dc879a3a0587eef827e7ef88c4019310c15883d8c6d',
}

# ---------------------------------------------------------------- company documents (NOT in the entry)
COMPANY = [  # id, title, publisher, address, date as printed, saved UTC, kept outside as, sha256
    ('targeted_regulation_20241031', 'Anthropic, "The case for targeted regulation" (news page)', 'Anthropic (anthropic.com)',
     'https://www.anthropic.com/news/the-case-for-targeted-regulation', 'Published Oct 31, 2024', '2026-12-19T07:18:18Z',
     'pages/anthropic/targeted_regulation_20241031.html', '99ea55f660f082764066fa34fe418450e1ff15b2e875e0d22c06c14a34a64dab'),
    ('targeted_regulation_20241031.narrow360', 'the same page as rendered here (the saved copy in headless Chrome, network blocked, in a window 360 CSS pixels wide, printed to one PDF page)', 'made here',
     'https://www.anthropic.com/news/the-case-for-targeted-regulation', 'Published Oct 31, 2024', '2026-12-19T17:39:59Z',
     'pages/anthropic/targeted_regulation_20241031.narrow360.pdf', '96b825e988194a7a0abd39e94e2a9c0d3b9779076aeadff6235d6ccb88382fe2'),
    ('public_benefit_report_2026', 'Anthropic, 2026 Public Benefit Report (PDF)', 'Anthropic (assets.claude.com)',
     'https://assets.claude.com/a9ceec76a54d28d27affffcdab6faf7c142cd587.pdf', 'PDF created Oct 21, 2026 (document information); no date on its page 8 or 9',
     '2026-11-26T06:57:06Z', 'pages/anthropic/public_benefit_report_2026.pdf', '1b3f5b38489a2f4245a584b62f3be8b05c04545acda0e23a87f73c611ac1ab8c'),
    ('policy_page', 'Anthropic, "Policy" page', 'Anthropic (anthropic.com)', 'https://www.anthropic.com/policy',
     'no date printed (read as saved 2026-11-26)', '2026-11-26T06:58:52Z', 'pages/anthropic/policy_page.html',
     '20fb15060e2639493b115fdc9339d2e3617ea618feb0a9b7a83a90ad25c98a19'),
    ('risk_report_aug2026', 'Anthropic, Risk Report August 2026 (redacted, PDF)', 'Anthropic (assets.claude.com)',
     'https://assets.claude.com/f61d49fa5596956a5dec75fea0e973bf6a6a8378.pdf', 'August 2026 (title)', '2026-11-26T10:48:42Z',
     'pages/anthropic/risk_report_aug2026.pdf', 'd76815f8c0bd284a33c7017d642d0734ba903ae63f7c1e6ca7778b35b2c40fa4'),
    ('policy_on_the_ai_exponential', 'Dario Amodei, "Policy on the AI Exponential" (essay)', 'Dario Amodei (darioamodei.com)',
     'https://darioamodei.com/post/policy-on-the-ai-exponential', 'June 2026', '2026-11-26T06:58:06Z',
     'pages/essays/policy_on_the_ai_exponential.html', 'd17b9fd35e621e39070ddacb788b928e8d0ec6dab9fa6d26ff10dd0444efcf96'),
]

# ---------------------------------------------------------------- the claims
# id, source (pack page path or company id), pdf pages (first, last) or '', passage as printed, used where
MEMO = 'pages/new_york/assembly_A06453_summary_actions_memo.html'
A9449 = 'pages/new_york/assembly_A09449_summary_actions_memo.html'
CLAIMS = [
    ('T01', 'targeted_regulation_20241031', '', 'The case for targeted regulation', 'title; cards 1, 2; texts'),
    ('T02', 'targeted_regulation_20241031', '', 'Published Oct 31, 2024', 'date; card 1 mark 1; texts'),
    ('T03', 'targeted_regulation_20241031', '', 'Governments should urgently take action on AI policy in the next eighteen months. The window for proactive risk prevention is closing fast.', 'card 1 crop (eighteen months marked); texts'),
    ('T04', 'targeted_regulation_20241031', '', 'Unfortunately, we are concerned that the federal legislative process will not be fast enough to address risks on the timescale about which we\u2019re concerned. Thus, we believe the right strategy is to push on multiple avenues in parallel, with federal legislation as an ideal first-choice outcome, but state regulation serving as a backstop if necessary.', 'card 3 crop (backstop words marked); texts'),
    ('T05', 'targeted_regulation_20241031', '', 'In the US, this will ideally happen at the federal level, though urgency may demand it is instead developed by individual states.', 'card 3 crop (individual-states words marked); texts'),
    ('T06', 'targeted_regulation_20241031', '', 'Federal regulation could also serve to pre-empt state regulation.', 'NOTES (the sentence after the backstop sentence)'),
    ('T07', 'targeted_regulation_20241031', '', 'Q: Should there be state, federal, or a combination of state and federal regulation in the US?', 'card 3 label (the FAQ question the backstop answer sits under, as printed); NOTES'),
    ('T09', 'targeted_regulation_20241031', '', 'It is critical over the next year that policymakers, the AI industry, safety advocates, civil society, and lawmakers work together to develop an effective regulatory framework that meets the conditions above and is agreeable to a wide range of stakeholders.', 'card 3 crop (the sentence before T05: what its "this" refers to)'),
    ('T08', 'targeted_regulation_20241031', '', 'The importance of getting this right - and soon', 'card 3 label (the heading over the individual-states passage, as printed)'),
    ('M01', MEMO, '', 'MEMORANDUM IN SUPPORT OF LEGISLATION', 'card 2 head crop; texts'),
    ('M02', MEMO, '', 'BILL NUMBER: A6453BREVISED 6/12/25', 'cards 1, 2; texts (June 12, 2025)'),
    ('M03', MEMO, '', 'SPONSOR: Bores', 'cards 1, 2; texts'),
    ('M04', MEMO, '', 'Another leading lab, Anthropic, warned that "the window for proactive risk prevention is closing fast" and that governments must put in place regulation of frontier models by April 2026 at the latest (8). Given New York\'s legislative calendar, that requires urgent action in our 2025 session. Anthropic also said that while they would prefer action at the federal level, they admitted that "the federal legislative process will not be fast enough to address risks on the timescale about which we\'re concerned" and "urgency may demand it is instead developed by individual states (9)."', 'card 1 (its first two sentences re-wrapped, one crop), card 2 (the shared crop, second sentence marked); texts'),
    ('M05', MEMO, '', '(8) https://www.anthropic.com/news/the- case-for-targeted-regulation (9) Ibid', 'card 2 footnote crop'),
    ('M06', MEMO, '', 'In March 2023, more than 1,000 tech leaders signed a letter calling for a "pause for at least 6 months" on training frontier models until inter- national safety standards could be established. The signatories from figures like Rachel Bronson, Steve Wozniak, Andrew Yang, and Elon Musk span the political spectrum and underscore the urgent need for caution (1).', 'NOTES 1; memo_names'),
    ('M07', MEMO, '', 'Developers of this technology continue to sound the alarm. In reviewing the safety of its latest model, OpenAi stated, "Several of our biology evaluations indicate our models are on the cusp of being able to mean- ingfully help novices create known biological threats, which would cross our high-risk threshold. We expect current trends of rapidly increasing capability to continue, and for models to cross this threshold in the near future (7)."', 'NOTES 1; memo_names'),
    ('M08', MEMO, '', 'In December 2024, Apollo Research tested large Ai models by making them believe they would be shut down; models from every lab test- ed (OpenAi, Anthropic, Google, and Meta) tried to make copies of them- selves on new servers and then lied to humans about their actions (3).', 'memo_names'),
    ('M09', MEMO, '', 'In 2023, more than a thousand experts, including the CEOs of Google DeepMind, Anthropic, and OpenAi and many world leading academics signed a letter stating that "mitigat- ing the risk of extinction from Ai should be a global priority alongside other societal-scale risks such as pandemics and nuclear war (10)."', 'memo_names'),
    ('M10', MEMO, '', 'already, 25% of the new code from Google\'s parent company Alphabet is written by Ai (2).', 'memo_names (a clause; the sentence opens "We are only a few years away")'),
    ('M11', MEMO, '', 'China\'s government has employed Meta\'s Ai model for both broad military uses (4) and citizen surveillance (5).', 'memo_names'),
    ('M12', MEMO, '', 'The Interna- tional Al Safety Report, written by over 100 experts from 30 countries (including the US) and led by the "godfather of Ai" Yoshua Bengio, iden- tified several emerging risks', 'memo_names (a cut: the sentence goes on)'),
    ('M13', MEMO, '', 'SAME AS SAME AS S06953-B', 'dates; texts'),
    ('M14', MEMO, '', 'SPONSOR Bores', 'texts (the bill page summary)'),
    ('S01', 'pages/new_york/assembly_S06953_summary_actions_memo.html', '', 'SPONSOR GOUNARDES', 'NOTES 16 (the Senate sponsor of S6953-B, as printed)'),
    ('S02', 'pages/new_york/assembly_S06953_summary_actions_memo.html', '', 'Memo not available', 'NOTES 16'),
    ('A01', MEMO, '', '06/12/2025 PASSED SENATE', 'card 1 mark 2; texts'),
    ('A02', MEMO, '', '06/12/2025 passed assembly', 'card 1 mark 2; texts'),
    ('A03', MEMO, '', '12/09/2025 DELIVERED TO GOVERNOR', 'dates'),
    ('A04', MEMO, '', '12/19/2025 SIGNED CHAP.699', 'card 1 mark 4; texts'),
    ('A05', MEMO, '', '12/19/2025 APPROVAL MEMO.76', 'dates; NOTES 7'),
    ('A06', MEMO, '', '06/12/2025 substituted by s6953b', 'dates'),
    ('N01', A9449, '', 'BILL NUMBER: A9449', 'dates'),
    ('N02', A9449, '', 'SPONSOR: Bores', 'dates; texts'),
    ('N03', A9449, '', 'This chapter makes amendments to clarify Chapter 699 of the laws of 2025.', 'texts; card 1 mark 5'),
    ('N04', A9449, '', '02/25/2026 substituted for a9449', 'dates'),
    ('N05', A9449, '', '03/27/2026 SIGNED CHAP.96', 'card 1 mark 5; texts'),
    ('N06', A9449, '', 'The purpose of this bill is to effectuate an amendment to Chapter 699 of the laws of 2025 (approval memo 76)', 'dates (a cut: the sentence goes on)'),
    ('N07', 'pages/new_york/S8828.pdf', '', '\u00a7 2. Article 44-B of the general business law, as added by a chapter of the laws of 2025 amending the general business law relating to the training and use of artificial intelligence frontier models, as proposed in legislative bills numbers S. 6953-B and A. 6453-B, is REPEALED and a new article 44-B is added to read as follows:', 'texts (repealed and replaced)'),
    ('C01', 'pages/histories/CA-SB53-history.dat', '', '2025-09-29 00:00:00	`Approved by the Governor.`', 'card 1 mark 3; texts'),
    ('C02', 'pages/histories/CA-SB53-history.dat', '', '`Chaptered by Secretary of State.  Chapter 138, Statutes of 2025.`', 'card 1 mark 3; texts'),
    ('C03', 'pages/california/CA-SB53-2025-CHP.xml', '', '(c) The Joint California Policy Working Group on AI Frontier Models has recommended sound principles for policy in artificial intelligence.', 'NOTES 5'),
    ('I01', 'pages/histories/IL-SB315-history.html', '', '5/29/2026 Senate Passed Both Houses', 'dates'),
    ('I02', 'pages/histories/IL-SB315-history.html', '', '7/06/2026 Senate Governor Approved', 'card 1 mark 6; texts'),
    ('I03', 'pages/histories/IL-SB315-history.html', '', 'Public Act . . . . . . . . . 104-0538', 'dates'),
    ('I04', 'pages/illinois/public_act_104-0538.pdf', '', 'Public Act 104-0538', 'dates'),
    ('P01', 'public_benefit_report_2026', (8, 9), 'In 2025 and 2026, we worked with lawmakers to strengthen and pass California\u2019s SB 53, New York\u2019s RAISE Act, and Illinois\u2019s SB 315.', 'card 1 crop 3; texts; CLAIM_280'),
    ('P02', 'public_benefit_report_2026', (9, 9), 'The bills we supported in California, New York, and Illinois are state-level policies.', 'NOTES'),
    ('P03', 'public_benefit_report_2026', (8, 8), 'Supported laws that apply to every frontier developer', 'NOTES (the heading over P01)'),
    ('P04', 'public_benefit_report_2026', (9, 9), 'Congress has not enacted any federal framework for frontier AI, so, despite our advocacy for federal legislation, we are still largely operating on voluntary commitments.', 'NOTES (the sentence under the heading P05)'),
    ('P05', 'public_benefit_report_2026', (9, 9), 'AI safety laws do not yet exist at the federal level', 'long text (A HEADING, not a sentence: semibold, on its own line, no full stop, over P02 and P04 on page 9)'),
    ('B01', 'pages/new_york/assembly_member_page_alex_bores.html', '', 'Assemblymember Alex Bores', 'texts (the sponsor\u2019s given name); NOTES 10'),
    ('B02', 'pages/new_york/assembly_member_page_alex_bores.html', '', 'Assembly District 73', 'NOTES 10'),
    ('L01', 'policy_page', '', 'We publish our own Responsible Scaling Policy and Transparency Hub , and have advocated for laws that require similar transparency, including California\u2019s SB 53, New York\u2019s RAISE Act, Illinois\u2019 SB 315, and the EU Code of Practice .', 'texts'),
    ('R01', 'risk_report_aug2026', (170, 170), 'In recent years we\u2019ve supported key safety legislation including California\u2019s SB 53 Act, while opposing what we felt were premature and overly blunt attempts to implement federal preemption of state AI regulation (where other AI developers were largely supportive or neutral).', 'texts'),
    ('R02', 'risk_report_aug2026', (170, 170), 'In the past six months, we were the first frontier developer to endorse Illinois\u2019s SB 315, signed in July.', 'texts'),
    ('E01', 'policy_on_the_ai_exponential', '', 'Thus, in 2025, Anthropic supported transparency legislation, helping to pass SB 53 in California, RAISE in NY, SB 315 in Illinois (in early 2026), and advocating for a transparency standard at the federal level .', 'texts (one clause; not a crop)'),
]

# dated steps: id, ISO date, what, claim ids that print it
DATES = [
    ('D1', '2024-10-31', 'Anthropic publishes "The case for targeted regulation" (governments should act "in the next eighteen months")', 'T02 T03'),
    ('D2', '2025-06-12', 'The sponsor\'s Memorandum in Support of A6453-B is revised (REVISED 6/12/25); S6953-B passes the Senate and the Assembly that day', 'M02 A01 A02 A06'),
    ('D3', '2025-09-29', 'California SB 53 approved by the Governor; chaptered, Chapter 138, Statutes of 2025', 'C01 C02'),
    ('D4', '2025-12-09', 'S6953-B delivered to the Governor', 'A03'),
    ('D5', '2025-12-19', 'S6953-B (the RAISE Act) signed, Chapter 699; approval memo 76', 'A04 A05'),
    ('D6', '2026-02-25', 'S8828 substituted for A9449 (the chapter amendment)', 'N04'),
    ('D7', '2026-03-27', 'S8828 signed, Chapter 96 (a chapter amendment to Chapter 699)', 'N05 N03'),
    ('D8', '2026-05-29', 'Illinois SB 315 passed both houses', 'I01'),
    ('D9', '2026-07-06', 'Illinois SB 315 approved by the Governor (Public Act 104-0538)', 'I02 I03'),
]

# every company and person the memo names, with the claim that holds the sentence
MEMO_NAMES = [
    ('Rachel Bronson', 'person', 'M06'), ('Steve Wozniak', 'person', 'M06'), ('Andrew Yang', 'person', 'M06'), ('Elon Musk', 'person', 'M06'),
    ('Alphabet ("Google\'s parent company")', 'company', 'M10'), ('Apollo Research', 'organisation', 'M08'),
    ('OpenAi (as printed)', 'company', 'M08 M07 M09'), ('Anthropic', 'company', 'M04 M08 M09'), ('Google', 'company', 'M08'),
    ('Meta', 'company', 'M08 M11'), ('China\'s government', 'government', 'M11'), ('Yoshua Bengio', 'person', 'M12'),
    ('Google DeepMind', 'company', 'M09'), ('Bores (sponsor)', 'person', 'M03'),
]


def source_text(src, pages, sources, cache):
    key = (src, pages)
    if key in cache:
        return cache[key]
    comp = {c[0]: c for c in COMPANY}
    if src in comp:
        p = os.path.join(sources, comp[src][6])
        if comp[src][7] and sha(p) != comp[src][7]:
            raise SystemExit(f'sha256 of {p} differs from the record')
    else:
        p = os.path.join(K, src)
    if p.endswith('.pdf'):
        t = pdf_text(p, *(pages or (None, None)))
    elif p.endswith('.html'):
        t = html_text(p)
    elif p.endswith('.xml'):
        t = norm(html.unescape(re.sub(r'<[^>]+>', ' ', open(p, encoding='utf-8').read())))
    else:
        t = norm(open(p, encoding='utf-8', errors='replace').read())
    cache[key] = (t, sha(p))
    return cache[key]


def whole_months(a, b):
    m = (b.year - a.year) * 12 + (b.month - a.month)
    if b.day < a.day:
        m -= 1
    return m


def add_months(a, n):
    y, m = divmod(a.month - 1 + n, 12)
    y += a.year; m += 1
    import calendar
    return dt.date(y, m, min(a.day, calendar.monthrange(y, m)[1]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--sources', help='folder holding the saved company copies (not part of the entry)')
    ap.add_argument('--gov', help='folder of the co-lane pages: copies the government pages into pages/')
    ap.add_argument('--rendering', help='the shared rendering of the A06453 page (copied to pages/rendering/)')
    a = ap.parse_args()
    # 1. government pages, whole
    idx = []
    for dst, src, addr, when, status, what in GOV:
        d = os.path.join(K, dst)
        os.makedirs(os.path.dirname(d), exist_ok=True)
        if a.gov and src:
            shutil.copyfile(os.path.join(a.gov, src), d)
        if a.rendering and src is None:
            shutil.copyfile(a.rendering, d)
        h = sha(d)
        if dst in GOV_SHA and GOV_SHA[dst] != h:
            raise SystemExit(f'{dst}: sha256 {h} differs from the recorded {GOV_SHA[dst]}')
        idx.append({'path': dst, 'address': addr, 'read_time_utc': when, 'status': status, 'sha256': h,
                    'bytes': os.path.getsize(d), 'what': what})
    write_tsv('pages/INDEX.tsv', ['path', 'address', 'read_time_utc', 'status', 'sha256', 'bytes', 'what'], idx)
    # 2. company record
    comp_rows = []
    for cid, title, pub, addr, date, saved, kept, h in COMPANY:
        if a.sources:
            got = sha(os.path.join(a.sources, kept))
            if h and got != h:
                raise SystemExit(f'{kept}: sha256 differs')
            h = got
        else:
            old = {r['document']: r for r in read_tsv('record/company_documents.tsv')}
            h = h or old[cid]['sha256']
        comp_rows.append({'document': cid, 'title': title, 'published_by': pub, 'address': addr, 'date_as_printed': date,
                          'saved_utc': saved, 'sha256': h, 'kept_outside_the_entry_as': kept,
                          'claims': ', '.join(c[0] for c in CLAIMS if c[1] == cid and '.' not in cid)})
    write_tsv('record/company_documents.tsv', ['document', 'title', 'published_by', 'address', 'date_as_printed', 'saved_utc', 'sha256',
                                               'kept_outside_the_entry_as', 'claims'], comp_rows)
    comp = {r['document']: r for r in comp_rows}
    # 3. claims, each re-found
    cache, rows, misses = {}, [], []
    old = {}
    if not a.sources and os.path.exists(os.path.join(K, 'claims.tsv')):
        old = {r['claim']: r for r in read_tsv('claims.tsv')}
    control = 'The window for proactive risk prevention is closing slowly.'
    for cid, src, pages, passage, used in CLAIMS:
        is_comp = src in comp
        if is_comp and not a.sources:
            r = dict(old[cid]); r['read_here'] = 'not re-read here (company copy not in the entry)'
            rows.append(r); continue
        t, h = source_text(src, pages or None, a.sources, cache)
        found = norm(passage) in t
        if not found:
            misses.append(cid)
        d = comp.get(src)
        rows.append({'claim': cid, 'kind': 'company document' if is_comp else 'government page',
                     'document': d['title'] if d else next(g[5] for g in GOV if g[0] == src),
                     'page': d['address'] if d else next(g[2] for g in GOV if g[0] == src),
                     'date_as_printed': d['date_as_printed'] if d else '',
                     'saved_copy': ('kept outside the entry: ' + d['kept_outside_the_entry_as']) if d else src,
                     'sha256': h, 'pdf_page': (f'{pages[0]}' if pages[0] == pages[1] else f'{pages[0]}-{pages[1]}') if pages else '',
                     'quoted_passage': passage, 'used_in': used, 'read_here': 'yes, found word for word' if found else 'NOT FOUND'})
    # the control: a changed sentence is not found
    t, _ = source_text('targeted_regulation_20241031', None, a.sources, cache) if a.sources else (open(os.path.join(K, MEMO)).read(), '')
    if norm(control) in t:
        raise SystemExit('control failed: a changed sentence was found')
    if misses:
        raise SystemExit('NOT FOUND on the saved page: ' + ', '.join(misses))
    write_tsv('claims.tsv', ['claim', 'kind', 'document', 'page', 'date_as_printed', 'saved_copy', 'sha256', 'pdf_page', 'quoted_passage',
                             'used_in', 'read_here'], rows)
    by = {r['claim']: r for r in rows}
    # 4. dates
    drows = []
    for did, iso, what, cl in DATES:
        drows.append({'step': did, 'date': iso, 'what': what, 'claims': cl,
                      'pages': ' ; '.join(sorted({by[c]['saved_copy'] for c in cl.split()})),
                      'as_printed': ' | '.join(by[c]['quoted_passage'] for c in cl.split())})
    write_tsv('tables/dates.tsv', ['step', 'date', 'what', 'claims', 'pages', 'as_printed'], drows)
    # 5. memo names (each name re-found in its sentence)
    nrows = []
    for name, kind, cl in MEMO_NAMES:
        base = re.sub(r' \(.*\)$', '', name).replace('OpenAi', 'OpenAi')
        for c in cl.split():
            if base.split(' (')[0] not in by[c]['quoted_passage'] and not base.startswith('Alphabet') and not base.startswith('Bores'):
                raise SystemExit(f'memo_names: {name} not in {c}')
        nrows.append({'name_as_printed': name, 'kind': kind, 'claims': cl,
                      'sentence': ' || '.join(by[c]['quoted_passage'] for c in cl.split())})
    # the memo's sentences (its text from MEMORANDUM IN SUPPORT to the footnotes), and how many name each company or person
    raw = open(os.path.join(K, MEMO), encoding='utf-8', errors='replace').read()
    raw = raw[raw.find("id='jump_to_Memo'"):]
    mtxt = html.unescape(re.sub(r'<[^>]+>', '', re.sub(r'(?i)<br\s*/?>', '\n', re.sub(r'(?is)<style\b.*?</style>', '', raw)))).replace('\xa0', ' ')
    just = norm(mtxt[mtxt.find('JUSTIFICATION'):mtxt.find('PRIOR LEGISLATIVE HISTORY')])
    sents = re.split(r'(?<=[.!?])["\u201d)]*\s+(?=[A-Z0-9"])', just)
    for r in nrows:
        key = re.sub(r' \(.*\)$', '', r['name_as_printed'])
        key = {'Alphabet': 'Alphabet', 'Bores': None}.get(key, key)
        r['sentences_of_the_justification_naming_it'] = '' if key is None else str(sum(key in x for x in sents))
    write_tsv('tables/memo_names.tsv', ['name_as_printed', 'kind', 'claims', 'sentences_of_the_justification_naming_it', 'sentence'], nrows)
    # the memo's footnotes, as printed, and the host of each
    foot = mtxt[mtxt.find('\n(1) http'):]
    foot = foot[:foot.find('Go to top')] if 'Go to top' in foot else foot
    notes = re.findall(r'\((\d+)\)\s*(.*?)(?=\n\(\d+\)|\Z)', foot.strip() + '\n', re.S)
    frows, prev = [], None
    for n, t in notes:
        printed = norm(t)
        m = re.match(r'https?://\s*([^/\s]+)', printed)
        host = m.group(1).lower().removeprefix('www.') if m else (prev if printed == 'Ibid' else '')
        frows.append({'note': n, 'as_printed': printed, 'host': host, 'ibid': 'yes' if printed == 'Ibid' else ''})
        prev = host
    if [f['note'] for f in frows] != [str(k) for k in range(1, len(frows) + 1)] or not frows:
        raise SystemExit('footnotes: not read in order')
    write_tsv('tables/memo_footnotes.tsv', ['note', 'as_printed', 'host', 'ibid'], frows)
    # 6. counts, by script, with their rules
    D = {d[0]: dt.date.fromisoformat(d[1]) for d in DATES}
    end18 = add_months(D['D1'], 18)
    laws = [('California SB 53', D['D3']), ('New York RAISE Act (Chapter 699, amended by Chapter 96)', D['D5']),
            ('Illinois SB 315', D['D9'])]
    signed_texts = [D['D3'], D['D5'], D['D7'], D['D9']]
    counts = [
        ('state_laws_signed', str(len(laws)), 'state laws',
         'the three laws Anthropic\'s 2026 Public Benefit Report names (P01), each counted once at its first signing; New York\'s law stands in two signed texts (Chapter 699 of 2025 and its chapter amendment, Chapter 96 of 2026) and counts as one law'),
        ('months_page_to_last_signing', str(next(n for n in range(1, 60) if add_months(D['D1'], n) >= max(d for _, d in laws))), 'calendar months',
         'the count of calendar months from Oct. 31, 2024 (Anthropic\'s page) that holds all three signings: Oct. 31, 2024 plus 20 months is June 30, 2026, before Illinois\' approval of July 6, 2026; plus 21 months is July 31, 2026, after it'),
        ('whole_months_elapsed_page_to_last_signing', str(whole_months(D['D1'], max(d for _, d in laws))), 'whole months',
         'whole months elapsed from Oct. 31, 2024 to July 6, 2026 (a month counts once its day of the month is reached): kept beside the count above, not drawn'),
        ('months_page_to_memo', str(whole_months(D['D1'], D['D2'])), 'whole months', 'whole months elapsed from Oct. 31, 2024 to June 12, 2025, the same rule'),
        ('eighteen_months_end', end18.isoformat(), 'date', 'Oct. 31, 2024 plus eighteen months (the end of the shaded span on card 1; the memo prints "April 2026")'),
        ('laws_signed_inside_eighteen_months', str(sum(d <= end18 for _, d in laws)), 'state laws', 'first signings on or before the end of the eighteen months'),
        ('signed_texts_inside_eighteen_months', str(sum(d <= end18 for d in signed_texts)), 'signed texts',
         'signed texts on or before the end of the eighteen months: SB 53, Chapter 699, Chapter 96 (Illinois is after)'),
        ('months_after_eighteen_to_illinois', str(whole_months(end18, D['D9'])), 'whole months', 'whole months elapsed from the end of the eighteen months to July 6, 2026'),
        ('rendering_window_css_px', '360', 'CSS pixels', 'not a count of the record: the width of the browser window in which Anthropic\'s saved page was rendered for the crops of cards 1 and 3 (tools/make_company_crops.py WINDOW)'),
        ('memo_footnotes_to_anthropic_page', '2', 'footnotes', 'footnotes (8) and (9) of the memo: (8) the address of Anthropic\'s page, (9) "Ibid"'),
        ('memo_names_anthropic', str(sum('Anthropic' in by[c]['quoted_passage'] for c in ('M04', 'M08', 'M09'))), 'paragraphs',
         'paragraphs of the memo\'s justification that print the word Anthropic (M04, M08, M09), found by script'),
    ]
    hosts = {}
    for f in frows:
        hosts.setdefault(f['host'], []).append(f['note'])
    counts += [
        ('memo_footnotes', str(len(frows)), 'footnotes', 'the numbered notes at the foot of the memo, (1) to the last, read from the saved page (tables/memo_footnotes.tsv)'),
        ('memo_footnote_hosts', str(len(hosts)), 'hosts', 'distinct hosts of the memo\'s footnotes ("Ibid" counted with the note before it; www. dropped)'),
        ('memo_footnotes_most_cited_host', max(hosts, key=lambda h: len(hosts[h])) + ' ' + str(max(len(v) for v in hosts.values())), 'host and footnotes',
         'the host cited by the most footnotes, and how many; every other host is cited once: ' + ', '.join(f'{h} {len(v)}' for h, v in hosts.items())),
    ]
    # the memo's whole text: Anthropic printed how often (a check on the paragraph count)
    memo_text = html_text(os.path.join(K, MEMO))
    memo_part = memo_text[memo_text.find('MEMORANDUM IN SUPPORT'):]
    counts.append(('word_anthropic_in_memo', str(len(re.findall(r'Anthropic', memo_part))), 'occurrences',
                   'the word "Anthropic" in the memo\'s text (from MEMORANDUM IN SUPPORT to the footnotes), counted by script; footnote (8) prints the address in lower case'))
    write_tsv('counts.tsv', ['count', 'value', 'unit', 'rule'], [dict(zip(['count', 'value', 'unit', 'rule'], c)) for c in counts])
    print(f'claims: {len(rows)} (company copies {"re-read" if a.sources else "not re-read"}); dates {len(drows)}; names {len(nrows)}; counts {len(counts)}')


if __name__ == '__main__':
    main()
