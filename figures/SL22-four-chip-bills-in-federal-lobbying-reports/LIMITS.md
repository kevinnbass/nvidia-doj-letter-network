# How to read the counts

## Which reports qualify?

The client labels come from an earlier search for chip legislation. Anthropic and seven named policy groups form a selected comparison. A fresh search by client and year looked at every issue on each returned quarterly report, including returns without a bill name. This design does not support a market ranking or prevalence estimate.

[The exact spellings and client IDs](record/client_fields.tsv) identify the selection. [Searches](tables/searches.tsv) record the request, retrieval time, result count, page and response hash. [The directory](tables/directory.tsv) includes quarters without a filing. Counts combine filed labels for each named client, including ordinary spelling and suffix variants. Names alone cannot prove identity across organizations.

The unit is one client ID, registrant ID, year and reporting quarter. The latest posted LD-2 for that combination replaces the previous version. Separate registrants working for one client file separate reports. The local client number on a form can repeat across registrants. The search uses the API client object's id with the registrant object's id.

There were 151 submissions, including 18 registrations and registration amendments. Of 133 LD-2 versions, 5 were superseded. Of the 128 remaining forms, 19 fall outside the selected client labels. The 109 selected reports include 3 terminations, of which 1 was marked for no activity. The [Alliance termination](pages/forms/9b15d16f-ede2-4b89-b7e2-61bd5ccaf8e6.html) includes a Chip Security number. A termination can carry a bill.

The counts are exact for these filed labels, selected quarters, versions, fields and numbers as retrieved. They do not measure every possible spelling, issue, registration, client relationship or later correction.

## Client choices

| Client selection | Reports | Any | Several proposals |
| :--- | ---: | ---: | ---: |
| Selected client labels | 109 | 39 | 18 |
| Include Aquia via Tower 19 | 116 | 39 | 18 |
| Include Nevada former-name client | 113 | 39 | 18 |
| Include both related labels | 120 | 39 | 18 |
| All names returned | 128 | 39 | 18 |

- 7 reports name Aquia Group on behalf of Anthropic as the client and Tower 19 as the registrant. Including that contract would move the Anthropic base from 41 to 48. The main count includes reports whose client field names Anthropic directly, including reports filed by Aquia Group.
- 4 reports use a Nevada entry with a Lionheart Ventures former name and a private-company description. The selected AI Policy Network entries list Delaware and describe nonprofit activity. A common name alone is insufficient to join those records.
- The remaining names are Demand Progress Education Fund (7) and AI Policy Network Action (1). Both stay distinct from the selected clients.

## What constitutes a match?

| Proposal | House number | Senate number |
| :--- | ---: | ---: |
| Chip Security Act | 3447 | 1705 |
| AI OVERWATCH Act | 6875 | 4456 |
| MATCH Act | 8170 | 4281 |
| Remote Access Security Act | 2683 | 3519 |

Use the specific issues on Line 16 of an LD-2. Require a chamber and a number for the same proposal in the 119th Congress. House and Senate versions can differ. A common proposal name does not imply identical text. Punctuation and spacing vary on the forms. The [original fields](tables/line16.tsv) preserve the words, and the [API reference spans](tables/references.tsv) identify every accepted occurrence, even on a superseded report. Use the status column before counting.

- In the [original form](pages/forms/65ea7ddf-457e-472b-8893-731f29c11339.html) for The AI Policy Network, the trade issue lists S. 1705 and H.R. 3447 without the Chip Security title. They count once. The preceding SAFE Chips reference is separate.
- The [Secure AI Project registration](pages/forms/11156344-0c6e-4ca3-90a0-bb311af8cb68.html) uses the name MATCH without a bill number. It is an LD-1. Other proposals also used that name. [The two quarterly reports](tables/reports.tsv) for this client carry no qualifying number.
- On the [original form](pages/forms/2816115c-eedd-49e7-90fa-0feb9f31b6c7.html) the Alliance pairs the OVERWATCH name with an unrelated Senate number. H.R. 6875 independently qualifies. On the [original form](pages/forms/77acb206-e3df-4e87-9d44-415d6bde9a0c.html), FDD Action lists H.R. 4281, a different measure from S. 4281. See [other bills](tables/other_bills.tsv) and the [independent reading of the spans](record/reviewed_references.tsv).
- When a title appeared alone under one issue but the correct number appeared on another part of the same report, the number determined the match. No additional quarterly report qualified on title alone.
- [Anthropic's first-quarter report](pages/forms/1fc93141-c0f8-4174-98dd-850afbed1b12.html) already listed the AI Diffusion Rule and export controls in 2025. Of its 14 reports in 2025, 0 listed any of the four target proposals by number. Its 27 reports in 2026 through the third quarter had 8 matches. That comparison cannot date the start of work on export controls.

## Source differences

The [Cuneo report for Demand Progress Action](pages/forms/b97359ae-cedb-4c1b-8aae-1c04059b2aa8.html) has an empty API activity array. Its printed Line 11 is unchecked and it has 5 populated Line 16 fields, including one on AI safeguards. Read all of them in [the print transcription](tables/line16.tsv). None contains a target number. In contrast, [the no-activity termination](pages/forms/dd093e14-a4b2-40dc-89e6-9c0ecc211f84.html) has Line 11 checked. The print comparison includes both forms.

Aquia Group's API name ends in Inc. The original prints show LLC. Some forms include an honorific for Katherine Oh. Both names, their identifiers and the posting and signature times are in [forms.tsv](tables/forms.tsv). Match the issue text and code with repetitions intact. The API can present issues in a different order.

## The Senate example

The four search subjects are earlier proposals. The November 2026 essay asks for three of them as part of the National Defense Authorization Act. Neither the reports nor that request establishes support for S. 6088 or for any particular provision of the later Senate text.

The illustration of the Senate bill in the guide uses only its [engrossed print](pages/congress/119s6088es.htm). Section 2 would add section 1758A to the Export Controls Act. The example fixes one location for the recipient. Subsections (a) and (b) also cover reexports, transfers within a country, headquarters and the headquarters of an ultimate parent. The notice interval runs back from approval. That interval sets the time for advance notice. The provision leaves the licensing decision with Commerce. The Under Secretary must consult the agencies on the Operating Committee for Export Policy. The proposed license has certification and supporting-data requirements.

Subsection (d) mandates denial for a restricted chip going to an entity in a country of concern and also reaches certain entities outside such a country. Subsection (e) sets a separate presumption of denial. Subsection (f) addresses access, including remote access, under a separate regulatory timetable. Subsection (g) defines the committees, country category and technical thresholds, with exclusions for products outside the data-center criteria and certain microprocessors. Use the [original lines for each provision](tables/legislative_sources.tsv) to check the precise conditions.
