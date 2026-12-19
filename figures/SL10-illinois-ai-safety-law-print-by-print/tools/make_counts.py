#!/usr/bin/env python3
"""make_counts.py: writes counts.tsv and dates.tsv from tables/ (made by build/count_prints.py) and the dates as the pages print them.
  python3 -I -B tools/make_counts.py
Every number of the cards and the texts is a row here, computed by script from a table (never typed)."""
import csv, datetime, os
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def tsv(p):
    with open(os.path.join(H, p), encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE))


rows = []
U = 'units (sentences and numbered items)'
SECOND = {r['print']: r for r in tsv('tables/second_count_comparison.tsv')}
AS_WRITTEN = ('HB3506',)  # FIX I2 ruling 1: HB 3506 is told by the rule as written (the second count), 4 of 73; the script's 4 of 72 is in LIMITS 4
for r in tsv('tables/prints_against_sb53.tsv'):
    k = r['print']
    if k in AS_WRITTEN:
        s = SECOND[k]
        rows.append((k + '_units_script', r['units'], U, f"{r['what']} against SB 53 as chaptered: all units counted, by the script (LIMITS 4)", 'tables/prints_against_sb53.tsv, row ' + k))
        r = dict(r, units=s['units_second'], the_same_words=s['same_second'], mostly_the_same_words=s['mostly_second'], partly=s['partly_second'], under_20_pct=s['own_second'])
        src = 'tables/second_count_comparison.tsv, row %s, columns *_second (the second count: the rule as written; the differing unit in tables/second_count_differing_units.tsv)' % k
    else:
        src = 'tables/prints_against_sb53.tsv, row ' + k
    for col, what in (('units', 'all units counted'), ('the_same_words', 'the same words (90% or more)'), ('mostly_the_same_words', 'mostly the same words (50% to under 90%)'),
                      ('partly', 'partly (20% to under 50%)'), ('under_20_pct', 'under 20%')):
        key = k + '_' + {'units': 'units', 'the_same_words': 'same', 'mostly_the_same_words': 'mostly', 'partly': 'partly', 'under_20_pct': 'under20'}[col]
        rows.append((key, r[col], U, f"{r['what']} against SB 53 as chaptered: {what}", src))
    pct = round(100 * int(r['the_same_words']) / int(r['units']))
    rows.append((k + '_same_pct', str(pct), 'percent, rounded', f"{r['what']}: the same words as a share of its units", 'by script from ' + src))
for r in tsv('tables/against_two_california_prints.tsv'):
    ck = {'CA_2025-07-17': 'jul17', 'CA_2025-09-05': 'sep05', 'CA_chaptered': 'chp'}[r['california_print']]
    rows.append((f"{r['illinois_print']}_{ck}_same", r['the_same_words'], U, f"{r['illinois_print']} against SB 53's print {r['california_print']}: the same words",
                 'tables/against_two_california_prints.tsv'))
ilc = tsv('tables/ilcompute_section_against_calcompute.tsv')
rows.append(('ilc_units', str(len(ilc)), U, "SB 3312's Section 30 (Consortium for ILCompute): all units", 'tables/ilcompute_section_against_calcompute.tsv rows'))
rows.append(('ilc_same', str(sum(1 for r in ilc if r['class'] == 'the same words')), U, 'Section 30 units in the same words as SB 53 (best twin)', 'same, class'))
rows.append(('ilc_mostly', str(sum(1 for r in ilc if r['class'] == 'mostly the same words')), U, 'Section 30 units mostly the same words', 'same, class'))
rows.append(('ilc_twin_in_11546_8', str(sum(1 for r in ilc if r['class'] == 'the same words' and r['sb53_section'] == 'SEC. 3. 11546.8')), U,
             "Section 30 units in the same words whose best twin is in SB 53's CalCompute section (Government Code 11546.8)", 'same, sb53_section'))
u = tsv('tables/units_every_print_against_sb53.tsv')
d3312 = [r for r in u if r['print'] == 'SB3312' and int(r['section'].replace('Section ', '')) <= 25]
rows.append(('SB3312_duties_units', str(len(d3312)), U, "SB 3312's duties part alone (Sections 1 to 25, without the consortium section and Section 95)", 'tables/units_every_print_against_sb53.tsv, by script'))
rows.append(('SB3312_duties_same', str(sum(1 for r in d3312 if r['class'] == 'the same words')), U, "SB 3312's duties part: the same words", 'same'))
two = tsv('tables/units_against_two_california_prints.tsv')
for k in ('HB4705', 'SB3312'):
    rows.append((k + '_same_only_from_sep05', str(sum(1 for r in two if r['illinois_print'] == k and r['same_words_only_from_sep05'] == 'yes')), U,
                 f'{k} units in the same words as the Sept. 5, 2025 print and not as the July 17 print', 'tables/units_against_two_california_prints.tsv'))
