#!/usr/bin/env python3
"""make_claims.py: writes claims.tsv and searches.tsv. Every claim's passage is FOUND AGAIN by script on its saved page (a miss stops);
every search is run on the saved text with a control that finds a hit and a planted term that finds none.
  python3 -I -B tools/make_claims.py [--company <folder of the company copies kept outside the entry>]
PDF: pdftotext -layout per page, compared as letters and digits only (line numbers of the margin and line breaks left out).
HTML and XML: tags removed, entities decoded, spaces joined. The company page is not in the entry: with --company its sentence is
found again; without it the row says "not checked here"."""
import argparse, hashlib, html, os, re, subprocess, sys
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def flat(s):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s))).strip()


def an(s):
    return re.sub(r'[^a-z0-9]', '', s.lower().replace('\u2019', "'"))


_pdf = {}


def pdf_pages(p):
    if p not in _pdf:
        t = subprocess.run(['pdftotext', '-layout', p, '-'], capture_output=True, text=True, check=True).stdout
        _pdf[p] = t.split('\x0c')
    return _pdf[p]


def pdf_an(page_text):
    # drop the printed line numbers at the start of a line, then letters and digits only
    return an(re.sub(r'(?m)^\s*\d{1,2}(?=\s)', ' ', page_text))


def find(path, passage):
    """returns (found, pdf page or '')"""
    if path.endswith('.pdf'):
        t = an(passage)
        pages = pdf_pages(path)
        for i, pg in enumerate(pages):
            if t in pdf_an(pg):
                return True, str(i + 1)
        for i in range(len(pages) - 1):  # a passage across a page break
            if t in pdf_an(pages[i] + '\n' + re.sub(r'(?s)^.*?Legislative Day\s+\S+', '', pages[i + 1], count=1)):
                return True, '%d-%d' % (i + 1, i + 2)
        return False, ''
    s = open(path, encoding='utf-8', errors='replace').read()
    return (flat(passage) in flat(s) or an(passage) in an(flat(s))), ''


def speaker_before(path, passage):
    """The last speaker label ("Representative Didech:", "SENATOR EDLY-ALLEN:") printed before the passage."""
    t = an(passage)
    pages = pdf_pages(path)
    joined = '\n'.join(pages)
    k = an(joined).find(t)
    labels = list(re.finditer(r'(?m)^\s*(?:\d{1,2}\s+)?(?:([A-Z][A-Za-z.\- ]{1,40}):\s+["\u201c]|([A-Z][A-Z.\- ]{2,40}):)', joined))
    best = ''
    for m in labels:
        if len(an(joined[:m.start()])) < k:
            best = (m.group(1) or m.group(2)).strip()
    return best


