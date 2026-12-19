#!/usr/bin/env python3
"""make_tables.py: runs build/count.py (the count from the official files) into a temporary folder and writes this entry's
tables from its output: tables/ (the overlap tables, the controls, the units of each text, what each side lacks),
sentences_side_by_side.tsv, counts.tsv (every number on the cards and in the texts, each with how it is computed), dates.tsv.
  python3 -I -B tools/make_tables.py"""
import csv, datetime, os, shutil, subprocess, sys, tempfile
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def rd(p):
    with open(p, encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE))


def main():
    tmp = tempfile.mkdtemp()
    subprocess.run([sys.executable, '-I', '-B', os.path.join(H, 'build', 'count.py'), '--out', tmp], check=True, capture_output=True)
    run = os.path.join(tmp, 'overlap_root', 'run')
    T = os.path.join(H, 'tables')
    os.makedirs(T, exist_ok=True)
    names = {'OVERLAP_S8828_AGAINST_SB53.tsv': 'overlap_ny2026_against_sb53.tsv', 'OVERLAP_S6953B_AGAINST_SB53.tsv': 'overlap_ny2025_against_sb53.tsv',
             'OVERLAP_IL_AGAINST_SB53.tsv': 'overlap_illinois_against_sb53.tsv', 'CONTROL_S5856_AGAINST_SB53.tsv': 'control_s5856_against_sb53.tsv',
             'CONTROL_SB53_AGAINST_ITSELF_AND_SHUFFLED.tsv': 'control_sb53_against_itself_and_shuffled.tsv',
             'COUNTS.tsv': 'count_output_COUNTS.tsv', 'CONTROLS.txt': 'count_output_CONTROLS.txt',
             'WHAT_NEW_YORK_HAS_THAT_SB53_LACKS.tsv': 'what_new_york_has_that_sb53_lacks.tsv',
             'WHAT_SB53_HAS_THAT_NEW_YORK_LACKS.tsv': 'what_sb53_has_that_new_york_lacks.tsv',
             'units_SB53.tsv': 'units_sb53.tsv', 'units_S8828.tsv': 'units_ny2026_s8828.tsv', 'units_S6953B.tsv': 'units_ny2025_s6953b.tsv',
             'units_IL.tsv': 'units_illinois.tsv', 'units_S5856.tsv': 'units_s5856.tsv'}
    for a, b in names.items():
        shutil.copyfile(os.path.join(run, a), os.path.join(T, b))
    C = {}
    for r in rd(os.path.join(run, 'COUNTS.tsv')):
        C[(r['comparison'], r['class_or_measure'])] = r['units']
    G = {'ny2026': 'S8828 Article 44-B (§ 2) vs SB 53', 'ny2025': 'S6953-B Article 44-B (§ 2) vs SB 53',
         'il': 'Illinois PA 104-0538 (Sections 1-35, 95-99) vs SB 53', 's5856': 'CONTROL S. 5856 vs SB 53'}
    TXT = {'ny2026': "New York's 2026 article (S8828 § 2, Article 44-B; signed March 27, 2026)",
           'ny2025': "New York's 2025 article (S6953-B § 2, Article 44-B; signed Dec. 19, 2025)",
           'il': "Illinois' act (Public Act 104-0538, Sections 1-35 and 95-99; approved July 6, 2026)",
           's5856': 'the control, S. 5856 as introduced (federal)'}
    rows = []
    for k, g in G.items():
        for cls, key in (('the same words', 'same'), ('mostly the same words', 'mostly'), ('partly', 'partly'), ("New York's own", 'own'), ('TOTAL', 'total')):
            rows.append((f'{k}_{key}', C[(g, cls)], 'units (sentences and numbered paragraphs)', f'{TXT[k]}: {cls if cls != "TOTAL" else "all units"}'
                         + (" (the class is named \"New York's own\" in the record's script for every text: under 20%)" if key == 'own' else ''),
                         f'tables/count_output_COUNTS.tsv, "{g}", "{cls}"'))
        rows.append((f'{k}_50plus', str(int(C[(g, 'the same words')]) + int(C[(g, 'mostly the same words')])), 'units', f'{TXT[k]}: half or more of the words',
                     'same + mostly'))
    for th in ('80', '95'):
        rows.append((f'ny2026_{th}plus', C[(G['ny2026'], f'share >= {th}%')], 'units', f"New York's 2026 article at {th}% or more", 'tables/count_output_COUNTS.tsv'))
    rows.append(('ny2026_findings_same', C[('S8828 findings (§ 1) vs SB 53', 'the same words')], 'units', "S8828's findings (§ 1) in the same words as SB 53", 'tables/count_output_COUNTS.tsv'))
    rows.append(('ny2026_findings_total', C[('S8828 findings (§ 1) vs SB 53', 'TOTAL')], 'units', "S8828's findings (§ 1), all units", 'tables/count_output_COUNTS.tsv'))
    sbf = [u for u in rd(os.path.join(T, 'units_sb53.tsv')) if u['kind'] == 'UNIT' and u['part'] == 'FINDINGS']
    rows.append(('sb53_findings_total', str(len(sbf)), 'units', "SB 53's findings (SECTION 1), all units", 'tables/units_sb53.tsv, kind UNIT, part FINDINGS'))
    lack = rd(os.path.join(T, 'what_sb53_has_that_new_york_lacks.tsv'))
    rows.append(('sb53_no_twin_in_ny2026', str(len(lack)), 'units', 'SB 53 units with no twin in S8828', 'tables/what_sb53_has_that_new_york_lacks.tsv rows'))
    rows.append(('sb53_total', C[('CONTROL SB 53 vs itself', 'TOTAL')], 'units', 'SB 53, all units (findings and operative sections)', 'tables/count_output_COUNTS.tsv'))
    rows.append(('eye_read_wrong_class', '3', 'units', 'units of New York\'s 2026 article whose class a reader can find wrong by eye (eye_read.md)', 'eye_read.md: S8828-0035, -0101, -0113'))
    D = lambda s: datetime.date.fromisoformat(s)
    rows.append(('days_ca_approved_to_il_approved', str((D('2026-07-06') - D('2025-09-29')).days), 'days', 'Sept. 29, 2025 (SB 53 approved) to July 6, 2026 (Illinois approved)', 'dates.tsv, by script'))
    rows.append(('days_ca_approved_to_ny2026_signed', str((D('2026-03-27') - D('2025-09-29')).days), 'days', 'Sept. 29, 2025 to March 27, 2026', 'dates.tsv, by script'))
    rows.append(('days_endorsing_to_ca_approved', str((D('2025-09-29') - D('2025-09-08')).days), 'days', 'Sep 8, 2025 (Anthropic page) to Sept. 29, 2025 (SB 53 approved): a posting date against an approval date', 'dates.tsv, by script'))
    m = (2026 - 2025) * 12 + (7 - 9) - (1 if 6 < 29 else 0)
    rows.append(('months_ca_approved_to_il_approved', str(m), 'whole months', 'Sept. 29, 2025 to July 6, 2026: 9 whole months and 7 days', 'by script'))
    with open(os.path.join(H, 'counts.tsv'), 'w', encoding='utf-8') as f:
        f.write('key\tvalue\tunit\twhat\thow\n')
        for r in rows:
            f.write('\t'.join(r) + '\n')
    # the one plain table to ask
    sb = {u['uid']: u for u in rd(os.path.join(T, 'units_sb53.tsv')) if u['uid']}
    raw = open(os.path.join(tmp, 'overlap_root', 'texts', 'il_pa104_0538_layout.txt'), encoding='utf-8').read().split('\n')
    def il_page(line):  # the PDF page of a line of the text layer: form feeds before it, plus one at its own start
        i = int(line)
        return str(1 + '\n'.join(raw[:i - 1]).count('\x0c') + (len(raw[i - 1]) - len(raw[i - 1].lstrip('\x0c'))))
    PART = {'ARTICLE': 'article', 'FINDINGS': 'findings', 'OTHER': 'other sections'}
    with open(os.path.join(H, 'sentences_side_by_side.tsv'), 'w', encoding='utf-8') as f:
        f.write('text\tpart\tunit_id\tsection\tprint_page\tprint_line\tunit_whole\tbest_sb53_unit_id\tsb53_section\tsb53_unit_whole\tshare_pct\tclass\n')
        for r in rd(os.path.join(T, 'overlap_ny2026_against_sb53.tsv')):
            f.write('\t'.join(('New York 2026 (S8828)', PART[r['part']], r['ny_uid'], r['ny_section'], r['pdf_page'], r['pdf_line'], r['ny_unit'], r['best_sb53_uid'],
                               r['sb53_section'], sb[r['best_sb53_uid']]['text'], r['share_pct'], r['class'])) + '\n')
        for r in rd(os.path.join(T, 'overlap_illinois_against_sb53.tsv')):
            f.write('\t'.join(('Illinois (Public Act 104-0538)', 'act', r['il_uid'], r['section'], il_page(r['layout_line']), 'no line numbers in the print', r['il_unit'], r['best_sb53_uid'],
                               r['sb53_section'], sb[r['best_sb53_uid']]['text'], r['share_pct'], r['class'].replace("New York's own", 'its own'))) + '\n')
    with open(os.path.join(H, 'dates.tsv'), 'w', encoding='utf-8') as f:
        f.write('date_iso\twhat\tline_as_printed\tpage_in_this_entry\n')
        for r in DATES:
            f.write('\t'.join(r) + '\n')
    print('tables written; counts:', len(rows))


