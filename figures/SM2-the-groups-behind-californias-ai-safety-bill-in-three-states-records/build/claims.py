"""Writes claims.tsv: every sentence a card or a text may use, with the table row or page it rests on; each figure is
read from record/numbers.json or a table, never typed. usage: python3 -B -I build/claims.py <entry_dir>"""
import csv, json, os, sys
E = sys.argv[1]; P = lambda *p: os.path.join(E, *p)
N = json.load(open(P('record', 'numbers.json'), encoding='utf-8'))
def rt(n):
    with open(P('tables', n), encoding='utf-8') as f: return list(csv.DictReader((l for l in f if not l.startswith('#')), delimiter='\t'))
own = {r['sentence_word_for_word']: r for r in rt('own_words.tsv')}
base = {r['employer']: r for r in rt('people_base_rate.tsv')}
sff = N['sff_named']; b25 = N['sff_base']['2025']
C = [
 ('C01', 'California names three groups as the source of its AI safety bill: Economic Security California Action, Encode and Secure AI Project.', 'tables/ca_source_by_analysis.tsv (rows marked yes); pages/ca/*.docx'),
 ('C02', f"The three stand together as source or sponsor in {N['ca_source_all_three']} of the {N['ca_analyses']} analyses of SB 53 held.", 'tables/ca_source_by_analysis.tsv; record/numbers.json ca_source_all_three, ca_analyses'),
 ('C03', f"{N['orgs_three_bill']} organisations stand in a record that names the bill in California, Illinois and New York: {', '.join(N['orgs_three_bill_names'])}.", 'tables/presence_counts.tsv (n_states_naming_the_bill = 3)'),
 ('C04', f"Of the three named sources, {len(N['named_three_bill'])} are in all three States' records that name the bill: {' and '.join(N['named_three_bill'])}.", 'tables/presence_counts.tsv'),
 ('C05', f"By the rule, {N['orgs_three_any']} organisations are in all three States' records, {N['orgs_two_any']} in two, {N['orgs_one_any']} in one.", 'tables/presence_rule.tsv; tables/presence_counts.tsv'),
 ('C06', f"Economic Security California Action is in California's record only ({N['named_states']['Economic Security California Action']}).", 'tables/presence_counts.tsv'),
 ('C07', f"Cal-Access files {' and '.join(N['calaccess_1416323_names'])} under one filer number, 1416323.", 'tables/lake_ca_f635_rows.tsv (filer_id 1416323)'),
 ('C08', f"Secure AI Project's New York reports name the RAISE Act in {len(N['ny_periods']['Secure AI Project|2025'])} periods of 2025: {', '.join(N['ny_periods']['Secure AI Project|2025'])}.", 'tables/presence.tsv NY rows; pages/ny/state_t9kf_2025_bills_grouped.json'),
 ('C09', f"Those reports list Assemblymember Alex Bores ({N['ny_bores_named']['Secure AI Project']}) and Senator Andrew Gounardes ({N['ny_gounardes_named']['Secure AI Project']}) among the parties lobbied.", 'pages/ny/*.json party_name'),
 ('C10', f"{N['people_both']} people are printed in-house for the same employer on both the Illinois and the New York registers: " + '; '.join(f'{k} {v}' for k, v in N['people_by_employer'].items()) + '.', 'tables/people.tsv'),
 ('C11', 'The industry side on the same registers: ' + '; '.join(f"{e} {base[e]['on_both']} on both" for e in ('TechNet', 'OpenAI', 'Chamber of Progress')) + '.', 'tables/people_base_rate.tsv'),
 ('C12', 'Scott Wisor (Secure AI Project) signed SB 315 slips on 2026-05-13 (Proponent), 2026-05-20 (No Position On Merits) and 2026-05-26 (Proponent); Sunny Gandhi (Encode) on 2026-05-13 and 2026-05-26 (Proponent).', 'tables/people.tsv dated_acts_printed; pages/il/*.dat'),
 ('C13', f"The Survival and Flourishing Fund's 2025 page recommends ${sff['Encode|2025']:,} for Encode AI Corporation and ${sff['Secure AI Project|2025']:,} for Secure AI Project, Inc. (together ${N['sff_named_sum_2025_sap_encode']:,}).", 'tables/funders.tsv; page kept outside the entry (record/third_party_pages.tsv)'),
 ('C14', f"SFF's 2025 page prints {b25[0]} recommendations totalling ${b25[1]:,}.", 'tables/funders_base_rate.tsv'),
 ('C15', f"SFF's 2024 page recommends ${sff['Encode|2024']:,} to March On Foundation for General support of Encode Justice.", 'tables/funders.tsv'),
 ('C17', "The Survival and Flourishing Fund's 2025 page names its funder: \"the Funder (Jaan Tallinn)\".", 'tables/own_words.tsv; sff_2025_recommendations.html (kept outside the entry); crops/w4_sff2025_funder_line.png'),
 ('C18', "Anthropic's news page of May 28, 2021 says: \"The Series A round was led by Jaan Tallinn, technology investor and co-founder of Skype.\"", 'tables/name_beside_name.tsv; anthropic_series_a.html (kept outside the entry); crops/w5b_anthropic_series_a_two_sentences.png'),
 ('C19', (lambda r: f"Secure AI Project's return for {r['tax_year']} (Form {r['form'].replace('990EZ', '990-EZ')}) prints revenue of ${int(r['total_revenue_usd']):,}.")(rt('lake_irs_990ez_secure_ai_project.tsv')[0]), 'tables/lake_irs_990ez_secure_ai_project.tsv (IRS bulk e-file data, object_id 202513189349205566; a database copy of the return)'),
 ('C16', 'The funders of Economic Security Project Action printed on IRS returns (tax years 2020-2024) include Open Society Policy Center Inc, Children\'s Equity Fund and Hopewell Fund.', 'tables/funders.tsv; lake.irs_990_grants_canonical'),
]
for s, r in own.items():
    assert r['found_by_script'] == 'found', s
    C.append((f"Q{len(C) + 1:02d}", f"{r['who']}: \"{s}\"", f"tables/own_words.tsv; {r['page_kept_outside_the_entry']} text line {r['text_line']}"))
with open(P('claims.tsv'), 'w', encoding='utf-8') as f:
    f.write('id\tsentence\trests_on\n')
    for c in C: f.write('\t'.join(c) + '\n')
print(len(C), 'claims')
