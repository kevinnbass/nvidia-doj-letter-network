"""Runs the steps of REPRODUCE.md into a new folder beside this one and compares what they make with this folder's files:
record.tsv, elements.tsv, quotes.tsv and figure.html (no browser needed), and with --render also figure.png (rendered in a Chrome
browser through Playwright for Python, as build/build.py --render does).

Usage: python3 -I -B build/reproduce.py --out <name of a new folder next to this one> [--render [--chrome <path>]]
Writes only into that new folder (it refuses one that exists) and removes nothing; prints a last line PASS or FAIL.
"""
import argparse
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
F = HERE.parent
COPIED = ('record', 'build', 'sources.tsv', 'claims.tsv', 'LIMITS.md')
MADE = ('record.tsv', 'elements.tsv', 'quotes.tsv', 'figure.html')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--render', action='store_true')
    ap.add_argument('--chrome')
    a = ap.parse_args()
    N = F.parent / a.out
    if N.exists():
        sys.exit(f'refused: {N.name} exists')
    N.mkdir()
    for c in COPIED:
        if (F / c).is_dir():
            shutil.copytree(F / c, N / c, ignore=shutil.ignore_patterns('__pycache__'))
        else:
            shutil.copy2(F / c, N / c)
    py = [sys.executable, '-I', '-B']
    subprocess.run(py + ['build/make_record.py', '--folder', str(N)], check=True, cwd=N)
    cmd = py + ['build/build.py', '--outdir', str(N)] + (['--render'] if a.render else []) + (['--chrome', a.chrome] if a.chrome else [])
    b = subprocess.run(cmd, cwd=N, capture_output=True, text=True)
    print(b.stdout.strip().split('\n')[-2] if a.render and b.stdout.count('\n') > 1 else b.stdout.strip())
    if b.returncode:
        print('reproduce: FAIL (build exit %d)' % b.returncode)
        sys.exit(1)
    made = MADE + (('figure.png',) if a.render else ())
    bad = [m for m in made if (N / m).read_bytes() != (F / m).read_bytes()]
    print(f'reproduce: {len(made) - len(bad)} of {len(made)} files made again byte for byte' + (f'; differ: {bad}' if bad else ''))
    print('reproduce:', 'PASS' if not bad else 'FAIL')
    sys.exit(0 if not bad else 1)


if __name__ == '__main__':
    main()
