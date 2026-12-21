# How to read the comparison

## The two member lists

The [source list](record/iti_pages.tsv) dates each Internet Archive capture in UTC. We used the title of every ITI link containing a member logo, including links whose logo appears as text. The selector is `a[title]:has(.member-company__logo)`. The [transcription](record/iti_tiles.tsv) gives the title, link, order and original line. Each page has a unique title for every member link. A search limited to image tags would miss Reflection AI.

We compared exact names, with the [April 23 list](tables/iti_changes.tsv) as a control. May 5 and October 2 are dates a reader could see those lists. The counts measure names appearing on pages. The snapshots leave the dates of any membership decisions, notices, additions, departures and intermediate changes open. The November redesign changed some labels. We excluded it from the arithmetic.

The [sourced company notes](tables/positions.tsv) distinguish a company’s own words, a question put to an executive, a press account and an association’s statement. A company’s appearance on a list or board gives no vote on the letter. A blank association cell indicates that the table makes no claim in that cell. The seven selected lobbying clients and the sample of companies discussed in the notes are different groups. The [source details](record/statements.tsv) state the limit on each claim.

## Seven client groups

The comparison asks about Anthropic and six other large technology or AI companies. These were selected for comparison. The results establish no ranking across the industry. The period covers seven complete reporting quarters, 2025 Q1 through 2026 Q3. The [search log](tables/queries.tsv) includes empty responses. Searches used the filing year, the client field and a specific client ID where available. A search for a registrant alone would miss reports prepared by outside firms.

The [selection list](record/selection.tsv) records all client IDs, their local numbers and the reasons for grouping them. A group can include several corporate labels. The comparison includes Amazon Web Services, Google Client Services, Google Public Sector and Meta Platforms labels that mention Facebook. It does not attempt to find every affiliate or predecessor of each company.

- The main count includes 692 reports under the primary labels and 20 under three variants. Those are seven for AWS Public Policy, Americas, six for Open AI and seven for Scale. [Read the selected registration fields](tables/identity_context.tsv). [Removing the variants](tables/sensitivity.tsv) leaves the same numbered hits. The Scale search for client ID 57254 used the ID alone. Its results enter once.
- The register can name an intermediary as client. Seven Tower 19 reports identify Aquia on behalf of Anthropic. Seven JGB reports identify Cornerstone on behalf of Google Client Services. Both groups remain [separate](tables/omitted.tsv). Including them gives 726 reports and the same matches. In particular, Aquia’s own filings naming Anthropic directly still count.
- The search also returned O.N.E. Amazon and a filing client naming Amazonas Holdings. Those six latest reports concern other clients.
- The [filers table](tables/filers.tsv) reads the printed Self box on line 7. Each group has seven self filings. Of those 49 reports, 10 name at least one proposal and three name all three. Two of those three are Anthropic filings and one is Amazon’s. Outside firms supplied three more all-three reports for Anthropic, two from Fierce Government Relations and one from Aquia.
- The three groups with no matching numbers account for 221 reports. This includes 155 for Meta, 35 for OpenAI and 31 for Scale AI. See [Meta’s trade issue text](tables/meta_trade.tsv) for examples of broader language. A zero cannot settle what a company discussed or believed.

## One filing per registration and quarter

We used the registrant and local client numbers that make up the printed Senate ID, plus the year and quarter. The LDA client directory ID is a separate field. We kept the last posting for each key using the time zone offset printed in the public response. The [filing table](tables/forms.tsv) preserves printed and indexed names. Some differ, so a filing’s spelling alone never determined its edition.

Of 786 distinct submissions returned, 33 were registrations. One of the remaining reports covered 2026 Q4. Of 752 in-window LD-2 forms, 20 were earlier versions. That leaves 732 latest reports before excluding the 14 intermediary filings and six other-client reports. All 752 forms and the [20 changes](tables/changes.tsv) remain available. Earlier versions include filings followed by an ordinary report or a termination. A later submission need not be marked as an amendment. Two sequences start with an amendment in the saved results.

The 712 include 17 termination filings and 20 with no activity. Five are both. Removing both categories leaves 680 reports and the same 23 matches. The [additional counts](tables/other_denominators.tsv) also show what changes if the report with a different House prefix is excluded.