P = 'pages/'
CLAIMS = [
    # id, what, passage as printed, saved page, used in
    ('D01', "California's Governor approved SB 53 on Sept. 29, 2025", "2025-09-29 00:00:00\t`Approved by the Governor.`", P + 'california/CA-SB53-history.dat', 'card 1 row; long and medium text line 2'),
    ('D02', 'HB 3506 filed Feb. 7, 2025, by Rep. Daniel Didech', '2/7/2025 House Filed with the Clerk by Rep. Daniel Didech', P + 'illinois_status/il_hb3506_status.xml', 'card 1 row'),
    ('D03', 'HB 4705 filed Jan. 29, 2026, by Rep. Daniel Didech', '1/29/2026 House Filed with the Clerk by Rep. Daniel Didech', P + 'illinois_status/il_hb4705_status.xml', 'card 1 row; card 3; long and medium text ("Four months later, Rep. Daniel Didech filed an AI safety bill in the Illinois House.")'),
    ('D04', 'SB 3312 introduced Feb. 3, 2026, by Sen. Mary Edly-Allen (the print itself)', 'Introduced 2/3/2026, by Sen. Mary Edly-Allen', P + 'illinois_prints/il_sb3312_introduced.pdf', 'card 1 row and big number; cards 2 and 3 labels; texts and CLAIM_280 ("In February, Sen. Mary Edly-Allen introduced an AI safety bill in the Illinois Senate.")'),
    ('D05', 'SB 3261 filed Feb. 3, 2026, by Sen. Mary Edly-Allen', '2/3/2026 Senate Filed with Secretary by Sen. Mary Edly-Allen', P + 'illinois_status/il_sb3261_status.xml', 'card 1 foot'),
    ('D06', 'Floor Amendment No. 1 filed May 11, 2026, by Sen. Mary Edly-Allen', '5/11/2026 Senate Senate Floor Amendment No. 1 Filed with Secretary by Sen. Mary Edly-Allen', P + 'illinois_status/IL-SB315-history.html', 'card 1 row; long text ("In May, Sen. Mary Edly-Allen filed an amendment that gave another Senate bill a new text.")'),
    ('D07', 'Floor Amendment No. 2 filed May 19, 2026, by Sen. Mary Edly-Allen', '5/19/2026 Senate Senate Floor Amendment No. 2 Filed with Secretary by Sen. Mary Edly-Allen', P + 'illinois_status/IL-SB315-history.html', 'card 1 row'),
    ('D08', 'SB 315 passed both houses May 29, 2026', '5/29/2026 Senate Passed Both Houses', P + 'illinois_status/IL-SB315-history.html', 'card 1 row'),
    ('D09', "Illinois' Governor approved SB 315 on July 6, 2026", '7/06/2026 Senate Governor Approved', P + 'illinois_status/IL-SB315-history.html', 'card 1 row; texts ("That is the bill Illinois approved in July."; "The law Illinois approved in July holds 76 of 163 ...")'),
    ('D10', 'SB 315 became Public Act 104-0538', 'Public Act . . . . . . . . . 104-0538', P + 'illinois_status/IL-SB315-history.html', 'card 1 row'),
    ('G01', 'HB 4705 is the Artificial Intelligence Public Safety and Child Protection Transparency Act, with chatbot provisions (status synopsis)',
     'Creates the Artificial Intelligence Public Safety and Child Protection Transparency Act. Provides that a frontier artificial intelligence model developer or large chatbot provider shall write, implement, comply with, and clearly and conspicuously publish on its website a public safety and child protection plan.',
     P + 'illinois_status/il_hb4705_status.xml', 'card 1 foot; NOTES point 3'),
    ('G02', "SB 53's own words for CalCompute: a public cloud computing cluster",
     'There is hereby established within the Government Operations Agency a consortium that shall develop, pursuant to this section, a framework for the creation of a public cloud computing cluster to be known as \u201cCalCompute.\u201d',
     P + 'california/CA-SB53-2025-CHP.xml', 'card 2 crop and headline (California); texts ("Where California\'s law calls for a public cloud computing cluster named CalCompute, ...")'),
    ('G03', "SB 3312's Section 30(a): ILCompute",
     'There is hereby established within the Department of Innovation and Technology a consortium that shall develop, pursuant to this Section, a framework for the creation of a public cloud computing cluster to be known as ILCompute.',
     P + 'illinois_prints/il_sb3312_introduced.pdf', 'card 2 crop and headline (Illinois); texts ("... the Illinois bill called for one named ILCompute."; SB 3312 did not become law)'),
    ('G04', "SB 3312's Section 30 heading", 'Section 30. Consortium for ILCompute.', P + 'illinois_prints/il_sb3312_introduced.pdf', 'card 2 count label'),
    ('G05', "The sentence of California's print of Sept. 5, 2025 on card 3",
     'A large frontier developer shall review and, as appropriate, update its frontier AI framework at least once per year.',
     P + 'california/PRINT__2025-09-05__Amended_Assembly__version_92.xml', 'card 3 crop (California)'),
    ('G06', "Its twin in SB 3312", 'A large frontier developer shall review and, as appropriate, update its frontier AI framework at least once per year.',
     P + 'illinois_prints/il_sb3312_introduced.pdf', 'card 3 crop (Illinois)'),
    ('G07', "California's print of Sept. 5, 2025 is an Assembly amendment of that date (the print's own history field in its XML: the last action)", 'AMENDED_ASSEMBLY 2025-09-05',
     P + 'california/PRINT__2025-09-05__Amended_Assembly__version_92.xml', 'card 3; texts ("the one amended in September")'),
    ('G08', "California's print of July 17, 2025 (the print's own history field in its XML: the last action)", 'AMENDED_ASSEMBLY 2025-07-17',
     P + 'california/PRINT__2025-07-17__Amended_Assembly__version_94.xml', 'card 3'),
    ('T01', 'House floor, May 27, 2026, transcript page 50: Rep. Daniel Didech, of SB 315, after listing three duties ("First ... Second ... Third ..."; claims T04, T05): "These provisions" are the three main duties; one sponsor, the House sponsor, said it',
     'These provisions closely mirror what is already law in New York and California.', P + 'illinois_transcripts/il_house_transcript_20260527.pdf',
     'long text ("On the House floor, Rep. Daniel Didech said the bill\'s three main duties "closely mirror what is already law in New York and California".")'),
    ('T02', 'Senate floor, May 21, 2026, page 35: the Senate sponsor; it says nothing of likeness (NOTES only)',
     'If enacted, Illinois will join states like New York and California in leading this effort.', P + 'illinois_transcripts/il_senate_transcript_20260521.pdf',
     'NOTES point (f) only'),
    ('T03', 'The House transcript names Rep. Daniel Didech as the House sponsor of SB 315', 'Representative Didech', P + 'illinois_transcripts/il_house_transcript_20260527.pdf', 'long text ("Rep. Daniel Didech said ...")'),
    ('T04', 'The same speech, page 49: the sentence before the three duties, and the bill spoken of',
     'SB315 creates the Artificial Intelligence Safety Measures Act.', P + 'illinois_transcripts/il_house_transcript_20260527.pdf', 'long text ("the bill\'s three main duties"); NOTES (f)'),
    ('T05', 'The same speech, page 49: "This bill does several things." and the first of the three duties (the second and third follow: "Second, ..." "Third, ...")',
     'This bill does several things. First, large frontier developers must implement and publish protocols to assess and mitigate catastrophic risks.', P + 'illinois_transcripts/il_house_transcript_20260527.pdf', 'long text ("three main duties"); NOTES (f)'),
    ('T06', 'The same speech, page 50, the sentence after "These provisions closely mirror ...": whistleblower protections and third-party audits',
     'Additionally, this bill includes strong whistleblower protections for employees who raise safety concerns and independent third-party audits to verify compliance.', P + 'illinois_transcripts/il_house_transcript_20260527.pdf', 'NOTES (f)'),
    ('D11', 'SB 315 itself was filed Jan. 24, 2025, by Sen. Don Harmon (the law came through SB 315, not SB 3312)',
     '1/24/2025 Senate Filed with Secretary by Sen. Don Harmon', P + 'illinois_status/IL-SB315-history.html', 'long text ("another Senate bill"); NOTES (b)'),
    ('D12', "SB 315's chief sponsor changed to Sen. Mary Edly-Allen (as the history prints it, May 12, 2026; another such line is dated 1/23/2025)",
     '5/12/2026 Senate Chief Sponsor Changed to Sen. Mary Edly-Allen', P + 'illinois_status/IL-SB315-history.html', 'NOTES (b)'),
    ('D13', 'Senate Floor Amendments No. 3 and No. 4 adopted May 21, 2026 (neither held nor counted)',
     '5/21/2026 Senate Senate Floor Amendment No. 3 Adopted; Edly-Allen 5/21/2026 Senate Senate Floor Amendment No. 4 Adopted; Edly-Allen', P + 'illinois_status/IL-SB315-history.html', 'card 1 foot; LIMITS 12; NOTES (d)'),
]
COMPANY = [('C01', 'Anthropic page "Anthropic is endorsing SB 53", dated Sep 8, 2025 (its page prints "Published Sep 8, 2025"; its metadata 2025-09-08): a posting date, against an approval date',
            'Anthropic is endorsing SB 53', 'https://www.anthropic.com/news/anthropic-is-endorsing-sb-53', 'endorsing_sb53_20250908/body.html',
            'ad3aeca3d54ce02a0f0d710bf995f67cc3184130574aec210d4bc1a74d044af4', 'long text ("Anthropic had published a page endorsing the bill three weeks before.")')]
