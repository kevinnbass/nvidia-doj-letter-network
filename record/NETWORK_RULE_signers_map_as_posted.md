<!-- The rule as the builder wrote it for the signers network map before drawing it; the posted signers map was built under this text. File paths and notes about the work are cut; the rules, quotations and counts are as written. What the independent reader later found is in audit/signers-map/AUDIT.md. -->

# The rule for "the Anthropic network" on this map, written from records (Step 0)

Written 2026-12-08 (UTC) before any drawing, by the builder. Every quotation below is a row of the map's record
(column `source_words`), re-found by the builder's record script in the source it names, character for character
(curly marks straightened). Counts are `build/rulecount.py`'s output. Nothing here says that anyone paid for the letter.

## 1. The investors: Anthropic's own page
Source: Anthropic, "Anthropic raises $124 million to build more reliable, general AI systems", "Published May 28, 2021",
https://www.anthropic.com/news/anthropic-raises-124-million-to-build-more-reliable-general-ai-systems (source id
`pages__series-a.html` in `sources/SOURCE_FILES.tsv`, sha256 d6dc6463fd5fe718c609235e590ad7977a7b604079f7dad1da0ac71cbe181443).
The paragraph that names the round's investors, whole:
"The Series A round was led by Jaan Tallinn, technology investor and co-founder of Skype. The round included participation from James McClave, Dustin Moskovitz, the Center for Emerging Risk Research, Eric Schmidt, and others."
- Of the funders the question named, the page names **Jaan Tallinn** ("led") and **Dustin Moskovitz** ("participation"), word for word (record rows `inv.tallinn`, `inv.moskovitz`).
- The same sentence names **Eric Schmidt** (`inv.schmidt`). The rule takes him in on the same footing as Moskovitz: the rule is "Anthropic's investors on Anthropic's own page", and the author's published network rule says the same thing in so many words (`the congress pack's plan (data/inputs/congress/PLAN.md in kevinnbass/anthropic-political-money-and-network)`, section 1.1a, clarification (1): "*T1-a* is met when Anthropic's own announcement of a priced round names the person (or their vehicle) as a participant"; its resulting calls: "Eric and Wendy Schmidt T1 (T1-a named in Series A; T1-b via SCSP)" and "Eric and Wendy Schmidt Fund, Operating Foundation, BEMC Foundation, BEMC 4 Association T1 vehicles"). Leaving him out would need a reason no record gives. A narrower reading would hold only Moskovitz's and Tallinn's funders; the counts without him are given in section 5.
- **James McClave** and **the Center for Emerging Risk Research** are named too. No funding record of these eleven groups read here names them or their foundations (the roster's funding records searched by script for McClave, BEMC, Emerging Risk, CERR, Macroscopic: 0; control: "Tallinn" found; rows `inv.mcclave`, `inv.cerr`). They are named in the Anthropic node and drawn with no line onward.
- An investment in Anthropic is money INTO Anthropic. The map draws these links in thin gray with arrowheads pointing at Anthropic, and never draws money from Anthropic.

## 2. The funders inside the network: each tied to an investor by its OWN record
| funder | tie | the record's own words | source |
|---|---|---|---|
| Good Ventures | Dustin Moskovitz's foundation | "working closely with Good Ventures, the charitable foundation of Dustin Moskovitz and Cari Tuna" | Coefficient Giving's release "Open Philanthropy Becomes Coefficient Giving, Expanding Work With Multiple Donors" (source id `pages__rename-press.html`, sha256 908a073d...) |
| Coefficient Giving (formerly Open Philanthropy) | serves Good Ventures as its staff | "Our founding and most significant partnership is with Good Ventures, for whom we serve as outsourced foundation staff." | its about page, coefficientgiving.org/about-us/, saved 2026-11-25 (source id `ea-ln-r5banks-55__text.txt`) |
| Jaan Tallinn's own ledger | his own page | "List of Donations 2007 - 2025" (columns disbursed, via, cur, amount, value, recipient, purpose; last line 2025-03-31) | jaan.info/philanthropy/donations.html, saved 2026-12-07T22:19:51Z (source id `jaan-donations__text.txt`) |
| Survival and Flourishing Fund | recommends Tallinn's grants | "a grant-recommendation process for the Funder Jaan Tallinn" (2024 page; the 2025 page: "for Funder Jaan Tallinn"); every table row names "Jaan Tallinn" as funder | survivalandflourishing.fund/2024/recommendations and /2025/recommendations, saved 2026-12-07 |
| Eric and Wendy Schmidt Fund for Strategic Innovation | Eric Schmidt is its president | its own Forms 990-PF for tax years 2022, 2023 and 2024, Part VIII: "ERIC SCHMIDT", "PRESIDENT & DIRECTOR" | IRS TEOS bulk XML, held whole in `sources/irs/` (source ids `irs-schmidtfund-990pf-2022__...`, `-2023__...`, `-2024__...`) |

Identity rests on the full name, the same way for all three: the page's "Dustin Moskovitz" and the release's "Dustin Moskovitz"; "Jaan Tallinn" on the page, on his own site and in the fund's tables; "Eric Schmidt" on the page and "ERIC SCHMIDT" on the fund's returns.

Coefficient Giving's own release also says it is "directing more than $100 million in funding from donors beyond Good Ventures in 2024": its list does not say whose money each award is. The map calls its awards "awarded" on its list and never calls them Moskovitz's money.

## 3. Outside the rule
- **The Future of Life Institute.** A saved record ties it to Tallinn, but as a recipient: his ledger lists 17 gifts TO it, 2014-07-22 to 2021-11-08, USD 1,640,000, and none after (rows `veh.fli`, `veh.fli.sum`, `veh.fli.last`; the ledger runs to 2025-03-31). No saved record read says its grants are his money or that he directs them; a co-founder line would be "co-founded by", not money. Its 2024 grants page shows Encode "Amount recommended $250,000.00". So it is drawn OUTSIDE the network, gray, with a dotted line from Tallinn's ledger labelled with those gifts, and Encode's line from it is labelled "outside the rule". (The independent reader later found that its 2024 Form 990 names "JAAN TALLINN, DIRECTOR"; see audit/signers-map/AUDIT.md. The author's broader published rule would count it as a network grantee, $1M or more from a principal funder; here it changes no count, because Encode also has the Survival and Flourishing Fund's recommendations.)
- **James McClave and the Center for Emerging Risk Research**: section 1.
- **The Open Philanthropy Action Fund** (its 2024 filing: $2,948,728 paid to Americans for Responsible Innovation and $400,000 to GovAI, in the roster): not drawn, to keep one line per group from the Moskovitz route; both groups are already tied through Coefficient Giving's list, so no count changes.

## 4. From a funder to a signer's group: ONLY the reader's corrected roster
Source: the independent reader's corrected roster of the fifteen signers, `record/inputs/signers_roster.tsv`. Each line drawn is re-read at its primary source by the builder's record script:
- Coefficient Giving's list as saved Nov. 25, 2026: GovAI, Institute for Progress, Foundation for American Innovation, Americans for Responsible Innovation, Council on Foreign Relations ("awarded"); amounts equal the machine map's record (`record/inputs/machine_map_record.tsv`, `amount.*`). The Center for AI Safety, the Action Fund's sister charity, "awarded" 4 grants, the last "General Support (Exit Grant)": drawn thin, to a small sister node, never to the Action Fund.
- Good Ventures' Forms 990-PF, July 2020 to June 2025: Hudson Institute, five payments, every one marked "BIPARTISAN COMMISSION ON BIODEFENSE" ("paid"); the commission's own words in its releases of March 16, 2020 and Aug. 23, 2022: "Hudson Institute is the Commission's fiscal sponsor."; its support page as saved Nov. 25, 2026: "Tax receipts will be provided by New Venture Fund, the Commission's fiscal sponsor." Drawn dashed.
- Tallinn's ledger: the Center for AI Safety Action Fund, five lines, 2023-08-22 to 2024-11-15 ("disbursed").
- The Survival and Flourishing Fund's tables: Encode, $50,000 (2024) and $516,000 (2025) ("recommended"). The ledger's two Encode lines ($10,000 and $234,000) are the figures in parentheses inside these, and the fund's 2024 figure for the Action Fund is the ledger's three 2024 general-support lines: partly the same money, never added. So the Action Fund's line is drawn from the ledger only, Encode's from the fund's tables only.
- The Schmidt Fund's Forms 990-PF, 2022 to 2024: the Foundation for Defense of Democracies, $100,000 a year, every payment for the "CYBERSPACE SOLARIUM COMMISSION 2.0" ("paid"); the 2023 line names it "FDD CENTER CYBER TECHNOLOGY AND INNOVATIONS CYBERSPACE SOLARIUM COMMISSION 2.0 (CSC 2.0)", the FDD center's commission. This row is in the roster (FDD row, funding_record); the reader did not count it because the Schmidt Fund is not an AI-safety funder on any record, and it is not one here either: it is in only because its president is named on Anthropic's page. (The independent reader of this map later found that the fund's own returns show other grants marked for AI safety, and that the project is housed at FDD's own Center; see audit/signers-map/AUDIT.md.)
- Demand Progress and the Tech Integrity Project: no money on record from any funder above (the reader's searches, and the Schmidt Fund's rows for tax years 2020 to 2024 in the IRS bulk returns: 0 to either; control: 3 to FDD).
- The three who sign with a former title (Central Intelligence Agency, U.S. Army, Utah's Second Congressional District): no group; drawn on the right with no line from the left.

## 5. The count by the rule (`python3 -I rulecount.py`, output as printed)
```
by the rule: (i) list only 6 at 5 groups; (ii) rule without Hudson 9 at 8 groups; (iii) rule with Hudson 10 at 9 groups; no such money 2 at 2 groups; former title 3; of 15; investors 3
without the Schmidt Fund: (i) list only 6 at 5 groups; (ii) rule without Hudson 8 at 7 groups; (iii) rule with Hudson 9 at 8 groups; no such money 3 at 3 groups; former title 3; of 15; investors 2
without the Future of Life Institute's line: (i) list only 6 at 5 groups; (ii) rule without Hudson 9 at 8 groups; (iii) rule with Hudson 10 at 9 groups; no such money 2 at 2 groups; former title 3; of 15; investors 3
```
- (i) Coefficient Giving's list only: **6** of 15, at 5 groups.
- (ii) every funder inside the rule, without Hudson: **9** of 15 (8 without the Schmidt Fund).
- (iii) the same with Hudson: **10** of 15 (9 without the Schmidt Fund).
- The Future of Life Institute changes nothing: Encode is tied through the Survival and Flourishing Fund.
- "Most" of the 15 stands on every one of these counts but (i): 8, 9 and 10 are each more than half of 15. Against that: 3 of the 15 sign with a former title and no group, and 2 sign for groups with no such money on record.

## 6. What the rule does not say
It ties funders to groups and groups to signers. It does not tie money to the letter, to a person, or to a position: the letter names no funder, and no record shows a funder asked for it. An award to a body is not money to a person. An investment in Anthropic is not Anthropic's money.
