#!/usr/bin/env python3
"""Measures how far a rebuilt figure is from a reference picture.

  python3 -I build/pixeldiff.py <rebuilt.png> <reference> [--mode png|x]
  --mode png (default): the reference is the PNG as posted (figures/<map>/figure.png). The two must have the same size.
  --mode x: the reference is the JPEG X serves (figures/<map>/as_served_by_x.jpg); the rebuilt PNG is resized to the
            JPEG's size (Lanczos) before measuring.
Prints three measures and the verdict against the tolerance below:
  mad      mean absolute difference per channel, 0-255
  changed  share of pixels whose largest channel difference is more than 48
  corr64   correlation of the two pictures in grey at 64 x 64 (1.000 = the same picture)
Tolerance (set from this repository's own calibration, see REPRODUCE.md; never raised to make a build pass):
  png: same size, and mad <= 3.0, changed <= 0.04, corr64 >= 0.9995
  x:   mad <= 4.0, changed <= 0.02, corr64 >= 0.9995
Calibration (build/PIXEL_CALIBRATION.txt): the same figure drawn with a different font configuration on the author's
machine scored corr64 0.9999 (both maps); X's JPEG of the posted PNG 0.99998; the posted PNG with one block of 1/64 of
its area painted over 0.9986 (signers) and 0.9939 (wide), which must fail and does.
Exit 0 within tolerance, 1 outside it.
"""
import argparse
import sys

import numpy as np
from PIL import Image

TOL = {"png": dict(mad=3.0, changed=0.04, corr64=0.9995), "x": dict(mad=4.0, changed=0.02, corr64=0.9995)}


def measure(a, b):
    A = np.asarray(a, dtype=np.int16)
    B = np.asarray(b, dtype=np.int16)
    d = np.abs(A - B)
    mad = float(d.mean())
    changed = float((d.max(axis=2) > 48).mean())
    ga = np.asarray(a.convert("L").resize((64, 64), Image.BILINEAR), dtype=np.float64).ravel()
    gb = np.asarray(b.convert("L").resize((64, 64), Image.BILINEAR), dtype=np.float64).ravel()
    corr = float(np.corrcoef(ga, gb)[0, 1])
    return mad, changed, corr


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rebuilt")
    ap.add_argument("reference")
    ap.add_argument("--mode", choices=("png", "x"), default="png")
    a = ap.parse_args()
    r = Image.open(a.rebuilt).convert("RGB")
    f = Image.open(a.reference).convert("RGB")
    if a.mode == "png" and r.size != f.size:
        print(f"pixeldiff: OUTSIDE tolerance (size {r.size[0]} x {r.size[1]} against {f.size[0]} x {f.size[1]})")
        sys.exit(1)
    if a.mode == "x":
        r = r.resize(f.size, Image.LANCZOS)
    mad, changed, corr = measure(r, f)
    t = TOL[a.mode]
    ok = mad <= t["mad"] and changed <= t["changed"] and corr >= t["corr64"]
    same = a.mode == "png" and mad == 0
    print(f"pixeldiff ({a.mode}): mad {mad:.3f}; changed {changed:.5f}; corr64 {corr:.5f}; "
          + ("IDENTICAL PIXELS" if same else ("WITHIN tolerance" if ok else "OUTSIDE tolerance")))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
