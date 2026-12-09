# Same-day gifts by employer, against a shuffle of the days

![the bars](figure.png)

**Gifts from Anthropic's and OpenAI's employees land on the same member of Congress on the same day about twice as often as a shuffle of the days gives. The 19 other employers: 0.53 to 1.28.**

For each of 21 employers, take every itemized gift from one of its employees to a member of Congress dated Jan. 1, 2025 or
later (120,409 gifts in all). Count the gifts that are dated the same day as a gift from *another* employee of the same
employer to the same member. Then deal each month's days out again among that employer's gifts of the month, 1,000 times, and
count again each time. A bar is the real count divided by the average of the 1,000 shuffles. 1.0 is the same as a shuffle.

| employer | gifts | same-day gifts | average shuffle | ratio | shuffles (of 1,000) at or above the real count |
|---|---:|---:|---:|---:|---:|
| OpenAI | 236 | 19 | 9.5 | 2.01 | 4 |
| Anthropic | 1,364 | 473 | 245.9 | 1.92 | 0 |
| Qualcomm | 1,226 | 154 | 120.6 | 1.28 | 4 |
| Broadcom | 1,678 | 291 | 233.3 | 1.25 | 0 |
| Goldman Sachs | 446 | 47 | 38.1 | 1.23 | 67 |
| Comcast | 2,550 | 845 | 697.5 | 1.21 | 0 |
| Pfizer | 2,149 | 542 | 485.1 | 1.12 | 2 |
| JPMorgan Chase | 3,916 | 1,567 | 1405.6 | 1.11 | 0 |
| Intel | 3,431 | 1,275 | 1166.3 | 1.09 | 0 |
| Lockheed Martin | 5,629 | 1,829 | 1701.7 | 1.07 | 0 |
| Boeing | 10,359 | 4,008 | 3761.7 | 1.07 | 0 |
| AT&T | 8,246 | 3,762 | 3545.7 | 1.06 | 0 |
| Meta | 3,951 | 1,970 | 1868.8 | 1.05 | 0 |
| Microsoft | 8,754 | 4,402 | 4237.2 | 1.04 | 0 |
| Google | 11,546 | 6,837 | 6633.3 | 1.03 | 0 |
| Apple | 8,894 | 4,934 | 4787.9 | 1.03 | 0 |
| Nvidia | 1,989 | 495 | 481.4 | 1.03 | 226 |
| Walmart | 23,980 | 11,233 | 10974.6 | 1.02 | 0 |
| Amazon | 18,887 | 9,279 | 9219.6 | 1.01 | 105 |
| AMD | 769 | 99 | 98.5 | 1.00 | 492 |
| Micron | 409 | 18 | 34.2 | 0.53 | 999 |

`record.tsv` holds the same table with each employer's number of givers and the spread of its shuffles (standard deviation,
lowest, highest). `left_out.tsv` lists the 28 gifts left out of other employers because the giver also appears under
Anthropic. `record_1000.tsv` is the same count on gifts of $1,000 or more; it is not drawn.

`figure_with_p_values.png` is the same picture with one more column: each employer's test. p is the share of the 1,000
shuffles, with the real count added, that reach the real count: (shuffles at or above + 1) / 1,001, one-sided; "p < 0.001"
where no shuffle reaches it.

![the bars with each employer's test](figure_with_p_values.png)

What cuts against it: `LIMITS.md`. How to rebuild it: `REPRODUCE.md`. Made by scripts and AI models; not checked by a person.
