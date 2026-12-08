#!/usr/bin/env python3
"""Checks claims.tsv against the record and the element tables. For every claim: each record row it names is a row of
record/record.tsv, each element it names is in elements.tsv or elements_second.tsv, every number in its sentence is a number
the record or the element tables carry, every name in its names column is found in them, and every quotation (12 or more
characters between straight double quotes) is found word for word in them.
Run (from the entry's root): python3 -I -B build/check_claims.py [--claims <file>]   Last line: 'claims: PASS (...)' or 'claims: FAIL (...)'."""
import argparse
import csv
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from layout import FIG, REC  # noqa: E402

csv.field_size_limit(10 ** 9)


def rows(p):
    with open(p, encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh, delimiter="\t", quoting=csv.QUOTE_NONE))


def nums(t):
    return {x.replace(",", "").lstrip("0") or "0" for x in re.findall(r"\d[\d,]*", t)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--claims", default=str(FIG / "claims.tsv"))
    a = ap.parse_args()
    rec = {r["id"]: r for r in rows(REC / "record.tsv")}
    els = {e["element"]: e for f in ("elements.tsv", "elements_second.tsv") for e in rows(FIG / f)}
    pool = "\n".join("\t".join(r.values()) for r in rec.values()) + "\n" + "\n".join("\t".join(e.values()) for e in els.values())
    pooln = nums(pool)
    bad = []
    cl = rows(a.claims)
    for c in cl:
        for rid in [x.strip() for x in c["record_rows"].split(";") if x.strip()]:
            if rid not in rec:
                bad.append(f"{c['claim_id']}: record row {rid} is not in record/record.tsv")
        for eid in [x.strip() for x in c["elements"].split(";") if x.strip()]:
            if eid not in els:
                bad.append(f"{c['claim_id']}: element {eid} is in neither element table")
        for n in sorted(nums(c["claim"]) - pooln):
            bad.append(f"{c['claim_id']}: the number {n} is in neither the record nor the element tables")
        for nm in [x.strip() for x in c["names"].split(";") if x.strip()]:
            if nm.lower() not in pool.lower():
                bad.append(f"{c['claim_id']}: the name {nm!r} is in neither the record nor the element tables")
        for q in re.findall(r'"([^"]{12,})"', c["claim"]):
            if q not in pool:
                bad.append(f"{c['claim_id']}: the quotation {q[:50]!r} is not found word for word")
    for b in bad:
        print("  " + b)
    print(f"claims: {'PASS' if not bad else 'FAIL'} ({len(cl)} claims; {len(bad)} problems)")
    sys.exit(0 if not bad else 1)


if __name__ == "__main__":
    main()
