#!/usr/bin/env python3
"""make_claims.py: writes claims.tsv, dates.tsv and searches.tsv of this entry. Every quoted passage is found again BY SCRIPT
in its official file (PDF: the words of pdftotext -bbox-layout, margin line numbers left out; HTML and XML: the text with tags
removed), letters and digits compared; a miss stops the script. The company line (Q-A1) is checked only when --sources gives
the saved copy kept outside the entry.
  python3 -I -B tools/make_claims.py [--sources <folder>]"""
import argparse, csv, hashlib, html, json, os, re, sys
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(H, 'build'))
import card_tools as ct  # noqa: E402

S25, S26 = 'pages/new_york/S6953B.pdf', 'pages/new_york/S8828.pdf'
M26, M25 = 'pages/new_york_assembly/a9449_summary_actions_memo.html', 'pages/new_york_assembly/a6453_summary_actions_memo.html'
H25, H26 = 'pages/histories/NY-S6953B-history.html', 'pages/histories/NY-S8828-history.html'
CA = 'pages/california/CA-SB53-2025-CHP.xml'
# claim, what, passage (as printed), file, used in
CLAIMS = [
    ('G01', 'S6953-B § 1421.2 (2025 article): the bar on deploying (page 4, lines 34-35)',
     'A large developer shall not deploy a frontier model if doing so would create an unreasonable risk of critical harm.', S25, 'card 1 crop; long text (quoted whole); short text, release claim A and first line 2 (paraphrase)'),
    ('G02', 'S6953-B § 1422.1(a) (2025 article): the civil penalty (page 5, lines 4-7)',
     'For a violation of section fourteen hundred twenty-one of this article, a civil penalty in an amount not exceeding ten million dollars for a first violation and in an amount not exceeding thirty million dollars for any subsequent violation.', S25,
     'card 2 crop (a); texts: "thirty million dollars"'),
    ('G03', 'S8828 § 1427.1 (2026 article): the civil penalty (page 8, lines 7-10; the sentence runs on to line 16)',
     'The attorney general may bring a civil action to recover a civil penalty in an amount not to exceed one million dollars for a first violation and in an amount not to exceed three million dollars per subsequent violation', S26,
     'card 2 crop (a); texts: "three million"'),
    ('G04', 'S6953-B § 1420.9 (2025 article): who is covered (page 3, lines 4-6)',
     '"Large developer" means a person that has trained at least one frontier model and has spent over one hundred million dollars in compute costs in aggregate in training frontier models.', S25,
     'card 2 crop (b); long text (paraphrase: "spent over one hundred million dollars in compute costs")'),
    ('G05', 'S8828 § 1420.10 (2026 article): who is covered (page 3, lines 53-55)',
     '"Large frontier developer" means a frontier developer that together with its affiliates collectively had annual gross revenues in excess of five hundred million dollars in the preceding calendar year.', S26,
     'card 2 crop (b); NOTES'),
    ('G06', 'S6953-B § 1420.7 (2025 article): "critical harm" (page 2, lines 35-37; the definition runs on)',
     '"Critical harm" means the death or serious injury of one hundred or more people or at least one billion dollars of damages to rights in money or property', S25, 'card 3 crop (c); NOTES'),
    ('G07', 'S8828 § 1420.3(a) (2026 article): "catastrophic risk" (page 2, lines 48-52; the definition runs on)',
     '"Catastrophic risk" means a foreseeable and material risk that a frontier developer\'s development, storage, use, or deployment of a frontier model will materially contribute to the death of, or serious injury to, more than fifty people or more than one billion dollars in damage to, or loss of, property arising from a single incident', S26,
     'card 3 crop (c); NOTES'),
    ('G08', 'S8828 § 1428.1 (2026 article): no developing, deploying or operating without a disclosure statement (page 8, lines 24-28)',
     'Except as otherwise provided in this section, no large frontier developer may develop, deploy, or operate a frontier model, in whole or in part in New York state, without having a current disclosure statement filed with the office and paying the required share.', S26,
     'card 3 crop; long text (paraphrase: "a disclosure statement filed with that office")'),
    ('G09', 'S8828 bill section 2: the repeal and the new article (page 2, lines 22-26)',
     'Article 44-B of the general business law, as added by a chapter of the laws of 2025 amending the general business law relating to the training and use of artificial intelligence frontier models, as proposed in legislative bills numbers S. 6953-B and A. 6453-B, is REPEALED and a new article 44-B is added to read as follows:', S26,
     'texts: "repealed that article and added a new one"'),
    ('G10', 'S8828 § 1420.16 (2026 article): the office (page 4, lines 11-13)',
     '"Office" means an office within the department of financial services, which shall report to the superintendent of financial services and is tasked with implementation of this article.', S26,
     'card 3 foot; long text ("an office in the Department of Financial Services")'),
    ('G11', 'S8828 § 1428.4 (2026 article): the assessment (page 8, line 55, to page 9, line 2)',
     'Large frontier developers shall be assessed in pro rata shares by the department to defray the operating expenses, including all direct and indirect costs, of administering the obligations imposed by this article.', S26,
     'card 3 count; long text ("a share of its costs for each large developer")'),
    ('G12', 'Assembly memorandum in support of A9449 (same as S8828): PURPOSE',
     'The purpose of this bill is to effectuate an amendment to Chapter 699 of the laws of 2025 (approval memo 76) relating to implementing a frontier AI framework that establishes safety protocols and discloses potential risks to the State.', M26,
     'card 4 crop; long text ("an amendment to the chapter of 2025"; "approval memo 76")'),
    ('G13', 'Assembly memorandum in support of A9449: JUSTIFICATION',
     'This chapter makes amendments to clarify Chapter 699 of the laws of 2025.', M26, 'card 4 crop; long text ("calls the change an amendment"); NOTES'),
    ('G14', 'Assembly memorandum in support of A9449: PRIOR LEGISLATIVE HISTORY (as printed, with its typo)',
     "This bill is'a chapter amendment to Chapter 699 of the laws of 2025.", M26, 'card 1 foot ("a chapter amendment to the 2025 act"); texts: "a chapter amendment"'),
    ('G15', 'Assembly page, actions of S6953-B: signed, chapter 699',
     '12/19/2025 SIGNED CHAP.699', H25, 'texts and cards: "December 2025", "Dec. 19, 2025"'),
    ('G16', 'Assembly page, actions of S6953-B: the approval memo, the same day',
     '12/19/2025 APPROVAL MEMO.76', H25, 'long text: "approval memo 76", "listed on the day the first article was signed"'),
    ('G17', 'Assembly page, actions of S8828: signed, chapter 96',
     '03/27/2026 SIGNED CHAP.96', H26, 'texts and cards: "March 27, 2026"; "three months later"'),
    ('G18', 'California SB 53 as chaptered, the official XML: approved',
     '<caml:ActionText>APPROVED</caml:ActionText><caml:ActionDate>2025-09-29</caml:ActionDate>', CA, 'card 1 ("the law approved Sept. 29, 2025")'),
    ('G19', 'S8828 § 1422.2(a) (2026 article): summaries of internal-use assessments every three months (page 5, lines 51-53; the sentence runs on)',
     'A large frontier developer shall transmit to the office a summary of any assessment of catastrophic risk resulting from internal use of its frontier models every three months', S26, 'NOTES'),
    ('G20', 'S8828 § 1422.3(b) (2026 article): the 24-hour disclosure (page 6, lines 15-18; the sentence runs on)',
     'If a frontier developer discovers that a critical safety incident poses an imminent risk of death or serious physical injury, the frontier developer shall disclose that incident within twenty-four hours to an authority', S26, 'NOTES'),
    ('G21', 'S8828 § 1421.4(a) (2026 article): no false statement about catastrophic risk (page 5, lines 23-25)',
     'A frontier developer shall not make a materially false or misleading statement about catastrophic risk from its frontier models or its management of catastrophic risk.', S26, 'NOTES'),
    ('G22', 'S8828 § 1428.5(a) (2026 article): the per-day penalty (page 9, lines 10-12)',
     'a civil penalty of one thousand dollars for each day the entity fails to file a disclosure as required by this section or fails to correct false information', S26, 'NOTES; card 3 count ("other items" of section 1428)'),
]
TR = 'pages/new_york_assembly/asm_transcript_2026-03-11.pdf'
# round 2: the sponsor's own words on the Assembly floor (and one other member's), the transcript of March 11, 2026; each found
# again in the PDF's text layer with the page breaks joined (card_tools.find_joined), its printed pages read from the page foot
FLOOR_CLAIMS = [
    ('F01', 'Assembly transcript, March 11, 2026, MR. BORES (the sponsor), page 11',
     'This bill represents the chapter amendments to the RAISE Act as passed by the Legislature last year and has been negotiated with the Governor and the Senate.',
     'card 2 crop (B); long text ("negotiated with the Governor and the Senate"); NOTES'),
    ('F02', 'Assembly transcript, March 11, 2026, MR. BORES, pages 11 to 12',
     "It keeps the intent of the original legislation while making amendments and restructuring it such that it is more consistent with California's SB 53 and establishes a nationwide standard for how we will regulate Frontier AI, while still maintaining seven or eight places where it goes beyond California's rules and provides real, new protections for New Yorkers.",
     'card 2 crop (B); long text ("more consistent with California\'s SB 53", "a nationwide standard"); NOTES point 1'),
    ('F03', 'Assembly transcript, March 11, 2026, MR. BORES, page 12',
     "I'd say more is similar than it looks like because it was restructured and things were moved around.", 'NOTES point 1'),
    ('F04', 'Assembly transcript, March 11, 2026, MR. BORES, page 13',
     "There's now no requirement to not release dangerous models.", 'card 2 headline and crop (A); long and medium texts; CLAIM_280; release claim B; first line 2'),
    ('F05', 'Assembly transcript, March 11, 2026, MR. BORES, page 13',
     'That -- that bit of potential liability was removed.', 'card 2 crop (A); NOTES point 3'),
    ('F06', 'Assembly transcript, March 11, 2026, MR. BORES, page 13',
     'Our definition of catastrophic risk went from potentially causing 100 deaths to 50 deaths.', 'card 2 crop (A); NOTES'),
    ('F07', 'Assembly transcript, March 11, 2026, MR. GANDOLFO (another member), page 16',
     'We are satisfied with some of the changes made to address concerns brought by some of my colleagues and some in the industry.', 'NOTES point 6'),
    ('F09', 'Assembly transcript, March 11, 2026, page 11: the line above crop (B), as its label gives it',
     'MR. BORES: Thank you, Madam Speaker.', 'card 2 label of crop (B)'),
    ('F08', 'Assembly transcript, March 11, 2026, the Clerk, page 11: the bill and its sponsors as read',
     'THE CLERK: Senate No. S08828, Rules Report No. 85, Gounardes, (Bores -- A09449).', 'card 2 label (the sponsor of the bill)'),
]
GOV_EXTRA = [
    ('G23', 'Assembly page for A9449: the memorandum in support names its sponsor', 'SPONSOR: Bores', M26, 'card 2 label'),
    ('G24', 'Assembly page, actions of S6953-B: the Senate passed the 2025 bill', '06/12/2025 PASSED SENATE', H25, 'long text ("New York\'s Legislature passed")'),
    ('G25', 'Assembly page, actions of S6953-B: the Assembly passed the 2025 bill', '06/12/2025 passed assembly', H25, 'long text ("New York\'s Legislature passed")'),
]
# for NOTES only: government pages kept outside the entry (sources_kept_outside_the_entry/pages/r373_floor/), checked with --sources
OUTSIDE = [
    ('N01', "Assembly member's newsletter (nyassembly.gov member files, May 21, 2026), page 2", 'Big tech spent tens of millions of dollars trying to stop this bill.',
     'r373_floor/bores_legislative_updates.pdf', 'https://nyassembly.gov/write/upload/member_files/073/pdfs/20260521_0118314.pdf', False, 'NOTES point 2'),
    ('N02', 'New York Senate transcript of Jan. 28, 2026, page 322 as printed: the vote on Calendar 94 (Senate Print 8828)',
     'In relation to Calendar 94, voting in the negative: Senator Walczyk. Ayes, 58. Nays, 1.',
     'r373_floor/senate_transcript_2026-01-28T1600.pdf', 'https://legislation.nysenate.gov/pdf/transcripts/2026-01-28T16:00:00', True, 'NOTES point 4'),
    ('N03', 'Assembly page of S08828, floor votes', 'DATE: 03/11/2026 Assembly Vote YEA/NAY: 140/2',
     'r373_floor/asm_s08828_votes_transcript.html', 'https://nyassembly.gov/leg/?default_fld=&leg_video=&bn=S08828&term=2025&Summary=Y&Actions=Y&Committee%26nbspVotes=Y&Floor%26nbspVotes=Y&Chamber%26nbspVideo%2FTranscript=Y', False, 'NOTES point 4'),
]


