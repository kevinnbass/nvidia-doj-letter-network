"""One pass over the State Board of Elections' bulk Receipts file.
usage: python3 -B -I build/scan.py <Receipts.txt> <outdir>
Writes:
  anthropic_rows_raw.tsv   every row, ALL years, whose contributor name (LastOnlyName + FirstName) or Employer
                           holds the word ANTHROPIC (word-bounded, any case); every column as printed + file_line;
                           rows with the word only in ANOTHER column are written with match_in=other_column (outside the rule)
  company_rows_raw.tsv     rows from 2025-01-01 on matching the other companies' rules (same two columns)
  year_counts.tsv          rows and dollars per year for Anthropic and for each control company, all years
  cmte_rows_raw.tsv        every row from 2025-01-01 on of the committees named in CMTE (the senator who filed the AI text)
"""
import csv, re, sys, collections
csv.field_size_limit(10**9)
src, out = sys.argv[1], sys.argv[2]
RULES = [
 ('Anthropic', re.compile(r'\banthropic\b', re.I)),
 ('OpenAI', re.compile(r'\bopen ?ai\b', re.I)),
 ('Google', re.compile(r'\b(google|alphabet|deepmind)\b', re.I)),
 ('Microsoft', re.compile(r'\bmicrosoft\b', re.I)),
 ('Meta', re.compile(r'^\s*meta(\s+platforms)?(,?\s+inc\.?)?\s*$|\bfacebook\b', re.I)),
 ('Amazon', re.compile(r'\bamazon\b', re.I)),
 ('Nvidia', re.compile(r'\bnvidia\b', re.I)),
 ('xAI', re.compile(r'\bx\.?ai\b', re.I)),
]
CMTE = {'34639', '40822'}  # Mary for Illinois; Mary for 10th Central Committee (Committees.txt)
PRE = re.compile(r'anthropic|open ?ai|google|alphabet|deepmind|microsoft|meta|facebook|amazon|nvidia|x\.?ai', re.I)
yc = collections.defaultdict(lambda: [0, 0.0])
fa = open(f'{out}/anthropic_rows_raw.tsv', 'w', newline=''); wa = csv.writer(fa, delimiter='\t', lineterminator='\n')
fc = open(f'{out}/company_rows_raw.tsv', 'w', newline=''); wc = csv.writer(fc, delimiter='\t', lineterminator='\n')
fm = open(f'{out}/cmte_rows_raw.tsv', 'w', newline=''); wm = csv.writer(fm, delimiter='\t', lineterminator='\n')
n = 0; short = 0
with open(src, encoding='latin-1', newline='') as f:
    rd = csv.reader(f, delimiter='\t', quoting=csv.QUOTE_NONE)
    hdr = next(rd); ix = {h: i for i, h in enumerate(hdr)}
    wa.writerow(['file_line', 'match_in'] + hdr); wc.writerow(['company', 'file_line', 'match_in'] + hdr); wm.writerow(['file_line'] + hdr)
    iC = ix['CommitteeID']
    iN, iF, iE, iD, iA = ix['LastOnlyName'], ix['FirstName'], ix['Employer'], ix['RcvDate'], ix['Amount']
    for r in rd:
        n += 1
        if len(r) < len(hdr): short += 1; continue
        if r[iC] in CMTE and r[iD][:10] >= '2025-01-01': wm.writerow([n + 1] + r)
        name = (r[iN] + ' ' + r[iF]).strip(); emp = r[iE].strip()
        if not PRE.search('\t'.join(r)): continue
        y = r[iD][:4]
        try: a = float(r[iA])
        except ValueError: a = 0.0
        if not (RULES[0][1].search(name) or RULES[0][1].search(emp)) and any(RULES[0][1].search(x) for x in r):
            wa.writerow([n + 1, 'other_column'] + r)
        for co, rx in RULES:
            mn = bool(rx.search(r[iN]) or rx.search(name)) if co != 'Meta' else bool(rx.search(r[iN]))
            me = bool(rx.search(emp))
            if not (mn or me): continue
            where = 'name' if mn else 'employer'
            yc[(co, where, y)][0] += 1; yc[(co, where, y)][1] += a
            line = n + 1
            if co == 'Anthropic': wa.writerow([line, where] + r)
            elif r[iD][:10] >= '2025-01-01': wc.writerow([co, line, where] + r)
with open(f'{out}/year_counts.tsv', 'w') as g:
    g.write('company\tmatch_in\tyear\trows\tdollars\n')
    for k in sorted(yc): g.write('\t'.join(k) + f'\t{yc[k][0]}\t{yc[k][1]:.2f}\n')
fa.close(); fc.close(); fm.close()
print('rows_read', n, 'short_rows', short)
