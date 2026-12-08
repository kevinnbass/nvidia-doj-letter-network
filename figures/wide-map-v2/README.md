# The wide flow map, version 2 (two images)

Placed, not yet posted. Version 1 of this map is `figures/wide-map/`; this version is self-contained: its record, sources, build
and audit are under `record/wide-map-v2/`, `sources/wide-map-v2/`, `build/wide-map-v2/` and `audit/wide-map-v2/`.

![Image 1](figure.png)

**Money on record from foundations and funds tied to three of Anthropic's Series A investors reaches 21 bodies. The 8 searched put out at least 71 dated acts against China getting Nvidia's chips, and 10 of the 15 signers of the letter asking the Justice Department to investigate Nvidia sign for one of those groups or co-founded the group Anthropic announced $40 million for**

![Image 2](figure_second.png)

**The same funders' money on record also reaches 6 bodies with no act on the records read, and two journalism bodies, Tarbell and ChinaTalk. Tarbell itself announced grants to NPR's Power and Influence team and to Machine Gods, and current or recent past Tarbell fellows wrote at least 33 pieces on the Huang story at 9 outlets**

`figure.png` is image 1 at 1600 pixels wide, `figure_second.png` image 2, each the file to be attached (sha256 in
`MANIFEST.sha256`).

## Which verb stands for which kind of record

The figure's own words (element `foot.money`):

> Each amount is the body's whole on the one record named, for all years and purposes. Awarded: Coefficient Giving's list as saved Nov. 25, 2026. Paid: a tax return's schedule of grants paid (Good Ventures' year runs July to June). Disbursed: Tallinn's own ledger, last line March 31, 2025. Recommended: the Survival and Flourishing Fund's 2024 and 2025 tables, the FTX Future Fund's list (last updated September 1, 2022), the Future of Life Institute's grants page. Lines of one family are never added: the list's awards and Good Ventures' payments are partly the same money, and so are the ledger and the fund's tables. A payee named is the payee the record prints, marked for the body. Purposes: every Institute for Progress award is under "Abundance & Growth".

## The counts, from the record

| record row | value | what |
|---|---|---|
| `letter.signers` | 15 | signers of the letter |
| `count.signers.total` | 15 | signers count: total |
| `count.signers.list_only` | 6 | signers count: list_only |
| `count.signers.list_groups` | 5 | signers count: list_groups |
| `count.signers.money_core` | 9 | signers count: money_core |
| `count.signers.role_only` | 1 | signers count: role_only |
| `count.signers.core` | 10 | signers count: core |
| `count.signers.with_commission` | 11 | signers count: with_commission |
| `count.signers.former` | 3 | signers count: former |
| `count.signers.former_untied` | 2 | signers count: former_untied |
| `count.signers.none_signers` | 2 | signers count: none_signers |
| `count.signers.not_tied` | 4 | signers count: not_tied |
| `count.signers.nos_core` | 9 | signers count: nos_core |
| `count.signers.nos_with` | 10 | signers count: nos_with |
| `count.signers.other_core` | 3 | signers count: other_core |
| `count.bodies_with_money` | 12 | bodies in column 4 with money on record from a funder inside the rule |
| `count.bodies_drawn` | 14 | bodies drawn in column 4 (the letter's eleven groups and the machine map's other three) |
| `acts.n.k80` | 1 | strong acts of k80 in the census reader's table |
| `acts.m.k80` | 1 | of them dated 2026-10-29 or later (reader_date_iso) |
| `acts.n.govai` | 2 | strong acts of govai in the census reader's table |
| `acts.m.govai` | 2 | of them dated 2026-10-29 or later (reader_date_iso) |
| `acts.n.iaps` | 12 | strong acts of iaps in the census reader's table |
| `acts.m.iaps` | 3 | of them dated 2026-10-29 or later (reader_date_iso) |
| `acts.n.ifp` | 9 | strong acts of ifp in the census reader's table |
| `acts.m.ifp` | 1 | of them dated 2026-10-29 or later (reader_date_iso) |
| `acts.n.cnas` | 13 | strong acts of cnas in the census reader's table |
| `acts.m.cnas` | 3 | of them dated 2026-10-29 or later (reader_date_iso) |
| `acts.n.fai` | 10 | strong acts of fai in the census reader's table |
| `acts.m.fai` | 2 | of them dated 2026-10-29 or later (reader_date_iso) |
| `acts.n.ari` | 18 | strong acts of ari in the census reader's table |
| `acts.m.ari` | 2 | of them dated 2026-10-29 or later (reader_date_iso) |
| `acts.n.cfr` | 6 | strong acts of cfr in the census reader's table |
| `acts.m.cfr` | 3 | of them dated 2026-10-29 or later (reader_date_iso) |
| `acts.total` | 71 | strong acts of the eight searched bodies |
| `acts.since` | 17 | of them dated 2026-10-29 or later |
| `acts.reposts` | 9 | reposts among them |
| `acts.weaker` | 10 | weaker items not counted |
| `acts.gain` | 6 | "U.S. buyers first" items not counted |
| `count.whole.n_inv_drawn` | 3 | the whole: n_inv_drawn |
| `count.whole.n_vehicles` | 6 | the whole: n_vehicles |
| `count.whole.n_bodies_money` | 22 | the whole: n_bodies_money |
| `count.whole.n_bodies_money_nocomm` | 21 | the whole: n_bodies_money_nocomm |
| `count.whole.n_bodies_drawn` | 24 | the whole: n_bodies_drawn |
| `count.whole.n_lines_inside` | 47 | the whole: n_lines_inside |
| `count.whole.n_lines_outside` | 4 | the whole: n_lines_outside |
| `count.actmoney.no_hudson` | 13 | bodies with an act and inside money: no_hudson |
| `count.actmoney.with_hudson` | 14 | bodies with an act and inside money: with_hudson |
| `count.actmoney.no_rand` | 12 | bodies with an act and inside money: no_rand |
| `count.actmoney.no_rand_with_hudson` | 13 | bodies with an act and inside money: no_rand_with_hudson |

