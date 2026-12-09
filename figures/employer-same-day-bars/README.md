# Same-day gifts by employer, against the average shuffle of the days

![the bars](figure.png)

**Gifts from OpenAI's and Anthropic's employees land on the same member of Congress on the same day about twice as often as the average shuffle of the days gives. The other 19 employers stand between 0.5 and 1.3.**

For each of 21 employers, take every itemized gift from one of its employees to a member of Congress dated 2025 on
(120,165 gifts in all; a gift that a conduit and the receiving committee both report is counted once). Count the gifts that are
dated the same day as a gift from *another* employee of the same employer to the same member. Then deal each month's days out
again among that employer's gifts of the month, 1,000 times, and count again each time. A bar is the real count divided by the
average of the 1,000 shuffles. 1.0 is the same as the average shuffle.

The test is a permutation test: the last column is the number of the 1,000 shuffles that reached the real count.

| employer | gifts | same-day gifts | average shuffle | ratio | shuffles of 1,000 that reached the real count |
|---|---:|---:|---:|---:|---:|
| OpenAI | 236 | 19 | 9.54 | 1.99 | 2 |
| Anthropic | 1,347 | 468 | 240.22 | 1.95 | 0 |
| Qualcomm | 1,226 | 154 | 119.58 | 1.29 | 5 |
| Broadcom | 1,677 | 289 | 233.18 | 1.24 | 0 |
| Comcast | 2,547 | 843 | 695.79 | 1.21 | 0 |
| Goldman Sachs | 445 | 45 | 37.74 | 1.19 | 84 |
| Pfizer | 2,149 | 542 | 485.94 | 1.12 | 0 |
| JPMorgan Chase | 3,915 | 1,567 | 1406.54 | 1.11 | 0 |
| Intel | 3,429 | 1,273 | 1163.24 | 1.09 | 0 |
| Lockheed Martin | 5,605 | 1,827 | 1703.37 | 1.07 | 0 |
| Boeing | 10,343 | 3,997 | 3755.89 | 1.06 | 0 |
| AT&T | 8,231 | 3,758 | 3547.51 | 1.06 | 0 |
| Meta | 3,946 | 1,967 | 1868.42 | 1.05 | 0 |
| Microsoft | 8,747 | 4,399 | 4231.13 | 1.04 | 0 |
| Apple | 8,890 | 4,935 | 4785.90 | 1.03 | 0 |
| Google | 11,539 | 6,838 | 6632.06 | 1.03 | 0 |
| Nvidia | 1,987 | 492 | 480.26 | 1.02 | 258 |
| Walmart | 23,919 | 11,174 | 10928.70 | 1.02 | 0 |
| Amazon | 18,809 | 9,265 | 9203.66 | 1.01 | 108 |
| AMD | 769 | 99 | 98.72 | 1.00 | 510 |
| Micron | 409 | 18 | 34.50 | 0.52 | 999 |

The numbers drawn are the gifts study's own table for every gift (`study_table_every_gift.tsv`, the study at
https://github.com/kevinnbass/congress-nvidia-posts-anthropic-gifts). `record.tsv` is that table in the picture's order with two
more columns: the same count made again here from the line tables with another seed (every employer's gifts and same-day gifts
equal the study's exactly; an average of 1,000 shuffles differs a little with the seed, so a ratio can move in the second
decimal: OpenAI's is 1.99 in the study's run and 1.96 in this one).

`first_version_published_lines/` holds this folder's first version, drawn from the study's line tables as published before its
recount of gifts reported twice (OpenAI 2.01, Anthropic 1.92). The numbers above replace it.

Posted on Dec. 9, 2026 (https://x.com/kevinnbass/status/2130553667119948091); `figure.png` is the picture as posted. The
gifts study has since published its own entry of this comparison on a later count (Anthropic 1.97 on 465 of 1,339 gifts; OpenAI
1.99 on 19 of 236), which is the record where the two differ:
https://github.com/kevinnbass/congress-nvidia-posts-anthropic-gifts/tree/main/figures/SD6-same-day-employer-bars . The two
study tables in this folder are the study's tables as they stood when the card was drawn; `LIMITS.md` opens with what differs.

What cuts against it: `LIMITS.md`. How to rebuild it: `REPRODUCE.md`. Made by scripts and AI models; not checked by a person.
