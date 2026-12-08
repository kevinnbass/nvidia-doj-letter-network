# REPRODUCE: the wide flow map, version 2

For an agent rebuilding and checking this figure. Run every command from this entry's root folder (inside the repository: the
same scripts are in `build/wide-map-v2/` and the files under `figures/wide-map-v2/`, `record/wide-map-v2/` and
`sources/wide-map-v2/`; run them from the repository's root with `build/wide-map-v2/` in place of `build/`).

## 1. What is needed

| what | version | note |
|---|---|---|
| Python | 3.14.4 | |
| playwright (Python) | 1.62.0 | `pip install -r build/requirements.txt` |
| pillow | 12.3.0 | same |
| numpy | 2.5.3 | same (used by `build/pixeldiff.py`) |
| Google Chrome | 158.0.8127.88 | the installed browser, driven by Playwright (`--browser chrome`, the default); the placed images were made this way |
| Inter (font) | 4.1 (Debian/Ubuntu package fonts-inter 4.1+ds-1) | installed system-wide, found by fontconfig as Inter; SIL Open Font License; not copied here |
| system | Ubuntu 26.04.1 LTS, Linux 7.0.0-44-generic | the machine where both images were rebuilt to the byte |

```
python3 -m venv .venv && . .venv/bin/activate
pip install -r build/requirements.txt
```
If Chrome stops at once with "chrome_crashpad_handler: --database is required", set `HOME` to a writable folder; if it stops with
"Socket path too long", set `TMPDIR` to a folder with a short path.

## 2. What the entry holds, and what must be fetched

Held here: the record the figure is drawn from (`record/record.tsv`, 355 rows; `record/counts.json`; `record/headline.json`),
the working tables it was computed from (`record/inputs/`, below), 15 IRS returns whole (`sources/irs/`), and the rows of
Coefficient Giving's grant list that any input names (`sources/rows/coefficient_grants_used.tsv`). `sources.tsv` lists every source
id a record cell names (110 rows): its address, the date saved, the sha256 of the copy read, where it is held or how to get it.
A record cell names a saved page or filing as `SRC:<source_id>`, and a working table as `record/inputs/<file>`.

| file | what | bytes | sha256 |
|---|---|---|---|
| `record/inputs/acts_census.tsv` | the census of acts, with its reader's class for each row | 117016 | `ab49fd4f949ed8bd...` |
| `record/inputs/acts_census_counts_lines.txt` | the census reader's three count lines (a control) | 673 | `1df838c8b21f0752...` |
| `record/inputs/acts_census_search_lines.txt` | the census reader's lines on what the search read and could not see | 993 | `5cbfca4cf0553236...` |
| `record/inputs/acts_other_side.tsv` | pieces by the searched bodies that argue the other way | 3533 | `4e551bd6162b0e11...` |
| `record/inputs/fellow_pieces.tsv` | pieces by Tarbell fellows (rows on the Huang story whole; other rows: person, group, outlet and date only) | 52820 | `d73db112c8909aa0...` |
| `record/inputs/machine_map_record.tsv` | the machine map's record, as read a second time | 40716 | `19da8cc1357368fe...` |
| `record/inputs/signers_counts_lines.txt` | the signers reader's two count lines (a control) | 414 | `c7fd4e5a899b660d...` |
| `record/inputs/signers_record_as_built.tsv` | the signers map's record as first built (the reader's unchanged rows must equal it) | 52635 | `b4cdbb10f674891b...` |
| `record/inputs/signers_record_checked.tsv` | the signers map's record as its independent reader corrected it | 63985 | `1d227d00dfd7863f...` |
| `record/inputs/signers_roster.tsv` | the letter's fifteen signers as the letter prints them (named by record cells; not read by the build) | 13787 | `9ec273a2366929e2...` |
| `record/inputs/upstream_bodies_checked.tsv` | the bodies, as checked | 19212 | `6268e6afb02048dd...` |
| `record/inputs/upstream_counts_lines.txt` | the upstream reader's count lines (a control) | 1043 | `38318da41615a9f1...` |
| `record/inputs/upstream_journalism_checked.tsv` | the journalism route, as checked | 16667 | `75987ca1f5023fe6...` |
| `record/inputs/upstream_money.tsv` | every money row of the upstream research, each with the primary file and place it was read at | 121320 | `cb93c6acafa725ee...` |
| `record/inputs/upstream_officers.tsv` | officers of the funders on their returns | 54532 | `7874e61dab8a3fb1...` |
| `record/inputs/upstream_pairs_checked.tsv` | funder and body pairs, as the upstream reader checked them | 27019 | `a4ad807db930cbfe...` |
| `record/inputs/upstream_ties_checked.tsv` | ties of each funder to an investor, as checked | 16907 | `479c257919e8960b...` |

