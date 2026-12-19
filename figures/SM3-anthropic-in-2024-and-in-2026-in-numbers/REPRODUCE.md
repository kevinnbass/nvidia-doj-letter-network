# Reproduce

From this folder, with Python 3 and Pillow:

    python3 -B -I build/make_tables.py     # tables/ from pages/ and the copied public ledger
    python3 -B -I build/claims.py          # claims.tsv from tables/
    python3 -B -I build/cards.py           # cards/ and views/ (390 and 430 px)
    python3 -B -I build/check_quotes.py    # quotations found again (third-party sources are kept outside this repository; those are skipped and named)
    python3 -B -I build/ladder.py .        # the test ladder; exit 0 only when every level passes and every control fails as it should
    python3 -B -I build/check_letters_at_pdfs.py <folder holding letters_pdf/>   # the letters' quotations at the PDFs themselves (company documents, not in this entry)
    python3 -B -I build/manifest.py        # MANIFEST.sha256

The federal lobbying pages were read from https://lda.gov/api/v1/filings/?client_name=Anthropic&filing_year=<year> (2024, 2025, 2026). To refresh 2026 after the fourth-quarter reports (due Jan. 20, 2027), fetch the same address again into pages/lda_api/ and rerun.
The gifts come from the Congress study's public table of gifts to members as corrected on Dec. 18, 2026 (repository congress-nvidia-posts-anthropic-gifts, figures/PN3-note-on-the-members-table-corrected-on-dec-18/employee_gifts.tsv, copied whole in tables/), grouped by the year of the gift date; build/make_tables.py checks that the whole table equals the total its NOTE.md prints (1,358 lines, $7,447,047.98).