def foot(pdf, pdf_page):
    ws = ct.words_of(pdf)[pdf_page - 1][2]
    low = max(w[1] for w in ws)
    f = [w for w in ws if abs(w[1] - low) < 2]
    assert len(f) == 1 and f[0][4].isdigit(), (pdf, pdf_page)
    return f[0][4]


LOBBY = [('L01', '788490', 'Executive Chamber', 'card 0 row (round 3); long text ("Anthropic\'s own lobbying report ... names that amendment bill and one party lobbied: the Governor"); first line 3'),
         ('L02', '792371', 'NYS Assembly', 'NOTES only (round 3: on no card, in no text)'),
         ('L03', '792358', 'NYS Assembly', 'NOTES only (round 3: on no card, in no text)'),
         ('L04', '791882', 'NYS Assembly', 'NOTES only (round 3: on no card, in no text)'),
         ('L05', '792371', 'Executive Chamber', 'NOTES only (round 3: on no card, in no text)')]
COMPANY = [('Q-A1', 'Anthropic, "Anthropic is endorsing SB 53" (web page; the page prints "Published Sep 8, 2025")',
            'Anthropic is endorsing SB 53, the California bill that governs powerful AI systems built by frontier AI developers like Anthropic.',
            'https://www.anthropic.com/news/anthropic-is-endorsing-sb-53', 'long text ("the bill Anthropic endorsed"); card 0 foot', 'endorsing_sb53'),
           # round 3 (task FIX E3): Anthropic's own words. (A) its 2026 Public Benefit Report, PDF pages 8 to 9, the sentence as printed
           # (its own curly apostrophes); (D) its page of Dec. 18, 2026, the whole sentence that holds the words the long text gives
           ('Q-A2', 'Anthropic, 2026 Public Benefit Report, PDF pages 8 to 9 (the sentence opens at the foot of page 8 and ends on page 9; page numbers printed at each foot)',
            'In 2025 and 2026, we worked with lawmakers to strengthen and pass California\u2019s SB 53, New York\u2019s RAISE Act, and Illinois\u2019s SB 315.',
            'https://assets.claude.com/a9ceec76a54d28d27affffcdab6faf7c142cd587.pdf',
            'card 0 headline and crop; long text (quoted whole), medium text ("worked with lawmakers to strengthen and pass"); CLAIM_280; release claim B; first lines 1 and 3', 'public_benefit_report_2026'),
           ('Q-D1', 'Anthropic, "Expanding our safeguards on AI research" (web page; the page prints "Published Dec 18, 2026"); the sentence before it: "These steps are voluntary."',
            'We would prefer them not to be: we support laws that would apply to every frontier developer, including us, with waiting periods of perhaps 60\u201390 days and government power to block training runs or model releases.',
            'https://www.anthropic.com/news/expanding-safeguards-ai-research',
            'long text (paraphrase: "this month Anthropic said it supports a government power to block model releases"); NOTES', 'expanding_safeguards_dec18')]
