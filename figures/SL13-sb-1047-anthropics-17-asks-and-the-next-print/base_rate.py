#!/usr/bin/env python3
"""base_rate.py: how much of the whole bill changed between two prints (the base rate beside the 17 asks).
Rule (fixed before the count, task FIX Q2 ruling 2): the BILL of each print (element caml:Bill of the Legislature's XML; the
Legislative Counsel's Digest left out), struck text (<?xm-deletion_mark data="..."?>) left out, every other tag dropped, curly marks
straightened, spaces joined; each paragraph (<p> element) cut into sentences after ". ", "? " or "! " followed by a capital letter or
an opening parenthesis; a SENTENCE is one over 40 characters; each distinct sentence counted once. A sentence of print A "stands
word for word" in print B when it is found, character for character, inside B's bill text (the paragraphs joined by one space).
Pairs: July 3 against Aug. 19, 2024 (the measure); controls: Aug. 19 against Aug. 22, 2024 (two prints close together) and a
print against itself (must be all); a planted sentence that stands in no print (must be found 0 times).
  python3 -I -B base_rate.py .            prints the table
  python3 -I -B base_rate.py . --write    writes base_rate.tsv"""
import html, os, re, sys
E = sys.argv[1]
F = {'2024-07-03': 'PRINT__2024-07-03__Amended_Assembly__version_91.xml', '2024-08-19': 'PRINT__2024-08-19__Amended_Assembly__version_90.xml',
     '2024-08-22': 'PRINT__2024-08-22__Amended_Assembly__version_89.xml', '2024-09-03': 'PRINT__2024-09-03__Enrolled__version_88.xml'}
PLANTED = 'A developer of a covered model shall paint the Frontier Model Division bright green before January 1, 2027.'


def norm(s):
    s = s.replace('\u2019', "'").replace('\u2018', "'").replace('\u201c', '"').replace('\u201d', '"').replace('\u00a0', ' ')
    return re.sub(r'\s+', ' ', s).strip()


def bill_paragraphs(d):
    x = open(os.path.join(E, 'pages', 'california', F[d]), encoding='utf-8').read()
    x = re.sub(r'<\?xm-deletion_mark data="[^"]*"\?>', '', x)
    x = re.sub(r'<\?xm-[^?]*\?>', '', x)
    bill = re.search(r'<caml:Bill[ >].*?</caml:Bill>', x, re.S).group(0)
    out = []
    for p in re.findall(r'<(?:xhtml:)?p[ >].*?</(?:xhtml:)?p>', bill, re.S):
        t = norm(html.unescape(re.sub(r'<[^>]+>', '', p)))
        if t:
            out.append(t)
    return out


def sentences(paras):
    seen, out = set(), []
    for p in paras:
        for s in re.split(r'(?<=[.?!])\s+(?=[A-Z(])', p):
            s = s.strip()
            if len(s) > 40 and s not in seen:
                seen.add(s)
                out.append(s)
    return out


def pair(a, b, extra=None):
    sa = sentences(bill_paragraphs(a)) + ([extra] if extra else [])
    tb = ' '.join(bill_paragraphs(b))
    return len(sa), sum(1 for s in sa if s in tb)


rows = []
for a, b, what in [('2024-07-03', '2024-08-19', 'MEASURE: the print before the letter against the next print'),
                   ('2024-08-19', '2024-08-22', 'CONTROL: two prints three days apart'),
                   ('2024-07-03', '2024-07-03', 'CONTROL: a print against itself (must be all)'),
                   ('2024-08-19', '2024-08-19', 'CONTROL: a print against itself (must be all)')]:
    n, k = pair(a, b)
    rows.append([a, b, what, n, k, f'{100 * k / n:.0f}%'])
tb = ' '.join(bill_paragraphs('2024-07-03'))
rows.append(['planted', '2024-07-03', 'CONTROL: a made-up sentence (must be found 0 times)', 1, int(PLANTED in tb), '0%' if PLANTED not in tb else '100%'])
hdr = ['print_a', 'print_b', 'what', 'sentences_over_40_characters_in_a', 'found_word_for_word_in_b', 'share']
out = '\t'.join(hdr) + '\n' + ''.join('\t'.join(str(v) for v in r) + '\n' for r in rows)
if '--write' in sys.argv:
    open(os.path.join(E, 'base_rate.tsv'), 'w', encoding='utf-8').write(out)
sys.stdout.write(out)
