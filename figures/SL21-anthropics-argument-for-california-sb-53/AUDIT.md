# How to check this figure

| Item | Check against the supplied source |
| --- | --- |
| Bill and date | The [index row](record/BILL_ANALYSIS_TBL.dat) assigns analysis 393377 to SB 53. It separates the analysis date from the date of the amendments. |
| Speaker | [The heading and attribution](evidence/attribution.png) introduce the argument. The opposition section begins after the final appeal for passage. |
| “These requirements” | Read the introductory sentence and the next five numbered items in the [support section](evidence/support.txt). |
| First and last sentences | Match the two complete quotations to the edges of the same paragraph. Their display order gives the company’s defense first. |
| Intervening language | Check the policy, system cards, other labs, smaller-company exemptions, qualifications and competitive incentives against the [original](evidence/SB53_analysis_393377_2025-09-11.docx). |
| Page break | In the [ordinary rendering](evidence/standard.pdf), the first eight lines appear on page 4 and the next eight on page 5. All 16 appear together on [extended page 4](evidence/extended.pdf). Compare the words and their left and right positions. |
| Selection | One rectangle, 3,059 by 1,596 pixels at 504 dpi, holds all 198 words. The [coordinate file](evidence/coordinates.json) gives the bounding boxes. |
| Highlighting | The first two lines and last three lines carry five marks. The marks cover 41 words in the first and last sentences. Compare the [plain](evidence/paragraph53.png) and [marked](evidence/paragraph53_marked.png) versions. |
| Card | Resize the marked crop proportionally to 2,620 by 1,367 pixels with Lanczos sampling. Compare it pixel by pixel to the area beginning at x = 190, y = 1,430 in the 3,000 by 3,000 image. |
| Visible text | Use the [layout](layout.tsv) with literal tabs. The [checker](build/check.py) verifies attribution, sentence labels, every line of the large quotations, their order, the source caption, bounds, spacing and the embedded crop. |
| Limits | Read the company's rationale and the separate opposition argument before drawing conclusions. [Scope and context](LIMITS.md) explain what can be learned from this document. |

Follow the [reproduction steps](REPRODUCE.md) to check the supplied files and generate a separate copy of the card and its tables.
