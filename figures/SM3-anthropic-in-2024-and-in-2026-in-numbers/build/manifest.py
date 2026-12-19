import hashlib, os
out = []
for r, _, fs in os.walk('.'):
    for f in fs:
        p = os.path.relpath(os.path.join(r, f), '.')
        if p == 'MANIFEST.sha256' or '__pycache__' in p: continue
        out.append(f"{hashlib.sha256(open(p, 'rb').read()).hexdigest()}  {p}")
open('MANIFEST.sha256', 'w').write('\n'.join(sorted(out, key=lambda x: x[66:])) + '\n'); print(len(out), 'files')