# dates as the pages print them (dates.tsv) and the intervals the texts tell
D = [('ca_approved', '2025-09-29', "California's Governor approves SB 53", 'pages/california/CA-SB53-history.dat: "Approved by the Governor." 2025-09-29'),
     ('anthropic_page', '2025-09-08', 'Anthropic posts "Anthropic is endorsing SB 53" (a posting date)', 'claims.tsv C-ANTH (company page kept outside the entry)'),
     ('hb3506_filed', '2025-02-07', 'HB 3506 filed by Rep. Daniel Didech', 'pages/illinois_status/il_hb3506_status.xml: "2/7/2025 House Filed with the Clerk by Rep. Daniel Didech"'),
     ('hb4705_filed', '2026-01-29', 'HB 4705 filed by Rep. Daniel Didech', 'pages/illinois_status/il_hb4705_status.xml: "1/29/2026 House Filed with the Clerk by Rep. Daniel Didech"'),
     ('sb3312_introduced', '2026-02-03', 'SB 3312 introduced by Sen. Mary Edly-Allen', 'pages/illinois_prints/il_sb3312_introduced.pdf page 1: "Introduced 2/3/2026, by Sen. Mary Edly-Allen"'),
     ('sb3261_filed', '2026-02-03', 'SB 3261 filed by Sen. Mary Edly-Allen', 'pages/illinois_status/il_sb3261_status.xml: "2/3/2026 Senate Filed with Secretary by Sen. Mary Edly-Allen"'),
     ('fa1_filed', '2026-05-11', 'SB 315 Senate Floor Amendment No. 1 filed by Sen. Mary Edly-Allen', 'pages/illinois_status/IL-SB315-history.html: "5/11/2026 Senate Senate Floor Amendment No. 1 Filed with Secretary by Sen. Mary Edly-Allen"'),
     ('fa2_filed', '2026-05-19', 'SB 315 Senate Floor Amendment No. 2 filed by Sen. Mary Edly-Allen', 'pages/illinois_status/IL-SB315-history.html: "5/19/2026 Senate Senate Floor Amendment No. 2 Filed with Secretary by Sen. Mary Edly-Allen"'),
     ('passed_both', '2026-05-29', 'SB 315 passed both houses', 'pages/illinois_status/IL-SB315-history.html: "5/29/2026 Senate Passed Both Houses"'),
     ('il_approved', '2026-07-06', "Illinois' Governor approves SB 315 (Public Act 104-0538)", 'pages/illinois_status/IL-SB315-history.html: "7/06/2026 Senate Governor Approved"'),
     ('senate_floor', '2026-05-21', 'Senate floor debate, 107th Legislative Day', 'pages/illinois_transcripts/il_senate_transcript_20260521.pdf'),
     ('house_floor', '2026-05-27', 'House floor debate, 113th Legislative Day', 'pages/illinois_transcripts/il_house_transcript_20260527.pdf')]
with open(os.path.join(H, 'dates.tsv'), 'w', encoding='utf-8') as f:
    f.write('key\tdate\twhat\tas_printed_on\n')
    for r in D:
        f.write('\t'.join(r) + '\n')
d = {k: datetime.date.fromisoformat(v) for k, v, *_ in D}


def months(a, b):
    m = (b.year - a.year) * 12 + b.month - a.month
    return m - (1 if b.day < a.day else 0), b.day - a.day if b.day >= a.day else None


m, rest = months(d['ca_approved'], d['hb4705_filed'])
rows.append(('months_ca_approved_to_hb4705', str(m), 'whole months', f'Sept. 29, 2025 to Jan. 29, 2026 (and {rest} days)', 'dates.tsv, by script'))
rows.append(('days_hb4705_to_sb3312', str((d['sb3312_introduced'] - d['hb4705_filed']).days), 'days', 'Jan. 29, 2026 to Feb. 3, 2026', 'dates.tsv, by script'))
rows.append(('days_anthropic_to_ca_approved', str((d['ca_approved'] - d['anthropic_page']).days), 'days', 'Sept. 8, 2025 (posting) to Sept. 29, 2025 (approval)', 'dates.tsv, by script'))
m2, _ = months(d['sb3312_introduced'], d['il_approved'])
rows.append(('months_sb3312_to_il_approved', str(m2), 'whole months', 'Feb. 3, 2026 to July 6, 2026', 'dates.tsv, by script'))
with open(os.path.join(H, 'counts.tsv'), 'w', encoding='utf-8') as f:
    f.write('key\tvalue\tunit\twhat\thow\n')
    for r in rows:
        f.write('\t'.join(r) + '\n')
print(len(rows), 'rows')