REPORT_PLANTED = 'In 2025 and 2026, we worked with lawmakers to weaken and pass California\u2019s SB 53, New York\u2019s RAISE Act, and Illinois\u2019s SB 315.'


def report_stream(pdf):
    """Round 3: letters and digits of Anthropic's report, page after page, each page's foot line (its page number and section
    name, the lowest printed line) left out, so a sentence that runs from one page to the next is found whole."""
    out = []
    for pw, ph, ws in ct.words_of(pdf):
        if not ws:
            continue
        low = max(w[1] for w in ws)
        out += [lo(w[4]) for w in ws if not (abs(w[1] - low) < 2 and low > 0.9 * ph)]
    return ''.join(out)
DATES = [('2025-09-08', 'Anthropic page "Anthropic is endorsing SB 53" (a posting date)', 'Published Sep 8, 2025', 'company document: record/company_documents.tsv endorsing_sb53 (not in this entry)'),
         ('2025-09-29', 'California SB 53 approved and chaptered', 'APPROVED 2025-09-29; CHAPTERED 2025-09-29', CA),
         ('2025-12-19', 'S6953-B signed (chapter 699 of 2025); approval memo 76 listed the same day', '12/19/2025 SIGNED CHAP.699 ; 12/19/2025 APPROVAL MEMO.76', H25),
         ('2026-03-27', 'S8828 signed (chapter 96 of 2026)', '03/27/2026 SIGNED CHAP.96', H26)]
