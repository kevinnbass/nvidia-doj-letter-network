"""Writes MANIFEST.sha256 (every file of the entry but itself). usage: python3 -B -I build/manifest.py <entry_dir>"""
import glob, hashlib, os, sys
E = sys.argv[1]
fs = sorted(os.path.relpath(f, E) for f in glob.glob(os.path.join(E, '**', '*'), recursive=True) if os.path.isfile(f) and not f.endswith('MANIFEST.sha256'))
with open(os.path.join(E, 'MANIFEST.sha256'), 'w') as o:
    for f in fs: o.write(hashlib.sha256(open(os.path.join(E, f), 'rb').read()).hexdigest() + '  ' + f + '\n')
print(len(fs), 'files')
