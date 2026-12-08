# AUDIT: the wide flow map (version 1), checked by an independent reader

The figure in `figures/wide-map/` was checked by an independent reader who did not build it, before it was posted. This
page gives what the reader compared, its verdict, every false mark it found and how each was corrected before the figure
was posted, what the figure does not draw, the planted faults and what could not be read. Every number and quotation
below is copied by script from the reader's report (its line is checked when this page is written). The reader's counts
are `audit/wide-map/counts_checked.txt`.

## What was compared, and how much
- Strings: Of the figure's 256 strings, 204 are traced by script to a cell of the three CHECKED records or to a saved page (172 EQUAL, 43 CONTAINS, 43 QUOTE EXACT, 1 LABEL). The other 52 are structural (column heads, key entries, tags, the foot's search lines), read by hand. No string was found that none of the three records holds, except the corrections below, whose sources are named.
- Acts: Every act drawn in a tile is a CENSUS_checked row the census reader kept as strong (`record/acts_census.tsv`); its drawn date is that row's `reader_date_iso`.
- Counts, recomputed with the reader's own rule: signers core 10, with Hudson 11, not tied 4 (2 at groups, 2 former title), without Schmidt 9 and 10; acts 71 total, 17 dated Oct. 29, 2026 or later. Every count on the strip, the tiles and the foot equals these.
- Pipes: every money line, one by one (from, to, amount, verb, years, purpose, colour, style), equal to the checked records. Nothing runs into the letter except the 15 signers' thin gray lines, and no money line reaches a signer.
- Quotations: All 43 quotations on the figure are re-found in their saved pages.
- The picture: overlap_check.py finds 0 lines through a label.

## Verdict
FIGURE: CLEAR, once the builder's rebuild had made the reader's three corrections below. The figure as posted is that rebuild: the reader's report gives its sha256 as `df4654cee2aaaa3ee50f213b8570b764f4682d2254f19fd87b8883dc3afc9972`, and `figures/wide-map/figure.png` here has sha256 `df4654cee2aaaa3ee50f213b8570b764f4682d2254f19fd87b8883dc3afc9972` (the same file).

## The false marks the reader found, and how each was corrected before the posting
1. `foot.ack`. Drawn first: "One act page names the funder: CNAS's Oct. 24, 2023 report, "This project is made possible with the generous support of Open Philanthropy"." Record: a second counted act names the funder (CNAS, May 7, 2026): "This paper was made possible with the generous support of Coefficient Giving." (found 1 time, one-letter control 0). Corrected to: "Two act pages name the funder, both CNAS's: its Oct. 24, 2023 report, "This project is made possible with the generous support of Open Philanthropy", and its May 7, 2026 report, "This paper was made possible with the generous support of Coefficient Giving"."
2. `m.fai.3` / `m.fai.4`. Drawn first: `$682,000 disbursed` / `by Jaan Tallinn, 2 lines, 2023-2024, on his own ledger (through his donor-advised funds at Founders Pledge)`. Record: the ledger has a third line for the Foundation for American Innovation, `2024-07-12 | SFF-spec | 25,000 | Lincoln Network | For general operating support`; The fund's 2024 table names FAI's grantee "Lincoln Network, Inc.". Corrected to: `m.fai.3` -> `$707,000 disbursed`; `m.fai.4` -> `by Jaan Tallinn, 3 lines, 2023-2024, on his own ledger (one of them, $25,000, to Lincoln Network, the name the fund's table gives FAI's grantee)`. No count changes.
3. The line from Coefficient Giving to the Center for AI Safety (pixels only). The line is drawn broken orange (dash 4 4) and 2.4 wide, and the box border is dashed orange. By the key, broken orange means commission money, which no record shows for it. Corrected to: draw pipe.cg.cais as a solid orange line 5.0 wide, give the sister box a plain border, and draw pipe.fli.encode 5.0 wide, keeping its gray dash.

After the corrections: FALSE AS DRAWN: none.

