# OVERLAP RULE: how much of a New York unit is California's SB 53 (written 2026-12-19 ~16:50Z, before any count was run)

A reader can apply this rule by hand. The script `tools/overlap.py` follows it. Changes C1, C2 and C3 were made after the first count; each is listed at the end, under "Changes after the first count" and "Changes made in the entry SL4", with its date and reason. The record's fingerprinted file stays beside this one unchanged (OVERLAP_RULE.as_in_the_record.md).

## 1. The texts and where they come from
- New York S8828 (2026): text layer of the official PDF `pages/ny_s8828_pdf/body.pdf` (`pdftotext -layout`), page and line numbers as printed.
- New York S6953-B (2025): text layer of `pages/ny_s6953b_pdf/body.pdf`, the same way.
- California SB 53 as chaptered: `pages/ca_official_bulk_prints/CA-SB53-2025-CHP.xml`, the element `caml:Bill` only (the Legislative Counsel's Digest is not part of the act and is left out). Each XML `<p>` is one paragraph. Its section is the nearest `caml:Num` (SECTION 1., SEC. 2. ...) and, inside a code section, the nearest law section number (22757.11 and so on).
- Illinois Public Act 104-0538: text layer of `pages/ilga_public_act_104_0538/body.pdf` (`pdftotext -layout`), with page headers removed.
- Federal control S. 5856 (MONITOR Act): `record_A0_map/helper_1/flat/BILLS-119s5856is.txt`, its third column (one row per enumerated paragraph).

## 2. Cutting a text into units
1. A paragraph starts where the print starts a new indented line (New York: after the line number, an indent of four or more spaces; Illinois: an indent of four spaces at the line start; SB 53: each `<p>`; S. 5856: each row).
2. A paragraph is then cut into sentences: a cut after `.` followed by one or more spaces and a capital letter or a quotation mark, except after the abbreviations `S.`, `A.`, `Sec.`, `U.S.C.`, `U.S.`, `No.`, `Inc.` and a lone capital letter.
3. Each sentence of a paragraph is one unit. Its leading enumeration markers are stripped (`1.`, `(a)`, `(1)`, `(ii)`, `§ 1421.`, `22757.12.`, `Section 5.`, `SEC. 3.`).
4. A unit of fewer than four words after normalisation (a heading such as "Transparency requirements." or a marker alone) is a HEADING: it is listed but not counted.
5. Parts kept apart and counted apart:
   - FINDINGS AND INTENT: S8828 § 1; SB 53 SECTION 1; S6953-B § 1 if any; Illinois findings if any.
   - THE NEW YORK ARTICLE: S8828 § 2 (Article 44-B, §§ 1420-1429; the table of sections is a HEADING list). This is the main count.
   - OTHER SECTIONS: S8828 §§ 3-5 (effective dates, severability) are counted apart.
   - The enacting clause, the title ("AN ACT ...") and the page furniture (page headers, "EXPLANATION--Matter in italics", the LBD number) are not units.

## 3. What is normalised (identically on both sides)
1. Line-end hyphens are joined ("fron-" + "tier" = "frontier"). Then EVERY hyphen between letters is deleted on both sides ("third-party" = "thirdparty"), so that a line-end break and a printed hyphen read alike.
2. Case is folded to lower case; curly quotes and apostrophes become straight; "’s" and "'s" are kept as part of the word.
3. Punctuation other than the apostrophe is replaced by a space; runs of spaces are one space.
4. Enumeration markers inside a sentence ("(a)", "(1)", "(ii)", "§") and section numbers (digits with a dot, such as 22757.12, and the numbers 1420 to 1429) are deleted.
5. NAME SWAPS (applied before steps 3 and 4, longest phrase first; each side is mapped to the same neutral word):
   | phrase (any of) | becomes |
   |---|---|
   | "the state of new york", "new york state", "new york", "the state of california", "california", "the state of illinois", "illinois" | `STATE` |
   | "new yorkers", "californians", "illinoisans", "residents of illinois" | `STATEPEOPLE` |
   | "office of emergency services", "the illinois emergency management agency and office of homeland security", "agency" (Illinois' defined term, capitalised "Agency" only) | `office` |
   | "this article", "this chapter", "this act" | `thispart` |
   No other swap is made. Numbers written in words ("five hundred million dollars") and in figures ("$500,000,000") are NOT made equal: they stay a difference.

## 4. The measure
For a New York unit U of n words and an SB 53 unit V:
- a word of U is COVERED by V if it lies inside some run of six or more consecutive words of U that also stands, as six or more consecutive words in the same order, somewhere in V (mechanically: every 6-word window of U that occurs as a 6-word window of V covers its six words);
- share(U, V) = covered words / n.
- The BEST TWIN of U is the SB 53 unit with the highest share (ties: the first in SB 53's order). U's share is that highest share.
- A unit of fewer than six words (but four or more) has share 100% if all its words stand in V consecutively in the same order, else 0%.
- Only one SB 53 unit is credited per New York unit (no pooling of runs from two SB 53 units).

## 5. The classes (thresholds fixed here)
| class | share of the New York unit's words in runs shared with its best SB 53 twin |
|---|---|
| "the same words" | 90% or more |
| "mostly the same words" | 50% to under 90% |
| "partly" | 20% to under 50% |
| "New York's own" | under 20% |
Counts are given in units AND in words (the sum of the units' word counts after normalisation), and at 80% and 95% as alternative top thresholds; the deciles of the shares are printed.
A unit is "with no twin" (for WHAT_NEW_YORK_HAS_THAT_SB53_LACKS.tsv) when its class is "New York's own". An SB 53 unit is "with no twin" in New York when no S8828 unit (Article, findings or other sections) has it as best twin with a share of 20% or more AND its own share against the S8828 units (the same measure, run the other way) is under 20%.

## 6. Contrasts and controls (same rule, same script)
- S6953-B (New York 2025) against SB 53.
- Illinois Public Act 104-0538 against SB 53.
- S. 5856 against SB 53: expected near nothing (median share under 10%; "the same words" at most a few definitions of common terms).
- SB 53 against itself: every unit must read 100%.
- SB 53 with its words shuffled (each unit's words shuffled within the unit, fixed seed 20261219) against the real SB 53: expected near nothing (no unit "the same words"; median 0%).
A control that does not come out as expected STOPS the count, and result.md says so.

## 7. Run twice
The script is run twice from scratch; the two runs' count tables must be byte-identical (sha256 compared).

## Amendments made BEFORE the first count (2026-12-19 ~16:52Z, after reading the prints' layout; no count had been run)
A1. The caption that follows a section number (the words up to the first period after "§ N.", "Section N." or a law section number,
    such as "Transparency requirements." or "Legislative findings and intent.") is a HEADING, whatever its length.
    The table of sections printed under "ARTICLE 44-B" (from that line to the line that begins "§ 1420.") is a HEADING list.
A2. A paragraph is also cut before an enumeration marker that follows a period inside it ("... requirements. 1. A large ..."),
    and the marker is stripped from the new unit.
A3. Illinois: only the new act is read (Sections 1 to 25, and Sections 95, 97, 99). Sections 80 and 90 amend two other Illinois
    statutes (the Freedom of Information Act and the Whistleblower Act) and are left out of the contrast. In the Illinois print a
    paragraph starts where a stripped line begins with an enumeration marker, a quotation mark or "Section N.", or where a line
    indented four or more spaces follows a line that ends in ".", ";" or ":". Page headers ("Public Act 104-0538",
    "SB0315 Enrolled ... LRB104 ...") are removed.
A4. In the display column of each unit (not in the measure) a line-end hyphen is dropped when the joined word stands unbroken
    elsewhere in the same text, and kept otherwise.

## Changes after the first count
C1 (2026-12-19 ~16:58Z, after run1): the marker stripper took "Section 3 " (no period) off the start of S8828 bill § 3's first
sentence ("§ 3. Section 3 of a chapter ..."). Rule 2.3 strips only "Section 5." WITH its period; the script now does the same.
The change touches one unit of "other sections" (0% before and after). run1 is kept in run1/ for comparison; the counts reported
are run2 and run3 (byte-identical).

## Changes made in the entry SL4 (2026-12-19, after the independent re-count; the record's file is kept unchanged as OVERLAP_RULE.as_in_the_record.md)
C2 (2026-12-19 ~17:25Z; a defect of the script against the rule as written, found by the independent re-count, check A8): (a) in the
Illinois text layer each page header "Public Act 104-0538" follows a form feed, so the script's test for a line that starts with the
header missed it; the header stood inside 21 Illinois units and once as a unit of its own. The rule (1 and A3) removes page headers;
the script now drops the form feed first. (b) The swaps are made longest phrase first (rule 3.5); the script replaced Illinois'
defined term "Agency" before the long name "the Illinois Emergency Management Agency and Office of Homeland Security", so the
definition of "Agency" kept more than three words and was counted as a unit; it is now a HEADING (three words after the swaps).
C3 (2026-12-19 ~17:25Z; the rule's list was incomplete): A3 named Sections 1 to 25, 95, 97 and 99 of Illinois' act. The new act also
holds Section 30 (Duties and obligations) and Section 35 (Home rule), which the print sets with wide spacing ("Section    30.").
They are now read: Sections 1 to 35 and 95 to 99. Sections 80 and 90, which amend two other Illinois statutes, stay out.
Illinois under the rule as first written with C2 only (Sections 1-25, 95-99): 75 / 22 / 11 / 52 of 160 units (the check's run_g).
No other text's count moves: New York's two articles, S. 5856 and the SB 53 controls are byte-identical to the record's run2.
