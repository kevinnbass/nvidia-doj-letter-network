# Checks

The offline checker reads the source files and tables in this entry. It verifies the recorded government hashes, looks up the quoted passages, checks page-specific quotations against their PDF pages and rejects a changed-word control for each quotation. The optional folder of saved originals enables a comparison of every disclosure field and a fresh check of the company quotations, essay date and House links.

The checker reconstructs the reporting quarters and bill groups, verifies each issue-line link, compares the two sponsor lists and ties the November release to the Senate status record. It tests the distinction between the four bills in the liability row and the six across categories. It compares all count rows with the source tables and checks a changed denominator as a control.

For the rendered figures, the checker reads the image pixels at all 52 chart marks, every quarter on the 11 reporting strips and all seven timeline boxes. It compares the marked source extracts with the crops placed on the figures. It also checks the image bounds, text and crop collisions, minimum text size and maximum height of 1.25 times the width.

The separate build tests compare two fresh renders with the supplied bytes, repeat the count by literal-number extraction, check the altered controls and verify the manifest. The five differences between number-extraction routes are described in [LIMITS.md](LIMITS.md).
