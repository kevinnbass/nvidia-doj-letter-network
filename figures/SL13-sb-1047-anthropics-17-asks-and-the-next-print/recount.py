#!/usr/bin/env python3
"""second_count.py: the SECOND count of entry SL13, written from RULE.md alone (it does not import or read tools/make_tables.py).
Route: xml.etree.ElementTree parses each print; the parser drops XML processing instructions, so the struck text that the
Legislature's file holds inside <?xm-deletion_mark data="..."?> is left out without a pattern. Text is joined from itertext(),
curly marks straightened, spaces joined.
For each marker it counts the whole print and the bill (element caml:Bill); for each ask it counts the aimed words (RULE.md's
words, taken from the entry's table column aimed_words) in the bill of the July 3 and Aug. 19, 2024 prints and says differs / the
same in substance. Prints one TSV to stdout.
THE BASE RATE (base_rate.py's written rule, counted here by the ElementTree route): each <p> element of the bill, its text joined
from itertext() without spaces, cut into sentences after ". ", "? " or "! " before a capital letter or "("; a sentence is one over 40
characters, each distinct one once; found when it stands inside the other print's bill paragraphs joined by one space. Rows
"base <a> <b>".
  python3 -I -B recount.py ."""
import csv, os, re, sys
import xml.etree.ElementTree as ET

E = sys.argv[1]
CAML = '{http://lc.ca.gov/legalservices/schemas/caml.1#}'
FILES = {'2024-07-03': 'PRINT__2024-07-03__Amended_Assembly__version_91.xml', '2024-08-19': 'PRINT__2024-08-19__Amended_Assembly__version_90.xml',
         '2024-08-22': 'PRINT__2024-08-22__Amended_Assembly__version_89.xml', '2024-09-03': 'PRINT__2024-09-03__Enrolled__version_88.xml'}


def clean(s):
    s = s.replace('\u2019', "'").replace('\u2018', "'").replace('\u201c', '"').replace('\u201d', '"').replace('\u00a0', ' ')
    return re.sub(r'\s+', ' ', s)


def texts(path):
    root = ET.parse(path).getroot()
    bill = [el for el in root.iter() if el.tag.endswith('}Bill') or el.tag == 'Bill']
    whole = clean(' '.join(root.itertext()))
    # the bill joined paragraph by paragraph (one space between elements' texts, none inside a run)
    b = clean(' '.join(bill[0].itertext())) if bill else ''
    return whole, b


T = {d: texts(os.path.join(E, 'pages', 'california', f)) for d, f in FILES.items()}
out = ['unit\tterm\t' + '\t'.join(f'{c}_{d}' for c in ('whole', 'bill') for d in FILES) + '\tplace']
for m in ['Frontier Model Division', 'price schedule', 'perjury', 'within 72 hours', 'computing cluster', 'covered model', 'Frontier Model Divisionx']:
    out.append('marker\t' + m + '\t' + '\t'.join(str(T[d][k].count(m)) for k in (0, 1) for d in FILES) + '\t')
with open(os.path.join(E, 'asks_at_the_next_print.tsv'), encoding='utf-8', newline='') as f:
    rows = list(csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE))
for r in rows:
    a = r['aimed_words']
    j, g = T['2024-07-03'][1].count(a), T['2024-08-19'][1].count(a)
    out.append(f'ask {r["ask_id"]}\t{a}\t' + '\t'.join(str(T[d][k].count(a)) for k in (0, 1) for d in FILES) + '\t' + ('differs' if j != g else 'the same in substance'))


def paras(d):
    root = ET.parse(os.path.join(E, 'pages', 'california', FILES[d])).getroot()
    bill = [el for el in root.iter() if el.tag.endswith('}Bill')][0]
    ps = [clean(''.join(el.itertext())).strip() for el in bill.iter() if el.tag.endswith('}p')]
    return [x for x in ps if x]


def base(a, b):
    seen = []
    for p in paras(a):
        for x in re.split(r'(?<=[.?!])\s+(?=[A-Z(])', p):
            x = x.strip()
            if len(x) > 40 and x not in seen:
                seen.append(x)
    tb = ' '.join(paras(b))
    return len(seen), sum(1 for x in seen if x in tb)


for a, b in [('2024-07-03', '2024-08-19'), ('2024-08-19', '2024-08-22'), ('2024-07-03', '2024-07-03'), ('2024-08-19', '2024-08-19')]:
    n, k = base(a, b)
    out.append(f'base {a} {b}\tsentences over 40 characters\t{n}\t{k}')
print('\n'.join(out))