Not held (third-party pages): the 19 pages below are read by `build/make_record.py` (the words and dates it copies) and by
`build/check.py` (rule R10 finds each quotation in its page). Save each as `sources/fetched/<source_id>`, then run
`python -I -B build/check_fetched.py`. Files named `..._text.txt` are the page's text as the author's saving tool wrote it (with a
header line such as `PUBLISHED: <date>` where the page gave one), `..._body.html` the page as served. A page fetched today may
differ from the copy read: then `check_fetched.py` says DIFFERENT, and the rebuild of the record may stop on a sentence that moved.
Step 3 needs no page.

| save as `sources/fetched/...` | address | saved (UTC) | sha256 of the copy read |
|---|---|---|---|
| adj-smugglec-110__text.txt | https://cset.georgetown.edu/wp-content/uploads/CSET-Chinas-Military-AI-Wish-List.pdf | 2026-11-26T17:31:13Z | `38475c17edb12d28ade1e5218f533412920609670bf83c34c50bc7b9905d68fe` |
| anthropic-ltbt__text.txt | https://www.anthropic.com/news/the-long-term-benefit-trust | 2026-11-12T17:42:21Z | `1417645c2f6ed9e2d67be5bb08bd272c3521f0c0383a1dec2ffbffb9a7dac7e4` |
| cnas-american-ai-companies-cant-get-enough-chips-aec180f1__text.txt | https://www.cnas.org/publications/reports/american-ai-companies-cant-get-enough-chips | 2026-11-25T14:42:55Z | `2a5c2e04b137b57e1bdce08de9130807cc552456399e4198af069ab07429e239` |
| ea-ag-labs-19__text.txt | https://www.anthropic.com/news/anthropic-raises-series-b-to-build-safe-reliable-ai | 2026-11-24T12:51:04Z | `9b704c61aba0a65d3690fadd205420d6555874c968695015464c5f97d2089b79` |
| ea-aw-011-wayback__body.html | https://ftxfuturefund.org/our-grants/ | 2026-11-24T13:42:23Z | `faeffd309b077f5e455579243c75ff4594659f6ce3732c8eb9843f43cf1f64e5` |
| ea-aw-011-wayback__text.txt | https://ftxfuturefund.org/our-grants/ | 2026-11-24T13:42:23Z | `11fc74c4e175c8d001f4235a2c82fb9f5be1b70c58c010467a606be96e398a51` |
| ea-ln-r7o39b-38__text.txt | https://horizonpublicservice.org/host-a-horizon-fellow-at-your-congressional-office/ | 2026-11-25T18:37:36Z | `43d43c4f17a515eb0006bcf3a4476f372ec506a99bdc397a14d5c9bdbcc92b62` |
| ea-ln-r7w29-45__body.html | https://www.cnas.org/publications/reports/american-ai-companies-cant-get-enough-chips | 2026-11-25T14:42:55Z | `062bc29c9ea66027ecae624b019315de10d176d4e1c72bf60c919792a5466ef4` |
| fed-p-chan-034__text.txt | https://www.rand.org/pubs/commentary/2025/08/leashing-chinese-ai-needs-smart-chip-controls.html | 2026-12-05T17:59:38Z | `ff4c8e0e898b1bc66ee3308d35b28a2862d1de3a166f9eb028f7b7fc85898736` |
| fed-p-heim-030__text.txt | https://www.rand.org/pubs/commentary/2025/02/deepseeks-lesson-america-needs-smarter-export-controls.html | 2026-12-05T18:01:56Z | `c08d7fe7432d5fbd01d2f802b9486f3b581dd3e73e7d0aed20ffcd304cc00dbd` |
| jaan-donations__text.txt | https://jaan.info/philanthropy/donations.html | 2026-12-07T22:19:51Z | `7e32444c8fce4cfe335a6ac447d8913bdc39449e4fa844c1ffa389dbc4b69564` |
| pages__cset-georgetown.html | https://www.georgetown.edu/news/largest-u-s-center-on-artificial-intelligence-policy-comes-to-georgetown/ | 2026-12-05T04:08:31.667839+00:00 | `b17577890a66856ce86a42d7a2dd6e15e750def5b597639fe49cf2d131a1ef46` |
| pages__series-a.html | https://www.anthropic.com/news/anthropic-raises-124-million-to-build-more-reliable-general-ai-systems | 2026-12-05T04:06:11.396948+00:00 | `d6dc6463fd5fe718c609235e590ad7977a7b604079f7dad1da0ac71cbe181443` |
| sff-2024-recommendations__text.txt | https://survivalandflourishing.fund/2024/recommendations | 2026-12-07T14:33:55Z | `80de8c66a90ccf20391d2aeebbad1b88dc06ef337facea5248b8b5d74d7b0d76` |
| sff-2025-recommendations__text.txt | https://survivalandflourishing.fund/2025/recommendations | 2026-12-07T14:34:01Z | `1917930d872c01632262b2faccb470fc02aab59c2438d40f95b44d70ea4f495e` |
| tb-ln-funders-114__text.txt | https://futureoflife.org/about-us/finances/ | 2026-11-24T05:41:46Z | `eee95df10c899fb7754c08994703a50f0b185f2484c5754a4315752ed5ab053d` |
| tb-ln-funders-125__body.html | https://epoch.ai/about/transparency | 2026-11-24T05:41:49Z | `f24bc48c7cb37b51af7e71547b9ad8d4da3dcdd3fcd974b656017762ed19b9b7` |
| tb-ln-grantees-2__text.txt | https://www.tarbellcenter.org/blog/tarbell-launches-10-million-institutional-grants-program-to-expand-ai-journalism | 2026-11-24T05:40:13Z | `ba6da9b961c632e051f980641177b2c2a325eb500c2578c4f24a79c45f3aa01b` |
| tb-r4c-r6g04-71__text.txt | https://www.rand.org/pubs/commentary/2025/08/america-should-rent-not-sell-ai-chips-to-china.html | 2026-11-25T17:23:33Z | `884b1da9b17439796160e6b1bd20415533c34d84bf7a4f7439b6d626977c5e58` |

