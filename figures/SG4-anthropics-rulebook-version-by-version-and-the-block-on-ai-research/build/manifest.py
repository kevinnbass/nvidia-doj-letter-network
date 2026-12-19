"""Writes MANIFEST.sha256: every file of the entry with its sha256. usage: python3 -B -I build/manifest.py <entry_dir>"""
import hashlib, os, sys
E = os.path.abspath(sys.argv[1])
files = sorted(os.path.relpath(os.path.join(r, f), E) for r, _, fs in os.walk(E) for f in fs if f != 'MANIFEST.sha256' and '__pycache__' not in r)
with open(os.path.join(E, 'MANIFEST.sha256'), 'w') as m:
    for f in files: m.write(hashlib.sha256(open(os.path.join(E, f), 'rb').read()).hexdigest() + '  ' + f + '\n')
print(len(files), 'files')
