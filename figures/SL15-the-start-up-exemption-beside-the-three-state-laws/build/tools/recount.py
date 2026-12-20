#!/usr/bin/env python3
"""Route 2 of the count (another method, from the written rule alone): pair the two readers' rows by the SET of words
(Jaccard of lower-case word sets >= 0.80, OR at least 95% of the shorter row's words (over 10 words) inside the longer row: a reader cut one printed sentence's list into pieces, and the unit is a sentence with its list; best pair first, each row used once, same law), then count per law the rows both
class as EVERY covered developer and as ONLY over the revenue line. Usage: recount.py X1.tsv X2.tsv OUT.tsv"""
import csv, re, sys
M = {'CA_SB53_2025_chaptered': 'CA', 'NY_S8828_ch96_2026': 'NY', 'IL_PA_104-0538': 'IL'}
def c(s):
    s = s.upper()
    return 'EVERY' if s.startswith('EVERY') else 'ONLY_LARGE' if s.startswith('ONLY') else 'OTHER'
def ws(s):
    return set(re.findall(r'[a-z0-9]+', s.lower().replace('\u2019', "'")))
a = [(M[r['law']], c(r['class']), ws(r['sentence_whole'])) for r in csv.DictReader(open(sys.argv[1], encoding='utf-8'), delimiter='\t') if r['law'] in M]
b = [(r['law'], c(r['class']), ws(r['sentence_whole'])) for r in csv.DictReader(open(sys.argv[2], encoding='utf-8'), delimiter='\t')]
def score(x, y):
    j = len(x & y) / len(x | y)
    sh = min(x, y, key=len)
    cov = len(x & y) / len(sh) if len(sh) > 10 else 0
    return max(j, 0.80 if cov >= 0.95 else 0)
cand = sorted(((score(x[2], y[2]), i, j) for i, x in enumerate(a) for j, y in enumerate(b) if x[0] == y[0]), reverse=True)
ua, ub, pairs = set(), set(), []
for s, i, j in cand:
    if s < 0.80: break
    if i in ua or j in ub: continue
    ua.add(i); ub.add(j); pairs.append((a[i], b[j]))
w = csv.writer(open(sys.argv[3], 'w', encoding='utf-8', newline=''), delimiter='\t', lineterminator='\n')
w.writerow(['law', 'both_every_covered_developer', 'both_only_over_the_revenue_line', 'pairs'])
for law in ('CA', 'NY', 'IL'):
    P = [p for p in pairs if p[0][0] == law]
    w.writerow([law, sum(p[0][1] == p[1][1] == 'EVERY' for p in P), sum(p[0][1] == p[1][1] == 'ONLY_LARGE' for p in P), len(P)])
