# Note: the members table, corrected on Dec. 18, 2026

This folder holds a corrected copy of [data/money/frozen_employee_gifts.tsv](../../data/money/frozen_employee_gifts.tsv): gifts
from people who name Anthropic as their employer to the committees of serving members of Congress. Counted and compared by
script; every added and changed line was compared with its filing a second time by a check that used none of the build's code.
Not checked by a person.

## Why the frozen table stays unchanged

`frozen_employee_gifts.tsv` (1,317 lines, $7,147,847.98, reports on file by Nov. 28, 2026) is left byte for byte as it was.
The published figures and cards were built from it and pin it by checksum, so that every published number can be rebuilt
exactly. The corrections are made here, in a dated table beside it.

## The three faults corrected

1. **Refunds still counted ($13,000.00).** Four gifts in the frozen table were refunded, in whole or in part.
   Left out (refunded in full): Todor Markov to Lisa Blunt Rochester for Senate, $7,000.00 (refunded the same day through the
   conduit); one of two $3,500.00 gifts of Abdul Jandali to Ro for Congress (refunded Oct. 16, 2026; the two gifts carry the
   same date and the same election, as does the refund, and the later line of the filing was taken out). Reduced (refunded in
   part): William Saunders to the Markey Victory Fund, $10,000.00 to $8,500.00; Evan Hubinger to the Matsui Victory Fund,
   $17,500.00 to $16,500.00. The note [PN2](../PN2-note-on-a-refunded-gift-and-a-voided-gift/) sets out the same four refunds.
2. **Late reports missing ($312,200.00).** 43 gifts to members' committees were first filed in reports received Nov. 29
   to Dec. 9, 2026. They are added after the frozen lines.
3. **One person under two keys.** Three people stood under two person keys each (a cut-off or reversed name on one filing).
   Their 4 lines are moved to one key (`inputs/person_keys.tsv` gives the proof for each). The table names 98 people before
   and 98 after: three keys leave and three people enter with the late lines.

Totals: frozen $7,147,847.98 less $7,000.00, $3,500.00, $1,500.00 and $1,000.00, plus $312,200.00: **$7,447,047.98** in
1,358 lines. 27 members' totals change (`member_totals.tsv`).

## Files

- `employee_gifts.tsv`: the frozen table's 30 columns, in the same order, plus `correction`. Lines that were not corrected equal
  the frozen lines and keep the frozen order; `correction` is empty on them. Added lines follow, sorted by member, date, filing
  and line, with `source` `filings-only` and `donor_pointer_source` `late_reports`.
- `corrections.tsv`: one row per line left out, reduced, re-keyed or added, with the filing pointers of the gift and of the
  refund; a line left out carries its whole frozen line.
- `member_totals.tsv`: per member, lines and dollars in the frozen and the corrected table, and the difference.
- `inputs/`: the 43 late lines (with the occupation as filed), the four refunds, the three person keys, and the four late
  lines not added.
- `build_corrected.py`: builds the three tables from the frozen table and `inputs/` (Python 3, standard library only).

## Rebuild and check

    python3 -I -B figures/PN3-note-on-the-members-table-corrected-on-dec-18/build_corrected.py --check   # compare a fresh build with the files here
    python3 -I -B figures/PN3-note-on-the-members-table-corrected-on-dec-18/build_corrected.py --plant   # one dollar added to one line in memory: must fail, writes nothing
    python3 -I -B figures/PN3-note-on-the-members-table-corrected-on-dec-18/build_corrected.py           # build, run the controls, write

`--root` gives the repository root (default: two folders above the script). The build gives the same bytes every time.

## Controls (the script stops, writes nothing and exits 1 if one fails)

- the frozen table has 1,317 lines and $7,147,847.98;
- the corrected table has 1,358 lines and $7,447,047.98, equal to the sum above;
- 43 lines added, $312,200.00; two refunded gifts left out ($10,500.00), two reduced ($2,500.00);
- every line not corrected equals the frozen line byte for byte, in the frozen order;
- no person key that was joined to another remains;
- no added line has the same donor filing and transaction as a frozen line; added lines with a frozen line of the same person,
  committee, date and amount are listed for reading (there are none);
- each added gift's committee belongs to exactly one member;
- the member totals add up to the two tables.

## Four late lines not added

Four lines in the late reports (Peter Lofgren to the Markey Victory Fund; Jan Leike, Daniel Ziegler and William Saunders to the
Yassamin Ansari Victory Fund, each $3,500.00, Oct. 21 to 23, 2026) are the gifts the frozen table already holds from the
48-hour notices of Oct. 25, 2026 of the two campaign committees (The Markey Committee; Yassamin Ansari for Congress). The
campaigns' own later reports show them as memo items under the transfer from the joint fundraising committee. Adding them
would count each gift twice. They are listed in `inputs/late_lines_held_as_notices.tsv`.

## Limits

- Reports received by Dec. 9, 2026. The conduits' reports in this set cover gifts through Nov. 23, 2026.
- A few gifts sent through a conduit for members' committees that the frozen table does not hold are not added here either;
  the entry [WG1](../WG1-all-federal-giving-by-people-who-name-anthropic-by-category/) lists them in its own row.
- A gift is counted as the filing gives it; a person's gift is that person's, not the company's. One gift of the frozen table
  stays counted although the committee's report says of it "Contribution will be refunded within 60 days" (Peter Lofgren to Bill
  Foster for Congress, $3,500.00, the committee's line of Oct. 20, 2026): no refund line is on file in the reports received by
  Dec. 9, 2026.
- Four of the added lines are gifts sent through a PAC that forwards gifts, whose own line names the member's committee by
  name; the committee id is on that report's forwarding line.
- Published figures and cards made before Dec. 18, 2026 use the frozen table, not this one.
