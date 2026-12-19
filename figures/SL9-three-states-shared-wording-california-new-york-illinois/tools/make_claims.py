#!/usr/bin/env python3
"""make_claims.py: claims.tsv, dates.tsv, tables/numbers_side_by_side.tsv and pages/INDEX.tsv, each passage found again by
script in the saved official file it names (pdftotext text layer for a PDF; tags stripped for a page).
  python3 -I -B tools/make_claims.py --scratch <folder> [--sources <folder kept outside the entry>]
A company page is not in the entry: its sentence is checked only when --sources is given ("not checked here" otherwise)."""
import argparse, hashlib, html, os, re, subprocess
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def flat(s):
    s = s.replace('\u2019', "'").replace('\u2018', "'").replace('\u201c', '"').replace('\u201d', '"').replace('\u00a7', '§')
    return re.sub(r'\s+', ' ', s)


_cache = {}


def text_of(path, scratch):
    if path not in _cache:
        if path.endswith('.pdf'):
            out = os.path.join(scratch, os.path.basename(path) + '.claims.txt')
            subprocess.run(['pdftotext', '-layout', path, out], check=True)
            t = open(out, encoding='utf-8').read()
            if 'S8828' in os.path.basename(path):  # the Senate print's margin line numbers and page headers are not words of the text
                t = re.sub(r'(?m)^ {0,3}\d{1,2} {2,}', ' ', t)
                t = re.sub(r'(?m)^\s*S\. 8828\s+\d+\s*$', ' ', t)
        else:
            t = open(path, encoding='utf-8', errors='replace').read()
            t = html.unescape(re.sub(r'<[^>]+>', ' ', t))
        _cache[path] = flat(t)
    return _cache[path]


PBR_PAGES = (8, 9)   # round 3: the report's sentence opens at the foot of PDF page 8 and runs on at the head of page 9
PBR_CONTROL = "In 2025 and 2026, we worked with lawmakers to strengthen and pass California's SB 53, New York's RAISE Act, and Massachusetts's SB 315."


def pbr_text(path, scratch):
    """The text layer of the report's PDF pages 8 and 9 only, the foot line of page 8 ("8   Our assessment") left out, so a
    sentence that runs across the page break reads whole."""
    key = (path, PBR_PAGES)
    if key not in _cache:
        out = os.path.join(scratch, 'pbr_pages_8_9.claims.txt')
        subprocess.run(['pdftotext', '-layout', '-f', str(PBR_PAGES[0]), '-l', str(PBR_PAGES[1]), path, out], check=True)
        t = open(out, encoding='utf-8').read().replace('\f', '\n')
        t = re.sub(r'(?m)^\s*\d{1,2}\s+Our assessment\s*$', ' ', t)
        _cache[key] = flat(t)
    return _cache[key]


def found(path, passage, scratch):
    if path.endswith('public_benefit_report_2026.pdf'):
        return flat(passage) in pbr_text(path, scratch)
    t = text_of(path, scratch)
    p = flat(passage)
    if p in t:
        return True
    # a line-end hyphen of the print ("arti- cle") is read joined
    return p in re.sub(r'(?<=[a-z])- (?=[a-z])', '', t)


