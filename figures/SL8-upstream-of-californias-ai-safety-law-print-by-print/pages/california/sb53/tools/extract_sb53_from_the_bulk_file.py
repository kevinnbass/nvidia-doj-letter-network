#!/usr/bin/env python3
"""extract_sb53_from_the_bulk_file.py ZIP OUTDIR [BILL_ID]
Copies out of the California Legislature's official bulk file (pubinfo_2025.zip) every print of one bill (the XML members
BILL_VERSION_TBL names), every analysis (the members BILL_ANALYSIS_TBL names), and the bill's rows of the history, authors and
bill tables, each UNMODIFIED, and writes SOURCE.tsv (file, sha256, bytes, member, what, date, the table's own row).
Reads the zip only; writes only under OUTDIR. Exact match on the bill id (202520260SB53 is not 202520260SB530)."""
import hashlib, io, os, re, sys, zipfile
zpath, out = sys.argv[1], sys.argv[2]
BILL = sys.argv[3] if len(sys.argv) > 3 else '202520260SB53'
os.makedirs(out, exist_ok=True)
z = zipfile.ZipFile(zpath)
names = set(z.namelist())
def rows(member):
    with z.open(member) as f:
        for line in io.TextIOWrapper(f, encoding='utf-8', errors='replace', newline='\n'):
            yield line.rstrip('\n')
def cells(line):
    return [c[1:-1] if len(c) >= 2 and c[0] == '`' and c[-1] == '`' else c for c in line.split('\t')]
def slug(s):
    return re.sub(r'[^A-Za-z0-9]+', '_', s).strip('_')
def kind_of(b):
    if b[:4] == b'%PDF': return 'pdf'
    if b[:2] == b'PK': return 'docx'
    if b[:5] == b'{\\rtf': return 'rtf'
    h = b[:300].lstrip().lower()
    if h.startswith(b'<?xml') or h.startswith(b'<caml') : return 'xml'
    if b'<html' in h or h.startswith(b'<!doctype') or h.startswith(b'<'): return 'html'
    return 'txt'
src = []
def put(member, fname, what, date, row):
    if member not in names:
        src.append((fname, 'MEMBER NOT IN THE ARCHIVE', '', member, what, date, row)); return
    b = z.read(member)
    if not os.path.splitext(fname)[1]:
        fname += '.' + kind_of(b)
    p = os.path.join(out, fname)
    if os.path.exists(p) and open(p, 'rb').read() != b:
        raise SystemExit('refusing to overwrite a different file: ' + p)
    if not os.path.exists(p):
        open(p, 'wb').write(b)
    src.append((fname, hashlib.sha256(b).hexdigest(), str(len(b)), member, what, date, row))
# prints
vers = [c for c in map(cells, rows('BILL_VERSION_TBL.dat')) if len(c) > 14 and c[1] == BILL]
vers.sort(key=lambda c: (c[3], -int(c[2]) if c[2].isdigit() else 0))
for c in vers:
    date = c[3][:10]
    put(c[14], f'PRINT__{date}__{slug(c[4])}__version_{c[2]}.xml', 'print: ' + c[4], date, '\t'.join(c))
# analyses
ana = [c for c in map(cells, rows('BILL_ANALYSIS_TBL.dat')) if len(c) > 10 and c[1] == BILL]
ana.sort(key=lambda c: c[7])
for c in ana:
    date = c[8][:10] if c[8] not in ('NULL', '') else c[7][:10]
    put(c[10], f'ANALYSIS__{date}__{slug(c[5])}__id_{c[0]}', 'analysis: ' + c[5] + ' (house ' + c[2] + ', type ' + c[3] + ')', date, '\t'.join(c))
# table rows, as the tables print them
def dump(member, fname, test):
    lines = [l for l in rows(member) if test(cells(l))]
    b = ('\n'.join(lines) + '\n').encode('utf-8')
    open(os.path.join(out, fname), 'wb').write(b)
    src.append((fname, hashlib.sha256(b).hexdigest(), str(len(b)), member + ' (the rows of this bill, unmodified lines)', 'table rows', '', str(len(lines)) + ' rows'))
dump('BILL_HISTORY_TBL.dat', 'HISTORY_ROWS.dat', lambda c: len(c) > 1 and c[0] == BILL)
vids = {c[0] for c in vers}
dump('BILL_VERSION_AUTHORS_TBL.dat', 'AUTHORS_ROWS.dat', lambda c: len(c) > 1 and c[0] in vids)
dump('BILL_TBL.dat', 'BILL_ROW.dat', lambda c: len(c) > 1 and c[0] == BILL)
dump('BILL_VERSION_TBL.dat', 'VERSION_ROWS.dat', lambda c: len(c) > 1 and c[1] == BILL)
dump('BILL_ANALYSIS_TBL.dat', 'ANALYSIS_ROWS.dat', lambda c: len(c) > 1 and c[1] == BILL)
with open(os.path.join(out, 'SOURCE.tsv'), 'w', encoding='utf-8') as f:
    f.write('file\tsha256\tbytes\tmember\twhat\tdate\ttable_row\n')
    for r in src:
        f.write('\t'.join(x.replace('\t', ' | ') if i == 6 else x for i, x in enumerate(r)) + '\n')
print('prints', len(vers), 'analyses', len(ana), 'files', len(src))
