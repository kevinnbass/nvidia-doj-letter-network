# CHANGES

Written by a script comparing the two trees (v0.1 as committed, and this tree); nothing
here is typed from memory.

## v0.1 (pushed 2026-12-08T06:10:24Z, commit 46858d6 2026-12-08T00:10:24-06:00 v0.1: the two letter maps as posted, with every element and claim)

The two figures as posted, each with the image X serves, every drawn element and every claim; a README and POSTED.md.

| file in v0.1 | sha256 (first 16) | in v1.0 |
|---|---|---|
| `POSTED.md` | `5605e952bc2b1770` | replaced in v1.0 |
| `README.md` | `bcbf61a679ae3701` | replaced in v1.0 |
| `figures/signers-map/as_served_by_x.jpg` | `603e99a46f4cf45a` | same bytes in v1.0 |
| `figures/signers-map/claims.tsv` | `8cde680b444a5bb4` | same bytes in v1.0 |
| `figures/signers-map/elements.tsv` | `bac606dc6b887eda` | same bytes in v1.0 |
| `figures/signers-map/figure.png` | `31d6f77e0764b3e9` | same bytes in v1.0 |
| `figures/wide-map/as_served_by_x.jpg` | `0e20ade6910c83f7` | same bytes in v1.0 |
| `figures/wide-map/claims.tsv` | `5b689380f4edef4e` | same bytes in v1.0 |
| `figures/wide-map/elements.tsv` | `b337e97ff329c017` | same bytes in v1.0 |
| `figures/wide-map/figure.png` | `df4654cee2aaaa3e` | same bytes in v1.0 |

## v1.0

Adds everything needed to rebuild and check each figure: `.gitignore`, `AGENTS.md`, `NOTICE`, `READERS.md`, `REPRODUCE.md`, `audit/`, `build/`, `figures/`, `llms.txt`, `record/`, `sources/` (66 files besides this one
and MANIFEST.sha256). README.md and POSTED.md are rewritten (generated from the tables by `build/make_docs.py`).

### Every difference in `figures/*/elements.tsv` and `claims.tsv` between v0.1 and v1.0

- `figures/signers-map/claims.tsv`: none (byte-equal)
- `figures/signers-map/elements.tsv`: none (byte-equal)
- `figures/wide-map/claims.tsv`: none (byte-equal)
- `figures/wide-map/elements.tsv`: none (byte-equal)
