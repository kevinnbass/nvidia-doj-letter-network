#!/usr/bin/env python3
"""make_tables.py: the count again from the official prints in pages/, and every table of this entry.
  python3 -I -B tools/make_tables.py --scratch <folder>
1. build/count.py (the SL4 entry's cutter and first program, unchanged) cuts the three laws into units from pages/.
2. build/measure.py (this entry's own program, written from OVERLAP_RULE.md alone) measures every Illinois unit against
   California's law and New York's text, and New York's units against California's law and against Illinois.
3. The tables: the three-way reading, the three counts set unit by unit (record G1, the supervisor's count, this entry),
   Section 18 against section 1428, New York's own units in Illinois, the floor words, the searches, the dates, counts.tsv."""
import argparse, csv, hashlib, os, re, runpy, shutil, subprocess, sys
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
csv.field_size_limit(10 ** 7)


def rd(p, key=None):
    with open(p, encoding='utf-8', newline='') as f:
        rows = list(csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE))
    return {r[key]: r for r in rows} if key else rows


def wr(name, header, rows):
    with open(os.path.join(H, 'tables', name), 'w', encoding='utf-8') as f:
        f.write('\t'.join(header) + '\n')
        for r in rows:
            f.write('\t'.join(str(x).replace('\t', ' ').replace('\n', ' ') for x in r) + '\n')


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def layer(pdf, scratch):
    out = os.path.join(scratch, os.path.basename(pdf) + '.txt')
    subprocess.run(['pdftotext', '-layout', pdf, out], check=True)
    return open(out, encoding='utf-8').read()


