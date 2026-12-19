"""Writes MANIFEST.sha256: sha256 of every file of the entry but itself, sorted by path.  usage: python3 -B -I build/manifest.py <entry_dir>"""
import hashlib, os, sys
E = sys.argv[1]; out = []
for r, ds, fs in os.walk(E):
    ds[:] = [d for d in ds if d != '__pycache__']
    for f in fs:
        p = os.path.relpath(os.path.join(r, f), E)
        if p != 'MANIFEST.sha256': out.append((p, hashlib.sha256(open(os.path.join(r, f), 'rb').read()).hexdigest()))
open(os.path.join(E, 'MANIFEST.sha256'), 'w').write(''.join(f'{h}  {p}\n' for p, h in sorted(out)))
print(len(out), 'files')
