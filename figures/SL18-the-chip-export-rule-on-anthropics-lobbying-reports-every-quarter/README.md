# Anthropic’s federal lobbying reports and the chip export rule

Anthropic’s in-house reports named the Commerce Department’s January 2025 chip export rule in **seven consecutive quarters**, from Q1 2025 through Q3 2026. The original report and the amendment for Q2 2025 cover the same quarter. That gives eight filings across the seven quarters.

On April 30, 2025, Anthropic recommended stronger controls. On May 13, Commerce announced a rescission and said a replacement rule would follow. **Six quarters ended after the announcement. Five began after it.** The April–June report covers both sides of May 13. The repeated filing language identifies the subject. It leaves open what Anthropic requested after the announcement.

[Start with the seven-row table](tables/the_rule_by_quarter_with_the_words_each_report_prints.tsv). Compare each start and end date to 2025-05-13. The filing links and line numbers lead back to the [Senate disclosure records](pages/lda_filings_rows.tsv). The Federal Register calls BIS-2025-0001 the Regulations.gov ID. The docket number is 250107-0007.

## What the reports name

Of 69 quarterly reports and amendments filed for Anthropic from January 2023 through September 2026, 40 name at least one measure. The [grouping table](data/input/bill_groups.tsv) maps 50 numbered labels and 18 labels starting with a name to **52 bills, rules, executive orders and other measures**. This includes policies without a bill number. Companion bills share one row. Filing 9389667a prints the Defense Production Act and P.L.115-232 as a single item, which is grouped once.

The [52-row table](tables/the_52_bills_rules_executive_orders_and_other_measures_on_its_reports.tsv) identifies all filing UUIDs, issue lines, quarters and categories. The [11 public matches](tables/the_11_positions_found_in_print.tsv) come from seven rows supported by company statements, three by one essay by CEO Dario Amodei, and one by a sponsor’s release. These are positions on a bill, provision or policy topic. The other 41 lack a match in the material read.

- Amodei’s November 2026 essay links the House versions of the three chip bills. The Senate companions are included for counting.
- The H.R. 1 statement concerns a single proposed ten-year moratorium amendment. The separate unnumbered moratorium and federal framework entries are policy positions. The July statement about state action includes the condition “if the federal government fails to act.”
- S. 3741 appears in the Q3 2026 report under both CPI and SCI. [Sen. Tom Cotton’s November 18 release](pages/senate/cotton_2026-11-18.html) lists Anthropic as an endorser. The [Senate status record](pages/govinfo/BILLSTATUS-119s3741.xml) supplies the bill number, title, sponsor and committee action. The [February 4 release](pages/senate/cotton_2026-02-04.html) has an earlier list without Anthropic. The claim is attributed to the sponsor.

## Pictures in order

1. [The chip export rule on seven quarters of reports](card_1_the_chip_export_rule_on_anthropics_reports_every_quarter.png) shows the filing dates alongside the April recommendation and the May announcement. Two marked crops show the announcement date and replacement language.
2. [The licensing rule and Anthropic’s three requests](card_2_the_rule_in_its_own_words_and_anthropics_three_asks.png) shows the license sentence as published, the exceptions and the proposal for more chips for some Tier 2 countries.
3. [Eleven public positions](card_3_fifty_two_on_its_federal_lobbying_reports_eleven_positions_in_print.png) gives each position and the reporting quarters. An orange bar indicates a mention. The seven bars run from Q1 2025 to Q3 2026.
4. [When each measure first appeared](card_4_what_its_federal_reports_name_by_quarter_and_by_kind.png) places each measure in its first reporting quarter. A ring means a public match was found at some point. The liability row has one match among four measures. Two additional bills with a liability clause appear in the reporting and checks row.

## Reading the evidence

- [Claims](claims.tsv) pairs each quotation with a source, hash and a check of altered wording. Derived rows cite the inputs. [Counts](counts.tsv) explains each calculation.
- [Card text](record/card_text.tsv) gives the statements in reading order and their sources. [Chart marks](record/card_marks.tsv) maps all 52 marks to the underlying issue lines, quarter, source claim when present, and coordinates.
- [Government files](pages/INDEX.tsv) lists the saved government originals and the disclosure extract. [API sources](record/filing_sources.tsv) and [company documents](record/company_documents.tsv) identify originals kept outside this entry.
- [Limits](LIMITS.md) explains the evidence and exclusions. [Reproduction](REPRODUCE.md) and [checks](CHECKS.md) cover the rebuild and verification steps.