## How we found a proposal

We read every printed Line 16, the field for specific lobbying issues. We looked for the chamber and number together, allowing spacing, case and punctuation differences. The [79 references](tables/references.tsv) retain each match and its offsets within the normalized printed text. They occur in 29 issue boxes across 23 reports. A second reading checked titles, abbreviations, adjacent bill numbers and alternate wording. A bare word such as MATCH is insufficient. Versions remain distinct until the last filing is selected.

| Proposal | House | Senate | In the main comparison |
|---|---|---|---|
| Chip Security | H.R. 3447 | S. 1705 | Yes |
| AI OVERWATCH | H.R. 6875 | S. 4456 | Yes |
| MATCH | H.R. 8170 | S. 4281 | Yes |
| Remote Access Security | H.R. 2683 | S. 3519 | Separate |

These are pairs of bill numbers in the 119th Congress. Counterparts can differ. The [three amendments](tables/requests.tsv) cited by the trade associations have separate numbers. A mention of an amendment alone would not qualify. Each proposal contributes at most once per report. Within a report, a reference on one sheet and another on a different sheet can qualify together.

**At least one** takes the union of the three sets. **All three** requires their intersection. The main comparisons count 18 reports naming Chip Security, 12 naming AI OVERWATCH and eight naming MATCH. The columns overlap. Six reports mention Remote Access Security, five for Google and one for Amazon. All six already appear in the first three sets. Only the Amazon filing names all four proposals. The [full comparison](tables/time_series.tsv) keeps each measure separate.

Restricting the test to the three [House links](record/essay_links.tsv) yields 17 reports naming at least one and four naming all three. Every Anthropic match includes H.R. 6875. Two Anthropic self filings use S. 1705 without H.R. 3447. They qualify for all three in the main count but drop from five to three for Anthropic on the House-only test. Six Google reports from its outside firm name S. 1705 without the House number. This is why Google’s lead in total reports depends on the test.

The [two Microsoft filings](tables/labor_context.tsv) from Penn Hill print “H.R.8170, MATCH Act, Entirety” under labor issues. Their surrounding language concerns workforce policy. Both H.R. 8170 and H.R. 8183 were introduced April 2, 2026. [The first concerns chipmaking equipment. The second concerns workforce legislation and talent marketplaces.](tables/match_titles.tsv) The main count records the number as printed. The alternative disregards both hits and leaves all 140 Microsoft reports in the denominator. Neither reading assigns a position or substitutes one bill for the other.

## What a date or number can show

A quarter identifies a reporting period. The posting time identifies when the filing appeared. The first matching quarter in these records may differ from the first time anyone discussed a proposal. The latest of the 23 positive reports was posted October 20, before Amodei shared his November essay. The reports cannot be read as responses to it. The comparison assigns no motive, meeting date, amount of money or support or opposition to a numbered reference.

The counts describe the saved searches at the time of collection. Later amendments, unlisted corporate names, generic descriptions and other records can change what another search finds. These are exact counts for this selection, with explicit alternative definitions. They do not estimate the amount of lobbying or establish a floor on support or opposition.

## The additional sources

The [additional source table](record/additional.tsv) adds 41 dated rows. These include 22 legislative records, 10 statements and reports on supporters, critics and Anthropic’s earlier words, six records of company views and three more association or Anthropic records. Each row gives the publisher, URL, retrieval time, hash, locator, its limit and, where available, a short extract. They supplement the [company notes](tables/positions.tsv). They do not change the report counts above, which come only from LDA.gov.

**Source times.** For P17, P18 and D04 in [the statements](record/statements.tsv) and J01, J02, J08, J09 and J10 in [the additional records](record/additional.tsv), the retrieval column gives the saved file’s timestamp to the second. The collection log entries came later the same day. R04 is Microsoft’s fourth-quarter 2025 report. January 20, 2026 is the signature date. These dates do not establish when any lobbying occurred.