## 3. Draw the two images from the record held here (no download)

```
python -I -B build/build.py --rec record --out ../rebuilt_from_record --mode main
python -I -B build/build.py --rec record --out ../rebuilt_from_record --mode de
```
Each prints one line and exits 0 when the layout has no problem, e.g. `figure.png 5600 x 13629 (css 1600 x 3894; ...); elements 303;
smallest text at 1600: 13.0 px; layout problems 0`. Then `../rebuilt_from_record/elements.tsv` must equal `elements.tsv` and
`elements_de.tsv` must equal `elements_second.tsv`, byte for byte; `figure_1600.png` is the first image as placed (`figure.png` here)
and `figure_de.png` the second (`figure_second.png`).

## 4. Rebuild everything from the inputs and check it

After step 2:
```
python -I -B build/reproduce.py --out ../rebuilt
python -I -B build/check_claims.py
```
`reproduce.py` runs `make_record.py` (the record from the inputs and the pages), `headline.py` (the title and count strip from the
record), `build.py` twice (the two images and their element tables) and `check.py` (13 rules on both images and 21 planted faults,
each of which must be rejected by its own rule), then compares every output with what is held here:

| output (under --out) | compared with | rule | sha256 |
|---|---|---|---|
| `record/record.tsv` | `record/record.tsv` | bytes | `228e9e7690d5b903828e84abc4ec9a7c24fa71056b35784346094e7bb0028643` |
| `record/counts.json` | `record/counts.json` | bytes | `f3000fac3b0861a94fcb85a56598021897d4ec75e9695d86f2f5635893036583` |
| `record/headline.json` | `record/headline.json` | bytes | `85e95985035ff2f391aaec15623884e70e87e8dc0ef3895ca80c925e38e153e6` |
| `record/amounts_equal.txt` | `record/amounts_equal.txt` | bytes | `7f59ae42314c52b44191ddb4275a65fb7f087a05258bb7b6bd4f05f65f724de6` |
| `record/refind_out.txt` | `record/refind_out.txt` | bytes | `4abe2b0c7696b8d03260da4881d165aa51b44046c3840d66133c54e82f30a2a6` |
| `figure/elements.tsv` | `elements.tsv` | bytes | `0146d2af25d7662a74e66249eab1daff201fd2f115a8ae52c9f6bc00a9e2e3c8` |
| `figure/elements_de.tsv` | `elements_second.tsv` | bytes | `086a9b2e1b26e40f88e6b8743ef370fcea633e0bfe2217fec6074ca826db3a3a` |
| `figure/figure_1600.png` | `figure.png` | pixels | `da4ff4e3e2958194bbd64a083e59c8fa0f5ff71b2c8015b4d423a983964acbf0` |
| `figure/figure_de.png` | `figure_second.png` | pixels | `24bd4c28676bdd523986d4b2121c89e8d72d8db48baf2b7b83f91073a27d13e6` |
| `check/check_out.txt` | `record/check_out.txt` | bytes | `5f5eb12fc0ab4f5689b2b0608e2368b8e7a7a29153e8206e58c2f7f75ebf3647` |