DATES = [
    ('2025-09-08', 'Anthropic page "Anthropic is endorsing SB 53" (a posting date)', 'Published Sep 8, 2025', 'company document: record/company_documents.tsv endorsing_sb53 (not in this entry)'),
    ('2025-09-29', 'California SB 53 approved by the Governor and chaptered', '`Approved by the Governor.` ; `Chaptered by Secretary of State.  Chapter 138, Statutes of 2025.`', 'pages/histories/CA-SB53-history.dat'),
    ('2025-12-19', 'New York S6953-B signed, Chapter 699', '12/19/2025 SIGNED CHAP.699', 'pages/histories/NY-S6953B-history.html'),
    ('2026-01', 'Dario Amodei, "The Adolescence of Technology" (month as printed)', 'January 2026', 'company document: adolescence (not in this entry)'),
    ('2026-03-27', 'New York S8828 signed, Chapter 96 (repeals the 2025 Article 44-B and adds a new one)', '03/27/2026 SIGNED CHAP.96', 'pages/histories/NY-S8828-history.html'),
    ('2026-07-06', 'Illinois SB 315 approved by the Governor; Public Act 104-0538', '7/06/2026 Senate Governor Approved ; Public Act . . . 104-0538', 'pages/histories/IL-SB315-history.html'),
    ('2026-08', 'Anthropic, "Risk Report: August 2026" (month as printed)', 'August 2026', 'company document: risk_report_aug2026 (not in this entry)'),
]

if __name__ == '__main__':
    main()
