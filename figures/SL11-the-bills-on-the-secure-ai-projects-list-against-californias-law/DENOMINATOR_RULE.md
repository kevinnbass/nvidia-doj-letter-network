# DENOMINATOR RULE, record B3 (the bills of the Secure AI Project's list), written 2026-12-19 about 20:05 UTC, BEFORE any count

Rule of the count: OVERLAP_RULE.md of the SL4 pack (sha256 32aea87ee4eab9af..., copy in build/, unchanged). Program: build/overlap.py
(byte-identical to the pack's, sha256 bec09210...), build/count.py (B2's copy: two path edits, tools/COPY_EDITS.diff), and
tools/b3_count.py (this record's cutter; it calls the record's make_units, best, klass, counts and norm unchanged).
Swaps: only those the rule's section 3.5 names (New York, California, Illinois and their offices). NO swap for New Jersey, Nebraska,
Michigan, Colorado or Massachusetts names or offices (attorney general, Authority, Attorney General of Nebraska and so on stay words).
California's own bills (AB 1, SB 27, AB 1864) get the rule's California swap because the rule names California (both sides swapped alike).

## Two denominators for every bill (each counted apart)
A. THE PART THAT WOULD ENACT DUTIES ON FRONTIER (OR FOUNDATION-MODEL) DEVELOPERS: the new act, chapter or article the bill would
   enact, by the bill's own headings, without the bill's closing sections (effective date, repealer) and without sections that
   enact something else. Per bill (sections as the print numbers them; pages are PDF pages):
   - MA S.3228 (337 pages): SECTION 164, CHAPTER 93M "TRANSPARENCY IN FRONTIER ARTIFICIAL INTELLIGENCE ACT", ch. 93M Sections 1-8
     (PDF pp. 148-169, print lines 3210-3650). Also reported: SECTION 164 whole (93M plus CHAPTER 93N "USE OF CHATBOTS BY
     COMMERCIAL ENTITIES", pp. 169-170, lines 3651-3664). And A against S. 2630's proposed chapter 93M (B1's units, part CHAPTER).
   - NJ A5864 I1 (27 pages): sections 1-15 (the "Frontier AI Safety Act": short title, definitions, duties, frontier examiners,
     the Authority's mechanism, penalties, regulations, construction, severability); not section 16 (effective date).
   - NE LB 1083 introduced (23 pages): Sections 1-9, which its Section 1 names "the Transparency in Artificial Intelligence Risk
     Management Act" (PDF pp. 2-16). Not Sec. 10 (Juvenile Mental Health Support Fund), Sec. 11 (public-records section 84-712.05
     reprinted whole), Secs. 12-14 (operative date, severability, repealer).
   - MI HB 4668 introduced (10 pages): the whole act, Secs. 1-13 (the bill is one new act).
   - CO HB25-1212 introduced (8 pages) and preamended (9 pages; its cover: "This Unofficial Version Includes Committee Amendments Not
     Yet Adopted on Second Reading"): SECTION 1, the new article 13.6 of title 8, "Whistleblower Protections for Workers Working in
     Artificial Intelligence"; not SECTION 2 (petition clause, effective date).
   - NY A3283-C, A3283 and S9279: § 2, the new Article 32-B "GENE SYNTHESIS LABS" of the public health law; not § 1 (short title)
     or § 3 (effective date). These bills are of another kind (gene synthesis); A is their operative article.
   - CA AB 1 (2027-28, introduced): bill sections that amend or add Business and Professions Code §§ 22757.x (the chapter SB 53
     enacted) and Labor Code §§ 1107-1107.2 (the whistleblower sections SB 53 enacted); not Government Code § 8586.51, the
     severability, urgency, mandate and findings sections.
   - CA SB 27 (2027-28, introduced): bill sections that amend or add Business and Professions Code §§ 22757.x; not SECTION 1
     (findings) or the closing sections.
   - CA AB 1864 (2025-26; chaptered print, and introduced print): Health and Safety Code §§ 24200-24204 (Chapter 1.5, gene synthesis);
     not SECTION 1 (findings). Another kind of bill.
B. THE WHOLE BILL: every section of the enacted text from the first section to the last (for NJ, up to the line "STATEMENT":
   the sponsors' statement after it is not bill text; for MA S.3228, all its sections, an economic-development bill of 337 pages).

## How a print is cut (rule 2.1 read for numbered-line prints)
1. Only lines that carry the print's own margin line number are text; every line without one is page furniture (headers such as
   "A5864 TULLY, PARK", "LB1083 LB1083", "VMP H02286'25_HB4668_INTR_1 tnde5y", "HB25-1212", "A. 3283--C", page marks "-2-",
   "N of 337", the cover). The margin number is removed. Nebraska's header year "2026 2026" sits where a line number stands and is
   dropped by an explicit line pattern (SKIPLINE). The text starts after the enacting clause (NJ "BE IT ENACTED ... of New Jersey:",
   NE "Be it enacted ...", MI "... ENACT:", CO "Be it enacted ...", NY "... do enact as follows:"); MA from its first numbered line.
2. A paragraph starts at a line that opens with an enumeration marker, a section number ("SECTION N.", "Sec. N.", "Section N.",
   "§ N", NJ "N."), a Colorado code section ("8-13.6-101.") or an opening quotation mark, when the line before ends a sentence
   (".", ";", ":", a closing quotation after "."), or with "and"/"or". A line all in capitals of more than five characters is a
   heading (not for Colorado, whose new law is printed in capitals). Hyphen at a line end: joined without space (the rule's norm
   then drops the hyphen, as in SB 53's "machine-based").
3. Sentences and units: the record's make_units (split_sentences, caption_split, MARK, norm) unchanged; a unit under four words is a
   heading (rule).
4. California's XML: the record's parse_sb53 logic applied to the bill's own XML from the official bulk file (no pages or lines).
5. FURNITURE TEST: no unit may hold a furniture string of its print (list per bill in tools/b3_count.py LAYOUT); control: a planted
   unit holding each string is caught. Also counted: units holding two small numbers in a row (a left-over line number would show).

## Changes after the hash (each listed with its effect)
D1 (code, 2026-12-19 about 20:06 UTC, before the first completed count): the comparison against S. 2630 reads B1's units of part
"FRONTIER" (B1's own name for its chapter 93M; 173 units, as B1 counted), not "CHAPTER" as written above; with "CHAPTER" no unit was
read and the run stopped with an error (moved to superseded_/run_A_typeerror_part_label). No other change.
