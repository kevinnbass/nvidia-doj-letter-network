#!/usr/bin/env python3
"""Lists the third-party pages the build reads (sources.tsv rows whose how_to_get says 'fetch') and checks each saved file under
sources/fetched/<source_id> against the sha256 of the copy the figure was built from.
Run (from the entry's root): python3 -I -B build/check_fetched.py
Prints one line per page (OK, DIFFERENT or MISSING) and 'fetched: PASS (...)' only when every page is there with the same sha256.
A page fetched today may differ from the copy read (sites change); the record names the words each row rests on."""
import csv
import hashlib
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from layout import SRC, SRCDIR  # noqa: E402

need = [r for r in SRC.values() if r["how_to_get"].startswith("fetch")]
ok = 0
for r in sorted(need, key=lambda r: r["source_id"]):
    p = SRCDIR / "fetched" / r["source_id"]
    if not p.is_file():
        print(f"MISSING    {r['source_id']}  <- {r['address']}")
        continue
    h = hashlib.sha256(p.read_bytes()).hexdigest()
    if h == r["sha256_of_copy_read"]:
        ok += 1
        print(f"OK         {r['source_id']}")
    else:
        print(f"DIFFERENT  {r['source_id']} (sha256 {h[:16]}, the copy read {r['sha256_of_copy_read'][:16]})")
print(f"fetched: {'PASS' if ok == len(need) else 'FAIL'} ({ok} of {len(need)} pages with the sha256 of the copy read)")
sys.exit(0 if ok == len(need) else 1)
