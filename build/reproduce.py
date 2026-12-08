#!/usr/bin/env python3
"""Rebuilds both figures from the records into a folder and compares them with what was posted.

Run (from the repository root): python3 -I -B build/reproduce.py --out <folder> [--browser chrome|chromium]
Steps: build/signers_map.py and build/wide_map.py write <folder>/signers-map/ and <folder>/wide-map/; then, for each map,
  elements.tsv must equal build/EXPECTED.tsv byte for byte (the content: every string and the record rows behind it);
  figure.png is compared with the posted PNG: IDENTICAL BYTES, or else the pixel measure of build/pixeldiff.py must be
  within its tolerance (another machine's browser or fonts may draw a pixel differently);
  figure.html is reported (it carries text widths the browser measured, so it can differ where the PNG differs).
Prints one line per file and a last line "reproduce: PASS (...)" or "reproduce: FAIL (...)". Reads only this repository.
"""
import argparse
import csv
import hashlib
import subprocess
import sys
from pathlib import Path

PACK = Path(__file__).resolve().parent.parent


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--browser", choices=("chrome", "chromium"), default="chrome")
    a = ap.parse_args()
    out = Path(a.out).resolve()
    if out == PACK or PACK in out.parents and out.parts[len(PACK.parts)] in ("figures", "record", "sources", "build"):
        sys.exit("reproduce.py: --out must not be the repository or one of its folders")
    out.mkdir(parents=True, exist_ok=True)
    for script in ("signers_map.py", "wide_map.py"):
        r = subprocess.run([sys.executable, "-I", "-B", str(PACK / "build" / script), "--out", str(out), "--browser", a.browser])
        if r.returncode:
            print(f"reproduce: FAIL ({script} exited {r.returncode})")
            sys.exit(1)
    exp = list(csv.DictReader((PACK / "build" / "EXPECTED.tsv").open(encoding="utf-8"), delimiter="\t"))
    fails, byte, tol = [], 0, 0
    for e in exp:
        p = out / e["file"]
        got = sha(p) if p.exists() else "missing"
        same = got == e["sha256"]
        if same:
            byte += 1
            print(f"{e['file']}: IDENTICAL BYTES ({got[:16]})")
            continue
        if e["rule"] == "bytes":
            fails.append(e["file"])
            print(f"{e['file']}: DIFFERS ({got[:16]}, expected {e['sha256'][:16]}): FAIL")
        elif e["rule"] == "pixels":
            r = subprocess.run([sys.executable, "-I", str(PACK / "build" / "pixeldiff.py"), str(p), str(PACK / e["reference"])],
                               capture_output=True, text=True)
            print(f"{e['file']}: bytes differ; {r.stdout.strip()}")
            if r.returncode:
                fails.append(e["file"])
            else:
                tol += 1
        else:
            print(f"{e['file']}: bytes differ ({got[:16]}); reported only")
    n = len(exp)
    print(f"reproduce: {'PASS' if not fails else 'FAIL'} ({byte} of {n} files identical to the byte, {tol} within the pixel "
          f"tolerance, {len(fails)} failing{': ' + ', '.join(fails) if fails else ''})")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
