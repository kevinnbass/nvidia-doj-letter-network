# Limits: what cuts against the bars, first

## The card as posted, and the study's later count (added Dec. 9, 2026)

This card was posted on Dec. 9, 2026 (https://x.com/kevinnbass/status/2130553667119948091). `figure.png`
(sha256 `c6586c40a9d3f719fdbf9845600358585beef5a9047a5669d254ee3677318fc5`) is the picture as posted and is not drawn again.
The gifts study has since published its own entry of the same comparison on a later count:
https://github.com/kevinnbass/congress-nvidia-posts-anthropic-gifts/tree/main/figures/SD6-same-day-employer-bars .
Where the two differ, that entry is the record. What differs:

- **Two rules changed the count after this card was drawn.** The card counts 11 lines of more than $0 that were later
  refunded in full (the study's column `gift` is 0 for them: Amazon 4, Anthropic 1, Boeing 1, Intel 1, Walmart 4), and it was
  drawn before the study took out 70 more conduit lines of gifts reported twice. On the study's later count Anthropic stands
  at 465 of 1,339 gifts against an average shuffle of 235.5, a ratio of 1.97 (on this card: 468 of 1,347 against 240.2, 1.95);
  OpenAI is unchanged at 19 of 236, 1.99. Four ratios differ in the second decimal, as posted and on the later count: Anthropic
  1.95 and 1.97; Broadcom 1.24 and 1.25; Boeing 1.06 and 1.07; Nvidia 1.02 and 1.03. The other 17 ratios and the order of the
  bars are the same; the largest change is 0.02. The headline's two sentences hold on either count. The study's
  `record/posted_picture_strings.tsv` sets every string of this card beside its own.
- **The second decimal moves with the seed.** Where same-day gifts are few (OpenAI, Qualcomm, Micron) the second decimal of a
  ratio moves with the seed of the shuffles. OpenAI's is 1.99 in the study's run of 1,000 shuffles, 1.96 in the run made here
  and 1.975 in the study's run of 100,000 (its `record/long_runs.tsv`). On the study's runs none of the other 19 employers is
  above 1.3.
- **Twenty-one tests, and nothing corrects for that.** The card carries 21 permutation tests, one an employer. Divided among
  21 tests, a level of 0.05 is 0.0024 a test. By the study's longer runs on its later count, OpenAI's share of shuffles at or
  above its real count is 0.0047 (473 of 100,000): it would not pass that level. Anthropic's would: none of 20,000 shuffles
  reaches its count. With 1,000 shuffles, a 0 in the last column means fewer than 1 in 1,000, the least a run of 1,000 can
  tell; the column cannot rank Anthropic's bar and the 13 others that carry 0.
- **The two study tables in this folder are superseded.** `study_table_every_gift.tsv` and
  `study_table_gifts_1000_plus.tsv` are the study's tables as they stood when the card was drawn. They are kept because every
  number on the posted card is a cell of the first. The study's later tables (its `record/employers.tsv`) replace them: on
  gifts of $1,000 or more they give Meta 3.10 and Anthropic 1.96 (463 of 1,274 gifts), and on every gift Anthropic's real
  count, 465, stands 14.9 standard deviations of the shuffles above their average. Items 1 and 3 below give those rows as
  they stand in the tables held here.

## The limits as written with the card

1. **Gift size.** Counting only gifts of $1,000 or more changes the order (`study_table_gifts_1000_plus.tsv`, not drawn): Meta
   3.10 (24 of 157 gifts against an average shuffle of 7.8), Anthropic 1.94
   (466 of 1,282), Amazon 1.76 (22 of 207), Microsoft 1.51
   (91 of 383); OpenAI 1.68 on 90 such gifts (11 against 6.5).
   Nearly all of Anthropic's gifts are large (1,282 of 1,347 are $1,000 or more); most other
   employers' gifts are smaller (Google: 565 of 11,539). So the bars on every gift also compare
   sizes of gift.
2. **Passing the test is not what sets two employers apart.** For 13 of the 19 other employers no shuffle of 1,000
   reaches the real count either (Broadcom, Comcast, Pfizer, JPMorgan Chase, Intel, Lockheed Martin, Boeing, AT&T, Meta, Microsoft, Apple, Google, Walmart), at ratios of 1.02 to 1.24. With thousands of gifts a small excess is beyond
   every shuffle. What differs for Anthropic and OpenAI is the size of the ratio.
3. **OpenAI's bar rests on few gifts**: 19 of 236 against an average shuffle of 9.5; 2 of
   1,000 shuffles reach 19 in the study's run (7 in the run made here). Anthropic:
   468 of 1,347 against 240.2; no shuffle reaches it (the highest was 297); the real count
   stands 14.8 standard deviations of the shuffles above their average.
4. **Why gifts share a day is not in the record.** An event, a joint fundraiser, a shared appeal or the day a committee enters
   its receipts can each put several givers on one day. A date is the day a filing gives for the gift: the receiving committee's
   or a conduit's.
5. **An employer is the employer as filed** on the contribution line, as the study's count assigns it. A giver who also appears
   under Anthropic is left out of the other employers (28 gifts of 5 givers). The study's main count of Anthropic (every year,
   another list of lines) gives 1.89.
6. A ratio is one count over another. It is not a probability and not a rate per member. No probability is made here from the
   standard deviations.
