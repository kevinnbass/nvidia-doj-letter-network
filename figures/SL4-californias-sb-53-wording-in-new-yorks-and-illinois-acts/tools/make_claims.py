#!/usr/bin/env python3
"""make_claims.py: writes claims.tsv (every quotation and fact of the cards and texts that is not a count) and searches.tsv
(every negative with its search and its control). Each quotation is taken from the units tables (government texts) or typed
from the saved copy (company documents), then found again on its page; the tool stops if one is not found.
  python3 -I -B tools/make_claims.py --sources <folder>   (the company copies kept outside this entry)"""
import argparse, csv, hashlib, html, os, re, subprocess
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def rd(p):
    with open(os.path.join(H, p), encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE, escapechar='\\'))


def alnum(t):
    return re.sub(r'[^a-z0-9]', '', t.lower().replace('\u2019', "'"))


def page_text(path):  # the same reading as check_card.py
    if path.endswith(('.xml', '.html')):
        t = open(path, encoding='utf-8').read()
        t = re.sub(r'<script.*?</script>|<style.*?</style>', ' ', t, flags=re.S)
        return html.unescape(re.sub(r'<[^>]+>', ' ', t))
    if path.endswith('.pdf'):
        t = subprocess.run(['pdftotext', '-layout', path, '-'], capture_output=True, text=True, check=True).stdout
        out = []
        for ln in t.split('\n'):
            ln = ln.replace('\x0c', '')
            if re.match(r'^\s*S\. \d{4}\s+\d+\s*$', ln) or ln.startswith(('Public Act 104-0538', 'SB0315 Enrolled')):
                continue
            out.append(re.sub(r'^\s{0,6}\d{1,2}(?=\s{2,}|$)', ' ', ln))
        return '\n'.join(out)
    return open(path, encoding='utf-8').read()


CA, NY26, NY25, IL = 'pages/california/CA-SB53-2025-CHP.xml', 'pages/new_york/S8828.pdf', 'pages/new_york/S6953B.pdf', 'pages/illinois/public_act_104-0538.pdf'
U = {'SB53': 'tables/units_sb53.tsv', 'S8828': 'tables/units_ny2026_s8828.tsv', 'IL': 'tables/units_illinois.tsv'}
E = {'endorsing_sb53': 'https://www.anthropic.com/news/anthropic-is-endorsing-sb-53', 'adolescence': 'https://darioamodei.com/essay/the-adolescence-of-technology',
     'policy_page': 'https://www.anthropic.com/policy', 'risk': 'https://assets.claude.com/f61d49fa5596956a5dec75fea0e973bf6a6a8378.pdf',
     'post': 'https://x.com/DarioAmodei/status/2129813875638100084'}
