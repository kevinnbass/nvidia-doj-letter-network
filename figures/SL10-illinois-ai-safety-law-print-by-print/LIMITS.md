# LIMITS (numbered; each with its page, or its search and control)

1. THE COUNT IS MECHANICAL. A unit "stands in the same words" when 90% or more of its words lie in runs of six or more words, in the
   same order, in ONE sentence of SB 53 as approved (OVERLAP_RULE.md section 4). It does not say who wrote a sentence or where it came
   from; the direction between two texts is read from their dates alone. State names and the emergency office's name are read alike
   (rule 3.5); "CalCompute" and "ILCompute" are not swapped, so the units that hold the two names count lower.
2. THE COUNTED PART of every print is the WHOLE NEW ACT it would enact (the co-supervisor's ruling of Dec. 19, 2026): every section
   except those that amend another Illinois statute (the Freedom of Information Act; the Whistleblower Act). For the Public Act that is
   rule C3's Sections 1 to 35 and 95 to 99. HB 3506's Section 40 and HB 4705's (and SB 3261's) Sections 40, 45 and 50 are sections of their
   new Acts above 35, which the unchanged script does not read; in the layout copy only their heading numbers are set to numbers the
   print does not use, and the tables give the printed numbers back (build/count_prints.py, RELABEL). Read in Sections 1 to 35 and 95 to
   99 only, HB 4705 is 48 of 133 (the supervisor's dig). SB 3312's 134 include its Section 30, "Consortium for ILCompute" (28 units, 17
   in the same words); its duties part alone (Sections 1 to 25) is 84 of 105, in this count and in the second count's part A.
   HB 4705 joins frontier developers and "large chatbot providers" in the same sections (status synopsis, claim G01), so its count holds
   chatbot sentences too.
3. A BILL PRINT IS SET INTO THE PUBLIC ACT'S LAYOUT before the unchanged script reads it (build/count_prints.py): printed line numbers,
   page headers and the LRB line removed, the base indent removed. The enrolled print so read counts 76 / 22 / 11 / 53 of 162; the
   Public Act itself 76 / 22 / 11 / 54 of 163 (one sentence cut differently at a line break, found by the supervisor's dig). Card 1's
   last bar is the Public Act's count, which equals the posted entry SL4's.
4. THE SECOND COUNT (a program written from the rule alone by another helper, finished Dec. 19, 2026 20:45Z) agrees unit by unit and
   class by class on HB 4705, SB 3261, SB 3312, Floor Amendments No. 1 and No. 2, the engrossed and the enrolled print
   (tables/second_count_comparison.tsv; both read as the whole new Act, the second count's part B). ONE unit differs, in HB 3506 (2025), Section 35: "The Attorney General may bring a civil action
   against a developer that violates Sections 15 or 25. A developer found guilty of violating Sections 15 or 25 may be assessed a civil
   penalty not to exceed $1,000,000." Rule 2.2 cuts "after `.` followed by one or more spaces and a capital letter ... except after the
   abbreviations S., A., Sec., U.S.C., U.S., No., Inc. and a lone capital letter": AS WRITTEN it cuts after "25." (two units, the second
   count's). The script (SL4's, unchanged) passes over a period after a number of one to three digits and keeps one unit. HB 3506 is
   4 of 73 by the rule as written (the second count; card 1 and counts.tsv, which take the row from tables/second_count_comparison.tsv)
   and 4 of 72 by the script (counts.tsv key HB3506_units_script); the units are under 20% either way, and no other print holds such a cut.
   The second count also reports two other readings, named and not told (counts as "the same words" of all units, the whole new Act):
   "inline cut" (a cut at an inline item number as well): Floor Amendment No. 1 82 of 136, No. 2 78 of 169, the engrossed and enrolled
   prints 78 of 165, the other prints as above; "indent gated" (an item starts only at an indented line): HB 4705 48 of 148, Floor
   Amendment No. 1 78 of 132, No. 2 74 of 165, the engrossed and enrolled prints 74 of 161, SB 3312 101 of 134, HB 3506 4 of 73
   (the second count's MY_COUNTS.tsv, part B_new_act). Only the rule as written is told on the cards and in the texts.
5. WHICH CALIFORNIA TEXT: HB 4705 and SB 3312 stand in the same words as SB 53's print of Sept. 5, 2025 exactly as much as in the law
   as approved (49 and 101 both); the count cannot tell the Sept. 5 print from the law. It says "final text" for that reason: the last
   Assembly amendment of Sept. 5, the enrolled print of Sept. 17 and the law of Sept. 29 count the same. The pack counts ONE earlier
   California print, that of July 17, 2025 (card 3 says "not its print of July 17, 2025"); the supervisor's dig also counts the print of
   Sept. 2, 2025 (15 and 33, as July 17). ONE sentence of the law stands in SB 53's July 17 print and not in its Sept. 5 print or the
   law: the Public Act's Section 15 item "anonymized and aggregated information about critical safety incidents that have been reviewed
   by the Agency or the Attorney General since the preceding report;" (tables/units_against_two_california_prints.tsv, PA104_0538 IL-0110:
   91.3% against July 17, 65.2% against Sept. 5 and the law). It is in the law, not in HB 4705 or SB 3312, so card 3's claim about the two
   February bills holds.
6. "ILCOMPUTE" in later prints: searches.tsv, S1: 0 hits in Floor Amendment No. 1, No. 2, the engrossed and enrolled prints and the
   Public Act; the same search finds 16 in SB 3312; the planted term "ILComputeQX" finds 0. "CalCompute": 0 in the Public Act, 15 in SB 53's
   XML (S2).
7. Card 3's sentence: 0 hits in SB 53's print of July 17, 2025; 1 in its print of Sept. 5, 2025 and 1 in the law (searches.tsv, S3).
8. DATES as the pages print them (dates.tsv, claims D01 to D10). HB 3506's and HB 4705's status pages print "Filed with the Clerk";
   SB 3312's print says "Introduced 2/3/2026, by Sen. Mary Edly-Allen" (no status page of SB 3312 is held; SB 3261's status page
   prints "Filed with Secretary" the same day). "Four months" is Sept. 29, 2025 to Jan. 29, 2026; "five days" is Jan. 29 to Feb. 3, 2026.
   Anthropic's page "Anthropic is endorsing SB 53" prints Sep 8, 2025: a posting date, against an approval date (21 days).
9. The floor sentences (claims T01, T02) are reported speech in the texts; the speaker labels printed before them are "Didech:" (House,
   May 27, 2026, transcript page 50) and "SENATOR EDLY-ALLEN:" (Senate, May 21, 2026, page 35).
10. Each Illinois print carries a Legislative Reference Bureau number (SB 3312, page 1: LRB104 19826 BDA); the cards and texts say nothing of
    who drafted any print.
11. California's passages are set from the Legislature's official XML, which holds no page or line numbers; Illinois' are cut from the
    PDF as printed, at 300 dpi; a printed line too long to read at 390 px wide is shown in two parts, a short one whole (each crop's JSON says so).
12. FOUR SENATE FLOOR AMENDMENTS to SB 315 were adopted May 21, 2026 (claim D13). Nos. 3 and 4 (filed May 20 and May 21, 2026, by Sen.
    Mary Edly-Allen) are not held and not counted; card 1's foot says so. So "the share fell" is said of the first two floor amendments only
    (No. 1: 80 of 133; No. 2: 76 of 166); the engrossed print, after all four, holds 76 of 162.
13. THE LAW CAME THROUGH SB 315, not through SB 3312. SB 315 was filed Jan. 24, 2025 by Sen. Don Harmon (claim D11); its history also
    prints "Chief Sponsor Changed to Sen. Mary Edly-Allen" (claim D12). Floor Amendment No. 1 gave SB 315 a new text. SB 3312 did not
    become law: it "called for" ILCompute; no count here sets Floor Amendment No. 1 against SB 3312 line by line.
14. THE HOUSE FLOOR SENTENCE (claim T01) is Rep. Daniel Didech's, about three duties: the same speech says "This bill does several
    things." and lists "First ... Second ... Third ..." (claims T04, T05), then says "These provisions closely mirror what is already law in
    New York and California.", then names whistleblower protections and third-party audits (claim T06). The Senate sponsor's sentence
    (claim T02) says nothing of likeness.
15. A COMPANY'S OWN ACCOUNT is not in this entry and on no card. The texts give one line of Anthropic's "Risk Report: August 2026"
    (page 170; claims C02 and C03, with its address and sha256; the PDF is kept outside the entry): the company's account of SB 315 as a
    whole, tied to no print, amendment or date of the Illinois record. No page held says who drafted any print.
16. HB 3506 (filed Feb. 7, 2025, by Rep. Daniel Didech, claim D02) is an earlier Illinois AI safety bill, before California's law; 4 of
    its 73 stand in the words California later approved (LIMITS 4).