# negatives: term, the print it is absent from, its control (the other print, where the same search finds it); a planted term
SEARCHES = [('shall not deploy', 'S8828'), ('injunctive', 'S8828'), ('declaratory', 'S8828'), ('compute cost', 'S8828'),
            ('one hundred million dollars', 'S8828'), ('thirty million dollars', 'S8828'), ('ten million dollars', 'S8828'),
            ('safety and security protocol', 'S8828'), ('division of homeland security and emergency services', 'S8828'),
            ('three million dollars', 'S6953-B'), ('five hundred million dollars', 'S6953-B'), ('disclosure statement', 'S6953-B'),
            ('department of financial services', 'S6953-B'), ('one thousand dollars', 'S6953-B'), ('twenty-four hours', 'S6953-B'),
            ('ZZQ planted control 9471', 'both')]


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def lo(s):
    return re.sub(r'[^a-z0-9]', '', s.lower().replace('\u2019', "'"))


_cache = {}


def find(path, passage):
    """(found, pdf_page). PDFs: card_tools.find on the bbox words (margin numbers left out); other files: tags removed."""
    if path.endswith('.pdf'):
        if path not in _cache:
            _cache[path] = ct.words_of(path)
        h = ct.find(_cache[path], passage)
        if h is None and lo(passage) in stream(path):  # a passage that runs over a page break
            return True, 'runs over a page break'
        return (h is not None), (h[0] + 1 if h else '')
    if path not in _cache:
        raw = open(path, encoding='utf-8', errors='replace').read()
        _cache[path] = (lo(html.unescape(re.sub(r'<[^>]+>', ' ', raw))), lo(raw))
    plain, raw = _cache[path]
    return (lo(passage) in plain or lo(passage) in raw), ''


