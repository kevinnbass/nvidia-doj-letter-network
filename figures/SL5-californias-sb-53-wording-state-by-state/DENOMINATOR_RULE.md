# DENOMINATOR RULE: which part of each bill is counted; the rule's swaps as written

The unit, the measure and the classes are those of OVERLAP_RULE.md (sha256 32aea87ee4eab9af9e510bed1620943353f6ad025a908f502ad5477b3ee6c723), unchanged.
This file fixes only what that rule does not say for these prints. Each choice follows the two independent counts this entry was compared with
(the first program's count and a second program written from the rule alone); where they differ, LIMITS.md point 3 says which units and why.

## 1. The part counted (the card's number): the chapter that would set the frontier developers' duties
| print | the part counted | not counted |
|---|---|---|
| Massachusetts S. 2630 | SECTION 2: its first sentence (it inserts the chapter) and proposed chapter 93M, "Transparency in Frontier Artificial Intelligence Act", Sections 1 to 9 | SECTION 1 (an Artificial Intelligence Innovation Trust Fund in chapter 29); the committee cover, title, enacting clause |
| Louisiana SB 474, engrossed | Section 1: its first sentence (it enacts the chapter) and proposed Chapter 54 of Title 51, R.S. 51:3111.1 to 3111.9 | Section 2 (effective date); title, digest |
| Utah H.B. 286, first substitute | proposed chapter 72b, 13-72b-101 to 13-72b-109 (Part 1) and 13-72b-201 to 13-72b-204 (Part 2), including its child-protection provisions | the thirteen lines "Section N. Section 13-72b-NNN is enacted to read:" (each places one code section; both counts leave them out); Section 14 (effective date); the long title |
| Tennessee SB 2171, as introduced | SECTION 1: its first sentence and new chapter 68-107 (68-107-101 to 68-107-107), which puts large frontier developers and large chatbot providers in one chapter | SECTIONS 2 to 4; title, enacting clause, page footers |
The enacting sentence of the section that inserts the chapter is counted with it, as the published New York count counted S8828's section 2 sentence inside its 126 (rule 2.5). Headings and captions are listed, never counted (rule 2.4 and A1).

## 2. Name swaps: the rule as written
Rule 3.5 maps California, New York and Illinois and each State's office that takes the Office of Emergency Services' tasks to neutral words, and says: "No other swap is made." The rule was fixed and fingerprinted before any of these bills was counted. So no name or office of Massachusetts, Louisiana, Utah or Tennessee is swapped: "the Commonwealth of Massachusetts" and "the State of California" stay a difference, as do each State's attorney general or office and SB 53's Office of Emergency Services. Every figure of the cards, the texts and counts.tsv's main rows is this count. (The co-supervisor's ruling of Dec. 19, 2026.)
The sensitivity run `build/count_states.py --swaps analogous` swaps each State's name and office as New York's are (the second count's table: Massachusetts "the commonwealth of massachusetts", "massachusetts", "the commonwealth", "commonwealth" -> STATE and "(the) attorney general" -> "(the) office"; Louisiana "the state of louisiana", "louisiana" -> STATE, "louisianans" -> STATEPEOPLE, its department -> "office"; Utah "the state of utah", "utah" -> STATE, "utahns" -> STATEPEOPLE, the Office of Artificial Intelligence Policy -> "office"; Tennessee's name -> STATE). Its figures stand only in LIMITS.md point 2 (tables/count_output_COUNTS_with_analogous_swaps.tsv).

## 3. Reading the prints (rule 2.1 and 2.3 for prints the rule did not name)
- Massachusetts and Louisiana: a paragraph starts at a line set four or more columns right of the page's body column, or at a section mark. Utah (hanging indents): at a line that begins with an enumeration marker after a line that ends a paragraph, at "Section N.", at a code section caption, or after a caption. Tennessee: the Tennessee record's reader (build/count_states.py, parse_tn), with its page-footer test.
- Section numbers 13-72b-NNN are deleted in Utah's text as SB 53's 22757.NN are (rule 3.4); Louisiana's subsection letters "A." to "G." and Massachusetts' "Section 9," are stripped as leading enumeration markers (rule 2.3: "Its leading enumeration markers are stripped").
