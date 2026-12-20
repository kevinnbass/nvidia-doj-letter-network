# Anthropic’s proposal and the essay it links

Sam McCandlish wrote [Expanding our safeguards on AI research](https://www.anthropic.com/news/expanding-safeguards-ai-research#what-about-our-own-work) for Anthropic on December 18, 2026. Under “What about our own work?” he says the same risks apply inside Anthropic. He then describes how the company can protect and test its own work. The fourth paragraph proposes a law that would cover Anthropic and every other frontier developer. It gives 60–90 days as a possible waiting period.

[The opening sentence](defense.png) comes from paragraph 1. [The complete proposal](proposal.png) comes from paragraph 4. Both images reflow the saved HTML for phone reading. The rust underlines are ours. The blue link on “support laws” is in the original paragraph.

[Compare the unmarked paragraph](proposal-print-p4.png) as it appears on page 4 of the saved six-page browser print. That page number belongs to this print. The section and paragraph numbers locate the passages on the website.

## What the link adds

The link goes to [“Proposed Principles for AI Legislation” in Dario Amodei’s *We Must Pace the Frontier, Part 2*](https://darioamodei.com/post/we-must-pace-the-frontier-part-2#proposed-principles-for-ai-legislation), dated November 2026.

- In item 2, Amodei proposes authority over commercial releases and internal frontier training or deployment when they present an unacceptable public risk. He calls for a defined administrative process.
- Item 5 also considers a broader test based on capability thresholds and corresponding safeguards. The first paragraph after the list limits the proposed rules to companies at or relatively close to the frontier.
- In the section’s last paragraph, Amodei says he intends to advocate for as much of the five-part proposal as possible. He favors federal legislation with states largely free to go further.

The two publications establish what their authors supported. Neither assigns any lobbying expense to the proposal or establishes that it became law.

## Source record and coordinates

[The record](record.json) includes each source address, displayed date, HTML date field, SHA-256 digest, exact quotations and source locations. In `quotes`, the keys `defense` and `proposal` refer to the December article. The keys `risk_process` and `advocacy` refer to the November essay. [The acquisition rows](reads.tsv) give the saved index’s UTC reading times and file sizes. The essay’s visible heading gives only the month and year.

Byte ranges and PDF word ranges start at zero and exclude the end position. Source index rows count from one, including the header. HTML offsets count UTF-8 bytes in the saved files. The proposal offset covers the entire HTML paragraph including its anchor. Each other offset covers the quoted text.

Chrome parsed the saved HTML offline. The extractor captured the first sentence of paragraph 1 as a document range and cloned paragraph 4 intact. It checked the complete paragraph markup against the HTML bytes. The reflows use Liberation Serif with browser line wrapping. In `views`, each `clip` is a single rectangle in the reflowed browser viewport. Each `marks` entry gives the underline’s left edge, top edge, width and height in image pixels.

The separate print crop preserves the original line breaks and link. On page 4, Poppler renders a rectangle starting 29 points from the left and 716 points from the top, 539 points wide and 50 points high. At 432 dpi each point becomes six pixels. The crop has no added marks. The extractor checks both passages against the page’s text layer after folding whitespace, and checks that every word inside the rectangle belongs to the complete proposal. The line boxes in `print.matches` use left, top, right and bottom coordinates in points.

## Reproduce the images

The two reflows can be rebuilt from the included HTML excerpts with Node.js, Chrome and Liberation Serif. Set `CHROME` to the browser executable if it has a different name from `google-chrome`. Use a fresh output directory.

```sh
node extract.cjs --reflow record.json reflow-copy
```

To repeat the source extraction and PDF comparison, supply the two original HTML files and the saved print matching the hashes in the record. This also requires Python 3 and Poppler’s `pdftotext` and `pdftoppm`. The full third-party files are excluded. A fresh print or a later revision of a webpage may differ. Browser, font and Poppler versions can affect pixel hashes.

```sh
node extract.cjs article.html essay.html print.pdf source-copy
```
