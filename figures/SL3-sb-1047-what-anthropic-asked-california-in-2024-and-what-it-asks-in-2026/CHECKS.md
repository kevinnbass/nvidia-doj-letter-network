# Checks run on this entry

- Every quotation of claims.tsv found again by script in its saved copy (the PDF text layer of the page named, the HTML text, the XML text of a print with its struck-out text left out, the Word text), with the copy's sha256: check_card.py (company documents with --sources).
- Every sentence of july_letter_asks.tsv and august_letter.tsv found again on its page; every passage of ask_by_ask_through_the_prints.tsv found again in its print. A miss stops the build.
- Every count of counts.tsv made twice by script (count and recount columns); the month and day counts and the "Frontier Model Division" counts recomputed by check_card.py.
- Every quotation drawn on a card held in claims.tsv: check_card.py.
- Planted faults: check_card.py --planted changes a quotation, a sha256, a card quotation, a month count and the asks table, and must catch all five.
- The cards: at most 1.25 times as tall as wide, 3000 wide; every text at 70 px or more; every crop's printed x-height at least 5 px and its line pitch at least 11 px at 390 wide (measured on the final pictures).
- No HTML or PDF of a company host in the entry; no machine path; no compiled file.
