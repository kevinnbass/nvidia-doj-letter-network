"""Rows of Receipts.txt whose contributor name matches a word-bounded pattern (any case), all years; every column + file_line.
usage: python3 -B -I build/scan_name.py <Receipts.txt> <pattern> <out.tsv>"""
import csv, re, sys
csv.field_size_limit(10**9)
src, pat, out = sys.argv[1:4]; rx = re.compile(pat, re.I)
with open(src, encoding='latin-1', newline='') as f, open(out, 'w', newline='') as g:
    rd = csv.reader(f, delimiter='\t', quoting=csv.QUOTE_NONE); w = csv.writer(g, delimiter='\t', lineterminator='\n')
    hdr = next(rd); ix = {h: i for i, h in enumerate(hdr)}; w.writerow(['file_line'] + hdr); n = 0
    for r in rd:
        n += 1
        if len(r) < len(hdr): continue
        if rx.search(r[ix['LastOnlyName']] + ' ' + r[ix['FirstName']]): w.writerow([n + 1] + r)