# (claim, what, page, unit or quoted text, pdf page, where used)
CLAIMS = [
    ('G01', 'SB 53 SECTION 1, a finding', CA, 'unit:SB53:SB53-0002', '', 'card 1 crop; long text (paraphrase)'),
    ('G02', 'S8828 bill section 1, a finding (page 1, line 3)', NY26, 'unit:S8828:S8828-0002', '1', 'card 1 crop; long text (paraphrase)'),
    ('G03', 'SB 53 section 22757.12(e)(1)(B): the false-statement sentence', CA, 'unit:SB53:SB53-0080', '', 'card 2 crop'),
    ('G04', 'S8828 section 1421(4)(a)(ii): the false-statement sentence (page 5, lines 26-28)', NY26, 'unit:S8828:S8828-0076', '5', 'card 2 crop'),
    ('G05', "Illinois' act Section 10(f)(1), its second paragraph: the false-statement sentence (PDF page 11; the print has no line numbers)", IL, 'unit:IL:IL-0083', '11', 'card 2 crop'),
    ('G06', 'SB 53 section 22757.11: "Critical safety incident"', CA, 'unit:SB53:SB53-0032', '', 'sentences_side_by_side.tsv (the same words in all three prints; not on a card)'),
    ('G07', 'S8828 section 1420: "Critical safety incident"', NY26, 'unit:S8828:S8828-0026', '3', 'sentences_side_by_side.tsv (the same words in all three prints; not on a card)'),
    ('G08', "Illinois' act Section 5: \"Critical safety incident\"", IL, 'unit:IL:IL-0015', '2', 'sentences_side_by_side.tsv (the same words in all three prints; not on a card)'),
    ('G09', 'SB 53 section 22757.11: "Property"', CA, 'unit:SB53:SB53-0049', '', 'sentences_side_by_side.tsv (the same words in all three prints; not on a card)'),
    ('G10', 'S8828 section 1420: "Property"', NY26, 'unit:S8828:S8828-0044', '4', 'sentences_side_by_side.tsv (the same words in all three prints; not on a card)'),
    ('G11', "Illinois' act Section 5: \"Property\"", IL, 'unit:IL:IL-0033', '4', 'sentences_side_by_side.tsv (the same words in all three prints; not on a card)'),
    ('G12', 'S8828 bill section 2: the repeal of the 2025 Article 44-B and a new one added (page 2, lines 22-26)', NY26, 'unit:S8828:S8828-0014', '2', 'card 1 headline; texts'),
    ('G13', 'S8828 section 1420: the office in the Department of Financial Services', NY26, 'unit:S8828:S8828-0047', '4', 'card 2 foot; long text'),
    ('G14', 'S8828 section 1428: the disclosure statement', NY26, 'unit:S8828:S8828-0123', '8', 'card 2 foot; long text'),
    ('G15', 'S8828 section 1428: the pro rata assessment', NY26, 'unit:S8828:S8828-0133', '8', 'card 2 foot ("a share of the office\'s costs"); long text ("a share of its costs")'),
    ('G16', 'S8828 section 1422: 72 hours', NY26, 'unit:S8828:S8828-0088', '6', 'card 2 foot; long text ("sooner than in California")'),
    ('G17', 'SB 53 section 22757.13: 15 days', CA, 'unit:SB53:SB53-0091', '', 'card 2 foot; long text ("sooner than in California")'),
    ('G18', 'SB 53 section 22757.12: the framework to publish', CA, 'unit:SB53:SB53-0050', '', 'long text'),
    ('G19', 'SB 53 SECTION 1(c): the working group', CA, 'unit:SB53:SB53-0004', '', 'NOTES'),
    ('G20', "SB 53 SECTION 1(o): the Governor's report", CA, 'unit:SB53:SB53-0018', '', 'NOTES'),
    ('G21', 'S8828 section 1420(10): five hundred million dollars (page 3, lines 53-55)', NY26, 'unit:S8828:S8828-0041', '3', 'NOTES'),
    ('G22', 'SB 53 section 22757.11(j): five hundred million dollars ($500,000,000)', CA, 'unit:SB53:SB53-0047', '', 'NOTES'),
    ('G23', "Illinois' act Section 5: $500,000,000", IL, 'unit:IL:IL-0030', '4', 'NOTES'),
    ('D01', 'SB 53 approved and chaptered, 2025-09-29', 'pages/histories/CA-SB53-history.dat', 'Approved by the Governor.', '', 'card 1 crop label; texts'),
    ('D02', 'SB 53 chaptered', 'pages/histories/CA-SB53-history.dat', 'Chaptered by Secretary of State.  Chapter 138, Statutes of 2025.', '', 'card 1 foot'),
    ('D03', 'S6953-B signed 12/19/2025, Chapter 699', 'pages/histories/NY-S6953B-history.html', 'SIGNED CHAP.699', '', 'card 1 bar label; texts'),
    ('D04', 'S8828 signed 03/27/2026, Chapter 96', 'pages/histories/NY-S8828-history.html', 'SIGNED CHAP.96', '', 'card 1 bar label; texts'),
    ('D05', 'Illinois SB 315 approved 7/06/2026, Public Act 104-0538', 'pages/histories/IL-SB315-history.html', 'Governor Approved', '', 'card 1 bar label; texts'),
    ('M01', 'Assembly page of A9449 (same as S8828; sponsor Bores), memo, PRIOR LEGISLATIVE HISTORY', 'pages/new_york_assembly/a9449_summary_actions_memo.html', "This bill is'a chapter amendment to Chapter 699 of the laws of 2025.", '', 'card 1 foot; NOTES point 1'),
    ('M02', 'Assembly page of A9449, memo, PURPOSE OR GENERAL IDEA OF BILL', 'pages/new_york_assembly/a9449_summary_actions_memo.html', 'The purpose of this bill is to effectuate an amendment to Chapter 699 of the laws of 2025 (approval memo 76) relating to implementing a frontier AI framework that establishes safety protocols and discloses potential risks to the State.', '', 'NOTES point 1'),
    ('M03', 'Assembly page of A9449, memo, EFFECTIVE DATE (NOTES only; never in a text or on a card)', 'pages/new_york_assembly/a9449_summary_actions_memo.html', 'This act shall take effect immediately; provided, however that the provisions of sections one, two and four of this act shall take effect on the same date and in the same manner as a chapter of the laws of 2025 amending the general business law relating to the training and use of artificial intelligence frontier models, as proposed in legislative bills numbers S. 6953-B and A. 6453-B, takes effect.', '', 'NOTES point 1 only'),
    ('M04', 'S8828 history: substituted for A9449', 'pages/histories/NY-S8828-history.html', 'substituted for a9449', '', 'NOTES point 1'),
    ('D06', 'S6953-B history: approval memo 76 on its signing day, 12/19/2025 (the memo itself is not held)', 'pages/histories/NY-S6953B-history.html', 'APPROVAL MEMO.76', '', 'NOTES point 1'),
    ('C01', 'Anthropic page, published Sep 8, 2025', E['endorsing_sb53'], 'Anthropic is endorsing SB 53 , the California bill that governs powerful AI systems built by frontier AI developers like Anthropic.', '', 'card 3 (a); long text (title)'),
    ('C09', 'Anthropic page, published Sep 8, 2025: the second sentence', E['endorsing_sb53'], "We’ve long advocated for thoughtful AI regulation and our support for this bill comes after careful consideration of the lessons learned from California's previous attempt at AI regulation (SB 1047).", '', 'card 3 (a), shown whole, not marked'),
    ('C10', 'Anthropic page, published Sep 8, 2025: federal level and a patchwork of state regulations', E['endorsing_sb53'], "While we believe that frontier AI safety is best addressed at the federal level instead of a patchwork of state regulations, powerful AI advancements won’t wait for consensus in Washington.", '', 'card 3 (a), shown whole, not marked; NOTES point 2'),
    ('C02', 'Dario Amodei essay, January 2026 (the sentence before)', E['adolescence'], "California’s SB 53 and New York’s RAISE Act are examples of this kind of legislation, which Anthropic supported and which have successfully passed.", '', 'card 3 (b); long text'),
    ('C03', 'Dario Amodei essay, January 2026', E['adolescence'], "In supporting and helping to craft these laws, we’ve put a particular focus on trying to minimize collateral damage, for example by exempting smaller companies unlikely to produce frontier models from the law.", '', 'card 3 (b); long text'),
    ('C04', 'Anthropic policy page (no date printed)', E['policy_page'], "We publish our own Responsible Scaling Policy and Transparency Hub , and have advocated for laws that require similar transparency, including California’s SB 53, New York’s RAISE Act, Illinois’ SB 315, and the EU Code of Practice .", '', 'card 4 (c); long and medium text'),
    ('C05', 'Anthropic page, published Sep 8, 2025: disclosure requirements', E['endorsing_sb53'], "The working group endorsed an approach of 'trust but verify ’, and Senator Scott Wiener’s SB 53 implements this principle through disclosure requirements rather than the prescriptive technical mandates that plagued last year's efforts.", '', 'NOTES'),
    ('C06', 'Dario Amodei essay, January 2026, footnote 19', E['adolescence'], 'SB 53 and RAISE do not apply at all to companies with under $500M in annual revenue.', '', 'card 3 (b), the footnote as the page sets it, not marked; NOTES'),
    ('C07', 'Anthropic Risk Report: August 2026, PDF page 170', E['risk'], "In the past six months, we were the first frontier developer to endorse Illinois’s SB 315, signed in July.", '170', 'card 4 (d); long text'),
    ('C11', 'Anthropic Risk Report: August 2026, PDF page 170, the next two sentences', E['risk'], "We testified repeatedly in support and publicly opposed a competing bill that would have shielded developers from liability, contrasting with other AI developers. We endorsed Massachusetts legislation that would establish some of the strongest AI safeguards in the country.", '170', 'card 4 (d), shown whole, not marked'),
    ('C08', 'Dario Amodei, post on X, Dec. 7, 2026 (text as held by the desk; not fetched by this entry)', E['post'], "We tried to get the strongest bill we could, and in fact we worked earlier on a stronger draft that was one of the inputs to the bill, but ultimately the bill authors had to compromise in order to get at least one large AI company other than Anthropic “at least to neutral.”", '', 'NOTES point 11 only (held back from the texts in round 2)'),
]
SEARCHES = [
    ("Illinois' act holds no twin of SB 53's \"leading the world\" sentence", IL, ['leading the world', 'remarkable public and private universities'], NY26, 'Illinois has no findings section'),
    ("New York's 2025 text holds no false-statement sentence", NY25, ['materially false or misleading statement'], NY26, ''),
    ("New York's 2025 text holds no $500 million revenue line", NY25, ['five hundred million', '500,000,000', 'gross revenues'], NY26, "its thresholds are compute costs"),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--sources', required=True)
    a = ap.parse_args()
    docs = {d['address']: d for d in rd('record/company_documents.tsv')}
    units = {k: {u['uid']: u for u in rd(p) if u['uid']} for k, p in U.items()}
    out = []
    for cid, what, page, q, pp, used in CLAIMS:
        if q.startswith('unit:'):
            _, k, uid = q.split(':')
            q = units[k][uid]['text']
        if page in docs:
            path = os.path.join(a.sources, docs[page]['kept_outside_the_entry_as'])
            sha = docs[page]['sha256']
            how = 'read on the saved copy kept outside this entry (company document)'
        else:
            path = os.path.join(H, page)
            sha = hashlib.sha256(open(path, 'rb').read()).hexdigest()
            how = 'read on the official file in this entry'
        if hashlib.sha256(open(path, 'rb').read()).hexdigest() != sha:
            raise SystemExit('sha256 differs: ' + cid)
        if alnum(q) not in alnum(page_text(path)):
            raise SystemExit('not on its page: ' + cid + ' ' + q[:60])
        out.append((cid, what, q, page, sha, pp, how + '; found again by script', used))
    with open(os.path.join(H, 'claims.tsv'), 'w', encoding='utf-8') as f:
        f.write('claim\twhat\tquoted_passage\tpage\tsha256\tpdf_page\thow_read\tused_in\n')
        for r in out:
            f.write('\t'.join(r) + '\n')
    with open(os.path.join(H, 'searches.tsv'), 'w', encoding='utf-8') as f:
        f.write('negative\tsearched_page\twords_searched\thits\tcontrol_page\tcontrol_hits\tplanted_control\tplanted_hits\tnote\n')
        for neg, p, words, ctl, note in SEARCHES:
            t, c = alnum(page_text(os.path.join(H, p))), alnum(page_text(os.path.join(H, ctl)))
            hits = sum(t.count(alnum(w)) for w in words)
            chits = sum(c.count(alnum(w)) for w in words)
            planted = 'leading the universe in quantum frontier licensing'
            ph = t.count(alnum(planted)) + c.count(alnum(planted))
            if hits or not chits or ph:
                raise SystemExit('a negative did not hold or its control failed: ' + neg)
            f.write('\t'.join((neg, p, ' | '.join(words), str(hits), ctl, str(chits), planted, str(ph), note)) + '\n')
    print('claims:', len(out), 'searches:', len(SEARCHES))


if __name__ == '__main__':
    main()
