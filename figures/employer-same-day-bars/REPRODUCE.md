# Reproduce

Needs Python 3 with numpy and matplotlib (built with numpy 2.3.5 and matplotlib 3.10.7), and the Inter fonts in
`../DB1-two-lines-card/build/fonts/` of this repository.

1. Get the line tables: `data/controls/employee_lines/part-*.tsv` of
   https://github.com/kevinnbass/congress-nvidia-posts-anthropic-gifts at commit `716a06a792b3c0a23964742f62ce17b5a5ab9775`.
2. From this folder: `python3 -I build.py --lines <that folder> --fonts ../DB1-two-lines-card/build/fonts --out out`
3. Compare: `sha256sum out/record.tsv out/record_1000.tsv out/left_out.tsv` must give

```
56e2329b212cea1f11df8277ff70648202f6cb3eacd736d14059b7cf0c61ebb3  record.tsv
dcf671fb0685b4bd61ee954ac8fd6cadc44eb23120baa373e75d0721ae3e9deb  record_1000.tsv
1519ddfb300fc355d36a7b0fec088f19485c09371b386c5b09146655c9cc39d9  left_out.tsv
```

The shuffles are seeded (`SEED` and `RUNS` at the top of `build.py`), so the tables come out the same on every run.
`figure.png` (sha256 `0e5d196cec6ff22047032761c770a94a900644e9fd2c6df321623bf09b6074b7`, 3000 by 3000) comes out byte for byte the same with the library versions
above; another matplotlib version may draw text a pixel differently. Every number drawn is a cell of `record.tsv`.

Add `--p-column` to step 2 to draw `figure_with_p_values.png` as well (sha256 `a2ed78355c0de7d3008b732b870f64048470578f75a91bc8885da94fd2c4cbb4`); the tables do not change.

A control: change the dates of some lines in a copy of the input and run again; the counts change.