## The reader's notes on wording and legibility (not false; the posted figure has them as built)
- Kicker "14 BODIES AND THEIR MONEY ON RECORD": 2 of the 14 (Demand Progress, Tech Integrity Project) have no money on record from the funders searched, and their boxes say so.
- The headline's "tied by record" is true under the rule printed in the foot; A stranger may read the headline as a personal tie, but the strip directly below spells out each kind.
- No line can be read as "Anthropic paid for the letter" or "an investor paid a signer". The dotted co-founder line runs down the gutter past three signers' dots.
- Money beside acts: the row layout invites "this money -> these acts". The foot says the money is tied to no act.
- At 1200 wide every string at or below 16.5 css (7.1 px or less) is illegible without zoom; At 560 only the title and the big numbers read.
- FAI's tile draws only its Nov. 18 signature: FAI: at least 10; 2 since; only its Nov. 18 signature is drawn (c1401).

## What the figure does not draw (the reader's MISSING list, as facts about the record)
- Tallinn's own ledger to 80,000 Hours: 22 lines, Sept. 6, 2012 to Feb. 29, 2024 (11 in USD, $947,000; 11 in GBP, £129,500).
- Tallinn's own ledger to IAPS: 3 lines in 2024, $183,000 (2 through Rethink Priorities "General support for Institute for AI Policy and Strategy", 1 direct, $153,000).
- Tallinn's own ledger to the Center for AI Safety (the sister charity): 4 lines in 2024, $1,350,000. One of them is Dec. 13, 2024, $300,000, "To support research and analysis of relevance to the Bureau of Industry and Security".
- The Survival and Flourishing Fund's 2025 tables: FAI $777,000 and GovAI $756,000 recommended (GovAI's includes a $696,000 matching pledge). Both come after the ledger's last line and neither is shown paid.
- The Open Philanthropy Action Fund's 2024 payments: ARI $2,948,728 and GovAI $400,000. Its return names Dustin Moskovitz a DIRECTOR. These may be the same money as the list's awards, so they are not added.
- The Schmidt fund's other AI-safety grants: 2023, $1,000,000, "AI SAFETY FUND WITH THE FRONTIER MODEL FORUM"; 2024, $100,000 to Georgetown, "SUPPORT FOR AI SAFETY DESIGN AND IMPLEMENTATION".
- Acts: Of the 71 counted acts, 18 are drawn as lines. FAI's tile shows 1 of its 10 (its signature) and GovAI's 1 of 2. The 41 acts the census added have checked labels in `record/acts_census.tsv` (column `reader_label`) and none is drawn.
- 3 more strong acts the census reader found in PDFs the search never opened: CNAS Feb. 21, 2024 and March 17, 2025 (the latter names "NVIDIA's H20"), and FAI Sept. 18, 2024. The foot says the count is a floor but not that these were found.
- ARI's own 2025 annual report: "BLOCKED NVIDIA BLACKWELL EXPORTS TO CHINA" and "We played a key supporting role in preventing a widely-expected deal for the U.S. to sell Nvidia Blackwell chips to China."
- Public First Action's own giving: the author's network tables count Public First Action gave $30,334,052.67 to political committees by their FEC reports, against Anthropic's quoted limit sentence; No filing shows whose money that was.
- The commission's later fiscal sponsor: its support page names "New Venture Fund, the Commission's fiscal sponsor" (Good Ventures $2,000,000 to it), not drawn.
- The bodies share authors. IAPS's Oct. 4, 2023 report and CNAS's Oct. 24, 2023 paper make the same six recommendations from a shared author.
- FAI's site also reposts a piece praising Nvidia's former chief (Nov. 12, 2026) and one against the DOJ's antitrust probe of Nvidia (Aug. 2, 2024).
- The six bodies not searched for acts (Hudson, the Action Fund, Encode, FDD, Demand Progress, Tech Integrity Project). Their tiles say so.
- The other investors on Anthropic's page (James McClave, the Center for Emerging Risk Research, "and others") appear in one note and are not drawn. Nor is Anthropic's Series B page.

## Planted faults
On copies of the rebuilt files, the reader's own check rejects 13 of 13 plants, each for its own kind. The builder's check rejects 12 of 13: it MISSES P11, "One act page names the funder", because nothing in it counts the act pages that name a funder.

## What could not be read or settled
- I did not open the PDFs the census never opened, and I did not re-run the census. The 71 stands on the census reader's checked table.
- I made no network request. The SFF 2025 page and the Open Philanthropy Action Fund return were read only through the checked record's rows.
- "disbursed" is the ledger's verb throughout. Whether the Lincoln Network line was paid is as settled as the ledger's other lines.
- The builder's own verification scripts were not re-run by the reader; its own checks replace them for the strings.
