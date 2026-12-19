#!/usr/bin/env python3
"""make_tables.py: the tables of this entry from the count's output (build/count_states.py --out <folder>).
  python3 -I -B tools/make_tables.py <count_out_folder> <count_out_folder_with_analogous_swaps>
The first folder is the count of the rule AS WRITTEN (no name or office swap for these four States), the entry's figures; the second
is the sensitivity run (--swaps analogous), whose figures stand only in LIMITS.md and NOTES.
Writes tables/units_<bill>.tsv, tables/overlap_<bill>_against_sb53.tsv, tables/count_output_COUNTS.tsv, tables/second_measure.tsv,
sentences_side_by_side.tsv (every counted unit beside its closest SB 53 sentence, with the column part) and counts.tsv
(source "this entry's count" for Massachusetts, Louisiana, Utah and Tennessee; "published, copied" for the rows of the published
entry SL4, which are not recounted here)."""
import csv, os, shutil, sys
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
out = sys.argv[1]
T = os.path.join(H, 'tables')
os.makedirs(T, exist_ok=True)
BILLS = {'ma': ('MA_S2630', "Massachusetts S. 2630, proposed chapter 93M (SECTION 2), a bill"),
         'tn': ('TN_SB2171', "Tennessee SB 2171 as introduced, new chapter 68-107 (SECTION 1), a bill"),
         'la': ('LA_SB474', "Louisiana SB 474 (engrossed), proposed R.S. 51:3111.1-3111.9 (Section 1), a bill"),
         'ut': ('UT_HB286S01', "Utah H.B. 286 (first substitute), proposed chapter 72b, 13-72b-101 to 13-72b-204, a bill"),
         'ma2': ('MA_S3228', "Massachusetts S.3228 (the Senate's text of July 24, 2026), SECTION 164's enacting sentence and chapter 93M, a bill")}
rd = lambda p: list(csv.DictReader(open(p, encoding='utf-8'), delimiter='\t', quoting=csv.QUOTE_NONE))
for k, (b, _) in BILLS.items():
    shutil.copyfile(os.path.join(out, 'units_%s.tsv' % b), os.path.join(T, 'units_%s.tsv' % b))
    shutil.copyfile(os.path.join(out, 'overlap_%s_against_sb53.tsv' % b), os.path.join(T, 'overlap_%s_against_sb53.tsv' % b))
shutil.copyfile(os.path.join(out, 'COUNTS_THIS_ENTRY.tsv'), os.path.join(T, 'count_output_COUNTS.tsv'))
shutil.copyfile(os.path.join(out, 'overlap_MA_S3228_against_MA_S2630.tsv'), os.path.join(T, 'overlap_MA_S3228_against_MA_S2630.tsv'))
shutil.copyfile(os.path.join(out, 'CONTROLS.txt'), os.path.join(T, 'count_output_CONTROLS.txt'))
cnt = {(r['bill'], r['part']): r for r in rd(os.path.join(out, 'COUNTS_THIS_ENTRY.tsv'))}
rows = [('key', 'value', 'unit', 'what', 'source')]
U = 'units (sentences and numbered items)'
for k, (b, what) in BILLS.items():
    r = cnt[(b, 'FRONTIER')]
    for col, nm in (('the_same_words', 'same'), ('mostly', 'mostly'), ('partly', 'partly'), ('its_own', 'own'), ('total_units', 'total')):
        rows.append((f'{k}_{nm}', r[col], U, f'{what}: {nm}', "this entry's count, tables/count_output_COUNTS.tsv, part FRONTIER"))
    rows.append((f'{k}_50plus', str(int(r['the_same_words']) + int(r['mostly'])), 'units', f'{what}: same + mostly', 'sum of the two rows above'))
# the published rows (entry SL4-californias-sb-53-wording-in-new-yorks-and-illinois-acts, counts.tsv), copied, not recounted
PUB = {'ny2026': (62, 22, 5, 37, 126, "New York's 2026 article (S8828 section 2, Article 44-B; signed March 27, 2026)"),
       'il': (76, 22, 11, 54, 163, "Illinois Public Act 104-0538 (SB 315; approved July 6, 2026)"),
       'ny2025': (1, 3, 1, 58, 63, "New York's 2025 article (S6953-B section 2; signed Dec. 19, 2025)"),
       's5856': (5, 11, 9, 591, 616, 'CONTROL: federal S. 5856 as introduced')}
for k, (a, m, p, o, t, what) in PUB.items():
    for nm, v in (('same', a), ('mostly', m), ('partly', p), ('own', o), ('total', t)):
        rows.append((f'{k}_{nm}', str(v), U, f'{what}: {nm}', 'published, copied (SL4 counts.tsv), not recounted here'))
