#!/usr/bin/env python3
"""recount.py : the count of this round, made twice.
Route A: from T5's measures_by_report.tsv (one row per measure per quarterly report) joined by T5's bill_groups.tsv.
Route B: from the filings' rows as read from the Senate lobbying API JSON (pages/lda_filings_rows.tsv), with a regex of this round's own,
  for the NUMBERED measures (H.R., S., S.Amdt., Regulations.gov ID, E.O., P.L.); it must find every numbered measure of route A
  on the same reports, and nothing route A lacks (each difference printed).
In this entry: run from the entry's folder as python3 -I -B record/second_route_recount.py . . ; it reads data/input/ and pages/lda_filings_rows.tsv and writes work/ (not part of the entry)."""
import csv, json, re, sys, os, glob, collections
T5, R = sys.argv[1], sys.argv[2]
csv.field_size_limit(10**9)
def tsv(p, skip_comment=True):
    with open(p, encoding='utf-8', newline='') as f:
        lines = [l for l in f if not (skip_comment and l.startswith('#'))]
    return list(csv.DictReader(lines, delimiter='\t', quoting=csv.QUOTE_NONE))
QORD = {'first_quarter': 1, 'second_quarter': 2, 'third_quarter': 3, 'fourth_quarter': 4}
QUARTERS = [f'{y} Q{q}' for y in range(2023, 2027) for q in range(1, 5) if not (y == 2026 and q == 4)]
mbr = tsv(os.path.join(T5, 'data', 'input', 'measures_by_report.tsv'))
groups = tsv(os.path.join(T5, 'data', 'input', 'bill_groups.tsv'))
filings = tsv(os.path.join(T5, 'data', 'input', 'filings.tsv'))
# member -> group
m2g = {}
for g in groups:
    for m in [x.strip() for x in g['members'].split(';')]:
        m2g[m] = g['bill_group']
measures = sorted({r['measure'] for r in mbr})
unjoined = [m for m in measures if m not in m2g]
reports = {r['filing_uuid'] for r in filings if r['type'] not in ('RR', 'RA')}
reports_with_measure = {r['filing_uuid'] for r in mbr}
gq = collections.defaultdict(set); gregs = collections.defaultdict(set); grep_ = collections.defaultdict(set)
for r in mbr:
    g = m2g.get(r['measure'], '??' + r['measure'])
    q = f"{r['year']} Q{QORD[r['period']]}"
    gq[g].add(q); gregs[g].add(r['registrant']); grep_[g].add(r['filing_uuid'])
out = os.path.join(R, 'work'); os.makedirs(out, exist_ok=True)
with open(os.path.join(out, 'recount_groups.tsv'), 'w', encoding='utf-8') as f:
    f.write('bill_group\toriginal_topic\tposition_scope\tquarters_named\tfirst_quarter\tn_quarters\tn_reports\tregistrants\n')
    for g in groups:
        n = g['bill_group']; qs = sorted(gq[n], key=QUARTERS.index)
        f.write('\t'.join([n, g['b2_kind'], g['printed_position_classes'], ';'.join(qs), qs[0] if qs else '', str(len(qs)), str(len(grep_[n])), ';'.join(sorted(gregs[n]))]) + '\n')
types = collections.Counter(r['type'] for r in filings)
print('A filings', len(filings), 'types', dict(types))
print('A quarterly reports (not RR/RA)', len(reports), 'of which name a measure', len(reports_with_measure))
print('A measures', len(measures), 'groups', len(groups), 'groups named on a report', len([g for g in groups if gq[g['bill_group']]]), 'unjoined', unjoined)
pos = [g for g in groups if g['printed_position_classes'] != 'no match in the sources read']
print('A groups with a position', len(pos), [g['bill_group'] for g in pos])
qall = sorted({q for s in gq.values() for q in s}, key=QUARTERS.index)
print('A quarters with a named measure', qall[0], 'to', qall[-1], len(qall))
# ---- route B: raw API JSON, own regex, numbered measures only
NUM = re.compile(r'\b(?:H\.\s*R\.\s*(\d{1,5})|S\.\s*Amdt\.\s*(\d{1,5})|S\.\s*(\d{1,5})(?!\d)|BIS-(\d{4}-\d{4})|(?:E\.\s*O\.|Executive Order)\s*(\d{5})|P\.\s*L\.\s*(\d{2,3}-\d{1,3}))')
def norm(mt):
    a, b, c, d, e, f = mt
    if a: return 'H.R.' + a
    if b: return 'S.Amdt.' + b
    if c: return 'S.' + c
    if d: return 'BIS-' + d
    if e: return 'E.O.' + e
    return 'P.L.' + f
b_rep = collections.defaultdict(set); seen_uuid = set()
def unesc(s): return re.sub(r'\\(.)', lambda m: {'t': '\t', 'n': '\n', 'r': '\r', '\\': '\\'}[m.group(1)], s)
for r in tsv(os.path.join(T5, 'pages', 'lda_filings_rows.tsv')):   # the filings' rows as read from the saved API JSON (no money fields)
    seen_uuid.add(r['filing_uuid'])
    if r['type'] in ('RR', 'RA'): continue
    for mt in NUM.findall(unesc(r['issue_line_whole'])):
        b_rep[norm(mt)].add(r['filing_uuid'])
# route A numbered measures, normalised the same way
a_rep = collections.defaultdict(set)
for r in mbr:
    for mt in NUM.findall(r['measure']):
        a_rep[norm(mt)].add(r['filing_uuid'])
onlyA = sorted(set(a_rep) - set(b_rep)); onlyB = sorted(set(b_rep) - set(a_rep))
diff_reports = [k for k in set(a_rep) & set(b_rep) if a_rep[k] != b_rep[k]]
print('B filing rows from saved JSON, distinct filings', len(seen_uuid), 'numbered measures B', len(b_rep), 'A', len(a_rep))
print('B only in A', onlyA); print('B only in B', onlyB); print('B report-set differences', sorted(diff_reports))
with open(os.path.join(out, 'recount_routeB_numbered.tsv'), 'w', encoding='utf-8') as f:
    f.write('measure\treports_route_A\treports_route_B\tequal\n')
    for k in sorted(set(a_rep) | set(b_rep)):
        f.write(f"{k}\t{len(a_rep.get(k, ()))}\t{len(b_rep.get(k, ()))}\t{'yes' if a_rep.get(k) == b_rep.get(k) else 'NO'}\n")
# planted control: a made-up bill number is not found by route B
print('B control H.R.99999 found:', 'H.R.99999' in b_rep)
