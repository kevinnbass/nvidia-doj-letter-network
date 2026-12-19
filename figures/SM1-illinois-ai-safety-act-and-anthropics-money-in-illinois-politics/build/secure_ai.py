"""Secure AI Project rows (contributor name, word-bounded) of Receipts.txt, joined to their filed documents, under the duplicate rule of make_gifts.py.
usage: python3 -B -I build/secure_ai.py <secure_ai_rows_raw.tsv from build/scan_name.py> <FiledDocs.txt> <tables_dir>
NOT part of the gift count of tables/gifts.tsv. Writes tables/secure_ai_project_in_kind.tsv and tables/secure_ai_project_totals.tsv"""
import csv, sys, os, collections
csv.field_size_limit(10**9)
src, FD, out = sys.argv[1:4]
R = list(csv.DictReader(open(src, encoding='latin-1'), delimiter='\t', quoting=csv.QUOTE_NONE))
need = {r['FiledDocID'] for r in R}; fd = {}
for d in csv.DictReader(open(FD, encoding='latin-1', newline=''), delimiter='\t', quoting=csv.QUOTE_NONE):
    if d['ID'] in need: fd[d['ID']] = d
key = lambda r: (r['CommitteeID'], r['RcvDate'][:10], r['Amount'], r['Description'].strip())
g = collections.Counter(key(r) for r in R)
H = ['ID', 'file_line', 'CommitteeID', 'RcvDate', 'Amount', 'LastOnlyName', 'D2Part', 'Description', 'FiledDocID', 'doc_DocName', 'doc_Amend', 'doc_period', 'Archived', 'equal_rows_on_record']
with open(os.path.join(out, 'secure_ai_project_in_kind.tsv'), 'w') as f:
    f.write('# Receipts.txt rows whose contributor name holds "Secure AI Project" (word-bounded, any case), all years, with the filed document; equal_rows_on_record = how many rows share committee, date, amount and description. No pair is proven one gift by the rule of tables/duplicates.tsv (no A-1 row, no amended report); NOT part of tables/gifts.tsv\n' + '\t'.join(H) + '\n')
    for r in R:
        d = fd[r['FiledDocID']]
        f.write('\t'.join([r['ID'], r['file_line'], r['CommitteeID'], r['RcvDate'][:10], r['Amount'], r['LastOnlyName'].strip(), r['D2Part'], r['Description'].strip(), r['FiledDocID'], d['DocName'].strip(), d['Amend'], d['RptPdBegDate'][:10] + ' to ' + d['RptPdEndDate'][:10], r['Archived'], str(g[key(r)])]) + '\n')
t = collections.defaultdict(lambda: [0, 0.0, 0, 0.0, '9999', '0000'])
for r in R:
    v = t[r['CommitteeID']]; v[0] += 1; v[1] += float(r['Amount']); v[4] = min(v[4], r['RcvDate'][:10]); v[5] = max(v[5], r['RcvDate'][:10])
seen = set()
for r in R:
    if key(r) in seen: continue
    seen.add(key(r)); t[r['CommitteeID']][2] += 1; t[r['CommitteeID']][3] += float(r['Amount'])
with open(os.path.join(out, 'secure_ai_project_totals.tsv'), 'w') as f:
    f.write('# per committee: every row counted (no duplicate proven), and, beside it, the count if each set of equal rows were one item (not proven)\ncommittee_id\trows\tdollars\trows_if_equal_rows_were_one\tdollars_if_equal_rows_were_one\tfirst_date\tlast_date\tdoc\n')
    for c, v in sorted(t.items()):
        f.write(f"{c}\t{v[0]}\t{v[1]:.2f}\t{v[2]}\t{v[3]:.2f}\t{v[4]}\t{v[5]}\t{', '.join(sorted({fd[r['FiledDocID']]['DocName'].strip() for r in R if r['CommitteeID'] == c}))}\n")
print(open(os.path.join(out, 'secure_ai_project_totals.tsv')).read())
