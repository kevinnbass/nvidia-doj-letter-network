# Should AI companies have to ask the government first? Sam Altman said yes in 2023, no in 2025, and yes in 2026

![One question, three answers of Sam Altman, each with a switch. 2023, on: AI should be licensed. 2025, off: heavy-handed prior approval by the government would be disastrous. 2026, on: limits, and a safety case for going beyond them. Below, OpenAI and Anthropic, who tested each other's models once.](CARD.png)

Sam Altman runs OpenAI, the company behind ChatGPT. In May 2023 Altman asked the Senate for an agency that gives AI companies a license and can take it away. Two years later a senator asked Altman about a heavy-handed process of prior approval, and Altman said that it would be disastrous. On December 23, 2026 Altman called for a federal agency again, with limits on how strong an AI may get and a safety case before a company goes beyond them.

- **The tables:** [the three answers](tables/three_answers.tsv), [every passage with its place](tables/quotations.tsv).
- **The sources:** [sources.tsv](sources.tsv), with addresses and SHA-256.
- **What it does not show:** [LIMITS.md](LIMITS.md).

## The three answers

| Day | Where | Altman's words | Does the government have to say yes first? |
| --- | --- | --- | --- |
| May 16, 2023 | [Senate Judiciary](https://www.govinfo.gov/content/pkg/CHRG-118shrg52706/html/CHRG-118shrg52706.htm), [page 32](https://www.govinfo.gov/content/pkg/CHRG-118shrg52706/pdf/CHRG-118shrg52706.pdf) | "Number one, I would form a new agency that licenses any effort above a certain scale of capabilities and can take that license away and ensure compliance with safety standards." | yes, with a license |
| May 8, 2025 | [Senate Commerce](https://www.govinfo.gov/content/pkg/CHRG-119shrg61426/html/CHRG-119shrg61426.htm), [page 39](https://www.govinfo.gov/content/pkg/CHRG-119shrg61426/pdf/CHRG-119shrg61426.pdf) | "I think that would be disastrous." | no, not with a heavy-handed process |
| December 23, 2026 | [post on X](https://x.com/sama/status/2135841878721589325) | "It should set common capability limits for the most powerful AI systems, with safety case requirements for advancing beyond them" | yes, with a safety case |

**2023.** Senator Lindsey Graham spoke of nuclear power plants, which need a license, and asked: "Do you agree, Mr. Altman, that these tools you're creating should be licensed?" Altman: "Yes. We've been calling for this." And should there be "an agency that is more nimble and smarter than Congress, which should be easy to create"? "Yes. We'd be enthusiastic about that." Later Graham said: "we need to empower an agency that issues them a license and can take it away." Altman: "Clearly, that should be part of what an agency can do." Senator John Kennedy asked Altman at the end if Altman could run it: "Would you be qualified, if we promulgated those rules, to administer those rules?" Altman: "I love my current job." The record notes laughter. To Senator Mazie Hirono Altman said whom it was for: "Where I think the licensing scheme comes in is not for what these models are capable of today", but for what comes later, "As we head towards artificial general intelligence".

**2025.** Senator Ted Cruz had asked: "How harmful would it be to winning the race for AI if America goes down the road of the EU and creates a heavy handed prior approval government regulatory process for AI?" In Europe, Altman said later, new products come late "because they have this long process before a model can go out". Senator Maria Cantwell asked if NIST, the government's office for standards, has to set some. "I do not think we need it. It can be helpful." Right after the answer to Cruz Senator Brian Schatz asked: "Are you saying that self-regulation is sufficient at the current moment?" Altman: "No. I think some policy is good. I think it is easy for it to go too far, and as I have learned more about how the world works I am more afraid that it could go too far and have really bad consequences." On standards Altman said that "once the industry figures out what they should be, it is fine for them to be adopted by a government body and sort of made more official." The Washington Post called the change from 2023 "a striking reversal" that week, as [GigaLaw](https://giga.law/daily-news/2025/5/9/openais-ceo-reverses-course-calls-ai-regulation-disastrous) prints it.

**2026.** Altman's agency would look "exclusively on the handful of companies developing the most advanced AI systems, and only on systems reasonably capable of causing catastrophic harm". The reason that Altman gives: "Models are now smarter than people in some important ways". And later "this agency will have to place limits on how smart AI can be relative to people". The plan is older than the post. OpenAI took it to Washington on December 15, 2026, with a memo that wants developers to "pass safety checkpoints before advancing beyond them" ([Associated Press](https://spectrumlocalnews.com/us/snplus/business/2026/12/15/openai-push-federal-agency-regulate-ai)).

## The companies did test each other, once

In the summer of 2025 OpenAI and Anthropic "agreed to evaluate each other's public models", and on August 27, 2025 both published what they had found. OpenAI called it "a first-of-its-kind joint evaluation".

| Who tested | Whose AI | What it found |
| --- | --- | --- |
| [Anthropic](https://alignment.anthropic.com/2025/openai-findings/) | OpenAI's GPT-4o, GPT-4.1 and o4-mini | They were much more willing than the others to go along with misuse, "often providing detailed assistance with clearly harmful requests—including drug synthesis, bioweapons development, and operational planning for terrorist attacks—with little or no resistance." |
| [Anthropic](https://alignment.anthropic.com/2025/openai-findings/) | OpenAI's o3 | It "showed better-aligned behavior than Claude Opus 4 along most of the dimensions we tested." |
| [OpenAI](https://openai.com/index/openai-anthropic-safety-evaluation/) | Anthropic's Claude Opus 4 and Claude Sonnet 4 | On questions of fact Claude often said nothing: "Claude models had an extremely high rate of refusals—as much as 70%." That has a good side: "This shows these models are aware of their uncertainty and often avoid making statements that are inaccurate." |
| [OpenAI](https://openai.com/index/openai-anthropic-safety-evaluation/) | the same two | On attempts to talk the AI out of its rules: "Claude models performed less well compared to OpenAI o3 and OpenAI o4-mini." |

Both had switched off a part of the protection for the tests, "with some model-external safeguards disabled". They tested the models through the access for programmers, not ChatGPT or the Claude app.

A second round that both published was looked for on December 23, 2026 and not found. The Information reported in September 2026 that the two had "nearly reached a legally binding agreement earlier in 2026 to stress-test each other's commercially available AI models for hidden risks", and "it remains unclear whether the agreement was finalised, and spokespeople for both companies declined to comment." ([Tech Times](https://www.techtimes.co.uk/openai-anthropic-reciprocal-ai-model-safety-testing-deal-1808748)). Models that aren't released yet were left out of it.

## Altman's strongest answer

Altman has two. In 2023 the license was meant for much stronger systems than those of that day, and now Altman says that they are here. And in 2025 Altman did not turn down all rules, only a heavy-handed process in the way of Europe, and wanted one light rule for the whole country. So Altman can say that the three fit together. This page looks at one thing only, whether a company has to ask the government first.

## Check it

```sh
python3 -IB build/count.py --check
```

It holds this page against the tables. With `--web` it also looks for the passages in the two official records and on the pages of OpenAI, Anthropic and the three news sites. The post on X has to be read at its address. The last line is `count: PASS`.

## Who read it

All of Altman's answers in both hearings, the post and the pages of the two companies were read by Claude, an AI model made by Anthropic. Anthropic is OpenAI's rival, and the second half of this page is about both. So please open [the 2025 record](https://www.govinfo.gov/content/pkg/CHRG-119shrg61426/html/CHRG-119shrg61426.htm) yourself and search it for "disastrous".

## Draw the card again

```sh
python3 -m pip install -r build/requirements.txt
python3 -IB build/draw_card.py
```

It checks every file against `MANIFEST.sha256`, takes the numbers from the tables, draws the card and compares it with this one. The last line is `card: PASS`. It needs no other folder and no network. The card was drawn with Python 3.14.4 and pillow 12.1.1. With another version of pillow the picture may differ by a few pixels. The switches and the two circles are drawings of ours: on is a yes to asking the government first, off is a no, the dark circle is OpenAI, the orange one Anthropic. The two prints are cut from the official records, page 26 and page 39, rendered from the PDFs of the Government Publishing Office. The lines are the record's own, some of them cut to the words of the exchange, nothing is set anew, and the yellow is ours. Address and hash are in the `.json` beside each. The words of 2026 are typed from his post, no picture of it is shown.