r = cnt[('MA_S3228', 'FRONTIER against MA_S2630 FRONTIER')]
for col, nm in (('the_same_words', 'same'), ('mostly', 'mostly'), ('partly', 'partly'), ('its_own', 'own'), ('total_units', 'total')):
    rows.append((f'ma2_vs_ma_{nm}', r[col], U, f"Massachusetts S.3228 chapter 93M (with SECTION 164's enacting sentence) against S. 2630's frontier part: {nm}",
                 "this entry's count, tables/count_output_COUNTS.tsv, part 'FRONTIER against MA_S2630 FRONTIER'"))
rows += [('tn_drawn', '1', 'flag', "Tennessee's bill is drawn: this count and the Tennessee second count agree class by class, one unit's part decided (LIMITS.md 3d)", 'tools/compare_second_count.py exit 0'),
         ('sb53_total', '207', 'units', "SB 53's units (sentences and numbered items)", 'build/count_states.py assertion'),
         ('days_endorsing_to_ca_approved', '21', 'days', "Anthropic's page Sept. 8, 2025 to SB 53 approved Sept. 29, 2025", 'dates.tsv'),
         ('ma_same_first_count', '147', 'units', 'Massachusetts, the first count, the rule as written: 147 of 173 (the enacting sentence outside its part)', 'first count COUNTS.tsv'),
         ('ma_same_second_count_state_swapped', '148', 'units', "Massachusetts, the second count's office-swap-off run, which still swaps the State's name: 148 of 174", 'second count MY_COUNTS.tsv'),
         ('eye_ma_hold', '10', 'pairs of 10', '"the same words" pairs read by eye that hold as the same sentence, Massachusetts', 'second count EYE_READ.tsv'),
         ('eye_la_hold', '6', 'pairs of 10', 'the same, Louisiana', 'second count EYE_READ.tsv'),
         ('eye_ut_hold', '6', 'pairs of 10', 'the same, Utah', 'second count EYE_READ.tsv')]
ana = {(r['bill'], r['part']): r for r in rd(os.path.join(sys.argv[2], 'COUNTS_THIS_ENTRY.tsv'))}
shutil.copyfile(os.path.join(sys.argv[2], 'COUNTS_THIS_ENTRY.tsv'), os.path.join(T, 'count_output_COUNTS_with_analogous_swaps.tsv'))
for k, (b, what) in BILLS.items():
    r = ana[(b, 'FRONTIER')]
    rows.append((f'{k}_same_analogous_swaps', r['the_same_words'], U, f"{what}: the same words with the State's name and office swapped as New York's are (sensitivity, LIMITS.md 2)",
                 'tables/count_output_COUNTS_with_analogous_swaps.tsv'))
    rows.append((f'{k}_total_analogous_swaps', r['total_units'], U, f'{what}: total, the same run', 'tables/count_output_COUNTS_with_analogous_swaps.tsv'))
with open(os.path.join(H, 'counts.tsv'), 'w', encoding='utf-8') as f:
    for r in rows:
        f.write('\t'.join(r) + '\n')
with open(os.path.join(H, 'sentences_side_by_side.tsv'), 'w', encoding='utf-8') as f:
    f.write('bill\tpart\tuid\tsection\tpdf_page\tline\tunit\tclosest_sb53_uid\tsb53_section\tsb53_sentence\tshare_pct\tclass\n')
    for k, (b, _) in BILLS.items():
        for r in rd(os.path.join(out, 'overlap_%s_against_sb53.tsv' % b)):
            part = {'FRONTIER': 'frontier part (counted)', 'DIRECTIVE': 'placing sentence (not in the part)', 'OTHER': 'other sections'}[r['part']]
            f.write('\t'.join((b, part, r['uid'], r['section'], r['pdf_page'], r['line'], r['unit'], r['best_sb53_uid'], r['sb53_section'], r['sb53_unit'], r['share_pct'], r['class'])) + '\n')
sm = rd(os.path.join(out, 'SECOND_MEASURE_THIS_ENTRY.tsv'))
with open(os.path.join(T, 'second_measure.tsv'), 'w', encoding='utf-8') as f:
    f.write('bill\tpart\twords\tfive_word_sequences\tfound_in_sb53\tshare_pct\tby\n')
    for r in sm:
        f.write('\t'.join((r['bill'], r['part'], r['words'], r['5grams'], r['5grams_in_SB53'], r['share_pct'], "this entry's count")) + '\n')
print('tables written')
