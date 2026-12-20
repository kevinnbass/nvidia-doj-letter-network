# Checks on the card

Run the [reproduction commands](REPRODUCE.md) to repeat the checks below. They compare files and selected wording. A person interpreting either proposal should read the linked sources.

## What can be repeated here

- `sha256sum` compares the files with [the checksum list](SHA256SUMS.txt). A successful check prints nothing.
- [The build](build/build.py) calls [the extractor](build/record.py) to check the government files, select the introduced version and match both cropped quotations to the retained passages. On success the build prints `Rebuilt record.tsv, elements.tsv, layout.tsv and card_californias_proposed_wait.png`.
- [The checker](build/check.py) follows the source links in the elements and claims tables, tests selected wording and checks the positions and text of the layout rows. It compares numeric tokens and capitalized name tokens in the claims with their cited rows, allowing the December abbreviation and common sentence openings. It prints `25 records, 19 elements, 23 claims, 31 layout rows`.
- The same program compares each output table and the PNG with the supplied copy and checks the image dimensions. It prints `Rebuilt tables and image match byte for byte`. The self-test prints `18 altered examples rejected for the expected reasons`.
- [The crop program](build/capture.py) locates the quoted words on the print’s text layer and renders the rectangle with Poppler. For the PDF supplied here it prints `bill f9f1507af3a2fa63a5893f4fa7ba1c6701b19b1298d7732e4ea549e858e2b06b [2499, 10712, 5289, 214]`. The two silent comparisons check the resulting image and coordinate file.

## Checks relying on saved originals

A comparison made before this folder was written, by a script that is not in it, found each retained essay passage in the saved HTML after removing markup and normalizing whitespace. The saved HTML and print matched the digests in [the source register](sources.tsv). The crop program also reproduced both continuous strips from the two saved print files, including their coordinate records. Only the government print is supplied here.

These checks concern the source versions identified in this folder. They establish neither later legislative status nor how either proposal would apply to a particular company.

## Changes tested in memory

This list comes from the check program. Each alteration must fail for the stated reason. The line index starts at zero.

| Item | Field | Original | Test value | Expected check |
| --- | --- | --- | --- | --- |
| Record B13 | source_text | `____ days` | `90 days` | Introduced language |
| Label right | text | `AS INTRODUCED` | `IN FORCE` | Proposal status |
| Label billvalue | text | `____` | `60` | Bill blank |
| Label essayvalue | text | `90` | `91` | Suggested range |
| Label essaycrop | record_ids | `E2` | `B13` | Crop source |
| Label essaycrop | emphasis | `perhaps 60` | `60` | Passage emphasis |
| Label billrule | text | `last change` | `first change` | Weight change |
| Label essayrule | text | `significantly more capable` | `new` | Capability condition |
| Label who | text | `over $1 billion` | `at least $1 billion` | Spending threshold |
| Label who | text | `With its affiliates` | `On its own` | Spending threshold |
| Label when | text | `later` | `earlier` | Later start |
| Label allowed | text | `certain customers` | `all customers` | Permitted activities |
| Label paused | text | `materially improve` | `improve` | Restricted use |
| Label caveat | text | `qualified agency` | `developer` | Essay qualification |
| Claim C08 | claim | `12 months` | `17 months` | Claim number |
| Claim C16 | claim | `Dario` | `David` | Claim name |
| Claim C16 | record_ids | `E2` | `E22` | Claim link |
| Line 0 | x | `135` | `-1` | Out of bounds |
