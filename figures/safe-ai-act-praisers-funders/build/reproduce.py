"""Rebuilds the record and the picture from this entry's own files and compares every output with the file held here, byte for byte.
Steps: build/make_record.py (record.json, elements.tsv), build/build.py --render (figure.png, figure.html, layout.tsv, geometry.tsv),
build/check.py and build/check_claims.py on what was rebuilt. Last line: 'reproduce: PASS (...)' or 'reproduce: FAIL (...)'.
Usage (from the entry's root): python3 -I -B build/reproduce.py --out <a new folder outside the entry> [--chrome <path>]
Writes only inside --out; removes nothing."""
import argparse
import hashlib
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
HELD = {'record.json': ROOT / 'record' / 'record.json', 'elements.tsv': ROOT / 'record' / 'elements.tsv', 'figure.png': ROOT / 'figure.png',
        'figure.html': ROOT / 'figure.html', 'layout.tsv': ROOT / 'layout.tsv', 'geometry.tsv': ROOT / 'geometry.tsv'}


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--chrome', default='/usr/bin/google-chrome')
    a = ap.parse_args()
    out = Path(a.out).resolve()
    if out == ROOT or ROOT in out.parents:
        sys.exit('reproduce.py: --out must be outside the entry')
    if out.exists() and any(out.iterdir()):
        sys.exit('reproduce.py: --out must be new or empty')
    py = [sys.executable, '-I', '-B']
    steps = [['make_record.py', '--out', str(out / 'record')],
             ['build.py', '--rec', str(out / 'record'), '--out', str(out / 'figure'), '--render', '--chrome', a.chrome],
             ['check.py', '--fig', str(out / 'figure')],
             ['check_claims.py', '--record', str(out / 'record' / 'record.json')]]
    for st in steps:
        r = subprocess.run(py + [str(HERE / st[0])] + st[1:], capture_output=True, text=True)
        last = (r.stdout.strip().splitlines() or [''])[-1]
        print(f'{st[0]}: exit {r.returncode}; {last[:160]}')
        if r.returncode != 0:
            print(r.stdout[-1500:], r.stderr[-1500:])
            print(f'reproduce: FAIL ({st[0]} exited {r.returncode})')
            sys.exit(1)
    made = {'record.json': out / 'record' / 'record.json', 'elements.tsv': out / 'record' / 'elements.tsv'}
    made.update({n: out / 'figure' / n for n in ('figure.png', 'figure.html', 'layout.tsv', 'geometry.tsv')})
    diff = [n for n in HELD if sha(HELD[n]) != sha(made[n])]
    for n in HELD:
        print(f'{n}: {"same bytes" if n not in diff else "DIFFERENT"} ({sha(made[n])[:16]})')
    if diff:
        print(f'reproduce: FAIL ({len(diff)} of {len(HELD)} outputs differ: {", ".join(diff)})')
        sys.exit(1)
    print(f'reproduce: PASS ({len(HELD)} of {len(HELD)} outputs byte-identical; picture {sha(made["figure.png"])})')


if __name__ == '__main__':
    main()
