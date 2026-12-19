"""Outside the entry: look up each slip organisation in the shared grants table (Open Philanthropy / Coefficient Giving grants
whose focus area is Navigating Transformative AI or Potential Risks from Advanced AI, or whose purpose names AI safety).
usage: python3 -B -I build/field_lookup.py <funders_grants.tsv> <out.tsv>"""
import csv, re, sys
csv.field_size_limit(10**9)
PAT = {'Future of Life Institute': r'^future of life institute', 'Redwood Research': r'^redwood research', 'Center for Humane Technology': r'^center for humane technology',
       'Secure AI Project': r'^secure ai project', 'Encode AI': r'^encode( ai| justice)?\b', 'Transparency Coalition': r'^transparency coalition',
       'AI Verification & Evaluation Research Institute': r'^ai verification', 'DemystifyAI': r'^demystify', 'Techne AI': r'^techne',
       'Design It For Us': r'^design it for us', 'Moms Against Media Addiction': r'^moms against media', 'Illinois National Organization for Women': r'national organization for women'}
AREA = re.compile(r'focus[-_]area=(Navigating Transformative AI|Potential Risks from Advanced (Artificial Intelligence|AI))')
PURP = re.compile(r'\bAI safety\b', re.I); FUNDER = re.compile(r'coefficient giving|open philanthropy', re.I)
R = list(csv.DictReader(open(sys.argv[1], encoding='utf-8'), delimiter='\t', quoting=csv.QUOTE_NONE))
with open(sys.argv[2], 'w') as g:
    g.write('body\tmet\trows_meeting_rule\tfirst_row\trow_key\tsrc_table\tsrc_row\n')
    for b, p in PAT.items():
        h = [r for r in R if FUNDER.search(r['funder']) and re.search(p, r['recipient'].strip().lower()) and (AREA.search(r['note']) or PURP.search(r['purpose']))]
        h.sort(key=lambda r: r['date'])
        if h:
            r = h[0]; a = AREA.search(r['note'])
            row = f"{r['funder']} to {r['recipient']}, {r['date']}, {r['amount_usd']} dollars, " + (f"focus area {a.group(1)}" if a else 'purpose names AI safety')
            g.write(f"{b}\tyes\t{len(h)}\t{row}\t{r['row_key']}\t{r['src_table']}\t{r['src_row']}\n")
        else:
            g.write(f"{b}\tno\t0\t\t\t\t\n")