TR = 'pages/transcripts/'
COMPANY = {  # company documents kept outside the entry: address and sha256 of the saved copy (record/company_documents.tsv)
    'endorsing_sb53_20250908/body.html': ('https://www.anthropic.com/news/anthropic-is-endorsing-sb-53',
                                          'ad3aeca3d54ce02a0f0d710bf995f67cc3184130574aec210d4bc1a74d044af4'),
    'anthropic/public_benefit_report_2026.pdf': ('https://assets.claude.com/a9ceec76a54d28d27affffcdab6faf7c142cd587.pdf',
                                                 '1b3f5b38489a2f4245a584b62f3be8b05c04545acda0e23a87f73c611ac1ab8c'),
}
CLAIMS = [
    # id, what, passage as printed, file in the entry (or company:<doc>), printed page, used in
    ('C01', 'California SB 53: approved by the Governor (status record, 2025-09-29)', 'Approved by the Governor.', 'pages/histories/CA-SB53-history.dat', '', 'card 1 box; long and medium texts (September 2025)'),
    ('C02', 'California SB 53: chaptered', 'Chapter 138, Statutes of 2025.', 'pages/histories/CA-SB53-history.dat', '', 'card 1 foot'),
    ('C03', 'Anthropic page, published Sep 8, 2025 (company document, kept outside the entry)', 'Anthropic is endorsing SB 53', 'company:endorsing_sb53_20250908/body.html', '', 'NOTES (point on the endorsement of California\'s bill; not in the texts or on the cards)'),
    ('C04', 'Anthropic page: its printed date', 'Published Sep 8, 2025', 'company:endorsing_sb53_20250908/body.html', '', 'NOTES (the endorsement\'s printed date)'),
    ('C15', 'Anthropic, 2026 Public Benefit Report (company document, kept outside the entry), PDF pages 8 to 9: the sentence opens at the foot of page 8 and runs on at the head of page 9', 'In 2025 and 2026, we worked with lawmakers to strengthen and pass California\u2019s SB 53, New York\u2019s RAISE Act, and Illinois\u2019s SB 315.', 'company:anthropic/public_benefit_report_2026.pdf', '8-9', 'card 1 band (crop of page 9, the words from "strengthen" to "SB 315" shaded); long text; medium text ("worked with lawmakers to strengthen and pass"); release claim B; FIRST_LINES 2 (reported); NOTES point 2'),
    ('C05', 'New York S8828: signed', '03/27/2026 SIGNED CHAP.96', 'pages/histories/NY-S8828-history.html', '', 'card 1 box; texts (March 2026)'),
    ('C06', 'New York: the Assembly bill A9449 is the same as S8828 and its sponsor is Bores', 'BILL NO A09449 SAME AS SAME AS S08828 SPONSOR Bores', 'pages/histories/a9449_summary_actions_memo.html', '', 'card 2 label (a)'),
    ('C07', 'Illinois SB 315: approved by the Governor', '7/06/2026 Senate Governor Approved', 'pages/histories/IL-SB315-history.html', '', 'card 1 box; texts (July 2026)'),
    ('C08', 'Illinois SB 315: Public Act number', 'Public Act . . . . . . . . . 104-0538', 'pages/histories/IL-SB315-history.html', '', 'card 1 box'),
    ('C09', 'Illinois: Senate chief sponsor', 'Senate Chief Sponsor Changed to Sen. Mary Edly-Allen', 'pages/histories/IL-SB315-history.html', '', 'card 2 label (b)'),
    ('C10', 'Illinois: House sponsor', 'House Alternate Chief Sponsor Changed to Rep. Daniel Didech', 'pages/histories/IL-SB315-history.html', '', 'card 2 label (c)'),
    ('C11', 'Illinois: Floor Amendment 1 filed', '5/11/2026 Senate Senate Floor Amendment No. 1 Filed with Secretary by Sen. Mary Edly-Allen', 'pages/histories/IL-SB315-history.html', '', 'card 3 foot (with tables/searches.tsv)'),
    ('C12', 'Illinois: Floor Amendment 2 filed', '5/19/2026 Senate Senate Floor Amendment No. 2 Filed with Secretary by Sen. Mary Edly-Allen', 'pages/histories/IL-SB315-history.html', '', 'card 3 foot'),
    ('C13', 'Illinois: passed the Senate', '5/21/2026 Senate Third Reading - Passed; 052-005-000', 'pages/histories/IL-SB315-history.html', '', 'NOTES'),
    ('C14', 'Illinois: passed the House', '5/27/2026 House Third Reading - Short Debate - Passed 110-000-000', 'pages/histories/IL-SB315-history.html', '', 'NOTES'),
    ('F1', 'New York Assembly, March 11, 2026, MR. BORES (whole sentence; the texts quote its clause)', "I will say that this -- we worked with California and legislators in a number of other states to make this bill quite similar to what has passed elsewhere, and I think ultimately and this is my personal opinion, not speaking for the Body or -- or the federal government, I think that it should be regulated at the Federal level, but the federal government is not passing things right now and so you're seeing states like New York step up.", TR + 'asm_transcript_2026-03-11.pdf', '14', 'card 2 (a); long text; NOTES (point b: the sentence goes on)'),
    ('F2', 'New York Assembly, March 11, 2026, MR. BORES (pages 11-12)', "It keeps the intent of the original legislation while making amendments and restructuring it such that it is more consistent with California's SB 53 and establishes a nationwide standard for how we will regulate Frontier AI, while still maintaining seven or eight places where it goes beyond California's rules and provides real, new", TR + 'asm_transcript_2026-03-11.pdf', '11', 'NOTES (the sentence ends on page 12: "protections for New Yorkers.")'),
    ('F3', 'Illinois Senate, May 21, 2026, SENATOR EDLY-ALLEN', 'If enacted, Illinois will join states like New York and California in leading this effort.', TR + 'il_senate_transcript_20260521.pdf', '35', 'card 2 (b), its last words in view; long text ("Illinois would join states like New York and California"); card 2 headline; NOTES (point f)'),
    ('F4a', 'Illinois Senate, May 21, 2026, SENATOR EDLY-ALLEN (the sentence on page 35)', 'Together, our states would represent roughly 40 percent of the American market,', TR + 'il_senate_transcript_20260521.pdf', '35', 'card 2 (b)'),
    ('F4b', 'the same sentence on page 36', 'creating what would effectively become a national standard for AI safety.', TR + 'il_senate_transcript_20260521.pdf', '36', 'card 2 headline and (b); long and medium texts'),
    ('F5', 'Illinois Senate, May 21, 2026, SENATOR EDLY-ALLEN', 'And frankly, if Congress continues to move slowly, states must lead.', TR + 'il_senate_transcript_20260521.pdf', '36', 'long text, reported ("if Congress keeps moving slowly, states must lead"); card 2 (b) shows its first printed line'),
    ('F6', 'Illinois Senate, May 21, 2026, SENATOR EDLY-ALLEN (on the definition of "frontier developer")', 'We have gone back and adopted the amendment that brings the language back on the "frontier developer" to the same language that\'s in the California and the New York model.', TR + 'il_senate_transcript_20260521.pdf', '37', 'NOTES'),
    ('F7', 'Illinois House, May 27, 2026, Didech', 'These provisions closely mirror what is already law in New York and California.', TR + 'il_house_transcript_20260527.pdf', '50', 'card 2 (c); long text; medium text (reported); release claim B'),
    ('H1', 'Illinois House, May 27, 2026, Didech: the first duty listed', 'First, large frontier developers must implement and publish protocols to assess and mitigate catastrophic risks.', TR + 'il_house_transcript_20260527.pdf', '49', 'long text ("publish protocols on catastrophic risk"); medium text and release claim B ("the law\'s main duties"); card 2 label (c)'),
    ('H2', 'the second duty listed (the sentence ends on page 50: "resulting from the internal use of their frontier models.")', 'Second, large frontier developers must publish a transparency report and submit a summary of an assessment of catastrophic risk', TR + 'il_house_transcript_20260527.pdf', '49', 'long text ("transparency reports"); card 2 label (c)'),
    ('H3', 'the third duty listed', 'Third, all frontier developers must report critical safety incidents.', TR + 'il_house_transcript_20260527.pdf', '50', 'long text ("to report critical safety incidents"); card 2 label (c)'),
    ('H4', 'the sentence after "These provisions closely mirror ..."', 'Additionally, this bill includes strong whistleblower protections for employees who raise safety concerns and independent third-party audits to verify compliance.', TR + 'il_house_transcript_20260527.pdf', '50', 'NOTES (point e)'),
    ('F8', 'New York Assembly, March 11, 2026, MR. GANDOLFO (the questioner)', 'Now my understanding is that this does resemble the legislation that was passed in California, which I think is a good thing.', TR + 'asm_transcript_2026-03-11.pdf', '13', 'NOTES (point c)'),
    ('F9', 'the next sentence, MR. GANDOLFO', 'I think if we had a deal with a 50 state patchwork of different AI regulations, that might hinder development and -- and innovation.', TR + 'asm_transcript_2026-03-11.pdf', '13', 'NOTES (point c)'),
    ('F10', 'New York Assembly, March 11, 2026, MR. BORES explaining the vote', "I'm proud to have worked with industry, with my colleagues on both sides of the aisle and people nationwide to really contribute to a nationwide standard and framework that can protect New Yorkers while allowing innovation to thrive.", TR + 'asm_transcript_2026-03-11.pdf', '16', 'NOTES (point d)'),
    ('P7', 'New York S8828 section 1428.6, page 9 lines 14-17 (the public list; Illinois unit IL-0139, one of the 4)', 'The office shall maintain and publish a list of large frontier developers who have filed disclosure statements, however such publication shall not include the contact information set forth in paragraph (d) of subdivision three of this section.', 'pages/new_york/S8828.pdf', '9', 'card 3 crop'),
    ('P8', 'Illinois Public Act 104-0538 Section 18(f), PDF page 19 (the public list)', 'The Agency shall maintain and publish a list of large frontier developers who have filed disclosure statements; however, the publication shall not include the contact information set forth in subsection (c).', 'pages/illinois/public_act_104-0538.pdf', '19', 'card 3 crop'),
    ('P1', 'New York S8828 section 1428.5(a)-(b), page 9 lines 10-13', 'a civil penalty of one thousand dollars for each day the entity fails to file a disclosure as required by this section or fails to correct false information; and (b) an amount equal to the assessments owed.', 'pages/new_york/S8828.pdf', '9', 'NOTES (point on the penalty; round 1 card 3 crop)'),
    ('P2', 'Illinois Public Act 104-0538 Section 18(e)(1)-(2)', 'a civil penalty of $1,000 for each day the person fails to file a disclosure as required by this Section or fails to correct false information; and (2) an amount equal to the assessments owed.', 'pages/illinois/public_act_104-0538.pdf', '19', 'NOTES (point on the penalty; round 1 card 3 crop)'),
    ('P3', 'New York S8828 section 1428 heading', '§ 1428. Large frontier developer disclosure.', 'pages/new_york/S8828.pdf', '8', 'card 3 headline (section 1428)'),
    ('P4', 'Illinois Public Act 104-0538 Section 18 heading', 'Section 18. Large frontier developer disclosure.', 'pages/illinois/public_act_104-0538.pdf', '17', 'card 3 headline (Section 18)'),
    ('P5', 'New York renewal (NOTES)', 'It shall be renewed every two years', 'pages/new_york/S8828.pdf', '8', 'NOTES'),
    ('P6', 'Illinois renewal (NOTES)', 'It shall be renewed annually', 'pages/illinois/public_act_104-0538.pdf', '17', 'NOTES'),
]
DATES = [
    ('2025-09-08', 'Anthropic page "Anthropic is endorsing SB 53" (a posting date)', 'C04'),
    ('2026-10-21', 'Anthropic, 2026 Public Benefit Report: the PDF\'s own creation date (its first page prints "Anthropic 2026"; no day printed); the sentence speaks of "2025 and 2026"', 'C15'),
    ('2025-09-29', 'California SB 53 approved by the Governor; chaptered, Chapter 138, Statutes of 2025', 'C01, C02'),
    ('2026-03-11', 'New York Assembly floor debate on S8828 (the transcript date)', 'F1'),
    ('2026-03-27', 'New York S8828 signed, Chapter 96', 'C05'),
    ('2026-05-11', 'Illinois Senate Floor Amendment No. 1 filed (no Section 18: tables/searches.tsv)', 'C11'),
    ('2026-05-19', 'Illinois Senate Floor Amendment No. 2 filed (holds Section 18: tables/searches.tsv)', 'C12'),
    ('2026-05-21', 'Illinois Senate floor debate; passed 52-5-0', 'F3-F6, C13'),
    ('2026-05-27', 'Illinois House floor debate; passed 110-0-0', 'F7, C14'),
    ('2026-07-06', 'Illinois SB 315 approved by the Governor; Public Act 104-0538', 'C07, C08'),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--scratch', required=True)
    ap.add_argument('--sources')
    a = ap.parse_args()
    os.makedirs(a.scratch, exist_ok=True)
    rows = []
    for cid, what, passage, f, page, used in CLAIMS:
        if f.startswith('company:'):
            src = os.path.join(a.sources, 'pages', f[8:]) if a.sources else None
            ok = ('yes' if found(src, passage, a.scratch) else 'NO') if src and os.path.exists(src) else 'not checked here (company page kept outside the entry)'
            h = sha(src) if src and os.path.exists(src) else COMPANY[f[8:]][1]
            loc = COMPANY[f[8:]][0]
        else:
            p = os.path.join(H, f)
            ok = 'yes' if found(p, passage, a.scratch) else 'NO'
            h, loc = sha(p), f
        rows.append([cid, what, passage, loc, h, page, ok, used])
    with open(os.path.join(H, 'claims.tsv'), 'w', encoding='utf-8') as fh:
        fh.write('claim\twhat\tpassage_as_printed\tfile_in_this_entry_or_address\tsha256\tprinted_page\tfound_again_by_script\tused_in\n')
        for r in rows:
            fh.write('\t'.join(r) + '\n')
    with open(os.path.join(H, 'dates.tsv'), 'w', encoding='utf-8') as fh:
        fh.write('date_iso\twhat\tclaims\n' + ''.join('\t'.join(d) + '\n' for d in DATES))
    # numbers side by side: every quoted phrase found again in its print
    out = [['item', 'new_york_s8828_as_printed', 'new_york_where', 'found_in_s8828', 'illinois_pa_104_0538_as_printed', 'illinois_where', 'found_in_public_act']]
    for it, ny, nyw, il, ilw in NUMBERS:
        out.append([it, ny, nyw, 'yes' if found(os.path.join(H, 'pages/new_york/S8828.pdf'), ny, a.scratch) else 'NO', il, ilw,
                    'yes' if found(os.path.join(H, 'pages/illinois/public_act_104-0538.pdf'), il, a.scratch) else 'NO'])
    with open(os.path.join(H, 'tables', 'numbers_side_by_side.tsv'), 'w', encoding='utf-8') as fh:
        fh.write(''.join('\t'.join(r) + '\n' for r in out))
    # round 3: the planted control (a made-up State in the report's sentence) must not be found in the same pages
    pbr = os.path.join(a.sources, 'pages', 'anthropic/public_benefit_report_2026.pdf') if a.sources else None
    if pbr and os.path.exists(pbr):
        print('report control found:', 'yes' if found(pbr, PBR_CONTROL, a.scratch) else 'no')
    else:
        print('report control: not checked here (company PDF kept outside the entry)')
    bad = [r[0] for r in rows if r[6] == 'NO'] + [r[0] for r in out[1:] if 'NO' in (r[3], r[6])]
    print('claims', len(rows), 'numbers', len(out) - 1, 'not found:', bad)


NUMBERS = [
    ('the filing', 'disclosure statement filed with the office', '§ 1428.1, p. 8', 'disclosure statement filed with the Agency', 'Section 18(a), p. 17'),
    ('how often renewed', 'It shall be renewed every two years', '§ 1428.2, p. 8 l. 31', 'It shall be renewed annually', 'Section 18(b), p. 17'),
    ('owners listed, private company', 'own a five percent or greater interest', '§ 1428.3(c), p. 8', 'own a 5% or greater interest', 'Section 18(c)(3), p. 18'),
    ('owners listed, publicly traded', 'own a fifty percent or greater interest', '§ 1428.3(c), p. 8', 'own a 50% or greater interest', 'Section 18(c)(3), p. 18'),
    ('contacts', 'a point of contact, secondary contact, and tertiary contact', '§ 1428.3(d), p. 8', 'a point of contact, secondary contact, and tertiary contact', 'Section 18(c)(4), p. 18'),
    ('what is paid', 'Large frontier developers shall be assessed in pro rata shares by the department', '§ 1428.4, p. 8', 'its pro rata share of the cost of administration of this Act, as estimated by the Agency', 'Section 18(d), p. 18'),
    ('penalty per day', 'a civil penalty of one thousand dollars for each day', '§ 1428.5(a), p. 9 l. 10', 'a civil penalty of $1,000 for each day', 'Section 18(e)(1), p. 19'),
    ('the public list', 'The office shall maintain and publish a list of large frontier developers who have filed disclosure statements', '§ 1428.6, p. 9 l. 14', 'The Agency shall maintain and publish a list of large frontier developers who have filed disclosure statements', 'Section 18(f), p. 19'),
]

main()
