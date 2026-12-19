"""Writes README.md, LIMITS.md and REPRODUCE.md with every figure read from record/numbers.json and tables/.
usage: python3 -B -I build/docs.py <entry_dir>"""
import csv, json, os, sys
E = sys.argv[1]; P = lambda *p: os.path.join(E, *p)
N = json.load(open(P('record', 'numbers.json'), encoding='utf-8'))


def rt(n):
    with open(P('tables', n), encoding='utf-8') as f: return list(csv.DictReader((l for l in f if not l.startswith('#')), delimiter='\t'))


base = {r['employer']: r for r in rt('people_base_rate.tsv')}
import re
sap = [r for r in rt('funders.tsv') if r['group'] == 'Secure AI Project'][0]
spec = re.search(r'Speculation: \((\$[\d,]+)\)', sap['line_or_id']).group(1); sap_amt = f"${int(sap['amount_usd']):,}"
sff = N['sff_named']; b25 = N['sff_base']['2025']; b24 = N['sff_base']['2024']
counts = {r['organisation']: r for r in rt('presence_counts.tsv')}
others3 = [o for o in N['orgs_three_bill_names'] if o not in ('Encode', 'Secure AI Project')]
README = f"""# SM2: the groups California names as the source of its AI safety bill, in the records of California, Illinois and New York

**The point.** California's Legislature names three groups as the source of SB 53: Economic Security California Action, Encode and Secure AI Project
(together, as source or sponsor, in {N['ca_source_all_three']} of the {N['ca_analyses']} analyses held). Two of them, Encode and Secure AI Project, stand in a
record that names the bill in all three States. {N['people_both']} people are printed in-house for the same employer on both the Illinois and the New York
lobbying registers; {sum(v for k, v in N['people_by_employer'].items() if k in ('Encode', 'Secure AI Project'))} of them for those two groups. The Survival and
Flourishing Fund's own page recommends ${N['sff_named_sum_2025_sap_encode']:,} for the two in its 2025 round.

Every row is a public record as printed: dates beside dates, names beside names, sums beside names. No record read prints who wrote any text.

## The cards
- `cards/card_1_the_count.png`: the organisations in two or three States' records, the three named sources first; one cell per State with the kind of record
  (filled mark: a record that names the bill; open mark: a registration with no bill). Count: {N['orgs_three_bill']} organisations in a record naming the bill in all three States.
- `cards/card_2_the_people.png`: the {N['people_both']} people on both the Illinois and New York registers for the same employer, with the SB 315 witness slips they signed.
- `cards/card_3_the_funders.png`: the point first (one fund's page recommends ${N['sff_named_sum_2025_sap_encode']:,} for Encode and Secure AI Project in 2025;
  the page names its funder); the Survival and Flourishing Fund's rows only, as bars to one scale (Secure AI Project: the fund's 1 row; Encode: the fund's 2 rows),
  each with year, recipient, purpose, amount and the page's label (recommended); under Secure AI Project's row, the revenue its Form 990-EZ for 2024 prints
  (tables/lake_irs_990ez_secure_ai_project.tsv: the IRS bulk e-file data, a database copy of the return); the fund's sentence that names "the Funder (Jaan Tallinn)"
  (crops/w4_sff2025_funder_line.png) above the fund's two rows of 2025 (crops/w2_sff2025_encode.png, crops/w3_sff2025_secureai.png: the row's six cells in the
  page's order (Source, Organization, Track Rec., Total Funding Rec., Receiving Charity, Purpose), one to a line: the page's style sheets are not saved); one line
  for the third group, whose parent's printed funders are of another kind (its two largest by sum and the count of the rest). No other funder of Encode or Secure AI
  Project stands on the card; all their rows are in tables/funders.tsv.
- `cards/card_4_in_their_own_words.png`: both groups' sentences on corporate funding, word for word, each introduced as its own page's words; Secure AI Project's
  "About" sentence; its team page's two phrases with the marked crop of that page (crops/w1_white_bio.png). The team page is the group's own account; no
  official page was read for the Senate post.
- `cards/card_5_a_name_beside_a_name.png`: two pages that print the same name, as marked crops with their labels and dates: the fund's 2025 sentence
  (crops/w4_sff2025_funder_line.png) and Anthropic's news page of May 28, 2021 (crops/w5b_anthropic_series_a_two_sentences.png: two sentences as the page prints them, the first clause marked; tables/name_beside_name.tsv). Nothing joins
  them but their place on the card. Card 4 could not hold this block within 1.25 (it would have been about 4,360 pixels tall), so it has a card of its own.
- `views/`: each card at 390 and 430 pixels wide.

## The tables
- `tables/presence.tsv` (one row per organisation, State and record line), `presence_rule.tsv` (the rule), `presence_counts.tsv` (the count).
- `tables/ca_source_by_analysis.tsv`: each analysis of SB 53 and each named group: source or sponsor printed, yes or no.
- `tables/people.tsv`, `people_base_rate.tsv`; `tables/funders.tsv`, `funders_totals.tsv`, `funders_base_rate.tsv`; `tables/own_words.tsv`; `tables/name_beside_name.tsv`; `tables/lake_irs_990ez_secure_ai_project.tsv` (build/q_returns.sql); `tables/timeline.tsv`.
- `tables/lake_*.tsv`: the register and tax-return rows as read from a database copy of the official registers (Cal-Access, the Illinois lobbyist register,
  the New York registrations, IRS Form 990 grant schedules); `tables/in_ca_lists_sb53.tsv`: the analyses' support and opposition lists, each found again in its file.
- `claims.tsv`: every sentence a card or a text may use and what it rests on. `pages/`: the governments' own files (INDEX.tsv). `record/third_party_pages.tsv`:
  the organisations' and funds' pages, one row each with the sentence used.
"""
LIMITS = f"""# LIMITS

## Base rates first
- **Organisations.** By the rule in tables/presence_rule.tsv, {N['orgs_total']} organisations stand in at least one of the three States' records read;
  {N['orgs_three_any']} in all three, {N['orgs_two_any']} in two, {N['orgs_one_any']} in one. Of the {N['orgs_three_bill']} in a record naming the bill in all
  three, {len(others3)} are not named sources: {', '.join(others3)}.
- **People.** In-house names on both registers, by employer: """ + '; '.join(f"{e} {r['on_both']} of {r['in_house_names_IL']} Illinois names" for e, r in base.items()) + f""".
- **Funds.** SFF's 2025 page prints {b25[0]} recommendations totalling ${b25[1]:,}; its 2024 page {b24[0]} totalling ${b24[1]:,}. FLI's 2024 page prints
  {N['fli_base'][0]} "Amount recommended" rows totalling ${N['fli_base'][1]:,}.

## What cuts against the cards, strongest first
0. On the funders and the name beside the name (first among what cuts):
   - A recommendation is the fund's own label; payment is not printed on the page.
   - Encode's sentence names "executives at frontier AI companies"; an investor of 2021 is not printed as an executive on any page read.
   - No page read says whether the person named holds Anthropic shares today.
   - The fund recommended {b25[0]} grants in 2025 (${b25[1]:,}); the two rows for these groups are ${N['sff_named_sum_2025_sap_encode']:,} of it.
   - Nothing on any page read says that this person directs, steers or decides anything for either group, or that the fund's money produced any bill.
     The two pages stand side by side on card 5 and nothing else joins them.
1. Presence is not authorship. A list entry, a slip, a report or a registration shows that a group stood in the record. No record read prints who wrote any
   text, and nothing here shows that anyone coordinated anything.
2. Industry groups stand in all three States too, and some on the other side: Chamber of Progress and TechNet are listed against SB 53 in California's analyses
   (opposed, or amendments asked) and filed Illinois slips as opponents.
3. A registration without the bill's number shows presence, not work on that bill.
4. A recommended grant is not proof of payment. SFF prints recommendations (S-process); payment and timing are not printed. For Secure AI Project the 2025 page
   prints a Speculation Grant of {spec} beside the {sap_amt} recommendation, with a footnote on which amount is meant to be granted.
5. Registering staff in every State a group works in is ordinary practice for small advocacy groups; that is the base rate above.
6. Economic Security California Action is in California's record only by this rule. The tax-return grants are to Economic Security Project Action (tax years
   2020-2024, purposes such as child tax credit work), a different printed name that Cal-Access files under the same filer number.
7. Encode Justice and Encode AI Corporation are joined here by the analyses' and Encode's own naming and the fiscal sponsors' purpose lines; no official record
   joining them was read.
8. The Becky White sentences are Secure AI Project's own page, not an official record; no official New York Senate page was read.
   The team page says "passing the RAISE Act with former Assemblymember Alex Bores in 2025"; no record read prints who drafted or wrote that act.
9. The New York reports are read from the State's service (data.ny.gov t9kf-dqbc) as grouped rows; reports that spell the bill in free text are not caught.
10. California individual lobbyists for these employers are not printed in the database copy of Cal-Access read, so no person is placed in California.
11. An earlier reading of the same records counted 4 organisations naming the bill in all three States, not {N['orgs_three_bill']}: it read OpenAI, TechNet and Secure AI Project in New York from the registrations, which print no bill, where the State's bi-monthly reports (data.ny.gov t9kf-dqbc) name A6453/S6953 for all three.
12. Secure AI Project's sentence on its "About" page ("Thanks in part to our work ...") stands on card 4 word for word, introduced as its own page's words; no line of this entry restates it, and no record read shows what any group's work produced.
13. Card 3 draws only the Survival and Flourishing Fund's rows. Encode's other printed funders ({len({r['funder_as_printed'] for r in rt('funders.tsv') if r['group'] == 'Encode' and not r['funder_as_printed'].startswith('Survival')})} funders, {len([1 for r in rt('funders.tsv') if r['group'] == 'Encode' and not r['funder_as_printed'].startswith('Survival')])} rows) are in tables/funders.tsv. Economic Security Project Action's {len([1 for r in rt('funders.tsv') if r['group'].startswith('Economic')])} grant rows ({len({r['funder_as_printed'] for r in rt('funders.tsv') if r['group'].startswith('Economic')})} funders) are there too; the card gives its two largest funders by sum and the count of the rest. Secure AI Project's revenue for 2024 is read from the IRS bulk e-file data (a database copy of its Form 990-EZ); the return's own page was not read.
14. The fund's rows on card 3 are crops of the saved page with its style sheets missing, so the grid shows one cell to a line; the small mark before "Some of the recommendations" in the crop of the fund's sentence is the page's list bullet, as the page prints it.
"""
REPRODUCE = """# REPRODUCE

1. `python3 -B -I build/derive.py . <folder of the third-party pages>`: builds every table in tables/ and record/numbers.json from pages/ and tables/lake_*.tsv.
   The third-party pages (record/third_party_pages.tsv: address, saved time, sha256) are fetched again by plain GET into one folder.
2. `python3 -B -I build/cards.py .`: draws cards/ and views/ (fonts in build/fonts, with their licences).
3. `python3 -B -I build/claims.py .` and `python3 -B -I build/docs.py .`: claims.tsv, README.md, LIMITS.md, REPRODUCE.md.
4. `python3 -B -I build/ladder.py . <folder of the third-party pages>`: the ladder (every level with a control that must fail).
5. The lake rows were read with build/q_*.sql and the queries written in tables/lake_*.tsv headers' build notes: the Illinois lobbyist register
   (Socrata 9xbi-x7x8), New York registrations (se5j-cmbb), Cal-Access CVR_LOBBY_DISCLOSURE_CD (Form 635), the IRS Form 990 grant schedules, and
   Secure AI Project's Form 990-EZ for 2024 in the IRS bulk e-file data (build/q_returns.sql).
For an agent: run the four steps in order from the entry folder; every figure on a card comes from record/numbers.json or a table, so a changed input
changes the card.
"""
open(P('README.md'), 'w').write(README); open(P('LIMITS.md'), 'w').write(LIMITS); open(P('REPRODUCE.md'), 'w').write(REPRODUCE)
print('docs written')