def stream(pdf):
    """letters and digits of the print's numbered lines, margin numbers and page headers left out"""
    # the page header (S. 8828 and the page number, top of each page after the first) and the margin numbers are left out
    return ''.join(lo(w[4]) for pw, ph, ws in ct.words_of(pdf) for w in ws if not (w[4].isdigit() and w[2] < 80) and w[1] > 45)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--sources')
    a = ap.parse_args()
    os.chdir(H)
    rows = []
    for cid, what, q, f, used in CLAIMS:
        ok, pg = find(f, q)
        if not ok:
            raise SystemExit('claim not found on its page: ' + cid)
        rows.append((cid, what, q, f, sha(f), pg, 'read on the official file in this entry; found again by script', used))
    for cid, what, q, f, used in GOV_EXTRA:
        ok, pg = find(f, q)
        if not ok:
            raise SystemExit('claim not found on its page: ' + cid)
        rows.append((cid, what, q, f, sha(f), pg, 'read on the official file in this entry; found again by script', used))
    for cid, what, q, used in FLOOR_CLAIMS:
        ok, p0, p1 = ct.find_joined(TR, q, True)
        if not ok:
            raise SystemExit('floor sentence not found in the transcript: ' + cid)
        pp = foot(TR, p0) if p0 == p1 else foot(TR, p0) + ' to ' + foot(TR, p1)
        assert ('page ' + pp.replace(' to ', ' to ') in what) or ('pages ' + pp in what), (cid, pp, what)
        rows.append((cid, what, q, TR, sha(TR), f'printed {pp} (PDF {p0}' + (f' to {p1})' if p1 != p0 else ')'),
                     'read on the rendered page and found again by script in the PDF text layer, page breaks joined', used))
    if ct.find_joined(TR, "There's now no requirement to release safe models.", True)[0]:
        raise SystemExit('planted floor sentence found: the search is broken')
    for cid, what, q, f, addr, by_lines, used in OUTSIDE:
        how = 'read on the saved government page kept outside the entry (sources_kept_outside_the_entry/pages/' + f + '); not checked here'
        shv = ''  # the sha256 of the saved copy is written when it is checked (--sources)
        if a.sources:
            p = os.path.join(a.sources, 'pages', f)
            ok = ct.find_joined(p, q, by_lines)[0] if p.endswith('.pdf') else find(p, q)[0]
            if not ok:
                raise SystemExit('NOTES claim not found on its saved page: ' + cid)
            how = how.replace('; not checked here', '; found again by script')
            shv = sha(p)
        rows.append((cid, what, q, addr, shv, '', how, used))
    # round 2 (READ_THIS_2): the State's lobbying rows, each claim one whole row of the saved answer as the State printed it
    LJ = 'pages/new_york_state_lobbying/state_t9kf_2026_bills.json'
    lrows = json.load(open(LJ, encoding='utf-8'))
    for cid, fid, body, used in LOBBY:
        r = [x for x in lrows if x['form_submission_id'] == fid and x['focus_identifying_number'] == 'A9449' and x['government_body'] == body]
        assert r, cid
        q = json.dumps(r[0], ensure_ascii=False)
        if not find(LJ, q)[0] or find(LJ, q.replace(r[0]['contractual_client_name'], 'Planted Client Holdings LLC'))[0]:
            raise SystemExit('lobbying row not found again, or its planted twin found: ' + cid)
        rows.append((cid, f"New York State lobbying row (data.ny.gov t9kf-dqbc), form {fid}, {r[0]['contractual_client_name']}, Jan/Feb 2026, A9449",
                     q, LJ, sha(LJ), '', "read in the State's saved answer; found again by script (a planted client name is not found)", used))
    docs = {r['document']: r for r in ct.tsv(os.path.join(H, 'record', 'company_documents.tsv'))}
    for cid, what, q, addr, used, doc in COMPANY:
        d = docs[doc]
        how = 'read on the saved copy kept outside the entry (sha256 beside); not checked here'
        if a.sources:
            p = os.path.join(a.sources, d['kept_outside_the_entry_as'])
            ok = (lo(q) in report_stream(p) and lo(REPORT_PLANTED) not in report_stream(p)) if p.endswith('.pdf') else find(p, q)[0]
            if sha(p) != d['sha256'] or not ok:
                raise SystemExit('company claim not found on its saved copy (or its planted twin found): ' + cid)
            how = 'read on the saved copy kept outside the entry (sha256 beside); found again by script'
        rows.append((cid, what, q, addr, d['sha256'], '', how, used))
    with open(os.path.join(H, 'claims.tsv'), 'w', encoding='utf-8') as f:
        f.write('claim\twhat\tquoted_passage\tpage\tsha256\tpdf_page\thow_read\tused_in\n')
        for r in rows:
            f.write('\t'.join(str(x) for x in r) + '\n')
    with open(os.path.join(H, 'dates.tsv'), 'w', encoding='utf-8') as f:
        f.write('date_iso\twhat\tline_as_printed\tpage_in_this_entry\n')
        for r in DATES:
            f.write('\t'.join(r) + '\n')
    s25, s26 = stream(S25), stream(S26)
    with open(os.path.join(H, 'searches.tsv'), 'w', encoding='utf-8') as f:
        f.write('term\tabsent_from\thits_S6953-B\thits_S8828\tcontrol\tverdict\n')
        for t, where in SEARCHES:
            h25, h26 = s25.count(lo(t)), s26.count(lo(t))
            if where == 'both':
                ok = h25 == 0 and h26 == 0
                ctl = 'planted term: must find nothing in either print'
            else:
                absent, other = (h26, h25) if where == 'S8828' else (h25, h26)
                ok = absent == 0 and other > 0
                ctl = 'the same search finds it %d time(s) in the other print' % other
            if not ok:
                raise SystemExit('search does not hold: ' + t)
            f.write(f'{t}\t{where}\t{h25}\t{h26}\t{ctl}\tholds\n')
    print('claims', len(rows), 'dates', len(DATES), 'searches', len(SEARCHES))


main()
