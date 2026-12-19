#!/usr/bin/env python3
"""make_tables.py: writes the entry's tables from the count run (build/h1_count.py) and the two readers' point-by-point tables.
  python3 -I -B tools/make_tables.py --run <h1_count --out folder> --reader-a <tsv> [--reader-b <tsv>] [--records <folder>]
What it does, all from the files of this entry:
 1. tables/prints.tsv, first_print.tsv, first_print_counts.tsv, shares_by_print.tsv, second_measure.tsv, count_controls.txt:
    the count run's own files (the run is made from pages/ by build/h1_count.py; the ladder compares it to the record's).
 2. tables/framework_point_by_point.tsv: both readers side by side; the DRAWN verdict is the weaker of the two
    (IN THE LAW > IN THE LAW IN PART > NOT IN THE LAW / THE LAW GOES ANOTHER WAY) and the DRAWN first print the later;
    each drawn first print re-found: every marker phrase of the point stands in that print and is absent from every earlier
    print (the prints read from their XML, processing instructions removed, tags stripped, spaces joined).
 3. tables/framework_count.tsv and counts.tsv, recomputed from those tables.
 4. claims.tsv: every quotation of the texts and cards, found again in its document by script: an analysis in its .docx
    (word/document.xml), a print in its XML, a company document in its saved copy (when --sources is given; else "not checked here").
 5. searches.tsv: the searches of the analyses (source, sponsors, support lists), each with its control and a planted name.
 6. the record's analyses tables, copied: analyses.tsv, analyses_summary.tsv, authors_and_history.tsv, beyond_the_framework.tsv."""
import argparse, csv, html, os, re, shutil, zipfile
K = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T = os.path.join(K, 'tables')
SB = os.path.join(K, 'pages', 'california', 'sb53')
ORDER = {'IN THE LAW': 3, 'IN THE LAW IN PART': 2, 'THE LAW GOES ANOTHER WAY': 1, 'NOT IN THE LAW': 0}
HELD = ('IN THE LAW', 'IN THE LAW IN PART')
PRINTS = [('P01', '2025-01-07', 'PRINT__2025-01-07__Introduced__version_99.xml'), ('P02', '2025-02-27', 'PRINT__2025-02-27__Amended_Senate__version_98.xml'),
          ('P03', '2025-03-27', 'PRINT__2025-03-27__Amended_Senate__version_97.xml'), ('P04', '2025-05-23', 'PRINT__2025-05-23__Amended_Senate__version_96.xml'),
          ('P05', '2025-07-08', 'PRINT__2025-07-08__Amended_Assembly__version_95.xml'), ('P06', '2025-07-17', 'PRINT__2025-07-17__Amended_Assembly__version_94.xml'),
          ('P07', '2025-09-02', 'PRINT__2025-09-02__Amended_Assembly__version_93.xml'), ('P08', '2025-09-05', 'PRINT__2025-09-05__Amended_Assembly__version_92.xml'),
          ('P09', '2025-09-17', 'PRINT__2025-09-17__Enrolled__version_91.xml'), ('P10', '2025-09-29', 'PRINT__2025-09-29__Chaptered__version_90.xml')]
BY_DATE = {d: k for k, d, f in PRINTS}


def rd(p):
    with open(p, encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE))


def rdq(p):
    """A table written with CSV quoting (the readers' tables: a cell with a quotation mark is quoted, its marks doubled)."""
    with open(p, encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f, delimiter='\t'))


def wr(p, cols, rows):
    with open(p, 'w', encoding='utf-8') as f:
        f.write('\t'.join(cols) + '\n')
        for r in rows:
            f.write('\t'.join(str(r.get(c, '')).replace('\t', ' ').replace('\n', ' ') for c in cols) + '\n')


def norm(s):
    s = s.replace('\u2019', "'").replace('\u2018', "'").replace('\u201c', '"').replace('\u201d', '"').replace('\u00a0', ' ').replace('\u200b', '')
    return re.sub(r'\s+', ' ', s).strip()


def print_text(fname):
    s = open(os.path.join(SB, fname), encoding='utf-8').read()
    s = s[s.find('<caml:Bill '):]
    s = re.sub(r'<\?xm-.*?\?>', '', s, flags=re.S)
    return norm(html.unescape(re.sub(r'<[^>]+>', ' ', s)))


def docx_paragraphs(path):
    x = zipfile.ZipFile(path).read('word/document.xml').decode('utf-8')
    out = []
    for p in re.findall(r'<w:p[ >].*?</w:p>', x, re.S):
        p = re.sub(r'<w:(br|tab|cr)\b[^>]*/>', '<w:t> </w:t>', p)  # a line break or tab is a space between words
        t = ''.join(re.findall(r'<w:t(?:\s[^>]*)?>(.*?)</w:t>', p, re.S))
        out.append(norm(html.unescape(t)))
    return out


