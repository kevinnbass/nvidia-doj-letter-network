# Reproduce

Needs Python 3 with numpy and matplotlib (built with numpy 2.3.5 and matplotlib 3.10.7), and the Inter fonts in
`../DB1-two-lines-card/build/fonts/` of this repository.

**The picture from the study's table.** From this folder:
`python3 -I build_v2.py --table study_table_every_gift.tsv --fonts ../DB1-two-lines-card/build/fonts --out out`
writes `out/figure.png` (sha256 `c6586c40a9d3f719fdbf9845600358585beef5a9047a5669d254ee3677318fc5` with the library versions above; another matplotlib version may draw
text a pixel differently). Every number drawn is a cell of `study_table_every_gift.tsv` (sha256 `9f82c411427d15b7e50d8534e23cb25471a68d3bcfee728b6caebf09730719c3`).

**The count again.** Add `--lines <folder>` with the study's recounted line tables (`part-*.tsv`): the public tables
`data/controls/employee_lines/` of https://github.com/kevinnbass/congress-nvidia-posts-anthropic-gifts with its recount of
gifts reported twice applied (the table held here is the study's first recount; the study's published entry,
`figures/SD6-same-day-employer-bars` of that repository, is on a later count and gives its own rows that went and came, so its
files rebuild its numbers, not this card's to the gift: `LIMITS.md` opens with what differs). The script then counts every employer again with its own seed and stops unless gifts and same-day gifts equal the
table exactly. Its two extra columns are in `record.tsv` (sha256 `91771c8f86f94a7800793426075b1c99b9795e391bcf44a1eb4adb1e79e5840d`).

**The first version** (`first_version_published_lines/`): `python3 -I build.py --lines <the public tables at commit
716a06a792b3c0a23964742f62ce17b5a5ab9775> --fonts ../DB1-two-lines-card/build/fonts --out out --p-column`.
