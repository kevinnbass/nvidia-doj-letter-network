# What was checked, how, and what remains open

This page lists the checks behind the entry, what each one covered, and what none of them covered. The checks used saved records. Some originals remain outside this entry. In particular, the third reader also used five outside index records for Arm Holdings PLC. None of these checks is a fresh collection, and none of them certifies the entry as a whole. [REPRODUCE.md](REPRODUCE.md) explains how to rerun the program checks yourself.

## 1. The lobbying report census

**What was read.** 32 saved searches of the LDA.gov filing index returned 830 results and 786 distinct submissions. Of those, 33 were registrations. One of the remaining reports covered 2026 Q4. The other 752 were LD-2 quarterly reports for 2025 Q1 through 2026 Q3, and each was compared with its own printed form. Per-client-ID searches are in [tables/queries.tsv](tables/queries.tsv), with empty responses kept.

**How.** An independent census read every one of the 752 prints and compared names, periods, posting times, issue codes and the full Line 16 text with the search results. It found no unresolved discrepancy and no form left unread. It then selected the latest edition for each Senate registrant and client number and quarter. That gives 732 latest reports, of which 712 fall under the seven selected client groups. The other 20 are 14 intermediary filings and six reports for unrelated clients. The 20 earlier editions are kept in [tables/changes.tsv](tables/changes.tsv).

**A second, separate reading.** A second reader used the signed times printed on the forms instead of the posting timestamps and selected the same 732 latest editions. It read 2,253 Line 16 boxes, including blank ones, of which 2,233 were filled. It found the same 29 boxes naming a proposal, in the same 23 reports. It also confirmed each of the 29 by the proposal's title as well as its number. The separate workforce bill H.R. 8183 served as a control for the shared word MATCH.

**A third, reverse reading.** A third reader started from the 786 search results and 11 separate Arm records (six Arm Inc. filings and five Arm Holdings PLC filings) and worked back to the tables. The six additional Arm Inc. prints appear in the [examples](tables/arm_examples.tsv). The reader checked the five Arm Holdings PLC filings through Invariant LLC in the saved index only. The readings agreed on all 797 rows, including client, registrant, quarter, posting time and edition where applicable. The text comparison covered the 752 quarterly prints. The reader matched each bill reference by normalized position in the text. The first pass disagreed because it counted a blank box as an issue and kept spaces inside Senate IDs. Once those reading rules matched, all 2,253 boxes agreed by line, code and text hash.

**Qualifications.** Every difference the census noted has one written treatment in [record/filing_notes.tsv](record/filing_notes.tsv), 75 in all. They include printed and indexed client or registrant names that differ (39 and 28 forms), two sequences that start with an amendment, one later termination and one form whose printed House prefix differs from the registrant's (see section 4). The two Microsoft reports printing H.R. 8170 among workforce issues are listed separately in [tables/labor_context.tsv](tables/labor_context.tsv).

**What it does not show.** The census covers the saved searches for the seven selected client groups. It does not find every affiliate, predecessor or intermediary of each company, and it does not establish a company's position, a contact date or spending on any bill.

## 2. The bill numbers

The eight bill numbers for the four proposals were read from the official Congress.gov bill status records in `pages/congress/`, with chamber, number, Congress, title and introduction date. See [tables/bills.tsv](tables/bills.tsv). The three House links in Amodei's essay were matched to H.R. 3447, H.R. 6875 and H.R. 8170 ([record/essay_links.tsv](record/essay_links.tsv)). H.R. 8170 and H.R. 8183 were both introduced April 2, 2026, and both use MATCH in a title. Their official titles differ ([tables/match_titles.tsv](tables/match_titles.tsv)).

**A correction.** The reverse reader found that an earlier version of the bill table labeled the display title as the official title. The two differ for seven of the eight numbers. [tables/bills.tsv](tables/bills.tsv) now keeps both in separate columns. No count changed.

## 3. The ITI member lists

The member list was transcribed from three Internet Archive captures of the ITI membership page, dated April 23, May 5 and October 2, 2026 ([record/iti_pages.tsv](record/iti_pages.tsv)). A separate reader re-extracted every member link title, address, line and position from the saved captures and compared them with all 82 names in [tables/iti_names.tsv](tables/iti_names.tsv) and both changes in [tables/iti_changes.tsv](tables/iti_changes.tsv). A control showed that changing a title or dropping a row made the comparison fail. All 80 April names appeared on May 5. Of the 80 May names, 79 appeared on October 2. Anthropic alone was missing. IonQ and Reflection AI were added, bringing the October list to 81 names. The Reflection AI link shows text rather than an image, so a count of logo images alone would miss it. The captures show what a reader could see on those dates. They do not date any decision, notice or departure.

