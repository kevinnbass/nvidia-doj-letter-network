# AUDIT: the wide flow map, version 2 (two images)

What was compared with what, the verdict, and what the check found. Written for this entry from the checks' own outputs; every number here is the number those outputs give.

## Who checked

1. The builder's own checker (`build/check.py`, held here as run): 13 rules on both images (listed at the top of the script), and 21 planted faults, each of which the rule meant for it must reject. Its last line on the placed images: `check: PASS: both images clean; 21 of 21 planted faults rejected` (`record/check_out.txt`).
2. The builder's re-find (`build/make_record.py`): every money row behind a drawn line was found again in the primary file it names (the grant list's row, the IRS return's grant block, the ledger's line, the fund's table, the archived FTX page), amount and words. `record/refind_out.txt`: 253 of 253 rows re-found. The joins with the earlier checked records are in `record/amounts_equal.txt`.
3. An independent reader who did not build the figure read both images against the checked tables (not against the builder's record), with its own scripts and its own planted faults. Its findings follow.

## What the independent reader compared

- Every money line on both images (37 drawn amounts and 8 notes in band D) against the checked table of funder and body pairs, with the corrected cells applied: each equal, the verb fitting the kind of record each time (awarded, paid, disbursed, recommended, announced), and the counts of grants, payments and lines and the years equal.
- Every act count, "since" count and drawn act date against the checked census: 71 counted acts, 17 on or after 2026-10-29, the first 2023-10-04, the last 2026-12-05; per band A body ARI 18 (2 since), 80,000 Hours 1 (1), GovAI 2 (2), IAPS 12 (3), IFP 9 (1), CNAS 13 (3), FAI 10 (2), CFR 6 (3). Each drawn act is a counted row.
- The signers, by the reader's own count: 10 tied, 11 counting Hudson's commission money, 4 not tied; without the Schmidt fund 9 and 10. Every name and title as the letter prints it.
- Bodies with money on record from a funder inside the rule: 22, and 21 without Hudson. No body rests only on "recommended" lines.
- The drawn strings: 412 elements on the two images; 248 traced to a checked cell, a count or a primary page, 164 structural and read by eye, 0 that could not be traced. Quotations: 72; 51 found again through the record, 18 more by the reader's own re-find script (each with a changed-word control that was not found), 3 are the figure's own category labels.
- The pieces by current or recent past Tarbell fellows: 33 distinct pieces read at a saved page, at 9 outlets, Nov. 9 to 24, 2026.
- The drawing: Hudson alone is dashed among the lines inside the rule; the outside funders are gray and dashed; no line runs into the letter but the signers' own; the only line out of Anthropic ends at Public First Action. Smallest type 13.0 px when the image is shown 1600 px wide, on both images; no text boxes overlap.

## Verdict

Nothing on either image is false as drawn. The reader proposed six changes of wording to the images and listed what the figure does not draw (below). None of the six was made: the images in this entry are the images as built and read (`figure.png` is the 1600-pixel-wide copy of the first image; sha256 in `MANIFEST.sha256`).

## The reader's six wording points, as they stand on these images

These are true as drawn but can be read as more than the record says. Each stands on the image here as it was built.

- W1, image 1, the title: "reaches 21 bodies" names no universe. The 21 are the bodies this research looked at: Coefficient Giving's list also has awards to Brookings, CSIS, AEI, FAS, SeedAI, IST, the Bipartisan Commission on Biodefense and FLI, none of them drawn. The reader's shorter true form: "reaches 21 policy, research and journalism bodies on this map".
- W2, image 2, the first number's caption: "2 say so in their own words" means that 2 of the band D bodies say in their own words that they take no policy positions (Horizon, Epoch).
- W3, image 2: Tallinn's ledger line of $300,000 "To support research and analysis of relevance to the Bureau of Industry and Security" stands in the Center for AI Safety's box in the column of outputs ("WHAT THEY PUT OUT"); it is money, not an output.
- W4, image 2, the Center for AI Safety's note: "$1,435,000 recommended (the fund)" adds the fund's 2024 and 2025 tables ($1,146,000 and $289,000); every other body prints the two years apart.
- W5, image 2: the note "The one dark line out of Anthropic is its own announced money" stands on an image that has no such line (it is on the first image).
- W6, image 1, Founders Pledge's box: the quotation of Tallinn's ledger drops a space; the ledger prints "founders pledge , they manage 2 of my DAF-s".

## What the figure does not draw (the reader's list, as facts about the record)

- The FTX Future Fund's two 2022 recommendations to the Institute for Law & AI, $1,180,000 (outside the rule; the FTX line to IFP is drawn).
- The Future of Life Institute's 2024 return: $2,470,096 paid to Silicon Valley Community Foundation, with a mixed purpose that names Encode and Tarbell (outside the rule). Image 1 draws only the Institute's $250,000 recommended to Encode.
- Coefficient Giving's awards to other policy bodies, none drawn: the Bipartisan Commission on Biodefense, the commission Hudson housed ($18,808,162, 8 awards, 2015-2025); Brookings $300,000; CSIS $118,307; AEI $422,000; FAS $1,152,288; SeedAI $4,994,460; IST $284,034; the Future of Life Institute as a recipient $1,912,000 (and Tallinn's ledger's $1,640,000 to it).
- Money from outside the network that is larger at some bodies: Hewlett to FDD $1,500,000, FAI $1,720,000, CNAS $1,200,000, RAND $1,200,000, CSET $575,000, Demand Progress $550,000; Effective Ventures to GovAI $407,000; Longview to Horizon; Manifund.
- Good Ventures' $816,000 "GENERAL SUPPORT" to Players Philanthropy Fund (year to June 2025), the amount of the grant list's Tarbell award: a lead, not drawn.
- Epoch's own page lists "Anthropic 2024 Small pilot for new benchmark"; not drawn.
- From the reader of version 1, still not drawn: 3 counted acts in PDFs the search never opened (CNAS Feb. 21, 2024 and March 17, 2025; FAI Sept. 18, 2024); ARI's 2025 annual report ("BLOCKED NVIDIA BLACKWELL EXPORTS TO CHINA"); Public First Action's $30,334,052.67 to political committees on their FEC reports; IAPS and CNAS sharing an author and six recommendations; FAI's reposts praising Nvidia's former chief and against the antitrust probe; the Schmidt fund's other AI-safety grants.
- Each of the 8 act tiles draws one counted act, so 63 of the 71 counted acts are not drawn; each has its checked label in the census.
- Rows the builder left out by ruling: Good Ventures' $1,715,000 to "INSTITUTE FOR PROGRESS AND ALTRUISM" (M1), the row M13 and Gannett's $8,500.

## The planted faults

- The independent reader planted 12 faults in copies of the images: its own check rejected 12 of 12. The builder's `build/check.py` rejected 11 of those 12: it does not catch the title's 21 changed to 24 (its rules compare the money lines, counts on the strip and act counts, not the title's body count), and it catches a body moved to another band only through an overlap of text boxes, not through a band rule.
- The builder's own 21 plants (`record/check_out.txt`): 21 of 21 rejected, each by the rule meant for it.

## What could not be read

- Whether any FTX Future Fund grant, or the fund's 2025 recommendations, was paid: no filing read shows either.
- Whose money each award on Coefficient Giving's list is (it says it also directs other donors' money).
- Whether the Guardian's two pieces suspected to be the same are one (it does not change the 33: both rest on a headline only).
- The 3 acts in PDFs the census never opened (counted in nothing).

## What this entry adds

The entry's own ladder (outside the entry, with its hand-over) rebuilt the record, both images and both element tables from the entry's files alone, byte for byte, ran the checker above, checked every number, name and quotation of `claims.tsv` against the record and the element tables, and ran a word test over every text file. All of it was done by script; no check by a person is claimed beyond the independent reader's reading above.