def docx_text(path):
    return ' '.join(docx_paragraphs(path))


def first_with(markers, texts):
    """The first print (in date order) in which every marker regex stands, and whether every earlier print lacks the full set."""
    for i, (k, d, f) in enumerate(PRINTS):
        if all(re.search(m, texts[k]) for m in markers):
            return k, d
    return '', ''


def markers_of(s):
    s = re.sub(r'\[absent in every earlier print\]', '', s or '').strip()
    return [m.strip() for m in s.split(';') if m.strip()]


def date_in(r, names):
    for n in names:
        m = re.search(r'(20\d\d-\d\d-\d\d)', r.get(n, '') or '')
        if m:
            return m.group(1)
    return ''


def reader_b(path):
    """Reader B's table, columns found by name: the point id (first column), the verdict, the first print's date."""
    rows = rdq(path)
    if not rows:
        return {}
    cols = list(rows[0].keys())
    vcol = next(c for c in cols if 'verdict' in c.lower())
    dcols = [c for c in cols if 'first' in c.lower() and ('date' in c.lower() or 'print' in c.lower())]
    mcols = [c for c in cols if 'marker' in c.lower()]
    out = {}
    for r in rows:
        v = (r[vcol] or '').strip().upper()
        v = next((k for k in sorted(ORDER, key=len, reverse=True) if v.startswith(k)), v)
        mk = re.search(r'"([^"]+)"', r.get(mcols[0], '') if mcols else '')
        rcol = next((c for c in cols if c.lower().startswith('report')), '')
        out[r[cols[0]].strip()] = dict(verdict=v, date=date_in(r, dcols), marker=(mk.group(1) if mk else ''),
                                       report=(r.get(rcol, '') or '').strip())
    return out