The ITI captures are not included in this entry. With your own copies you can repeat the check with `--original-lists` (see [REPRODUCE.md](REPRODUCE.md)).

## 4. Registrations and context forms

17 context forms are joined in [tables/identity_context.tsv](tables/identity_context.tsv). Nine are registrations filed before 2025, listed in [record/earlier_registrations.tsv](record/earlier_registrations.tsv). Each was matched to its client and registrant numbers, form type and printed posting time, and each registration's effective date was read from the form. One Card & Associates termination report for Amazon, for 2025 Q1, prints a House ID whose prefix differs from the House registrant number in its search result. Its effect appears in [tables/other_denominators.tsv](tables/other_denominators.tsv) under scope `without_house_difference`, where Amazon falls from 176 reports to 175 and its match stays.

## 5. Company statements and press accounts

**The main statements.** An independent reader compared 64 statements and 40 extracts in [record/statements.tsv](record/statements.tsv) with 47 saved originals, and the 20-company map in [tables/positions.tsv](tables/positions.tsv) with its sources. It found the claims matched the saved records within their stated limits. One correction followed, to the limit attached to P12, Meeks's question about paid lobbyists. The longest quotation from any single address is 23 words. The House interview of December 1 was read from the rendered pages, including pages 84–85. Page 84 has no usable text layer and was read as an image.

**The supplementary rows.** A separate reader confirmed rows L01–L22, J01–J10 and F01–F05 of [record/additional.tsv](record/additional.tsv) against their saved originals, each with a locator and a written note. A second independent reader then checked F06 and X01–X03 against their saved originals and recomputed each file's SHA-256 hash, which matched the hash in the row. Its decisions are reflected in the rows as they now stand.

- **X01**, the July 21, 2025 letter of seven associations to Mast and Meeks, was confirmed with one correction. The letter proposes that the National Institute of Standards and Technology lead a review of technical feasibility and standardization, and the row now says so instead of saying the institute would develop standards. Its limit states that the letter addresses H.R. 3447 alone and names no company's position.
- **X02**, TechNet's March 3, 2026 post, was confirmed as written.
- **X03**, Jack Clark's June 25, 2025 written testimony, was confirmed. Its locator now separates the general recommendation on page 2, which is addressed to the U.S. government, from the request to Congress in the addendum on page 3. The row's statement that Clark urged Congress rests on that addendum sentence.
- **F06**, the October 14, 2026 Reuters account of ASML's chief financial officer, was confirmed with corrections. The row now marks its excerpt as the reporter's paraphrase rather than a quotation of Roger Dassen, and it keeps the condition that MATCH would pass after the U.S. midterm elections. The account concerns the proposed limits on deep ultraviolet lithography sales to China and nothing else.

**What these checks do not do.** They confirm that a row says what its cited source says. They do not make a company's affiliation, a board seat, an association's letter or a lobbying report into that company's vote or position, and the tables make no such inference. The full non-government pages are not part of this entry, so a reader checks those rows at the cited address and locator.

## 6. The program checks

`python3 -IB build/reproduce.py` re-reads the saved records and recomputes every table, then requires the counts listed in [REPRODUCE.md](REPRODUCE.md) and byte-identical results. The pictures are redrawn with `--pictures` and the member lists are re-extracted with `--original-lists`. Separate test sequences for the lobbying prints, the client ID routes and both pictures were run while the entry was being assembled. Each test ran on saved copies. A successful run prints the number of files and tables that matched.

## 7. Known gaps

- **Outside pages.** The letter in X01, the post in X02 and the Reuters account in F06 are not redistributed. A reader checks those rows at the cited address and locator. The House testimony in X03 is saved in `pages/legislation/` and can be checked directly.
- **F06 read narrowly.** It reports what Reuters wrote after a call with reporters. Its excerpt is the reporter's paraphrase. It gives no ASML position on S. 6088 or the other two proposals.
- **Coverage.** The search covers seven selected client groups, their listed variants and the client IDs in [record/selection.tsv](record/selection.tsv). Unlisted corporate names, generic descriptions that never print a bill number and editions posted after a file was retrieved can all be missed.
- **Pictures.** The pictures were checked against their element tables and source maps. Whether they render identically on another system depends on the drawing library (see [REPRODUCE.md](REPRODUCE.md)).
- **No outcome.** The legislative records show the Senate passing S. 6088 on December 20, during the legislative day of December 19, and the House schedule listing it for December 21 under suspension of the rules. The calendar gives no vote time or outcome for S. 6088. The House bills and the Senate amendments have their own legislative numbers.
- **Scope of review.** These checks cover the saved records and the calculations shown here. They do not establish a company’s unreported position or certify a separate research database.