On the author's machine it printed:
```
make_record.py: exit 0; record.tsv: 355 rows; failures 0
headline.py: exit 0; Without Eric Schmidt's fund: 9 signers tied, and 10 counting Hudson. RAND, whose commentary on rand.org runs both ways, is among the 21 bodies.
build.py --mode main: exit 0; figure.png 5600 x 13629 (css 1600 x 3894; at 1600 wide: 1600 x 3894); elements 303; smallest text at 1600: 13.0 px; layout problems 0
build.py --mode de: exit 0; figure_de.png 5600 x 6458 (css 1600 x 1845; at 1600 wide: 1600 x 1845); elements 109; smallest text at 1600: 13.0 px; layout problems 0
check.py: exit 0; check: PASS: both images clean; 21 of 21 planted faults rejected
reproduce: PASS (10 of 10 identical to the byte, 0 within the pixel tolerance, 0 failing)
```
- `bytes`: identical to the byte. These are the content: the record, every string drawn with its record rows, the check's report.
- `pixels`: identical to the byte on a machine like the author's; elsewhere within `build/pixeldiff.py`'s tolerance (same size,
  mean absolute difference at most 3.0, at most 4% of pixels changed by more than 48, grey 64 x 64 correlation at least 0.9995).
  Fonts and the browser draw text a pixel differently from machine to machine; the element tables must still be identical.

`check_claims.py` checks `claims.tsv` (the figure's factual sentences, each with the record rows and elements it rests on): every
record row and element named exists, and every number, name and quotation of each sentence is in the record or the element
tables. Last line `claims: PASS (...)`.

## 5. What the build cannot show

`AUDIT.md` says what was checked against what, and what the figure does not draw; `LIMITS.md` the limits printed on the images.

## 6. Inside the repository nvidia-doj-letter-network

There the entry's files sit under `figures/wide-map-v2/` (the images, the element tables, `claims.tsv`), `record/wide-map-v2/`
(this entry's `record/`), `sources/wide-map-v2/` (`sources.tsv`, `irs/`, `rows/`; fetched pages go to
`sources/wide-map-v2/fetched/<source_id>`), `build/wide-map-v2/` (this entry's `build/`) and `audit/wide-map-v2/` (`AUDIT.md`,
`LIMITS.md` and this file). `build/layout.py` finds them there by itself. The same steps, from the repository's root:
```
python -I -B build/wide-map-v2/build.py --rec record/wide-map-v2 --out ../rebuilt_v2_from_record --mode main
python -I -B build/wide-map-v2/check_fetched.py
python -I -B build/wide-map-v2/reproduce.py --out ../rebuilt_v2
python -I -B build/wide-map-v2/check_claims.py
```