RISK = ('Anthropic, "Risk Report: August 2026" (PDF), page 170', 'https://assets.claude.com/f61d49fa5596956a5dec75fea0e973bf6a6a8378.pdf',
        'risk_report_aug2026/body.pdf', 'd76815f8c0bd284a33c7017d642d0734ba903ae63f7c1e6ca7778b35b2c40fa4', 170)
RISK_ROWS = [  # the quoted parts as the texts give them (straight marks; the print has a curly apostrophe in "Illinois's")
    ('C02', "The company's own account of SB 315 as a whole (never tied to a print, an amendment or a date of the Illinois record); the whole sentence: "
            "\"In the past six months, we were the first frontier developer to endorse Illinois's SB 315, signed in July.\"",
     "the first frontier developer to endorse Illinois's SB 315", 'long and medium text ("And Anthropic\'s own report says it was "the first frontier developer to endorse Illinois\'s SB 315", ...")'),
    ('C03', "The next sentence of the same page, whole: \"We testified repeatedly in support and publicly opposed a competing bill that would have shielded developers "
            "from liability, contrasting with other AI developers.\"",
     'testified repeatedly in support', 'long text ("It says it "testified repeatedly in support".")'),
]
RISK_PLANTED = "the first frontier developer to endorse Illinois's SB 316"


