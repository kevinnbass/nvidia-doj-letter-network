#!/usr/bin/env python3
"""make_tables.py: GONE.tsv, CAME_IN.tsv, NUMBERS_SIDE_BY_SIDE.tsv, SEARCHES.tsv, MEMO_SENTENCES.tsv from a run of e1_count.py.
Usage: python3 -I -B scripts/make_tables.py --run <run folder> --out <folder>
Page and line spans: each unit is found again, letters and digits only, in the print's own numbered lines (pdftotext -layout;
margin line numbers and page headers as printed). Kinds are this helper's plain grouping (KIND below), for the reader."""
import argparse, os, re, html, hashlib, sys

HERE = os.path.dirname(os.path.abspath(__file__))
P = os.path.join(os.path.dirname(HERE), 'pages')  # pack edit: the pack's own pages
MEMO26 = os.path.join(P, 'new_york_assembly', 'a9449_summary_actions_memo.html')  # pack edit
MEMO25 = os.path.join(P, 'new_york_assembly', 'a6453_summary_actions_memo.html')  # pack edit


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def stream(path, hdr):
    """letters-and-digits stream of the numbered lines; pos[i] = (page, line)"""
    chars, pos, page = [], [], 1
    for L in open(path, encoding='utf-8').read().split('\n'):
        if re.match(r'^\s+S\. ' + hdr + r'\s+(\d+)\s*$', L):
            page = int(re.match(r'^\s+S\. ' + hdr + r'\s+(\d+)\s*$', L).group(1)); continue
        m = re.match(r'^\s?(\d{1,2}) (.*)$', L)
        if not m:
            continue
        ln = int(m.group(1))
        for ch in re.sub(r'[^a-z0-9]', '', m.group(2).lower()):
            chars.append(ch); pos.append((page, ln))
    return ''.join(chars), pos


def lo(t):
    return re.sub(r'[^a-z0-9]', '', t.lower())


def span(st, unit, page, line):
    s, pos = st
    start = next((i for i, p in enumerate(pos) if p >= (int(page), int(line))), 0)
    k = lo(unit)
    i = s.find(k, start)
    if i < 0:
        return '?'
    a, b = pos[i], pos[i + len(k) - 1]
    return 'p%d l%d-%d' % (a[0], a[1], b[1]) if a[0] == b[0] else 'p%d l%d to p%d l%d' % (a[0], a[1], b[0], b[1])


def hits(st, term):
    s, pos = st
    k = lo(term)
    out, i = [], s.find(k)
    while i >= 0:
        out.append('p%d l%d' % pos[i]); i = s.find(k, i + 1)
    return out


def read_tsv(p):
    L = open(p, encoding='utf-8').read().splitlines()
    h = L[0].split('\t')
    return [dict(zip(h, x.split('\t'))) for x in L[1:]]


# ---- plain kinds of the 2025 article's units (this helper's grouping)
def kind25(uid):
    n = int(uid.split('-')[1])
    if n == 2: return 'the bill section that adds the article (not a provision of the article)'
    if 4 <= n <= 8: return 'definitions: appropriate redactions'
    if n in (9, 10): return 'definitions: artificial intelligence, artificial intelligence model'
    if n in (11, 13, 14, 15, 22, 23, 24, 25): return 'who is covered (frontier model, large developer, compute cost, knowledge distillation)'
    if n == 12: return 'definitions: deploy'
    if 16 <= n <= 21: return 'definitions: critical harm'
    if 28 <= n <= 33: return 'the document a developer must write: the safety and security protocol (its contents)'
    if 34 <= n <= 38: return 'definitions: safety incident'
    if 39 <= n <= 41: return 'definitions: trade secret'
    if 42 <= n <= 49: return 'what a large developer must do before deploying (protocol, retention, publication, transmission, access, test records, safeguards)'
    if n == 50: return 'what a large developer must not do: deploy a model that creates an unreasonable risk of critical harm'
    if n in (51, 52): return 'annual review of the protocol, and publication of a modified protocol'
    if n in (53, 54): return 'incident reporting (to the attorney general and the division of homeland security and emergency services)'
    if n == 55: return 'what a large developer must not do: false or misleading statements'
    if 56 <= n <= 61: return 'who enforces, and penalties and remedies'
    if n in (62, 63, 64): return 'general clauses (duties cumulative, scope, severability)'
    return 'other'


