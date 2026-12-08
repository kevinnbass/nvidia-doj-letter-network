# Who funds the groups behind the Nov. 18, 2026 letter asking the Justice Department to investigate Nvidia

Two figures, with a table of every element drawn on each and every claim behind it.

On Nov. 18, 2026, fifteen people signed a letter asking the Justice Department "to investigate Nvidia's knowledge of and response to illegal chip smuggling operations". These figures put beside each signer the money on record for the group that signer signs for, and trace each funder to a name on Anthropic's own funding page.

Version 0.1, Dec. 8, 2026. Compiled by Kevin Bass (@kevinnbass). Corrections are welcome as issues: name the element or the claim id.

## The figures

| Figure | What it shows | Folder |
|---|---|---|
| Signers map | The fifteen signers, the eleven groups the letter prints beside them, the money on record for each group, the funder, and the Anthropic Series A investor a record ties that funder to. | `figures/signers-map/` |
| Wide flow map | The same, wider: Anthropic's Series A page and the group Anthropic itself announced money for, the three investors, their funders and funds, 14 bodies with every money line, what eight of them put out (at least 71 dated acts against China getting Nvidia's chips), and the letter with its fifteen signers. | `figures/wide-map/` |

Each folder holds:

- `figure.png`: the figure as built. `as_served_by_x.jpg`: the same picture as X serves it from the post.
- `elements.tsv`: every element drawn on the figure (130 on the signers map, 256 on the wide map), with its text and the record it comes from.
- `claims.tsv`: one line for each claim (61 and 208): its kind (count, amount, quotation, tie, act, at least), the words, the verb the record supports, and the ids of the records and sources behind it.

`POSTED.md` lists the posts these figures went out with.

## How to read a money line

Every money line carries the verb of its record, and the verbs are not interchangeable:

- **awarded**: an award on Coefficient Giving's published grant list (formerly Open Philanthropy), as saved Nov. 25, 2026; the whole group, all years and purposes.
- **paid**: a grant paid, from the schedule of a tax filing.
- **disbursed**: a line on Jaan Tallinn's own published ledger.
- **recommended**: a recommendation in a fund's or institute's own table.
- **announced**: money a company announced in its own words; no filing read shows it received.

The figures print their own rule and limits at the foot. Two of those lines, in the figures' words: "An award to a body is not money to a person. The letter names no funder, and no record shows a funder asked for it."

## What is being added

This first version holds the two figures with their element and claim tables. The ids in those tables point to material that is being packed into this repository now:

- the record tables behind every node, line, amount, verb and quotation;
- the rule for which funders count, as written before the count was made;
- the census of dated acts, with its search rule;
- the source list: addresses, hashes and the quoted words;
- the build scripts, and `REPRODUCE.md` with directions for an agent to rebuild each figure and check every element against the tables.
