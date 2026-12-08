# AUDIT: the census of acts (`record/acts_census.tsv`), checked by an independent reader

The wide flow map's act counts ("at least 71 (17 dated Oct. 29, 2026 or later)") and its act lines come from a census
of the eight searched bodies' own websites made by one written search (`record/SEARCH_RULE.md`). An independent reader
who did not make the census checked it before the map was drawn; its verdict and corrections are in the table's
`reader_*` columns. This page gives what the reader compared, its verdict and cuts, the counts it recommends, the
controls, the planted faults and what could not be read. Every number and quotation below is copied by script from the
reader's report (its line is checked when this page is written).

## What was compared, and how much
- Every check below ran on the saved raw bodies with my own text code (the reader's own text extraction, not the census's). Seven public PDFs were fetched to settle the file-host question (3 from CNAS's file store, 4 from FAI's file host).
- Arithmetic: my script reproduces 89/18, 80/16, 87/18, 78/16, every per-body split (57 new, 3 new since Oct. 29, the years 3/5/43/38 and Nov. 2026 = 17).
- Quotations: 138 quoted parts exact, 10 exact once the extractor's stray spaces are removed, 2 run across two page elements; every label quotation exact; control: one word changed is not found.
- The 57 new acts the census added were each read and given a verdict (the table's `reader_verdict`, `reader_class` and `reader_why` columns).

## Verdict
CLEAR WITH CUTS. The builder's census is honest work and its arithmetic is right. The census's first count was not to be printed: 89 must not be printed. The reader's cuts:
- c1234 GovAI, Oct. 25, 2023 -> OUT: counted as an act against Chinese cloud renting, the paper argues against banning it: "Yet a blanket ban on this access would likely lead to adverse outcomes." It is listed with the pieces that argue the other way.
- c0038 ARI, Oct. 31, 2025 -> OUT (duplicate of a letter the rule leaves out).
- c0001 ARI -> IN BUT WEAK, and its date is wrong. Date 2024-04-07 -> 2025-04-07.
- Not in the headline (IN BUT WEAK): c1138, c0907, c1338, c0969, c0056, c1312, c0649, c0770 (plus c0001 and the map's own borderline iaps.1).
- Counted apart, a different ask (U.S. buyers first): the GAIN AI Act items c0027, c0031, c0033, c0034, c0040 and the map's ari.4.
- One upgrade: c1134 (FAI, May 12, 2024) is a full act, not weak.
- Six labels to change before any was printed: c1057, c1271, c1332, c0018, c1244, c1336 (the table's column `reader_label`).

## The count the reader recommends, which the map prints
at least 71 (17 dated Oct. 29, 2026 or later). It includes 30 of the map's 32 earlier acts and 41 of the 57 new acts. It counts 9 reposts and the Nov. 18 letter once for each of the 5 bodies whose staff signed it. By body: ARI 18, CNAS 13, IAPS 12, FAI 10, IFP 9, CFR 6, GovAI 2, 80,000 Hours 1. By year: 2 (late 2023), 2 (2024), 34 (2025), 33 (2026); Nov. 2026 alone 16.

Other counts for the foot: 62 without the reposts (15 since Oct. 29); 81 with the 10 weaker items (18 since); 87 adding the 6 U.S.-buyers-first items. Outside the census, this reading found 3 more strong acts (and 1 weaker) in PDFs the search never opened; they are not in 71, which stays a floor of what the written search saw.

## Controls
- A sample of pages the census left out: A, 40 random OUT rows (5 per body): 0 are acts. Miss rate 0 of 40; the exact 95% upper bound for 0 of 40 is 0.088.
- B, all 8 OUT rows whose title names Nvidia or a chip model: 0 are acts.
- C (wider net, not asked for), all 31 OUT rows whose title says "chip(s)": no reading miss; one search miss: c0844, CNAS's "Comments on the Advanced Computing/Supercomputing IFR" (Feb. 21, 2024), whose PDF on CNAS's file store was never opened.
- A floor in a second sense: 34 OUT rows name no Nvidia chip but are titled on chips, export controls or smuggling; the rule's Nvidia-name test leaves them out by design.
- Recall: All 32 map acts are reached and read IN. Opening some of the PDFs the search did not open (8 CNAS PDFs and 4 FAI PDFs) found 3 acts: CNAS, Feb. 21, 2024; CNAS, March 17, 2025, AI Action Plan response: "the United States should tighten controls by implementing restrictions on leading inference chips, particularly NVIDIA's H20"; FAI, Sept. 18, 2024, a coalition letter FAI posted, for the Remote Access Security Act.
- Pieces that argue the other way: the census's list of them (`record/inputs/acts_other_side.tsv`): its 4 stand; the reader added c1234. all 1,398 candidate pages were screened for wording that argues for selling or renting to China (control planted sentence found): no further piece. None of my 71 argues the other way.

## The search rule, as the reader found it
- It was written before the first fetch: the rule was first written at 2026-12-07T22:06:18.932Z and the first request was made at 22:07:02Z, and the text above "Amendments" is unchanged since.
- A1 (22:18:17Z) says it came "before any page was screened"; by then 470 content pages had been fetched and screened by script; the claim is still wrong by 2 minutes 38 seconds. A2 (22:38:42Z) holds. A4 (00:29:43Z) was written after the reading: not a rule fixed in advance.
- Uneven: 0 of CNAS's file-store PDFs were opened, though 140 in-window CNAS pages link 143 of them; FAI's own PDFs sit on cdn.sanity.io (199 in-window FAI pages link 190, none opened); GovAI's on govai.b-cdn.net (12 pages, 12 PDFs, none opened). A3's file list and site search were applied to ARI alone: 17 of ARI's 27 IN rows, 13 of its 18 in my headline are PDFs that no page reached by the first routes links to. ARI's lead over the other bodies is in part a measure of the search. So the per-body split is not a ranking.

## Facts the reader found that the census does not count
- ARI's 2025 annual report lists among "ARI's Big Wins in 2025": "BLOCKED NVIDIA BLACKWELL EXPORTS TO CHINA" (its own claim; ari.us PDF, upload date 2026-05-27; row c0056, weak: a retrospective account of acts already counted).
- The bodies share authors: IAPS's Oct. 4, 2023 report and CNAS's Oct. 24, 2023 working paper carry the same six recommendations from a shared author.
- FAI's site also reposts a piece praising Nvidia's former chief (Nov. 12, 2026) and one against the DOJ's antitrust probe of Nvidia (Aug. 2, 2024).
- IFP's April 2025 testimony was given April 8, 2025 by its then Director of Emerging Technology Policy, not its president; IFP posted it April 22.

## Planted faults
Seven planted faults, each in its own copy of the census. The builder's check, run unchanged on each copy, rejected 3 of 7; the reader's check rejected 7 of 7. The builder's check missed a date moved across Oct. 29, an interview marked IN, a repost marked as the body's own, and a count changed in prose; the reader's check rejected each.

## What could not be read
CNAS's other 135 file-store PDFs, FAI's other 186 file-host PDFs and GovAI's 12 on govai.b-cdn.net; IFP's WordPress file list; the 1,240 OUT rows outside my sample (79 sampled rows, 77 distinct); the first-run originals of the 9 reposts.
