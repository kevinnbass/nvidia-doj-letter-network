#!/usr/bin/env python3
"""Writes figures/<map>/claims.tsv from figures/<map>/elements.tsv, the map's record and sources/SOURCES.tsv.

One row per claim a figure makes: each count (title, big numbers, hub), each tie, each amount with its verb and the kind of
record behind it, each quotation (one row per quoted passage), each "at least N", each dated act. Nothing is typed: the
text is the element's text, the record rows are the element's own source list, the sources are the rows SOURCES.tsv gives
for those record ids.
Run (from the repository root): python3 -I build/make_claims.py [--out <folder>]   (default: write into figures/)
"""
import argparse
import csv
import json
import re
from pathlib import Path

PACK = Path(__file__).resolve().parent.parent
csv.field_size_limit(10 ** 9)
MAPS = {"signers-map": "record_signers_map.tsv", "wide-map": "record_wide_map.tsv"}
QUOTE = re.compile(r'"([^"]{3,})"')
VERBS = ("awarded", "paid", "disbursed", "recommended", "announced", "committed", "gave", "granted")


def rows_of(p):
    with open(p, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh, delimiter="\t", quoting=csv.QUOTE_NONE))


def ids_in(src, rec):
    """record ids an element's source list names (patterns like signer.* expanded against the record)"""
    out = []
    for tok in re.split(r"[;,]\s*|\s+", src):
        tok = tok.strip()
        if not tok:
            continue
        if "*" in tok:
            rx = re.compile("^" + re.escape(tok).replace(r"\*", "[^ ]*") + "$")
            out += [i for i in rec if rx.match(i)]
        elif tok in rec:
            out.append(tok)
    seen, res = set(), []
    for i in out:
        if i not in seen:
            seen.add(i)
            res.append(i)
    return res


def kind_of(e):
    k, t = e["kind"], e["text"]
    if k in ("title", "number", "number_small", "hub_n", "tile_n") or (k == "number_caption" and re.search(r"\d", t)):
        return "count"
    if k.startswith("money"):
        return "amount"
    if k in ("node_tie", "role_label", "line_label", "arrow_label", "node_sub", "node_out"):
        return "tie"
    if k.startswith("act") or k.startswith("tile"):
        return "act"
    return ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(PACK / "figures"))
    a = ap.parse_args()
    src_rows = rows_of(PACK / "sources" / "SOURCES.tsv")
    for m, recf in MAPS.items():
        rec = {r["id"]: r for r in rows_of(PACK / "record" / recf)}
        by_id = {}
        for s in src_rows:
            if s["map"] == m:
                by_id.setdefault(s["record_id"], []).append(s["source_id"])
        out = []
        for e in rows_of(PACK / "figures" / m / "elements.tsv"):
            ids = ids_in(e["source"], rec)
            srcs = []
            for i in ids:
                for s in by_id.get(i, []):
                    if s not in srcs:
                        srcs.append(s)
            verb = ""
            kinds = sorted({rec[i]["kind"] for i in ids})
            for i in ids:
                try:
                    x = json.loads(rec[i].get("extra") or "{}")
                except ValueError:
                    x = {}
                if isinstance(x, dict) and x.get("verb"):
                    verb = x["verb"]
                    break
            if not verb:
                verb = next((v for v in VERBS if re.search(r"\b" + v + r"\b", e["text"])), "")
            base = dict(map=m, element=e["element"], element_kind=e["kind"], text=e["text"], verb=verb,
                        record_ids="; ".join(ids), record_kinds="; ".join(kinds), source_ids="; ".join(srcs))
            ck = kind_of(e)
            if ck:
                out.append(dict(base, claim_kind=ck, quoted=""))
            if re.search(r"\bat least\b", e["text"], re.I):
                out.append(dict(base, claim_kind="at_least", quoted=""))
            for q in QUOTE.findall(e["text"]):
                out.append(dict(base, claim_kind="quotation", quoted=q))
        cols = ["claim_id", "map", "claim_kind", "element", "element_kind", "text", "quoted", "verb", "record_ids", "record_kinds", "source_ids"]
        d = Path(a.out) / m
        d.mkdir(parents=True, exist_ok=True)
        with (d / "claims.tsv").open("w", encoding="utf-8", newline="") as fh:
            fh.write("\t".join(cols) + "\n")
            for n, r in enumerate(out, 1):
                r["claim_id"] = f"{m}.c{n:03d}"
                fh.write("\t".join(str(r[c]).replace("\t", " ") for c in cols) + "\n")
        kinds = {}
        for r in out:
            kinds[r["claim_kind"]] = kinds.get(r["claim_kind"], 0) + 1
        print(f"{m}: {len(out)} claims {dict(sorted(kinds.items()))}")


if __name__ == "__main__":
    main()
