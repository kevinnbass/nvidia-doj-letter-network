# Which chip proposals appeared in lobbying reports for Anthropic and seven policy groups?

**39 of 109 quarterly reports** listed a House or Senate number for at least one of the four proposals. The reports cover January 2025 through September 2026. The eight client names were selected for comparison after a preliminary search. The counts describe this selection only.

![Quarterly lobbying reports, by proposal and client group](figure/figure.png)

## Where the reports overlap

| Client | Reports | Any | Chip Security | AI OVERWATCH | MATCH | Remote Access Security |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Alliance for Secure AI Action | 7 | 7 | 7 | 3 | 3 | 0 |
| American Security Fund | 16 | 6 | 6 | 1 | 3 | 0 |
| Anthropic | 41 | 8 | 5 | 8 | 5 | 0 |
| Center for AI Safety Action Fund | 9 | 5 | 5 | 0 | 0 | 0 |
| Demand Progress Action | 15 | 4 | 3 | 0 | 1 | 0 |
| FDD Action | 7 | 5 | 5 | 4 | 2 | 2 |
| Secure AI Project | 2 | 0 | 0 | 0 | 0 | 0 |
| The AI Policy Network | 12 | 4 | 4 | 2 | 2 | 3 |
| Selection | 109 | 39 | 35 | 18 | 16 | 5 |

Each proposal column counts a report once, even if the form cites both chambers or repeats the reference under several issues. **Any** counts a report only once across all four columns. [The combinations](tables/overlap.tsv) show that 18 reports appear in more than one column. The 74 report–proposal pairs come from 39 distinct reports.

All 8 matching reports for Anthropic listed AI OVERWATCH. Of those, 5 identified each of the three proposals that Dario Amodei later asked Congress to put in the National Defense Authorization Act. Only 3 listed all three specific House numbers in [his November 2026 essay](https://darioamodei.com/post/we-must-pace-the-frontier-part-2). See the [side-by-side references](tables/essay_comparison.tsv) and the [source passage](figure/essay_marked.png).

A bill number places a subject on a report. It cannot establish support, opposition, coordination, what anyone spent on that bill or when a contact took place. Amodei's published request supplies a separate statement of his position.

## The dates matter

[American Security Fund](pages/forms/671082a0-5c40-4c78-8006-6531d6f495aa.html) and [THE ALLIANCE FOR SECURE AI ACTION](pages/forms/59145146-9408-4b0f-95de-b83ec495f856.html) appear as clients on reports covering the first quarter of 2026. Both list the House MATCH bill, H.R. 8170. It was introduced on [April 2, 2026](pages/congress/119hr8170.xml), after that quarter ended. The reports were posted on April 16, 2026 and April 20, 2026, respectively. Both also list Chip Security. [See the two entries](tables/timing.tsv).

## A separate Senate bill

On [December 20, 2026](https://www.senate.gov/legislative/LIS/floor_activity/12_19_2026_Senate_Floor.htm) the Senate passed the Export Controls Modernization Act of 2026, **S. 6088**, without amendment by unanimous consent. Its [engrossed text](https://www.govinfo.gov/content/pkg/BILLS-119s6088es/html/BILLS-119s6088es.htm) is separate from the four proposals used to search the earlier reports. The [House Clerk](https://docs.house.gov/floor/Default.aspx?date=2026-12-21) listed it for possible consideration under suspension of the rules the week of Dec. 21, 2026. That schedule gives no House result.

For a company located in a country of concern, the Senate bill would require Commerce to deny a license for a chip in its restricted category. For a covered chip eligible for approval, the Under Secretary of Commerce for Industry and Security would have to submit the application and proposed license to House Foreign Affairs and Senate Banking at least **15 days before approval**. [Read the terms and exceptions](LIMITS.md#the-senate-example) and [the Senate print](pages/congress/119s6088es.pdf).

## Read the record

- [Every selected report](tables/reports.tsv), [matching reports](tables/matching_reports.tsv), [populated Line 16 fields](tables/line16.tsv) and [original form links](tables/forms.tsv).
- [The four pairs of bill numbers](tables/bill_numbers.tsv), [other titles and numbers](tables/other_bills.tsv), [annual results](tables/years.tsv) and [quarterly results](tables/quarters.tsv).
- [Selection and qualifications](LIMITS.md), [source guide](claims.tsv), [checks](CHECKS.md) and [offline reproduction](REPRODUCE.md).

The Senate [LDA.gov API](https://lda.gov/api/) responses were retrieved on December 20, 2026. The [saved form pages](record/sources.tsv) span November 24, 2026 through December 20, 2026.

Senate Office of Public Records cannot vouch for the data or analyses derived from these data after the data have been retrieved from LDA.gov.