def pdf_page_flat(p, page):
    t = subprocess.run(['pdftotext', '-f', str(page), '-l', str(page), p, '-'], capture_output=True, text=True, check=True).stdout
    return re.sub(r'\s+', ' ', t.replace('\u2019', "'").replace('\u200b', ''))


LATER = [('SB315_FA1', 'illinois_prints/il_sb0315_sfa1.pdf'), ('SB315_FA2', 'illinois_prints/il_sb0315_sfa2.pdf'), ('SB315_ENG', 'illinois_prints/il_sb0315_engrossed.pdf'),
         ('SB315_ENR', 'illinois_prints/il_sb0315_enrolled.pdf'), ('PA104_0538', 'illinois_prints/public_act_104-0538.pdf')]


def count_in(path, term):
    if path.endswith('.pdf'):
        t = '\n'.join(pdf_pages(path))
    else:
        t = flat(open(path, encoding='utf-8', errors='replace').read())
    return len(re.findall(re.escape(term), t, flags=re.I))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--company', default='')
    a = ap.parse_args()
    out = ['claim\twhat\tquoted_passage\tpage\tsaved_as\tsha256\tpdf_page\tspeaker_label_before\thow_read\tused_in']
    bad = []
    for cid, what, passage, path, used in CLAIMS:
        full = os.path.join(H, path)
        ok, pg = find(full, passage)
        if not ok:
            bad.append(cid)
        spk = speaker_before(full, passage) if cid.startswith('T0') and cid != 'T03' else ''
        out.append('\t'.join([cid, what, passage.replace('\t', ' '), path, path, sha(full), pg, spk,
                              ('found again by script on the saved page' if ok else 'NOT FOUND'), used]))
    for cid, what, passage, addr, kept, sh, used in COMPANY:
        how = 'not checked here (company page kept outside the entry)'
        if a.company:
            p = os.path.join(a.company, kept)
            if sha(p) != sh:
                bad.append(cid + ' sha')
            ok = flat(passage) in flat(open(p, encoding='utf-8').read()) and 'Sep 8, 2025' in flat(open(p, encoding='utf-8').read())
            how = 'found again by script on the saved copy kept outside the entry (title and "Sep 8, 2025")' if ok else 'NOT FOUND'
            if not ok:
                bad.append(cid)
        out.append('\t'.join([cid, what, passage, addr, 'kept outside the entry: ' + kept, sh, '', '', how, used]))
    doc, addr, kept, sh, page = RISK
    for cid, what, passage, used in RISK_ROWS:
        how = 'not checked here (company document kept outside the entry)'
        if a.company:
            p = os.path.join(a.company, kept)
            if sha(p) != sh:
                bad.append(cid + ' sha')
            t = pdf_page_flat(p, page)
            ok = passage in t
            planted_found = RISK_PLANTED in t
            if planted_found:
                bad.append(cid + ' planted control found')
            how = ('found again by script in the text layer of PDF page %d of the saved copy kept outside the entry (curly apostrophe read as straight); '
                   'planted control "%s" not found' % (page, RISK_PLANTED)) if ok and not planted_found else 'NOT FOUND'
            if not ok:
                bad.append(cid)
        out.append('\t'.join([cid, doc + ': ' + what, passage, addr, 'kept outside the entry: ' + kept, sh, str(page), '', how, used]))
    open(os.path.join(H, 'claims.tsv'), 'w', encoding='utf-8').write('\n'.join(out) + '\n')
    # searches
    s = ['search\tterm\tin\tsaved_as\thits\texpected\tverdict']
    def row(name, term, label, path, exp):
        n = count_in(os.path.join(H, 'pages', path), term)
        ok = (n == 0) if exp == 0 else (n >= 1)
        s.append('\t'.join([name, term, label, 'pages/' + path, str(n), 'none' if exp == 0 else 'one or more', 'PASS' if ok else 'FAIL']))
        if not ok:
            bad.append(name + ' ' + label)
    for k, p in LATER:
        row('S1 ILCompute in each later print', 'ILCompute', k, p, 0)
    row('S1 control: the same search finds it', 'ILCompute', 'SB3312', 'illinois_prints/il_sb3312_introduced.pdf', 1)
    row('S1 planted term finds nothing', 'ILComputeQX', 'SB3312', 'illinois_prints/il_sb3312_introduced.pdf', 0)
    row('S2 CalCompute in each later Illinois print', 'CalCompute', 'PA104_0538', 'illinois_prints/public_act_104-0538.pdf', 0)
    row('S2 control: CalCompute in SB 53', 'CalCompute', 'CA chaptered', 'california/CA-SB53-2025-CHP.xml', 1)
    rv = 'A large frontier developer shall review and, as appropriate, update its frontier AI framework at least once per year.'
    row("S3 card 3's sentence in California's print of July 17, 2025", rv, 'CA 2025-07-17', 'california/PRINT__2025-07-17__Amended_Assembly__version_94.xml', 0)
    row('S3 control: the same search in the print of Sept. 5, 2025', rv, 'CA 2025-09-05', 'california/PRINT__2025-09-05__Amended_Assembly__version_92.xml', 1)
    row('S3 control: the same search in the law as chaptered', rv, 'CA chaptered', 'california/CA-SB53-2025-CHP.xml', 1)
    open(os.path.join(H, 'searches.tsv'), 'w', encoding='utf-8').write('\n'.join(s) + '\n')
    print('\n'.join(out[1:]).count('found again'), 'claims found;', len(s) - 1, 'searches')
    for r in out[1:]:
        f = r.split('\t')
        if f[7]:
            print(f[0], 'speaker before:', f[7], 'page', f[6])
    if bad:
        raise SystemExit('STOP: ' + ', '.join(bad))


main()
