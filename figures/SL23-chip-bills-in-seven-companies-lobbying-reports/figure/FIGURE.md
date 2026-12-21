# Anthropic, ITI and the three chip proposals

The Information Technology Industry Council (ITI) listed 80 company names on May 5, 2026. Only Anthropic was missing on October 2. The 79 names on both dates and two names new to the list, IonQ and Reflection AI, make 81 on the October page.

Each mark represents a name on the May page, in page order. The taller orange mark represents Anthropic, sixth in that order. Matching uses the title on each linked member logo. The comparison measures the two published lists. The dates of the captures cannot establish when a company decided to leave or when its membership ended.

The account of the decision comes from an ITI spokesperson quoted in a September 8 report by Maria Curi for Axios. The statement describes a broad consensus among ITI members. The letter has five association signatures. Neither record establishes the position of each member company.

The table compares the requests to Congress by proposal. The September 3 letter cites Senate amendments to the fiscal 2027 National Defense Authorization Act. The essay Dario Amodei shared on November 30 links to House bills. The versions can differ. Each proposal appears once.

## Source details

- The dates, archive addresses and hashes appear in `record/iti_pages.tsv`. The corresponding names, links, ordinals and source lines appear in `record/iti_tiles.tsv`. The chart uses the May and October rows. The additional April 23 capture is available as a comparison. The two marked member-link excerpts in the record show three consecutive titles apiece, printed directly from the archived HTML. The source lines and original text are in `record/iti_member_excerpts.json`.
- `letter.json` gives the amendment numbers from page 1, the request from page 2, the signatures from page 3 and the source address. The crop shows the closing request on page 2.
- `essay.json` gives the November essay, its three links and the request on page 4 of the saved print. The web page displays November 2026. `essay_date.json` gives the page’s machine-readable date and the time Amodei shared it.
- `iti_statement.json` records the attribution and reason given to Axios. `iti_statement_marked.png` shows the complete reason in an offline print of the archived paragraph. The print uses local formatting. The card paraphrases the account.
- The letter and essay each have an original excerpt, a marked excerpt and underline coordinates in the original crop’s pixels. The linked text in the essay retains its printed color.

## Reproducing the picture

Run from this directory with the record directory alongside it.

```sh
python3 -I -B build.py --record ../record --out ../rebuilt_opposition --proofs
```

The renderer reads the two ITI tables, `scope.json`, the marked excerpts, source details and the fonts in this directory. Both font licenses are included. Use a new output directory or one with matching results. Omitting `--proofs` skips only the reduced copies.

`figure.png` is the 3000 × 3600 original. Each reduced copy retains the same proportions. `record.tsv` maps the printed items and counts to their sources. `elements.tsv` gives the rectangle of each label, member mark and excerpt in pixels from the top left. Both tables use tab separators and UTF-8.

Rendering depends on Python and Pillow with WOFF2, FreeType and libraqm support. Differences in text rasterization or PNG compression can affect file hashes. The words, list comparison, dates, marker order and source references should agree.
