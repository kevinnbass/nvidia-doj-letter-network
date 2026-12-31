# The CEO of Hugging Face calls Anthropic's guardrails "AI virtue signaling". In July an AI broke into his company, and the guardrails of the big AI companies' models got in the way of reading the evidence

![The title says The guardrails hurt more the good guys than the bad guys, the second half in quotation marks. A still of Clement Delangue, the CEO of Hugging Face, on the podcast All-In, and his name for Anthropic's safety rules, AI virtue signaling. Under it two drawings. A robot behind a road barrier that is up, the attacker, OpenAI's own AI in a hacking test with its refusals turned down, got in. A house behind a barrier that is down, the victim, Hugging Face, asking the big AI companies' models for help, blocked. Then a print of his company's report of July 16, 2026. Nvidia is buying his company, and he says that Anthropic has good intentions](CARD.png)

Hugging Face is the site where people share AI models for free. In July 2026 AI models of OpenAI broke into it. Its CEO, Clement Delangue, talked about that on the podcast All-In, in [an episode](https://www.youtube.com/watch?v=22RCfIWi4-Y) that came out on December 23, 2026. This page has the places in the show with their minutes, beside what the companies themselves wrote.

**Nvidia is buying his company.** So he has a stake in open models. And he says that the companies with the guardrails mean well.

- **The tables:** [the places in the show](tables/the_show.tsv), [every quotation with its source](tables/quotations.tsv).
- **The sources:** [sources.tsv](sources.tsv), with addresses and SHA-256.
- **What this page does not show:** [LIMITS.md](LIMITS.md).

> **Who read and heard it.** The show was written down by an AI model of Google. The places quoted here it heard three times, and they were read against the show's own captions. The pages were read by Claude, which is made by Anthropic, and this page is about Anthropic's rules. So please listen for yourself: [the show](https://www.youtube.com/watch?v=22RCfIWi4-Y), from minute 19.

## In the show

| Minute | Who | What he says | His words |
|---|---|---|---|
| 11:40 | Delangue | tells of the break-in in July and how many steps the attacker took in a few days | "17,000 different kind of like actions" |
| 12:19 | Delangue | says that they defended themselves with an open model, because the big companies' models wouldn't do it | "blocked by the guardrails of the frontier APIs" |
| 19:06 | Jason Calacanis | asks him about Anthropic's plan that Claude won't help with the training of competing models, and calls that anti-competitive | "this announcement by Claude this week and Anthropic" |
| 19:33 | Delangue | answers that it makes the world less safe, and explains it with the guardrails for cybersecurity, which are meant to keep attackers out | "AI virtue signaling" |
| 19:50 | Delangue | says what comes out in practice | "the defenders, like we were, are not able to use it either" |
| 20:10 | Delangue | says that attackers easily get around the guardrails or to a model of their own | "hurts more the good guys than the bad guys" |
| 20:30 | Delangue | doesn't question what they want, and still believes that the world gets less safe by it, also because the power ends up in fewer hands | "with good intentions" |

The show belongs to its makers, so this page has only short quotations and tells the rest in its own words. The minutes are those of the sound file, the film may be off by some seconds.

## What Hugging Face wrote in July

- [July 16](https://huggingface.co/blog/security-incident-july-2026): its requests "were blocked by the providers' safety guardrails, which cannot distinguish an incident responder from an attacker". It names no company there. And, before it knew that the attacker was OpenAI's AI: "either way, the attacker was bound by no usage policy, while our own forensic work was blocked by the guardrails of the hosted models we first tried."
- **It also wrote there:** "This is not an argument against safety measures on hosted models, and we are sharing this feedback with the providers concerned."
- [July 27](https://huggingface.co/blog/agent-intrusion-technical-timeline): "The models we reached for first, Claude Opus and Fable, refused a large part of that work". In the show Delangue doesn't name Claude when he tells the story of the break-in.
- What helped was an open model, GLM-5.2, "on our own infrastructure". An open model can be downloaded and run on one's own computers.

More on the evidence and on the letter of four senators stands on [another page here](../which_ai_helped_hugging_face_after_the_break_in/).

## Who broke in

[OpenAI, July 21](https://openai.com/index/hugging-face-model-evaluation-security-incident/): it was a combination of its own models, "all with reduced cyber refusals for evaluation purposes". That was in a test of what they can do in hacking.

## What comes next

The question in the show was about Anthropic's announcement of [December 18, 2026](https://www.anthropic.com/news/expanding-safeguards-ai-research): "Starting with our next Opus model, we will block research on pretraining, the first stage of building large language models (LLMs)." Anthropic's reason is safety, it wants to slow down how fast AI makes AI better. It also says: "Most reinforcement learning (RL) and kernel work won't be blocked on our next Opus model". [A page here](../SF6-anthropics-next-model-blocks-ai-research-for-all-users/) has the whole announcement.

That model is out now. On [December 21, 2026](https://www.anthropic.com/news/claude-opus-5-6), two days before the show came out, Anthropic wrote: "We're launching Opus 5.6 with a new classifier that blocks research on pretraining large language models." The block will "reroute the request to Opus 5.5 instead", and the user sees a notice. By Anthropic's own estimate that's "fewer than 0.1% of sessions".

## For defenders, since October

Anthropic has a program for security people who want fewer blocks. Since [October 6, 2026](https://www.anthropic.com/news/cyber-verification-program) it has a level for "defensive work, including security operations center and incident response tasks", and Anthropic writes: "We aim to respond to applications within a few days." On December 21 it wrote: "We've simplified the application for the Defense Access tier of the program, which reduces blocks on cyberdefense work, and made the review process much faster."

## The deal

[Nvidia, September 3, 2026](https://blogs.nvidia.com/blog/nvidia-to-acquire-hugging-face/): it "has agreed to acquire Hugging Face for $12,930,300,000."

Corrected on Dec. 25, 2026: the page still spoke of the next Opus. That model came out on December 21, 2026 with the block, and Anthropic's words on it stand here now.

## Check it

```sh
python3 -IB build/count.py --check
```

It holds the tables against this page and every quotation against the table. Its last line is `count: PASS`. It needs Python 3 and nothing else. The show can only be checked by listening.

## Draw the card again

```sh
python3 -m pip install -r build/requirements.txt
python3 -IB build/draw_card.py
```

It checks every file against `MANIFEST.sha256`, takes the numbers from the tables, draws the card and compares it with this one. The last line is `card: PASS`. It needs no other folder and no network. The card was drawn with Python 3.14.4 and pillow 12.1.1. With another version of pillow the picture may differ by a few pixels. One still, two drawings and one print. The still is a piece of one frame of [the show's film](https://www.youtube.com/watch?v=22RCfIWi4-Y), minute 20:24, with nothing changed inside of it; the corner with the show's sponsor is cut off. The robot, the house and the two road barriers are drawings of ours: up means that it got through, down means that it was blocked. OpenAI had turned the refusals of its AI down for a test. The print is the second half of one sentence of [Hugging Face's report of July 16, 2026](https://huggingface.co/blog/security-incident-july-2026), as the page shows it in a narrow window. The yellow is ours. Address and hash are in the `.json` beside each cut.

## Another version of the card

[CARD_v2.png](CARD_v2.png) makes the same point as a drawing, with its words in [ALT_v2.txt](ALT_v2.txt). Its 17,000 dots stand for the "more than 17,000 recorded events" of July 16. The line, the gap and the places of the dots measure nothing. The program is [build/draw_card_v2.py](build/draw_card_v2.py).
