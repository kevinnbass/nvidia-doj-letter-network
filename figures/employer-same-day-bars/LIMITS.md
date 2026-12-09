# Limits: what cuts against the bars, first

1. **Gift size.** Counting only gifts of $1,000 or more changes the order (`record_1000.tsv`, not drawn): Meta 2.90
   (25 of 162 gifts against an average shuffle of 8.6), Anthropic 1.91
   (471 of 1,299), Boeing 1.76 (12 of 67),
   OpenAI 1.73 (11 of 90), Amazon 1.69, Microsoft 1.51.
   Nearly all of Anthropic's gifts are large (1,299 of 1,364 are $1,000 or more); most
   other employers' gifts are smaller (Google: 571 of 11,546 are $1,000 or more; Walmart: 33 of 23,980).
   So the bars on every gift also compare sizes of gift.
2. **Passing a test is not what sets two employers apart.** For 12 of the 19 other employers no shuffle of 1,000
   reaches the real count either (Broadcom, Comcast, JPMorgan Chase, Intel, Lockheed Martin, Boeing, AT&T, Meta, Microsoft, Google, Apple, Walmart), at ratios of 1.02 to 1.25. With thousands of gifts a small excess is
   beyond every shuffle. What differs for Anthropic and OpenAI is the size of the ratio.
3. **OpenAI's bar rests on few gifts**: 19 of 236 against an average shuffle of 9.5;
   4 of 1,000 shuffles reach 19. Anthropic: 473 of 1,364 against
   245.9; 0 of 1,000 shuffles reach it (the highest was 300; the real count
   stands 14.5 standard deviations above the average).
4. **The count holds some gifts twice.** The line tables are the study's matched count as published (commit named in
   `REPRODUCE.md`). Its owner has found that some gifts given through a conduit are listed twice (once from the conduit's
   report, once from the committee's) and is recounting. A gift counts here only when a different giver gave to
   the same member that day, so a second line of the same giver does not by itself add a same-day gift; but the numbers here
   are those of the published tables, not of the recount.
5. **Why gifts share a day is not in the record.** An event, a joint fundraiser, a shared appeal or the day a committee enters
   its receipts can each put several givers on one day. A date is the day the reporting committee gives for the gift.
6. **An employer is the employer as filed** on the contribution line, as the study's matched count assigns it. A giver who also
   appears under Anthropic is left out of the other employers (28 gifts; `left_out.tsv`).
7. A ratio is one count over another. It is not a probability and not a rate per member.