def rename_header(head):
    """its_date / its_kind after first_print_the_same_words become its_date_same_words / its_kind_same_words; after
    first_print_mostly_or_better, its_date_mostly / its_kind_mostly."""
    out, tag = [], ''
    for c in head.split('\t'):
        if c == 'first_print_the_same_words':
            tag = '_same_words'
        elif c == 'first_print_mostly_or_better':
            tag = '_mostly'
        out.append(c + tag if c in ('its_date', 'its_kind') else c)
    return '\t'.join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--run', required=True)
    ap.add_argument('--reader-a', required=True)
    ap.add_argument('--reader-b', default='')
    ap.add_argument('--records', default='')
    ap.add_argument('--sources', default='')
    a = ap.parse_args()
    os.makedirs(T, exist_ok=True)
    for src, dst in (('PRINTS.tsv', 'prints.tsv'), ('FIRST_PRINT.tsv', 'first_print.tsv'), ('FIRST_PRINT_COUNTS.tsv', 'first_print_counts.tsv'),
                     ('SHARES_BY_PRINT.tsv', 'shares_by_print.tsv'), ('SECOND_MEASURE.tsv', 'second_measure.tsv'),
                     ('CONTROLS_AND_LOG.txt', 'count_controls.txt'), ('FRAMEWORK_POINTS_AGAINST_THE_LAW.tsv', 'framework_units_against_the_law.tsv')):
        shutil.copyfile(os.path.join(a.run, src), os.path.join(T, dst))
    # round 2: the count run's FIRST_PRINT.tsv names two columns its_date and two its_kind; the entry's copy names each once
    # (header line only; every row byte for byte the run's; the ladder compares the rows with the run's and the record's)
    fpp = os.path.join(T, 'first_print.tsv')
    raw = open(fpp, encoding='utf-8', newline='').read()
    head, rest = raw.split('\n', 1)
    open(fpp, 'w', encoding='utf-8', newline='').write(rename_header(head) + '\n' + rest)
    texts = {k: print_text(f) for k, d, f in PRINTS}

    # ---- 2. the two readers, side by side, and the drawn reading
    A = rdq(a.reader_a)
    B = reader_b(a.reader_b) if a.reader_b and os.path.exists(a.reader_b) else {}
    shutil.copyfile(a.reader_a, os.path.join(T, 'reader_a_framework_point_by_point.tsv'))
    if B:
        shutil.copyfile(a.reader_b, os.path.join(T, 'reader_b_framework_point_by_point.tsv'))
        lnf = os.path.join(os.path.dirname(a.reader_b), 'LAW_NOT_IN_FRAMEWORK.tsv')
        if os.path.exists(lnf):
            shutil.copyfile(lnf, os.path.join(T, 'beyond_the_framework_reader_b.tsv'))
    rows = []
    for r in A:
        p = r['point']
        va, da = r['verdict'].strip(), r['first_print_date'].strip()
        b = B.get(p, {})
        vb, db = b.get('verdict', ''), b.get('date', '')
        vd = va if not vb else min((va, vb), key=lambda v: ORDER.get(v, -1))
        db = db if vb in HELD else ''
        dd = '' if vd not in HELD else max([x for x in (da, db) if x] or [''])
        mk = markers_of(r['first_print_marker'])
        found_k, found_d = first_with(mk, texts) if mk else ('', '')
        if vd in HELD:
            if dd == da:
                chk = 'PASS' if found_d == da else f'FAIL (markers first stand in {found_d or "no print"})'
            else:
                # the later print is reader B's: reader B's marker phrase (as it wrote it; case ignored) is re-found
                kb, dbb = first_with(['(?i)' + re.escape(b['marker'])], texts) if b.get('marker') else ('', '')
                chk = ('PASS (reader B\'s marker: "' + b['marker'] + '")') if dbb == dd else f'FAIL (reader B\'s marker first stands in {dbb or "no print"})'
        else:
            chk = 'not held: no first print'
        rows.append(dict(point=p, framework_words=r['framework_words'], law_section=r['law_section'],
                         reader_a_verdict=va, reader_a_first_print_date=da, reader_b_verdict=vb or 'NOT LANDED',
                         reader_b_first_print_date=(db if vb in HELD else '') if vb else 'NOT LANDED',
                         readers_agree=('' if not vb else ('yes' if (va == vb and (da == db or va not in HELD)) else 'no')),
                         drawn_verdict=vd, drawn_first_print=BY_DATE.get(dd, ''), drawn_first_print_date=dd,
                         before_or_after_20250707=('' if not dd else ('before' if dd < '2025-07-07' else 'on or after')),
                         marker_reader_a=r['first_print_marker'], marker_check=chk,
                         report_20250617_holds='', how_sure_reader_a=r['how_sure'], why_a_reader_could_differ=r['why_a_reader_could_differ']))
    # the report's nine, from reader A's count row (its page and sentence stand in reader A's column report_20250617)
    fc_a = {x['measure']: x for x in rd(os.path.join(os.path.dirname(a.reader_a), 'FRAMEWORK_COUNT.tsv'))}
    rep = fc_a['points the report of June 17, 2025 already holds (whole or in part)']['points'].split()
    for r in rows:
        r['report_20250617_holds'] = 'yes' if r['point'] in rep else 'no'
        rb = B.get(r['point'], {}).get('report', '')
        r['report_20250617_holds_reader_b'] = ('NOT LANDED' if not B else ('yes' if re.match(r'(?i)^(yes|in part)', rb) else 'no'))
    cols = list(rows[0].keys())
    wr(os.path.join(T, 'framework_point_by_point.tsv'), cols, rows)

    # ---- the drawn count, point by point
    FC = []
    for v in ('IN THE LAW', 'IN THE LAW IN PART', 'NOT IN THE LAW', 'THE LAW GOES ANOTHER WAY'):
        FC.append(dict(measure='drawn verdict: ' + v, count=sum(r['drawn_verdict'] == v for r in rows), points=' '.join(r['point'] for r in rows if r['drawn_verdict'] == v)))
    for k, d, f in PRINTS:
        ps = [r['point'] for r in rows if r['drawn_first_print'] == k]
        if ps:
            FC.append(dict(measure=f'held, first standing in the print dated {d} ({k})', count=len(ps), points=' '.join(ps)))
    FC.append(dict(measure='points where the two readers differ', count=sum(r['readers_agree'] == 'no' for r in rows), points=' '.join(r['point'] for r in rows if r['readers_agree'] == 'no')))
    wr(os.path.join(T, 'framework_count.tsv'), ['measure', 'count', 'points'], FC)

    # ---- 3. the count
    C = []

    def cnt(key, value, unit, how):
        C.append(dict(key=key, value=value, unit=unit, how=how))
    held = [r for r in rows if r['drawn_verdict'] in HELD]
    cnt('fw_points', len(rows), "numbered points of Anthropic's framework", 'rows of tables/framework_point_by_point.tsv')
    cnt('fw_whole', sum(r['drawn_verdict'] == 'IN THE LAW' for r in rows), 'points', 'drawn_verdict = IN THE LAW')
    cnt('fw_part', sum(r['drawn_verdict'] == 'IN THE LAW IN PART' for r in rows), 'points', 'drawn_verdict = IN THE LAW IN PART')
    cnt('fw_held', len(held), 'points held by the law whole or in part', 'drawn_verdict IN THE LAW or IN THE LAW IN PART')
    cnt('fw_not', sum(r['drawn_verdict'] not in HELD for r in rows), 'points not in the law', 'drawn_verdict NOT IN THE LAW or THE LAW GOES ANOTHER WAY')
    for k, d, f in PRINTS:
        cnt('fw_first_' + k, sum(r['drawn_first_print'] == k for r in held), f'points first standing in the print dated {d}', 'drawn_first_print')
    cnt('fw_held_before_20250707', sum(r['before_or_after_20250707'] == 'before' for r in held), 'points', 'drawn_first_print_date before 2025-07-07')
    cnt('fw_held_on_or_after_20250707', sum(r['before_or_after_20250707'] == 'on or after' for r in held), 'points', 'drawn_first_print_date on or after 2025-07-07')
    cnt('report_holds_reader_a', sum(r['report_20250617_holds'] == 'yes' for r in rows), 'points the report of June 17, 2025 holds whole or in part', "reader A")
    cnt('report_holds_reader_b', sum(r['report_20250617_holds_reader_b'] == 'yes' for r in rows), 'points the report of June 17, 2025 holds whole or in part', "reader B (yes or in part)")
    cnt('report_holds_floor', sum(r['report_20250617_holds'] == 'yes' and r['report_20250617_holds_reader_b'] in ('yes', 'NOT LANDED') for r in rows),
        'points BOTH readers find in the report of June 17, 2025, whole or in part (a floor)', 'both readers')
    p05 = [r for r in rows if r['drawn_first_print'] == 'P05' and r['drawn_verdict'] in HELD]
    cnt('fw_first_P05_in_report_both', sum(r['report_20250617_holds'] == 'yes' and r['report_20250617_holds_reader_b'] == 'yes' for r in p05),
        'of the points first standing in the print dated 2025-07-08, those BOTH readers find in the report of June 17, 2025, whole or in part',
        'framework_point_by_point.tsv report_20250617_holds and report_20250617_holds_reader_b, both yes: ' +
        ' '.join(r['point'] for r in p05 if r['report_20250617_holds'] == 'yes' and r['report_20250617_holds_reader_b'] == 'yes'))
    cnt('fw_first_P05_in_report_reader_a', sum(r['report_20250617_holds'] == 'yes' for r in p05),
        'of the points first standing in the print dated 2025-07-08, those reader A finds in the report of June 17, 2025', 'report_20250617_holds yes')
    cnt('readers_differ', sum(r['readers_agree'] == 'no' for r in rows), 'points where the two readers differ', 'readers_agree = no')
    cnt('reader_b_landed', 1 if B else 0, '1 if the second reader\'s table was read', 'file present')
    # reader A's and reader B's own headline numbers
    for nm, src in (('a', None), ('b', B)):
        if nm == 'a':
            hv = [(r['reader_a_verdict'], r['reader_a_first_print_date']) for r in rows]
        elif B:
            hv = [(r['reader_b_verdict'], r['reader_b_first_print_date']) for r in rows]
        else:
            continue
        cnt(f'reader_{nm}_held', sum(v in HELD for v, d in hv), 'points', f'reader {nm.upper()} alone')
        cnt(f'reader_{nm}_first_P05', sum(v in HELD and d == '2025-07-08' for v, d in hv), 'points', f'reader {nm.upper()} alone')
    fp = rd(os.path.join(T, 'first_print.tsv'))
    cnt('law_units', len(fp), 'sentences and numbered items of the law as chaptered', 'rows of tables/first_print.tsv')
    for k, d, f in PRINTS:
        cnt('law_first_' + k, sum(r['first_print_the_same_words'] == k for r in fp), f'law units first standing, in the same words, in the print dated {d}', 'first_print.tsv column first_print_the_same_words')
    cnt('law_before_20250617', sum(r['first_print_the_same_words'] in ('P01', 'P02', 'P03', 'P04') for r in fp), 'law units first standing in a print dated before June 17, 2025', 'first_print.tsv its_date (the first one)')
    cnt('law_findings_section1', sum(r['part'] == 'FINDINGS' for r in fp), 'law units of SECTION 1 (findings)', 'first_print.tsv part')
    fwu = rd(os.path.join(T, 'framework_units_against_the_law.tsv'))
    cnt('fw_units', len(fwu), "units of the framework's text (its points, sentence by sentence)", 'rows of tables/framework_units_against_the_law.tsv')
    sm = rd(os.path.join(T, 'shares_by_print.tsv'))
    cnt('sb1047_same_in_law', sum(1 for r in fp if float(r['best_share_pct_in_sb1047_enrolled'] or 0) >= 90), 'law units in the same words in SB 1047 as enrolled', 'first_print.tsv best_share_pct_in_sb1047_enrolled >= 90')
    cnt('sb1047_same_in_law_calcompute', sum(1 for r in fp if float(r['best_share_pct_in_sb1047_enrolled'] or 0) >= 90 and r['section'].startswith('SEC. 3')), 'of those, in SEC. 3 (CalCompute)', 'first_print.tsv section SEC. 3')
    cnt('law_units_in_framework_same_or_mostly', sum(1 for r in fp if float(r['best_share_pct_in_framework'] or 0) >= 50), 'law units with half or more of their words in the framework', 'first_print.tsv best_share_pct_in_framework >= 50')
    sec = rd(os.path.join(T, 'second_measure.tsv'))
    for r in sec:
        if r['print'] == 'P10' and r['against'] == 'framework':
            cnt('five_word_in_framework', r['found_in_document'], "of the law's five-word sequences found in the framework", 'second_measure.tsv P10 framework')
            cnt('five_word_total', r['five_word_sequences'], "five-word sequences of the law", 'second_measure.tsv P10')

    # ---- 4. claims: quotations found again in their documents
    an = lambda i: next(os.path.join(SB, f) for f in sorted(os.listdir(SB)) if f.endswith(f'id_{i}.docx'))
    pr = lambda k: os.path.join(SB, dict((x, f) for x, d, f in PRINTS)[k])
    Q = [
        ('Q-A1', 'analysis', an(390544), 'Assembly Privacy and Consumer Protection, hearing July 16, 2025 (print of July 8)',
         'Under the amendments, a "large developer" must also have annual gross revenues exceeding $100,000,000, a threshold recently referenced by Anthropic in its description of their transparency framework.'),
        ('Q-A1b', 'analysis', an(390563), 'the same analysis, second copy',
         'Under the amendments, a "large developer" must also have annual gross revenues exceeding $100,000,000, a threshold recently referenced by Anthropic in its description of their transparency framework.'),
        ('Q-A1p', 'analysis', an(390544), 'the same analysis, the sentence before Q-A1',
         'In response to these concerns, the author has agreed to amendments that add a second threshold to better define the intended scope.'),
        ('Q-A1pb', 'analysis', an(390563), 'the same analysis, second copy, the sentence before Q-A1b',
         'In response to these concerns, the author has agreed to amendments that add a second threshold to better define the intended scope.'),
        ('Q-A0', 'analysis', an(390544), 'the same analysis, its first line', 'Date of Hearing: July 16, 2025'),
        ('Q-A2', 'analysis', an(390544), 'Assembly Privacy and Consumer Protection, hearing July 16, 2025', 'This bill seeks to implement the recommendations of the Working Group Report.'),
        ('Q-A3', 'analysis', an(387496), 'Senate Floor Analyses, third reading (print of May 23, 2025)', 'SOURCE: Economic Security California Action Encode Secure AI Project'),
        ('Q-A3b', 'analysis', an(402127), 'Senate Floor Analyses, unfinished business (the table dates it Sept. 29, 2025 by amendment)', 'SOURCE: Economic Security California Action Encode Secure AI Project'),
        ('Q-A4', 'analysis', an(391061), 'Assembly Appropriations (print of July 17, 2025)',
         'This bill integrates recommendations of the working group, modified elements of SB 1047, and input from other stakeholders to create a regulatory regime for foundation AI models.'),
        ('Q-A5', 'analysis', an(393225), 'Assembly Privacy and Consumer Protection, hearing Sept. 11, 2025 (print of Sept. 5): support list', 'Anthropic Pbc'),
        ('Q-A6', 'analysis', an(393225), 'Assembly Privacy and Consumer Protection, hearing Sept. 11, 2025 (print of Sept. 5)',
         'The bill is supported by a large coalition of civil society, labor, AI safety groups, and Anthropic, a frontier model developer.'),
        ('Q-A7', 'analysis', an(393377), 'Assembly floor analysis (print of Sept. 5, 2025): arguments in support', 'Anthropic, writes in support:'),
        ('Q-A7b', 'analysis', an(393225), 'Assembly Privacy and Consumer Protection, hearing Sept. 11, 2025: arguments in support', 'Anthropic, writes in support:'),
        ('Q-A8', 'analysis', an(390544), 'the same analysis as Q-A1: the name of the group as this committee prints it', 'Encode Justice'),
        ('Q-B6', 'print', pr('P01'), 'introduced print of Jan. 7, 2025', 'the findings of the Joint California Policy Working Group on AI Frontier Models'),
        ('Q-B7', 'print', pr('P07'), 'print of Sept. 2, 2025', 'five hundred million dollars ($500,000,000)'),
        ('Q-B1', 'print', pr('P06'), 'print of July 17, 2025, 22757.12(e)',
         'A large developer shall not make a materially false or misleading statement about catastrophic risk from its foundation models, its management of catastrophic risk, or its implementation of or compliance with its safety and security protocol.'),
        ('Q-B2', 'print', pr('P06'), 'print of July 17, 2025, 22757.16(a)(1)(B)(i)',
         'If the violation is a first violation subject to a civil penalty pursuant to subparagraph (A), a large developer shall be provided with a 30-day period to cure the violation after notification by the Attorney General.'),
        ('Q-B2b', 'print', pr('P07'), 'print of Sept. 2, 2025', 'a large developer shall be provided with a 30-day period to cure the violation after notification by the Attorney General.'),
        ('Q-B3s', 'print', pr('P06'), 'print of July 17, 2025, 22757.11 (the words card 2 quotes)', 'annual gross revenues in excess of one hundred million dollars ($100,000,000)'),
        ('Q-B8', 'print', pr('P05'), 'print of July 8, 2025, 22757.12(e): the bar on false statements as it first stands',
         'A large developer shall not make a materially false or misleading statement about catastrophic risk from its foundation models or its management of catastrophic risk.'),
        ('Q-B3', 'print', pr('P06'), 'print of July 17, 2025, 22757.11(g)(1)(A)(ii)', 'The person had annual gross revenues in excess of one hundred million dollars ($100,000,000) in the preceding calendar year.'),
        ('Q-B4', 'print', pr('P10'), 'chaptered print, 22757.11(j)',
         '"Large frontier developer" means a frontier developer that together with its affiliates collectively had annual gross revenues in excess of five hundred million dollars ($500,000,000) in the preceding calendar year.'),
        ('Q-B5', 'print', pr('P10'), 'chaptered print, 22757.12(e)(1)(B)',
         'A large frontier developer shall not make a materially false or misleading statement about its implementation of, or compliance with, its frontier AI framework.'),
    ]
    absent = [('Q-N1', 'print', pr(k), f'print {k}: the cure is absent', '30-day period to cure') for k in ('P01', 'P02', 'P03', 'P04', 'P05', 'P08', 'P09', 'P10')]
    absent += [('Q-N2', 'print', pr(k), f'print {k}: the $100,000,000 revenue line is absent', 'annual gross revenues') for k in ('P01', 'P02', 'P03', 'P04', 'P05')]
    absent += [('Q-N3', 'print', pr(k), f'print {k}: the ban on false statements about compliance is absent', 'implementation of or compliance with') for k in ('P01', 'P02', 'P03', 'P04', 'P05')]
    absent += [('Q-N4', 'print', pr('P05'), 'print P05 (July 8, 2025): the revenue line card 2 quotes is absent', 'annual gross revenues in excess of one hundred million dollars ($100,000,000)')]
    absent += [('Q-N0', 'analysis', an(390544), 'planted control: a sentence no analysis holds', 'a threshold recently referenced by Openai in its description')]
    CL = []
    for cid, kind, path, where, s in Q + absent:
        hay = docx_text(path) if kind == 'analysis' else texts[next(k for k, d, f in PRINTS if f == os.path.basename(path))]
        found = norm(s) in hay
        want = not cid.startswith('Q-N')
        CL.append(dict(id=cid, kind=kind, document=os.path.relpath(path, K), where=where, sentence=s, found_by_script='yes' if found else 'no',
                       expected='found' if want else 'absent', ok='yes' if found == want else 'NO',
                       note='SOURCE line: the three names stand on three lines under SOURCE:' if cid.startswith('Q-A3') else ''))
    # company documents: checked only when the saved copies are given
    CQ = [('Q-F1', 'anthropic_framework', 'IV.A', 'Prohibit intentionally false or materially misleading statements related to SDF compliance'),
          ('Q-F2', 'anthropic_framework', 'IV.C', '30-day right to cure'),
          ('Q-F3', 'anthropic_framework', 'I.B', 'Should not apply to start-ups and very small companies, based on either an annual revenue or aggregate R&D expenditure threshold.'),
          ('Q-P1', 'anthropic_need_for_transparency', 'date line', 'Published Jul 7, 2025'),
          ('Q-P2', 'anthropic_need_for_transparency', 'body (a later capture)', "Internally, we've discussed the following examples for what the threshold could look like: annual revenue cutoff amounts on the order of $100 million; or R&D or capital expenditures on the order of $1 billion annually."),
          ('Q-P3', 'anthropic_need_for_transparency', 'related articles (shows the capture is later)', 'Dec 19, 2025'),
          ('Q-E1', 'anthropic_endorsing_sb53', 'first sentence', 'Anthropic is endorsing SB 53 , the California bill that governs powerful AI systems built by frontier AI developers like Anthropic.'),
          ('Q-E2', 'anthropic_endorsing_sb53', 'date line', 'Published Sep 8, 2025')]
    docs = {d['document']: d for d in rd(os.path.join(K, 'record', 'company_documents.tsv'))}
    for cid, doc, where, s in CQ:
        d = docs[doc]
        res = 'not checked here'
        if a.sources:
            p = os.path.join(a.sources, d['kept_outside_the_entry_as'])
            if p.endswith('.pdf'):
                import subprocess
                hay = norm(subprocess.run(['pdftotext', p, '-'], capture_output=True, text=True, check=True).stdout)
            else:
                raw = open(p, encoding='utf-8').read()
                hay = norm(html.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'<script.*?</script>|<style.*?</style>', ' ', raw, flags=re.S))))
            res = 'yes' if norm(s) in hay else 'no'
        CL.append(dict(id=cid, kind='company', document=d['address'] + ' (sha256 ' + d['sha256'] + '; kept outside the entry)', where=where, sentence=s,
                       found_by_script=res, expected='found', ok=('yes' if res in ('yes', 'not checked here') else 'NO'), note=d['date_as_printed']))
    wr(os.path.join(K, 'claims.tsv'), ['id', 'kind', 'document', 'where', 'sentence', 'found_by_script', 'expected', 'ok', 'note'], CL)

    # ---- 5. searches of the analyses, each with its control and a planted name
    S = []
    docs14 = sorted(f for f in os.listdir(SB) if f.startswith('ANALYSIS__') and f.endswith('.docx'))
    paras = {f: docx_paragraphs(os.path.join(SB, f)) for f in docs14}
    full = {f: ' '.join(v) for f, v in paras.items()}

    def src_paras(f):
        """The statements that name a source or sponsors: the SOURCE block (the SOURCE: paragraph and the paragraphs under it up to
        the next heading), each SENTENCE that holds "sponsor" (sponsored, co-sponsors), each list entry marked "(sponsor)", "(Co-source)" or the like."""
        ps, out = paras[f], []
        for i, p in enumerate(ps):
            if re.match(r'^SOURCE:', p):
                blk = [p]
                for q in ps[i + 1:]:
                    if not q or re.match(r'^[A-Z][A-Z .]+:', q):
                        break
                    blk.append(q)
                out.append(' '.join(blk))
            for snt in re.split(r'(?<=[.!?])\s+(?=[A-Z])', p):
                if re.search(r'sponsor', snt, re.I) and not re.match(r'^SOURCE:', snt):
                    out.append(snt)
            for m in re.finditer(r'([A-Z][A-Za-z .&-]+?) \((?:co-)?(?:source|sponsor)\)', p, re.I):  # a list line "Encode (Co-source)"
                out.append(m.group(0))
        return out

    three = ('Economic Security California Action', 'Encode', 'Secure AI Project')
    def srch(sid, what, pred, ctrl, planted):
        hit = [f for f in docs14 if pred(f)]
        S.append(dict(id=sid, search=what, analyses_searched=len(docs14), hits=len(hit),
                      which=' '.join(re.search(r'id_(\d+)', f).group(1) for f in hit),
                      control=ctrl[0], control_hits=sum(1 for f in docs14 if ctrl[1](f)), planted=planted[0], planted_hits=sum(1 for f in docs14 if planted[1](f))))
    srch('S1', 'the SOURCE block, a sentence with "sponsor" or a "(sponsor)" line naming all three groups (Economic Security California Action, Encode, Secure AI Project), read together in one analysis',
         lambda f: all(t in ' '.join(src_paras(f)) for t in three),
         ('the same, any one of the three', lambda f: any(t in ' '.join(src_paras(f)) for t in three)),
         ('the same, a planted group "Zzyxx Planted Org"', lambda f: 'Zzyxx Planted Org' in ' '.join(src_paras(f))))
    srch('S2', 'Anthropic in the SOURCE block, a sentence with "sponsor" or a "(sponsor)" line', lambda f: 'Anthropic' in ' '.join(src_paras(f)),
         ('Encode in the same paragraphs', lambda f: 'Encode' in ' '.join(src_paras(f))),
         ('a planted name "Zzyxx Planted Org"', lambda f: 'Zzyxx Planted Org' in ' '.join(src_paras(f))))
    srch('S3', '"Anthropic Pbc" (the form of a registered support list) anywhere in the analysis', lambda f: 'Anthropic Pbc' in full[f],
         ('"Encode" anywhere', lambda f: 'Encode' in full[f]), ('"Zzyxx Planted Org Pbc"', lambda f: 'Zzyxx Planted Org Pbc' in full[f]))
    srch('S4', '"a threshold recently referenced by Anthropic" anywhere in the analysis', lambda f: 'a threshold recently referenced by Anthropic' in full[f],
         ('"Working Group Report" anywhere', lambda f: 'Working Group Report' in full[f]),
         ('"a threshold recently referenced by Openai"', lambda f: 'a threshold recently referenced by Openai' in full[f]))
    for nm, pat in (('OpenAI', r'OpenAI|Open Ai|Openai'), ('Google', r'Google'), ('Meta', r'\bMeta\b'), ('xAI', r'\bxAI\b|X-Ai|\bX\.AI\b'), ('Microsoft', r'Microsoft')):
        # in a registered list: the paragraphs between a "Support"/"Opposition" heading and "Analysis Prepared by"
        def inlist(f, pat=pat):
            ps = paras[f]
            on, hits = False, False
            for p in ps:
                if re.match(r'^(REGISTERED SUPPORT|SUPPORT:|Support$|Support \(|OPPOSITION:|Opposition$|Oppose Unless Amended|Opposition \(|Support If Amended)', p, re.I):
                    on = True
                if re.match(r'^(Analysis Prepared by|Prepared by|-- END --)', p, re.I):
                    on = False
                if on and re.search(pat, p):
                    hits = True
            return hits
        def inlist_tech(f):
            return inlist(f, pat=r'TechNet|Technet')
        srch('S5-' + nm, f'{nm} in a registered support or opposition list', inlist,
             ('TechNet in the same lists', inlist_tech), ('a planted name in the same lists', lambda f: inlist(f, pat='Zzyxx Planted Org')))
    # S6 (round 2): "annual gross revenues" in each print; control: a phrase the July 8 print holds; planted: a misspelling
    for k, d, f in PRINTS:
        S.append(dict(id='S6-' + k, search=f'"annual gross revenues" in the print dated {d} (its XML, struck-out matter removed; 1 print searched)',
                      analyses_searched=1, hits=texts[k].count('annual gross revenues'), which=k,
                      control='"safety and security protocol" in the same print (the July 8 print holds it)', control_hits=texts[k].count('safety and security protocol'),
                      planted='"annual gross revenuez"', planted_hits=texts[k].count('annual gross revenuez')))
    s1 = next(x for x in S if x['id'] == 'S1')
    cnt('analyses', len(docs14), "the Legislature's analyses of SB 53", 'pages/california/sb53/ANALYSIS__*.docx')
    cnt('analyses_naming_the_three', s1['hits'], 'analyses whose SOURCE block or sponsor sentences name all three groups', 'searches.tsv S1')
    cnt('analyses_naming_any_of_the_three', s1['control_hits'], 'analyses whose SOURCE block or sponsor sentences name at least one of the three', 'searches.tsv S1 control')
    S.append(dict(id='S1-detail', search='per analysis: the source and sponsor statements read', analyses_searched=len(docs14), hits='',
                  which=' || '.join(re.search(r'id_(\d+)', f).group(1) + ': ' + ' | '.join(src_paras(f))[:400] for f in docs14), control='', control_hits='', planted='', planted_hits=''))
    wr(os.path.join(K, 'searches.tsv'), ['id', 'search', 'analyses_searched', 'hits', 'which', 'control', 'control_hits', 'planted', 'planted_hits'], S)
    cnt('analyses_anthropic_source', next(x for x in S if x['id'] == 'S2')['hits'], 'analyses naming Anthropic as source or sponsor', 'searches.tsv S2')
    cnt('analyses_anthropic_support_list', next(x for x in S if x['id'] == 'S3')['hits'], 'analyses listing "Anthropic Pbc"', 'searches.tsv S3')
    wr(os.path.join(K, 'counts.tsv'), ['key', 'value', 'unit', 'how'], C)

    # ---- 6. the record's analyses tables (H2), copied
    if a.records:
        for src, dst in (('ANALYSES.tsv', 'analyses.tsv'), ('ANALYSES_SUMMARY.tsv', 'analyses_summary.tsv'),
                         ('AUTHORS_AND_HISTORY.tsv', 'authors_and_history.tsv'), ('beyond_first_prints.tsv', 'beyond_the_framework.tsv'),
                         ('BEYOND_THE_FRAMEWORK.md', 'beyond_the_framework.md'), ('CHECKS.txt', 'analyses_checks_of_the_record.txt')):
            shutil.copyfile(os.path.join(a.records, src), os.path.join(T, dst))
    print('tables written;', 'reader B read' if B else 'reader B NOT LANDED')


main()