## What is on it, element by element

- `elements.tsv`: 303 drawn strings of image 1, `elements_second.tsv`: 109 of image 2, each with the record ids it comes from.
- `claims.tsv`: 20 claims (4 amount, 4 count, 4 fact, 8 quotation), each with its record rows and elements.
- The record: `../../record/wide-map-v2/record.tsv` (355 rows).

## The audit

Nothing on either image is false as drawn. The reader proposed six changes of wording to the images and listed what the figure does not draw (below). None of the six was made: the images in this entry are the images as built and read (`figure.png` is the 1600-pixel-wide copy of the first image; sha256 in `MANIFEST.sha256`).

`../../audit/wide-map-v2/AUDIT.md` gives what was compared and how; `../../audit/wide-map-v2/LIMITS.md` the limits printed on the images;
`../../audit/wide-map-v2/REPRODUCE.md` every step to rebuild both images and check them.

## What it does not draw

- The FTX Future Fund's two 2022 recommendations to the Institute for Law & AI, $1,180,000 (outside the rule; the FTX line to IFP is drawn).
- The Future of Life Institute's 2024 return: $2,470,096 paid to Silicon Valley Community Foundation, with a mixed purpose that names Encode and Tarbell (outside the rule). Image 1 draws only the Institute's $250,000 recommended to Encode.
- Coefficient Giving's awards to other policy bodies, none drawn: the Bipartisan Commission on Biodefense, the commission Hudson housed ($18,808,162, 8 awards, 2015-2025); Brookings $300,000; CSIS $118,307; AEI $422,000; FAS $1,152,288; SeedAI $4,994,460; IST $284,034; the Future of Life Institute as a recipient $1,912,000 (and Tallinn's ledger's $1,640,000 to it).
- Money from outside the network that is larger at some bodies: Hewlett to FDD $1,500,000, FAI $1,720,000, CNAS $1,200,000, RAND $1,200,000, CSET $575,000, Demand Progress $550,000; Effective Ventures to GovAI $407,000; Longview to Horizon; Manifund.
- Good Ventures' $816,000 "GENERAL SUPPORT" to Players Philanthropy Fund (year to June 2025), the amount of the grant list's Tarbell award: a lead, not drawn.
- Epoch's own page lists "Anthropic 2024 Small pilot for new benchmark"; not drawn.
- From the reader of version 1, still not drawn: 3 counted acts in PDFs the search never opened (CNAS Feb. 21, 2024 and March 17, 2025; FAI Sept. 18, 2024); ARI's 2025 annual report ("BLOCKED NVIDIA BLACKWELL EXPORTS TO CHINA"); Public First Action's $30,334,052.67 to political committees on their FEC reports; IAPS and CNAS sharing an author and six recommendations; FAI's reposts praising Nvidia's former chief and against the antitrust probe; the Schmidt fund's other AI-safety grants.
- Each of the 8 act tiles draws one counted act, so 63 of the 71 counted acts are not drawn; each has its checked label in the census.
- Rows the builder left out by ruling: Good Ventures' $1,715,000 to "INSTITUTE FOR PROGRESS AND ALTRUISM" (M1), the row M13 and Gannett's $8,500.
