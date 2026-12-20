#!/usr/bin/env python3
"""Section B: in each print of California's SB 53, every sentence that puts a duty on a developer, with the defined
term that is its subject, sorted under the revenue line (a class defined without the revenue line) or over it only.
Usage: python3 -I -B build/tools/duties_by_print.py PACK_DIR OUT.tsv OUT_SENTENCES.tsv (PACK_DIR holds pages/california/...)
The print's law text = every caml:LawSectionVersion's text, deletion marks dropped (<?xm-deletion_mark data=...?>),
insertion marks kept. Unit (round 1's): a sentence with its list counted once (split at '. ' followed by a capital or
'(' that starts a new subdivision). A duty sentence: holds 'shall' (or 'shall not'), and the subject before the first
'shall' names a developer class. The subject is the last developer term before 'shall'."""
import csv, html, re, sys, os

PRINTS = [('pages/california/sb53_prints_2025/PRINT__2025-07-17__Amended_Assembly__version_94.xml', '2025-07-17'),
          ('pages/california/sb53_prints_2025/PRINT__2025-09-02__Amended_Assembly__version_93.xml', '2025-09-02'),
          ('pages/california/sb53_prints_2025/PRINT__2025-09-05__Amended_Assembly__version_92.xml', '2025-09-05'),
          ('pages/california/CA-SB53-2025-CHP.xml', '2025-09-29 (chaptered)')]
TERMS = ['large frontier developer', 'frontier developer', 'large developer', 'developer']


def law_text(xml):
    xml = re.sub(r'<\?xm-deletion_mark data="[^"]*"\?>', '', xml)
    xml = re.sub(r'<\?[^?]*\?>', '', xml)
    parts = re.findall(r'<caml:LawSectionVersion[^>]*>(.*?)</caml:LawSectionVersion>', xml, re.S)
    out = []
    for p in parts:
        paras = re.findall(r'<p[^>]*>(.*?)</p>', p, re.S)
        for q in paras:
            s = html.unescape(re.sub(r'<[^>]+>', ' ', q))
            s = re.sub(r'\s+', ' ', s).strip().replace('\u2019', "'").replace('\u201c', '"').replace('\u201d', '"')
            if s:
                out.append(s)
    return out


def sentences(paras):
    """Round 1's unit: a sentence with its list counted once. A paragraph that follows one ending in ':' (and each
    paragraph after it until a paragraph ends in '.' at the list's level) joins that sentence."""
    units, open_list = [], False
    for p in paras:
        if open_list and units:
            units[-1] += ' ' + p
        else:
            units.append(p)
        if p.rstrip().endswith(':'):
            open_list = True
        elif p.rstrip().endswith('.') and not re.search(r'(;|; and|; or)$', p.rstrip()):
            # a list closes at the item that ends with a full stop
            open_list = False
    out = []
    for u in units:
        for s in re.split(r'(?<=\.)\s+(?=[A-Z])', u):
            out.append(s.strip())
    return out


def is_duty(s):
    """A 'shall' that puts a duty: not 'shall be deemed', 'shall not be construed', 'shall be known', 'shall apply'."""
    rest = re.sub(r'\bshall (not )?be (deemed|construed|known|liable)\b|\bshall (not )?apply\b|\bshall be provided\b|\bshall be subject\b|\bshall become\b', '', s)
    return bool(re.search(r'\bshall\b', rest))


def subject(s):
    m = re.search(r'\bshall\b', s)
    if not m:
        return None
    head = s[:m.start()].lower()
    last = head.rsplit(',', 1)[-1]
    if not any(t in last for t in TERMS) and re.search(r'\b(auditor|attorney general|office|agency)\b', last):
        return None
    best, pos = None, -1
    for t in TERMS:
        for mm in re.finditer(r"\b%s(s|'s)?\b" % t, head):
            if mm.start() > pos or (mm.start() == pos and len(t) > len(best)):
                # prefer the longest term at the latest position
                if mm.start() >= pos:
                    best, pos = t, mm.start()
    if best is None:
        return None
    # take the longest term ending at the found position
    for t in TERMS:
        i = head.rfind(t)
        if i >= 0 and i + len(t) >= pos + len(best) and i <= pos:
            best = t; break
    return best


def defs(paras):
    """Each defined developer class with its definition whole: the paragraph that opens it and every paragraph after it
    until the next defined term opens (a paragraph with a letter and a quoted term) or the section ends."""
    d, cur = {}, None
    for p in paras:
        m = re.match(r'\(([a-z]{1,2})\)\s*(?:\(\d\)\s*)?"([^"]+)" means (.*)', p)
        if m:
            cur = m.group(2) if m.group(2) in ('Large frontier developer', 'Frontier developer', 'Large developer', 'Developer') and m.group(2) not in d else None
            if cur:
                d[cur] = m.group(3)
            continue
        if re.match(r'\([a-z]{1,2}\)\s*(\(\d\)\s*)?"', p) or re.match(r'\d{4,5}\.\d', p) or re.match(r'\([a-z]\)\s+[A-Z][a-z]+ (shall|may)', p):
            cur = None
        if cur:
            d[cur] += ' ' + p
    return d


def revenue_line(dd):
    for t in ('Large frontier developer', 'Large developer'):
        v = dd.get(t, '')
        m = re.search(r'annual gross revenues? (?:in excess of|exceeding) ([^($]*\(?\$[\d,]+\)?)', v)
        if m:
            return m.group(1).strip()
    return 'none'


def main(src, out, out_s):
    rows, srows = [], []
    for fn, date in PRINTS:
        paras = law_text(open(os.path.join(src, fn), encoding='utf-8').read())
        dd = defs(paras)
        under = {t for t, v in dd.items() if 'revenue' not in v.lower() and 'large developer' not in t.lower()}
        n_under = n_over = 0
        for s in sentences(paras):
            if 'Section 1107' in s and False:
                pass
            sub = subject(s) if is_duty(s) else None
            if not sub:
                continue
            cls = sub.capitalize()
            if cls not in dd:
                kind = 'subject not a defined class in this print'
            elif cls in under:
                kind = 'under the revenue line'; n_under += 1
            else:
                kind = 'over the revenue line only'; n_over += 1
            srows.append([date, sub, kind, s])
        rows.append([fn, date, ' | '.join('%s: %s' % (k, v) for k, v in sorted(dd.items())), revenue_line(dd), n_under, n_over])
    w = csv.writer(open(out, 'w', encoding='utf-8', newline=''), delimiter='\t', lineterminator='\n')
    w.writerow(['print', 'date', 'defined classes with their thresholds quoted', 'revenue line as printed', 'duty sentences on a developer under the revenue line: n', 'on those over it only: n'])
    w.writerows(rows)
    w = csv.writer(open(out_s, 'w', encoding='utf-8', newline=''), delimiter='\t', lineterminator='\n')
    w.writerow(['print date', 'subject term', 'class', 'sentence'])
    w.writerows(srows)
    for r in rows:
        print(r[1], 'revenue line', r[3], '| under', r[4], '| over', r[5])


if __name__ == '__main__':
    main(*sys.argv[1:4])
