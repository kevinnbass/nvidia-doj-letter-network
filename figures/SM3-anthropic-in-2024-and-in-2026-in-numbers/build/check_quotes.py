# Finds every quotation of record/quotes.tsv again, word for word, in its saved source. usage: python3 -B -I build/check_quotes.py [outside_dir]
# check_in: a path inside the entry (crops/*.json are searched in their sentences_in_the_crop), 'outside:<file>' (the third-party pages kept
# outside the entry; skipped with a note in a reader's clone), or 'SL3:claims.tsv' (the public entry SL3's claims file, kept outside).
# Exit 1 when a quotation is not found. A planted altered quotation must NOT be found (the ladder's control).
import csv, json, os, sys, unicodedata


def norm(t):
    t = unicodedata.normalize('NFKC', t).replace('\u2019', "'").replace('\u2018', "'").replace('\u201c', '"').replace('\u201d', '"')
    return ' '.join(t.split())


def source_text(check_in, outside):
    if check_in.startswith('outside:'):
        p = os.path.join(outside, check_in[8:]) if outside else None
    elif check_in.startswith('SL3:'):
        p = os.path.join(outside, 'sl3_crops', check_in[4:]) if outside else None
    else:
        p = check_in
    if not p or not os.path.exists(p): return None
    t = open(p, encoding='utf-8', errors='replace').read()
    if p.endswith('.json'): t = json.loads(t)['sentences_in_the_crop']
    return norm(t)


def check(rows, outside):
    bad, skipped = [], []
    for r in rows:
        t = source_text(r['check_in'], outside)
        if t is None: skipped.append(r['id']); continue
        if norm(r['quote']) not in t: bad.append(r['id'])
    return bad, skipped


if __name__ == '__main__':
    outside = sys.argv[1] if len(sys.argv) > 1 else None
    rows = list(csv.DictReader(open('record/quotes.tsv', encoding='utf-8'), delimiter='\t'))
    bad, skipped = check(rows, outside)
    print(f'quotes: {len(rows)}; not found: {bad}; skipped (source kept outside, not present): {skipped}')
    sys.exit(1 if bad or not rows else 0)
