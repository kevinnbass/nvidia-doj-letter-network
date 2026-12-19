#!/usr/bin/env python3
"""check_card.py: checks the entry's claims, counts and cards against its saved pages.
  python3 -I -B check_card.py                      government documents (whole in pages/) and the cards
  python3 -I -B check_card.py --sources <folder>   also the company documents, from saved copies kept outside the entry
  python3 -I -B check_card.py --planted [--sources <folder>]   plants five faults and must catch all five
Company documents (Anthropic's letters and pages, Dario Amodei's essays) are not in this entry: their addresses, dates and
sha256 are in record/company_documents.tsv. Without --sources their quotations are reported "not checked here: fetch the
address and compare the sha256". Needs Python 3 and poppler-utils (pdftotext) for the letters."""
import argparse, csv, datetime, hashlib, html, os, re, subprocess, sys, zipfile

H = os.path.dirname(os.path.abspath(__file__))


def tsv(p):
    with open(os.path.join(H, p), encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE, escapechar='\\'))


def alnum(s):
    return re.sub(r'[^a-z0-9]', '', s.lower())


def text_of(path):
    if path.endswith('.pdf'):
        return subprocess.run(['pdftotext', path, '-'], capture_output=True, text=True, check=True).stdout.split('\f')
    s = open(path, encoding='utf-8', errors='replace').read() if not path.endswith('.docx') else \
        re.sub(r'</w:p>', '\n', zipfile.ZipFile(path).read('word/document.xml').decode('utf-8'))
    if path.endswith('.xml'):
        s = re.sub(r'(?s)<\?.*?\?>', ' ', s)   # the amended prints' struck-out text (deletion marks) is not text the print holds
    s = re.sub(r'(?s)<(script|style)[^>]*>.*?</\1>', ' ', s)
    return [html.unescape(re.sub(r'<[^>]+>', ' ' if not path.endswith('.docx') else '', s))]


def check(sources=None, planted=False):
    errs, notes = [], []
    claims = tsv('claims.tsv')
    docs = {d['address']: d for d in tsv('record/company_documents.tsv')}
    if planted:
        claims = [dict(c) for c in claims]
        g = {c['claim']: c for c in claims}
        g['G03']['quoted_passage'] = g['G03']['quoted_passage'].replace('narrow', 'widen')          # fault 1: a changed quotation
        g['G01']['sha256'] = '0' * 64                                                               # fault 2: a wrong sha256
    cache, company_checked, company_skipped = {}, 0, 0
    for c in claims:
        if c['page'] in docs:
            if not sources:
                company_skipped += 1
                continue
            p = os.path.join(sources, docs[c['page']]['kept_outside_the_entry_as'])
        else:
            p = os.path.join(H, c['page'])
        if not os.path.exists(p):
            errs.append(f"{c['claim']}: saved copy missing ({c['page']})"); continue
        if hashlib.sha256(open(p, 'rb').read()).hexdigest() != c['sha256']:
            errs.append(f"{c['claim']}: sha256 differs from the saved copy"); continue
        if p not in cache:
            cache[p] = [alnum(t) for t in text_of(p)]
        pages = cache[p]
        hay = pages[int(c['pdf_page']) - 1] if c['pdf_page'] else ''.join(pages)
        if alnum(c['quoted_passage']) not in hay:
            errs.append(f"{c['claim']}: quotation not found on its page")
        elif c['page'] in docs:
            company_checked += 1
    # every quotation drawn on a card is held in claims.tsv
    held = ' '.join(alnum(c['quoted_passage']) for c in tsv('claims.tsv'))
    lay = tsv('layout.tsv')
    card_text = ' '.join(r['text'] for r in lay if r['kind'] == 'text')
    if planted:
        card_text += ' "Anthropic asked for a federal AI agency in 2024."'                         # fault 3: a quotation not held
    joined = re.sub(r'\s+', ' ', card_text)
    titles = ' '.join(alnum(d['title']) for d in docs.values())
    for q in re.findall(r'"([^"]{8,})"', joined):
        for part in re.split(r'(?<=[.?!])\s+', q):   # a quotation of two sentences: each sentence is held
            if len(part) >= 8 and alnum(part) not in held and alnum(part) not in titles:
                errs.append('card quotation not held in claims.tsv: ' + part[:60])
    # counts: the month counts and the agency counts, recomputed here
    cnt = {r['what']: r for r in tsv('counts.tsv')}
    if planted:
        cnt = {k: dict(v) for k, v in cnt.items()}
        cnt['whole calendar months from August 2024 (the August letter) to June 2026 (the essay, which prints no day)']['count'] = '21'  # fault 4
    m = (2026 - 2024) * 12 + (6 - 8)
    if str(m) != cnt['whole calendar months from August 2024 (the August letter) to June 2026 (the essay, which prints no day)']['count']:
        errs.append('month count differs from the dates')
    d = (datetime.date(2026, 12, 18) - datetime.date(2024, 8, 21)).days
    if str(d) != cnt['days from Aug. 21, 2024 to Dec. 18, 2026']['count']:
        errs.append('day count differs from the dates')
    prints = [('July 3, 2024', 'CA-SB1047-2024-AMD-0703.xml'), ('Aug. 19, 2024', 'CA-SB1047-2024-AMD-0819.xml'),
              ('Aug. 22, 2024', 'CA-SB1047-2024-AMD-0822.xml'), ('enrolled', 'CA-SB1047-2024-ENR.xml')]
    for label, f in prints:
        n = len(re.findall(r'Frontier\s+Model\s+Division', ''.join(text_of(os.path.join(H, 'pages', 'california', f)))))
        key = f'"Frontier Model Division" in the {label} print'
        if key not in cnt or str(n) != cnt[key]['count']:
            errs.append(f'Frontier Model Division count differs: {label}')
    # the July letter's asks: 17 rows of asks (and 3 framework points) in july_letter_asks.tsv
    asks = tsv('july_letter_asks.tsv')
    if planted:
        asks = asks[:-4]                                                                            # fault 5: a lost ask
    n_asks = sum(1 for a in asks if not a['group'].startswith('framework'))
    if str(n_asks) != cnt['asks in the July letter, the two two-part bullets split']['count']:
        errs.append(f'asks table holds {n_asks} asks, counts.tsv says {cnt["asks in the July letter, the two two-part bullets split"]["count"]}')
    return errs, company_checked, company_skipped


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--sources')
    ap.add_argument('--planted', action='store_true')
    a = ap.parse_args()
    if a.planted:
        errs, _, _ = check(a.sources, planted=True)
        kinds = ['G03: quotation not found', 'G01: sha256 differs', 'card quotation not held', 'month count differs', 'asks table holds']
        caught = sum(any(k in e for e in errs) for k in kinds)
        print(f'planted faults caught: {caught} of 5')
        print('caught: 5 of 5' if caught == 5 else 'MISSED a planted fault')
        sys.exit(0 if caught == 5 else 1)
    errs, done, skipped = check(a.sources)
    for e in errs:
        print('FAIL', e)
    if a.sources:
        print(f'company quotations: {done} checked against the saved copies')
    else:
        print(f'company quotations: {skipped} not checked here: fetch the address and compare the sha256 (record/company_documents.tsv)')
    print('check_card:', 'PASS' if not errs else f'FAIL ({len(errs)})')
    sys.exit(1 if errs else 0)


if __name__ == '__main__':
    main()