def kind26(uid):
    n = int(uid.split('-')[1])
    if n == 14: return 'the bill section that repeals and re-adds the article (not a provision of the article)'
    if 15 <= n <= 47: return 'definitions and who is covered'
    if 48 <= n <= 60: return 'the frontier AI framework (write, publish, review, update)'
    if 61 <= n <= 74: return 'the transparency report before deploying'
    if 75 <= n <= 77: return 'false or misleading statements'
    if 78 <= n <= 79: return 'redactions'
    if 80 <= n <= 91: return 'incident reporting and internal-use summaries (the office)'
    if 92 <= n <= 103: return 'what the office does with reports; its annual report'
    if 104 <= n <= 113: return 'federal-standard route for incident reporting'
    if n == 114: return 'loss of equity'
    if n in (115, 116): return 'general clauses (duties cumulative, scope)'
    if 117 <= n <= 119: return 'exceptions (colleges and universities; Empire AI consortium)'
    if 120 <= n <= 122: return 'who enforces, and penalties'
    if 123 <= n <= 137: return 'large frontier developer disclosure statement (filing, owners, contacts, assessments, per-day penalty, public list)'
    if n in (138, 139): return 'rulemaking authority of the office'
    return 'other'


NOTE25 = {
    'S6953B-0004': 'The 2026 article holds a redaction rule in other words: § 1421.5 (p5 l31-41 of S8828), "may make redactions ... necessary to protect such frontier developer\'s trade secrets ..."; the term "appropriate redactions" is not in the 2026 print (SEARCHES.tsv).',
    'S6953B-0009': '"Artificial intelligence" is not defined in the 2026 article; it defines "Artificial intelligence model" in other words (§ 1420.2, p2 l44-47).',
    'S6953B-0011': '"compute cost" is not in the 2026 print (SEARCHES.tsv).',
    'S6953B-0014': 'The 2026 print keeps "10º26" as printed (§ 1420.9(a), p3 l46-48) but holds no dollar line on compute (SEARCHES.tsv: "compute cost", "one hundred million dollars").',
    'S6953B-0015': '"knowledge distillation" is not in the 2026 print (SEARCHES.tsv).',
    'S6953B-0023': '"large developer" (without "frontier") is not used in the 2026 article; it defines "large frontier developer" by annual gross revenues (§ 1420.10, p3 l53-55).',
    'S6953B-0024': 'partly: the 2026 article holds an exception for accredited colleges and universities in § 1426.1 (p8 l1-3), in other words.',
    'S6953B-0036': 'partly: the 2026 "critical safety incident" holds "unauthorized access to, modification of, or exfiltration of, the model weights" (§ 1420.4(a), p3 l17-19).',
    'S6953B-0043': '"safety and security protocol" is not in the 2026 print; its document is the "frontier AI framework" (§ 1420.7, § 1421.1) and a "transparency report" (§ 1421.3).',
    'S6953B-0046': '"division of homeland security and emergency services" is not in the 2026 print (SEARCHES.tsv).',
    'S6953B-0050': '"shall not deploy" is not in the 2026 print (SEARCHES.tsv). § 1428.1 of the 2026 print holds a different bar: no large frontier developer may develop, deploy, or operate a frontier model in New York without a current disclosure statement filed with the office and paying the required share (p8 l24-28).',
    'S6953B-0053': 'partly: the 2026 print holds a seventy-two-hour report of a critical safety incident to the office (§ 1422.3(a), p6 l8-14), and a twenty-four-hour disclosure for imminent risk of death or serious physical injury (§ 1422.3(b), p6 l15-20).',
    'S6953B-0054': 'Its three items (date, reasons, short and plain statement) stand in the 2026 print as contents of the office\'s reporting mechanism (§ 1422.1(a)-(c), p5 l42-48); the unit as a whole is under 20%.',
    'S6953B-0055': 'The 2026 article holds false-statement bars in other words (§ 1421.4(a), p5 l23-28) with a good-faith carve-out (§ 1421.4(b), p5 l29-30).',
    'S6953B-0056': 'partly: the attorney general\'s civil action stands in § 1427.1 of the 2026 print (p8 l7-16).',
    'S6953B-0057': 'KEPT BY THE MEASURE (66.7%) BUT THE NUMBERS DIFFER: 2025 "ten million dollars" / "thirty million dollars"; 2026 "one million dollars" / "three million dollars" (§ 1427.1, p8 l7-10). See NUMBERS_SIDE_BY_SIDE.tsv.',
    'S6953B-0058': 'KEPT BY THE MEASURE (53.3%: the shared run is "of section fourteen hundred twenty-one of this article") BUT "injunctive or declaratory relief" is not in the 2026 print (SEARCHES.tsv: "injunctive", "declaratory").',
    'S6953B-0064': 'Not in the 2026 ARTICLE; a severability clause stands in S8828 bill § 4 (outside the article, p9 l33-39), share against the whole S8828 in column share_vs_whole_S8828_pct.',
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--run', required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    root = os.path.join(a.run, 'overlap_root', 'texts')
    st25 = stream(os.path.join(root, 's6953b_layout.txt'), r'6953--B')
    st26 = stream(os.path.join(root, 's8828_layout.txt'), r'8828')
    # whole-S8828 shares for the 2025 units (all parts), no name swap, with the copied overlap.py functions
    sys.argv = ['x', '--out', os.path.join(a.run, 'scratch_whole')]
    import importlib.util
    src = open(os.path.join(HERE, 'overlap.py'), encoding='utf-8').read().rstrip()[:-len('main()')]
    os.environ['OVERLAP_ROOT'] = os.path.join(a.run, 'overlap_root')
    sys.argv = ['overlap.py', os.path.join(a.run, 'overlap_root', 'scratch')]
    g = {'__name__': 'ov'}
    exec(compile(src, 'overlap.py', 'exec'), g)
    g['SWAPS'] = []
    u25 = [u for u in g['parse_ny'](os.path.join(root, 's6953b_layout.txt'), 'S6953B') if u['kind'] == 'UNIT' and u['part'] == 'ARTICLE']
    u26all = [u for u in g['parse_ny'](os.path.join(root, 's8828_layout.txt'), 'S8828') if u['kind'] == 'UNIT']
    whole = {u['uid']: (t['uid'], t['sec_label'], s) for u, t, s in g['best'](u25, u26all)}

    def W(name, header, rows):
        with open(os.path.join(a.out, name), 'w', encoding='utf-8') as fh:
            fh.write('\t'.join(header) + '\n')
            for r in rows:
                fh.write('\t'.join(str(x).replace('\t', ' ') for x in r) + '\n')

    os.makedirs(a.out, exist_ok=True)
    # ---- GONE
    r25 = read_tsv(os.path.join(a.run, 'UNITS_2025_AGAINST_2026.tsv'))
    gone = []
    for r in r25:
        sh = float(r['share_pct'])
        if r['class'] in ('its own', 'partly') or r['uid_2025'] in ('S6953B-0057', 'S6953B-0058'):
            rt = ('no twin in the 2026 article (its own, under 20%)' if r['class'] == 'its own' else
                  'partly (20% to under 50%)' if r['class'] == 'partly' else 'kept by the measure, but a printed item of it is not in the 2026 print')
            wu, ws, wsh = whole[r['uid_2025']]
            twin = ('%s %s' % (r['best_twin_2026'], r['section_2026'])) if sh > 0 else 'none (no shared run of six words)'
            gone.append((r['uid_2025'], rt, kind25(r['uid_2025']), r['section_2025'], span(st25, r['unit_2025'], r['page'], r['line']), r['n_words'],
                         r['share_pct'], twin, '%.1f' % (wsh * 100), ('%s %s' % (wu, ws)) if wsh > 0 else 'none',
                         NOTE25.get(r['uid_2025'], ''), r['unit_2025']))
    W('GONE.tsv', ['uid_2025', 'row_type', 'kind', 'section_2025', 'page_lines_in_S6953-B_print', 'n_words', 'share_vs_2026_article_pct',
                   'best_twin_2026', 'share_vs_whole_S8828_pct', 'best_twin_whole_S8828', 'note', 'sentence_whole_as_printed'], gone)
    # ---- CAME_IN
    tw = read_tsv(os.path.join(a.run, 'THREE_WAY.tsv'))
    came = []
    for r in tw:
        if r['class_vs_2025_article'] in ('its own', 'partly'):
            pc = r['class_vs_sb53_published']
            ca = ('stands in California\'s words (%s)' % pc if pc in ('the same words', 'mostly the same words') else
                  'partly in California\'s words' if pc == 'partly' else 'stands in neither (New York\'s own against SB 53)')
            came.append((r['uid_2026'], 'no twin in the 2025 article' if r['class_vs_2025_article'] == 'its own' else 'partly (20% to under 50%) against the 2025 article',
                         kind26(r['uid_2026']), r['section_2026'], span(st26, r['unit_2026'], r['page'], r['line']), r['n_words'],
                         r['share_vs_2025_pct'], ca, r['share_vs_sb53_pct_published'], r['best_sb53_uid'] + ' ' + r['sb53_section'], r['unit_2026']))
    W('CAME_IN.tsv', ['uid_2026', 'row_type', 'kind', 'section_2026', 'page_lines_in_S8828_print', 'n_words', 'share_vs_2025_article_pct',
                      'against_SB53_published_class', 'share_vs_sb53_pct_published', 'best_sb53_twin', 'sentence_whole_as_printed'], came)
    # summary of CAME_IN by kind and California class
    from collections import Counter
    c = Counter((x[2], x[7].split(' (')[0]) for x in came)
    W('CAME_IN_BY_KIND.tsv', ['kind', 'against_SB53', 'units'], sorted((k, v, n) for (k, v), n in c.items()))
    cg = Counter(x[2] for x in gone if x[1].startswith('no twin') or x[1].startswith('partly'))
    W('GONE_BY_KIND.tsv', ['kind', 'units_no_twin_or_partly'], sorted(cg.items()))
    # ---- searches with controls
    terms = ['safety and security protocol', 'frontier AI framework', 'transparency report', 'disclosure statement', 'large developer',
             'large frontier developer', 'compute cost', 'one hundred million dollars', 'five million dollars', 'five hundred million dollars',
             'gross revenues', 'knowledge distillation', 'shall not deploy', 'unreasonable risk', 'audit', 'auditor', 'third part',
             'injunctive', 'declaratory', 'attorney general', 'division of homeland security and emergency services',
             'department of financial services', 'superintendent', 'seventy-two hours', 'twenty-four hours', 'thirty days', 'five years',
             'every three months', 'every two years', 'once per year', 'annual review', 'ten million dollars', 'thirty million dollars',
             'one million dollars', 'three million dollars', 'one thousand dollars', 'civil penalty', 'one hundred or more people',
             'fifty people', 'one billion dollars', '10º26', 'appropriate redactions', 'trade secret', 'safeguards', 'whistleblow', 'internal use', 'assess',
             'ZZQ planted control 9471']
    srows = []
    for t in terms:
        h25, h26 = hits(st25, t), hits(st26, t)
        srows.append((t, len(h25), ' '.join(h25), len(h26), ' '.join(h26)))
    W('SEARCHES.tsv', ['term (searched letters and digits only, case folded, across line ends, numbered lines of the print)',
                       'hits_S6953-B', 'where_S6953-B', 'hits_S8828', 'where_S8828'], srows)
    # ---- memo sentences
    rows = []
    for path, bill in ((MEMO26, 'A9449 (2026; same as S8828)'), (MEMO25, 'A6453-B (2025; same as S6953-B)')):
        s = open(path, encoding='utf-8').read()
        t = re.sub(r'<br\s*/?>', '\n', s); t = re.sub(r'</p>|</div>|</pre>', '\n', t); t = re.sub(r'<[^>]+>', '', t); t = html.unescape(t)
        t = t[t.find('NEW YORK STATE ASSEMBLY'):]
        heads = ['TITLE OF BILL:', 'PURPOSE OR GENERAL IDEA OF BILL:', 'SUMMARY OF PROVISIONS:', 'JUSTIFICATION:', 'PRIOR LEGISLATIVE HISTORY:',
                 'FISCAL IMPLICATIONS FOR STATE AND LOCAL GOVERNMENTS:', 'EFFECTIVE DATE:']
        idx = [(t.find(h), h) for h in heads]
        for j, (i, h) in enumerate(idx):
            end = idx[j + 1][0] if j + 1 < len(idx) else t.find('Go to top')
            body = t[i + len(h):end]
            want = (h in ('PURPOSE OR GENERAL IDEA OF BILL:', 'SUMMARY OF PROVISIONS:', 'JUSTIFICATION:', 'PRIOR LEGISLATIVE HISTORY:') if bill.startswith('A9449')
                    else h in ('PURPOSE OR GENERAL IDEA OF BILL:', 'SUMMARY OF PROVISIONS:'))
            if not want and not (bill.startswith('A6453') and h == 'JUSTIFICATION:'):
                continue
            paras = [re.sub(r'\s+', ' ', p).strip() for p in re.split(r'\n\s*\n', body) if p.strip()]
            for p in paras:
                if not want:  # A6453 JUSTIFICATION: only its statement of what the bill does, and the paragraph naming Anthropic (beyond the task)
                    if not (p.startswith('Our laws') or p.startswith('1.') or p.startswith('2.') or p.startswith('3.') or 'Anthropic, warned' in p or 'Anthropic also' in p):
                        continue
                    note = 'A6453 JUSTIFICATION: what the bill does, in the memo\'s words' if not 'Anthropic' in p else 'BEYOND THE TASK: the A6453 JUSTIFICATION paragraph that names Anthropic (for the lane; not a statement of why the 2026 bill changed the article)'
                else:
                    note = ''
                found = re.sub(r'\s+', ' ', t).find(p) >= 0
                rows.append((bill, h.rstrip(':'), p, 'found again in the page text: %s' % ('yes' if found else 'NO'), note, os.path.relpath(path, a.out), sha(path)))
    W('MEMO_SENTENCES.tsv', ['memo', 'section', 'text_whole_as_on_the_page (line breaks joined; hyphen breaks as printed)', 'check', 'note', 'page', 'sha256'], rows)
    print('tables written', a.out)


main()