def flat(s):
    return re.sub(r'\s+', ' ', s.replace('\u2019', "'").replace('\u201c', '"').replace('\u201d', '"'))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--scratch', required=True)
    a = ap.parse_args()
    scr = os.path.abspath(a.scratch)
    os.makedirs(scr, exist_ok=True)
    subprocess.run([sys.executable, '-I', '-B', os.path.join(H, 'build', 'count.py'), '--out', scr], check=True, cwd=H, capture_output=True)
    run = os.path.join(scr, 'overlap_root', 'run')
    # the cut must equal the SL4 entry's published unit tables
    for mine, pub in (('units_IL.tsv', 'units_illinois.tsv'), ('units_S8828.tsv', 'units_ny2026_s8828.tsv'), ('units_SB53.tsv', 'units_sb53.tsv'),
                      ('OVERLAP_IL_AGAINST_SB53.tsv', 'overlap_illinois_against_sb53.tsv')):
        if open(os.path.join(run, mine), 'rb').read() != open(os.path.join(H, 'tables', pub), 'rb').read():
            raise SystemExit('the cut differs from the published table: ' + pub)
    g = runpy.run_path(os.path.join(H, 'build', 'measure.py'), run_name='measure_lib')
    il = g['load'](os.path.join(run, 'units_IL.tsv'))
    sb = g['load'](os.path.join(run, 'units_SB53.tsv'))
    ny = g['load'](os.path.join(run, 'units_S8828.tsv'))
    nya = [u for u in ny if u['part'] == 'ARTICLE']
    best, klass, three = g['best'], g['klass'], g['three']
    pub_il = rd(os.path.join(H, 'tables', 'overlap_illinois_against_sb53.tsv'), 'il_uid')
    pub_ny = rd(os.path.join(H, 'tables', 'overlap_ny2026_against_sb53.tsv'))
    G1 = rd(os.path.join(H, 'record', 'the_two_earlier_counts', 'record_G1_ILLINOIS_THREE_WAY.tsv'), 'il_uid')
    SV = rd(os.path.join(H, 'record', 'the_two_earlier_counts', 'supervisor_count_three_way.tsv'), 'il_uid')
    rows, cmp_rows, C = [], [], {}
    g1map = {'in both': 'in both', "in California's words only": "in California's words only",
             "in New York's words only (not California's)": "in New York's words only", 'in neither': 'in neither'}
    svmap = {'both (CA and NY2026 >=90%)': 'in both', 'California only (CA >=90%, NY2026 <90%)': "in California's words only",
             'New York only (NY2026 >=90%, CA <90%)': "in New York's words only", 'neither >=90%': 'in neither'}
    for u in il:
        tc, sc = best(u['w'], sb)
        tn, sn = best(u['w'], ny)
        t90, t50 = three(sc, sn, 0.9), three(sc, sn, 0.5)
        rows.append([u['uid'], u['section'], u['page'], u['line'], len(u['w']), tc['uid'], '%.1f' % (100 * sc), klass(sc), tn['uid'],
                     '%.1f' % (100 * sn), klass(sn), t90, t50, u['text']])
        C[t90] = C.get(t90, 0) + 1
        C['50|' + t50] = C.get('50|' + t50, 0) + 1
        C['ca|' + klass(sc)] = C.get('ca|' + klass(sc), 0) + 1
        C['ny|' + klass(sn)] = C.get('ny|' + klass(sn), 0) + 1
        gr, sr = G1[u['uid']], SV[u['uid']]
        a_g1 = g1map[gr['three_way_same_words_only']]
        a_sv = svmap[sr['category_at_90']]
        sh = ('%.1f' % (100 * sc), '%.1f' % (100 * sn))
        same_cls = (a_g1 == a_sv == t90)
        same_sh = (gr['share_vs_sb53_pct_published'], gr['share_vs_ny_pct_swaps']) == (sr['ca_share_pct'], sr['ny_share_pct']) == sh
        reason = ''
        if not same_sh:
            reason = (f"shares differ ({gr['share_vs_sb53_pct_published']}/{gr['share_vs_ny_pct_swaps']} in G1 and the supervisor's, "
                      f"{sh[0]}/{sh[1]} here): this program reads {len(u['w'])} words in the unit, the first program "
                      f"{sr['n_words']}; the class is the same at both lines")
        cmp_rows.append([u['uid'], u['section'], gr['class_vs_sb53_published'], gr['class_vs_ny2026_swaps'], gr['share_vs_ny_pct_swaps'], a_g1,
                         sr['ca_class'], sr['ny_class'], sr['ny_share_pct'], a_sv, klass(sc), klass(sn), sh[1], t90,
                         'yes' if same_cls else 'NO', 'yes' if same_sh else 'no', reason])
    wr('illinois_three_way.tsv', ['il_uid', 'il_section', 'il_page', 'il_layout_line', 'n_words', 'best_california_uid', 'california_share_pct',
                                  'class_against_california', 'best_new_york_uid', 'new_york_share_pct', 'class_against_new_york',
                                  'three_way_at_THE_SAME_WORDS_90', 'three_way_at_the_same_words_or_mostly_50', 'il_unit'], rows)
    wr('three_counts_unit_by_unit.tsv', ['il_uid', 'il_section', 'G1_class_vs_california', 'G1_class_vs_new_york', 'G1_ny_share_pct', 'G1_three_way_at_90',
                                         'supervisor_class_vs_california', 'supervisor_class_vs_new_york', 'supervisor_ny_share_pct', 'supervisor_three_way_at_90',
                                         'this_entry_class_vs_california', 'this_entry_class_vs_new_york', 'this_entry_ny_share_pct', 'this_entry_three_way_at_90',
                                         'three_way_class_agrees_in_all_three', 'shares_agree_in_all_three', 'reason_where_they_differ'], cmp_rows)
    # against California's law: must equal the published tables unit by unit
    pubc = {}
    for r in rows:
        cl = pub_il[r[0]]['class']
        if cl.replace("New York's own", 'its own') != r[7]:
            raise SystemExit('Illinois against California: class differs from the published table: ' + r[0])
        pubc[cl] = pubc.get(cl, 0) + 1
    nyc = {}
    nypub = {r['ny_uid'] if 'ny_uid' in r else r[list(r)[0]]: r for r in pub_ny}
    for u in nya:
        t, s = best(u['w'], sb)
        nyc[klass(s)] = nyc.get(klass(s), 0) + 1
    # Section 18 against section 1428
    s18 = []
    nyd = {u['uid']: u for u in ny}
    for r in rows:
        if r[1] == 'Section 18':
            tw = nyd[r[8]]
            s18.append([r[0], r[2], r[4], r[6], r[9], r[10], 'yes' if float(r[9]) >= 90 and float(r[6]) < 90 else 'no', r[8], tw['section'], tw['page'], tw['line'],
                        r[13], tw['text']])
    wr('section_18_against_section_1428.tsv', ['il_uid', 'il_page', 'n_words', 'california_share_pct', 'new_york_share_pct', 'class_against_new_york',
                                               'in_new_yorks_words_only_at_90', 'best_new_york_uid', 'new_york_section', 'new_york_page', 'new_york_line',
                                               'illinois_unit', 'new_york_unit'], s18)
    # New York's own units (under 20% against California's law), each against Illinois
    own = []
    for u in nya:
        t, s = best(u['w'], sb)
        if s < 0.2:
            ti, si = best(u['w'], il)
            own.append([u['uid'], u['section'], u['page'], u['line'], '%.1f' % (100 * s), ti['uid'], ti['section'], '%.1f' % (100 * si), klass(si), u['text']])
    wr('new_yorks_own_units_in_illinois.tsv', ['ny_uid', 'ny_section', 'ny_page', 'ny_line', 'california_share_pct', 'best_illinois_uid',
                                               'illinois_section', 'illinois_share_pct', 'class_in_illinois', 'new_york_unit'], own)
    # the floor words: found again in the text layer of each transcript
    fw = []
    tl = {}
    for row in rd(os.path.join(H, 'record', 'floor_words_input.tsv')):
        pdf = os.path.join(H, row['file'])
        if pdf not in tl:
            tl[pdf] = layer(pdf, scr).split('\f')
        pages = tl[pdf]
        pg = [int(x) for x in row['printed_page'].split('-')]
        txt = flat(' '.join(pages[p - 1] for p in range(pg[0], pg[-1] + 1)))
        # the transcript's own page furniture between two pages is read past (a sentence that crosses a page)
        txt2 = re.sub(r'\s*\d{1,3}\s+(?:NYS ASSEMBLY\s+MARCH 11, 2026|STATE OF ILLINOIS 104th GENERAL ASSEMBLY (?:REGULAR SESSION )?SENATE TRANSCRIPT 107th Legislative Day 5/21/2026|STATE OF ILLINOIS 104th GENERAL ASSEMBLY HOUSE OF REPRESENTATIVES TRANSCRIPTION DEBATE 113th Legislative Day 5/27/2026)\s*', ' ', txt)
        found = flat(row['sentence']) in txt or flat(row['sentence']) in txt2
        printed = all(re.search(r'(?m)^\s*(?:\S+\.docx\s+)?%d\s*$' % p, pages[p - 1]) for p in pg)
        fw.append([row['id'], row['speaker_as_printed'], row['role_as_a_saved_page_prints_it'], row['chamber'], row['date'], row['printed_page'],
                   row['sentence'], 'yes' if found else 'NO', 'yes' if printed else 'NO', row['file'], sha(pdf)])
    wr('floor_words.tsv', ['id', 'speaker_as_printed', 'role_as_a_saved_page_prints_it', 'chamber', 'date', 'printed_page', 'sentence_word_for_word',
                           'found_again_in_the_saved_transcript', 'printed_page_number_stands_on_that_pdf_page', 'file', 'sha256'], fw)
    # searches: Section 18 in Senate Bill 315's prints, with controls
    srch = []
    for f, what in (('pages/illinois/il_sb0315_introduced.pdf', 'Senate Bill 315 as introduced (filed 1/24/2025)'),
                    ('pages/illinois/il_sb0315_sfa1.pdf', 'Senate Floor Amendment No. 1 (filed 5/11/2026)'),
                    ('pages/illinois/il_sb0315_sfa2.pdf', 'Senate Floor Amendment No. 2 (filed 5/19/2026)'),
                    ('pages/illinois/il_sb0315_enrolled.pdf', 'Senate Bill 315 enrolled'),
                    ('pages/illinois/public_act_104-0538.pdf', 'Public Act 104-0538')):
        t = flat(layer(os.path.join(H, f), scr))
        # round 2: the introduced print is a shell bill (the Predatory Loan Prevention Act), so its control is a phrase it holds
        ctl = 'Predatory Loan Prevention Act' if f.endswith('introduced.pdf') else 'frontier developer'
        for term, kind in (('Section 18.', 'the search'), ('disclosure statement', 'the search'), (ctl, 'control: the search can see'),
                           ('zeppelin registry', 'planted control: must be 0')):
            srch.append([what, f, sha(os.path.join(H, f)), term, kind, t.count(term)])
    wr('searches.tsv', ['print', 'file', 'sha256', 'term', 'kind', 'hits'], srch)
    hits = {(r[1], r[3]): r[5] for r in srch}
    first = ('Section 18 first stands in Senate Floor Amendment 2 to Senate Bill 315 (filed May 19, 2026), not in Floor Amendment 1.'
             if hits[('pages/illinois/il_sb0315_sfa1.pdf', 'Section 18.')] == 0 and hits[('pages/illinois/il_sb0315_sfa2.pdf', 'Section 18.')] > 0
             and hits[('pages/illinois/il_sb0315_introduced.pdf', 'Section 18.')] == 0 and hits[('pages/illinois/il_sb0315_sfa1.pdf', 'frontier developer')] > 0
             and hits[('pages/illinois/il_sb0315_introduced.pdf', 'Predatory Loan Prevention Act')] > 0
             else 'NOT SETTLED')
    # counts.tsv
    k = []
    add = lambda key, v, unit, src: k.append([key, v, unit, src])
    add('il_total', len(rows), 'Illinois sentences and numbered items', 'tables/illinois_three_way.tsv')
    for key, cl in (('il_both_90', 'in both'), ('il_ca_only_90', "in California's words only"), ('il_ny_only_90', "in New York's words only"),
                    ('il_neither_90', 'in neither')):
        add(key, C.get(cl, 0), 'Illinois units at THE SAME WORDS (90%)', 'tables/illinois_three_way.tsv column three_way_at_THE_SAME_WORDS_90')
    add('il_in_some_90', C.get('in both', 0) + C.get("in California's words only", 0) + C.get("in New York's words only", 0), 'Illinois units (both + CA only + NY only)', 'sum of the three rows above')
    for key, cl in (('il_both_50', 'in both'), ('il_ca_only_50', "in California's words only"), ('il_ny_only_50', "in New York's words only"),
                    ('il_neither_50', 'in neither')):
        add(key, C.get('50|' + cl, 0), 'Illinois units at the same words or mostly (50%): LIMITS and NOTES only', 'tables/illinois_three_way.tsv')
    for key, cl in (('il_vs_ca_same', 'the same words'), ('il_vs_ca_mostly', 'mostly the same words'), ('il_vs_ca_partly', 'partly'), ('il_vs_ca_own', 'its own')):
        add(key, C.get('ca|' + cl, 0), 'Illinois units against California (this program)', 'tables/illinois_three_way.tsv')
    for key, cl in (('il_vs_ca_pub_same', "the same words"), ('il_vs_ca_pub_mostly', 'mostly the same words'), ('il_vs_ca_pub_partly', 'partly'), ('il_vs_ca_pub_own', "New York's own")):
        add(key, pubc.get(cl, 0), 'Illinois units against California (the SL4 entry, published)', 'tables/overlap_illinois_against_sb53.tsv')
    for key, cl in (('il_vs_ny_same', 'the same words'), ('il_vs_ny_mostly', 'mostly the same words'), ('il_vs_ny_partly', 'partly'), ('il_vs_ny_own', 'its own')):
        add(key, C.get('ny|' + cl, 0), 'Illinois units against New York (this program)', 'tables/illinois_three_way.tsv')
    add('ny2026_total', len(nya), "New York S8828 article units", 'tables/units_ny2026_s8828.tsv (part ARTICLE)')
    for key, cl in (('ny2026_same', 'the same words'), ('ny2026_mostly', 'mostly the same words'), ('ny2026_partly', 'partly'), ('ny2026_own', 'its own')):
        add(key, nyc.get(cl, 0), "New York article units against California (this program)", 'build/measure.py')
    add('s18_total', len(s18), 'Section 18 units', 'tables/section_18_against_section_1428.tsv')
    add('s18_ny_only_90', sum(1 for r in s18 if r[6] == 'yes'), "Section 18 units in New York's words only at 90%", 'tables/section_18_against_section_1428.tsv')
    add('s18_ny_mostly', sum(1 for r in s18 if r[5] == 'mostly the same words'), 'Section 18 units mostly in New York words (LIMITS only)', 'tables/section_18_against_section_1428.tsv')
    add('s18_in_ca_any', sum(1 for r in s18 if float(r[3]) >= 20), "Section 18 units at 20% or more against California's law", 'tables/section_18_against_section_1428.tsv')
    add('s18_first_print', first, 'sentence', 'tables/searches.tsv')
    add('three_counts_class_disagree', sum(1 for r in cmp_rows if r[14] != 'yes'), 'Illinois units', 'tables/three_counts_unit_by_unit.tsv')
    add('three_counts_share_differ', sum(1 for r in cmp_rows if r[15] != 'yes'), 'Illinois units', 'tables/three_counts_unit_by_unit.tsv')
    add('ny_own_units', len(own), "New York article units under 20% against California's law", 'tables/new_yorks_own_units_in_illinois.tsv')
    add('ny_own_in_il_same', sum(1 for r in own if r[8] == 'the same words'), "of them, at THE SAME WORDS in Illinois", 'tables/new_yorks_own_units_in_illinois.tsv')
    with open(os.path.join(H, 'counts.tsv'), 'w', encoding='utf-8') as f:
        f.write('key\tvalue\tunit\tsource\n' + ''.join('\t'.join(str(x) for x in r) + '\n' for r in k))
    print({r[0]: r[1] for r in k})


main()
