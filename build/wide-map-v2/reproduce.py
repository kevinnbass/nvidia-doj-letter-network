#!/usr/bin/env python3
"""Rebuilds the record, the figure's two images and their element tables from this entry's own files, runs the checker, and
compares every output with the files held here (build/EXPECTED.tsv).

Run (from the entry's root, after REPRODUCE.md step 2 has saved the third-party pages under sources/fetched/):
  python3 -I -B build/reproduce.py --out <folder outside the entry> [--browser chrome|chromium]
Steps, each a script of build/ run with this Python:
  1 make_record.py  --out <out>/record                   record.tsv, counts.json, amounts_equal.txt, refind_out.txt
  2 headline.py     --rec <out>/record --out <out>/record    headline.json
  3 build.py        --rec <out>/record --out <out>/figure --mode main   figure.png, figure_1600.png (image 1 as placed), elements.tsv
  4 build.py        --rec <out>/record --out <out>/figure --mode de     figure_de.png (image 2 as placed), elements_de.tsv
  5 check.py        --rec <out>/record --fig <out>/figure --out <out>/check   check_out.txt (13 rules on both images, 21 planted faults)
Then every output named in build/EXPECTED.tsv is compared with the file held here: rule 'bytes' must be identical; rule
'pixels' must be identical or within build/pixeldiff.py's tolerance. Last line: 'reproduce: PASS (...)' or 'reproduce: FAIL (...)'.
"""
import argparse
import csv
import hashlib
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from layout import FIG, REC  # noqa: E402


def held(name):
    return REC / name[len("record/"):] if name.startswith("record/") else FIG / name


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--browser", default="chrome", choices=("chrome", "chromium"))
    a = ap.parse_args()
    out = Path(a.out).resolve()
    if out == FIG or FIG in out.parents:
        sys.exit("reproduce.py: --out must be outside the entry")
    R, F, C = out / "record", out / "figure", out / "check"
    py = [sys.executable, "-I", "-B"]
    steps = [("make_record.py", ["--out", str(R)]), ("headline.py", ["--rec", str(R), "--out", str(R)]),
             ("build.py", ["--rec", str(R), "--out", str(F), "--mode", "main", "--browser", a.browser]),
             ("build.py", ["--rec", str(R), "--out", str(F), "--mode", "de", "--browser", a.browser]),
             ("check.py", ["--rec", str(R), "--fig", str(F), "--out", str(C)])]
    for script, args in steps:
        r = subprocess.run(py + [str(HERE / script)] + args, capture_output=True, text=True)
        last = (r.stdout.strip().splitlines() or [""])[-1]
        label = f"{script} --mode {args[args.index('--mode') + 1]}" if "--mode" in args else script
        print(f"{label}: exit {r.returncode}; {last[:160]}")
        if r.returncode != 0:
            print(r.stdout[-2000:], r.stderr[-2000:])
            print(f"reproduce: FAIL ({script} exited {r.returncode})")
            sys.exit(1)
    with (HERE / "EXPECTED.tsv").open(encoding="utf-8", newline="") as fh:
        exp = list(csv.DictReader(fh, delimiter="\t"))
    same = near = bad = 0
    for e in exp:
        o, h = out / e["output"], held(e["held_as"])
        if not o.exists():
            print(f"{e['output']}: MISSING"); bad += 1; continue
        so = sha(o)
        if so == e["sha256"] == sha(h):
            same += 1; continue
        if e["rule"] == "pixels":
            r = subprocess.run(py + [str(HERE / "pixeldiff.py"), str(o), str(h)], capture_output=True, text=True)
            print(f"{e['output']}: bytes differ; {r.stdout.strip()}")
            if r.returncode == 0:
                near += 1; continue
        else:
            print(f"{e['output']}: bytes differ from {e['held_as']} ({so[:16]} vs {e['sha256'][:16]})")
        bad += 1
    verdict = "PASS" if bad == 0 else "FAIL"
    print(f"reproduce: {verdict} ({same} of {len(exp)} identical to the byte, {near} within the pixel tolerance, {bad} failing)")
    sys.exit(0 if bad == 0 else 1)


if __name__ == "__main__":
    main()