- **What counts as a position.** A company’s own words count as its own. A reporter’s account, an unnamed source or an association’s letter does not. Nvidia’s December 9 quarterly report describes possible benefits of Chip Security and AI OVERWATCH and possible risks from MATCH. It asks Congress for nothing in those passages. The October 14 Reuters item reports ASML’s chief financial officer opposing the proposed MATCH limits on DUV lithography sales to China, in remarks to reporters after earnings. It supplies no ASML view of the other proposals or of S. 6088. The Dutch government’s objection on ASML’s behalf is Roll Call’s account, without a quotation. Oracle’s objection concerns S. 3519, a different bill.
- **Association letters.** The July 21, 2025 letter concerns H.R. 3447 alone and asks the committee leaders to consider alternatives before a committee vote. TechNet’s March 2026 post names the Chip Security Act without a chamber or number. Neither gives any member company’s view. Roll Call’s list of ITI members on September 23 gives no position for them.
- **Supporters.** The advocacy groups’ endorsements are dated by their announcements. FDD Action gives no date for its earlier endorsements. NBC named three of six companies behind the June Chip Security letter and noted they could benefit. The August letter is known through Semafor’s report.
- **Anthropic before the essay.** Jack Clark’s June 2025 testimony and the April 2025 diffusion-rule comments name none of the three proposals. The September 2025 Punchbowl account does not name the tracking bill. Amodei’s June 2026 essay praised MATCH and AI OVERWATCH before the September 3 letter. None of these dates marks when his advocacy began.
- **Identifying the proposals in news reports.** Roll Call identifies the proposals by senator and subject. The guide links Cotton’s chip-tracking proposal and Ricketts’s equipment proposal to amendments 6105 and 6585 by sponsor and subject, checked against Senator Warren’s release.

## The legislative record

These four sets of legislative numbers serve different purposes.

| What | Numbers | Where it stood in these records |
|---|---|---|
| Earlier bills | H.R. 3447 and S. 1705 (Chip Security), H.R. 6875 and S. 4456 (AI OVERWATCH), H.R. 8170 and S. 4281 (MATCH) | Introduced May 2025 to April 2026. Amodei’s essay linked the three House bills. |
| Senate amendments | S.Amdt. 6105, 6575 and 6585 to S. 4784 | Submitted June 24 and July 13, 2026. The associations asked that they be left out. The status file shows submission only. |
| Defense bills | S. 4784 (Senate), H.R. 8800 (House) | Cloture on taking up S. 4784 failed July 14 (50–46) and December 20 (56–42). The House passed H.R. 8800 on July 22 (216–212). The Senate received it September 14. |
| Separate package | S. 6088, Export Controls Modernization Act of 2026 | Passed the Senate by unanimous consent December 20, legislative day December 19. Listed for House consideration under suspension on Monday, December 21. |

- **How the texts differ.** Section 2 of S. 6088 calls for at least 15 days’ notice to congressional committees before approval of certain chip licenses. H.R. 6875 as introduced called for at least 30 days and provided for Congress to block a transaction by enacting a joint resolution. That comparison uses the introduced House print alone. Section 3 of S. 6088 would direct officials to seek agreements with other countries. Section 4 describes safeguards against diversion, including audits, conditional attestations and checks on location. It calls for an assessment beginning at enactment and would require safeguards within a year, subject to feasibility and waiver provisions. It leaves the method open. Sections 5 to 7 cover export enforcement, efforts to extract capabilities from AI models and fentanyl sanctions.
- **Votes.** Unanimous consent records no individual senator’s vote. The two cloture votes concerned taking up the defense bill, not the amendments or S. 6088. Cosponsoring an amendment says nothing about a senator’s vote on taking up the defense bill.
- **Dates.** The Congressional Record issue bears the legislative day of December 19. The Senate’s attestation and floor log give December 20.
- **The House.** The Clerk’s weekly list and the Majority Leader’s schedule record plans for consideration. The December 20 copy of the schedule listed the three House bills as amended. The December 21 copy lists S. 6088 instead. The schedule’s 4:00 p.m. vote estimate applies to the House as a whole, in Eastern time. A schedule establishes neither a vote on this bill nor an outcome.
- **What the records cannot show.** No legislative record here gives a company’s position, and no lobbying report here can be read as a response to the December events. The latest of the 23 matching reports was posted October 20.
