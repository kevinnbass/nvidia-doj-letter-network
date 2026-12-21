# Source checks

## Coverage

The [directory](tables/directory.tsv) has 37 client IDs returned by 8 name searches. Each ID was queried separately for each filing year. The [name route and ID route](tables/routes.tsv) agree on 151 unique filing IDs and every field in their JSON objects. These responses include registrations, reports, earlier versions and related names. The [source register](record/sources.tsv) gives the URL, retrieval time, size and SHA-256 for each original.

## Forms and amendments

- All 133 quarterly versions have their original LD-2 print forms here. The [form index](tables/forms.tsv) records the printed and API names, registrant and local client numbers, signatures, periods, amendment and termination markers, activity status and bill sets. The extra registration is the example discussed in [the scope notes](LIMITS.md).
- There are 312 populated Line 16 descriptions on the 109 selected forms. The API returned 307. The 5 extra fields are all on [the Cuneo form](pages/forms/b97359ae-cedb-4c1b-8aae-1c04059b2aa8.html). Repeating the count directly on the print forms produced the same 39 matches. The [print fields](tables/line16.tsv) give the original HTML line numbers, issue codes, text, chamber numbers and proposal labels. A break in the HTML is shown as a space.
- [All 5 amendment pairs](tables/amendments.tsv) are traceable by both filing IDs. In 2 pairs the issue code or wording changed. All pairs retained the same set of target proposals. Use the latest report only.

## Independent comparison

An independent reading of the name-search pages covered 151 filing versions, 403 API descriptions and 145 numeric spans, including the two misleading references. The saved readings are [filings](record/reviewed_filings.tsv), [issue hashes](record/reviewed_issues.tsv) and [references](record/reviewed_references.tsv). A second extraction of the original forms checked the form fields and bill numbers. Differences in issue sequence and printed name format do not change report identity. See the [specific decisions](LIMITS.md#what-constitutes-a-match).

[The figure records](figure/record.tsv) trace its numbers to the filing IDs. [The drawing table](figure/elements.tsv) locates each label, number and bar. [The marked crop](figure/essay_marked.png) is one passage from Amodei's essay. Its linked bill numbers are compared separately with the [numbers on each report](tables/essay_comparison.tsv).

The [Senate print](pages/congress/119s6088es.htm) used here is the one identified as engrossed. The [legislative source index](tables/legislative_sources.tsv) ties its conditions to the text, the Senate action to the floor record, and the possible House consideration to the dated heading and item. The calendar is a snapshot.
