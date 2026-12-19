# Finds each quotation of the two 2024 letters and the Dec. 18, 2026 page again, word for word, in the PDFs themselves (pdftotext, page by page).
# The PDFs are company documents: they are kept outside the entry (record/third_party_pages.tsv lists them), in <outside_dir>/letters_pdf/.
# usage: python3 -B -I build/check_letters_at_pdfs.py <outside_dir> [--write]   writes record/quotes_at_pdfs.tsv with --write; exit 1 when one is not found.
# A planted altered quotation must NOT be found (the ladder's control).
import csv, hashlib, os, subprocess, sys, unicodedata

PDF = {'Q_JUL2024': 'sb1047_letter_20240723__documentcloud_copy.pdf', 'Q_JUL2024B': 'sb1047_letter_20240723__documentcloud_copy.pdf',
       'Q_AUG2024': 'letter_newsom_20240821.pdf', 'Q_DEC2026': 'expanding_safeguards_dec18.rendered.pdf'}


def norm(t):
    t = unicodedata.normalize('NFKC', t)
    for a, b in (('\u2019', "'"), ('\u2018', "'"), ('\u201c', '"'), ('\u201d', '"'), ('\u2013', '-'), ('\u2014', '-'), ('\u00ad', '')):
        t = t.replace(a, b)
    return ' '.join(t.split())


def pages(path):
    n = int([l for l in subprocess.run(['pdfinfo', path], capture_output=True, text=True, check=True).stdout.split('\n') if l.startswith('Pages:')][0].split()[1])
    return [norm(subprocess.run(['pdftotext', '-layout', '-f', str(i), '-l', str(i), path, '-'], capture_output=True, text=True, check=True).stdout) for i in range(1, n + 1)]


def find(rows, outside):
    out = []; cache = {}
    for r in rows:
        if r['id'] not in PDF: continue
        p = os.path.join(outside, 'letters_pdf', PDF[r['id']])
        if p not in cache: cache[p] = pages(p)
        q = norm(r['quote']); hit = [i + 1 for i, t in enumerate(cache[p]) if q in t]
        out.append([r['id'], r['quote'], PDF[r['id']], hashlib.sha256(open(p, 'rb').read()).hexdigest(), ','.join(map(str, hit)) or 'NOT FOUND', len(cache[p])])
    return out


if __name__ == '__main__':
    rows = list(csv.DictReader(open('record/quotes.tsv', encoding='utf-8'), delimiter='\t'))
    res = find(rows, sys.argv[1])
    for x in res: print(x[0], 'page', x[4], 'of', x[5])
    if '--write' in sys.argv:
        with open('record/quotes_at_pdfs.tsv', 'w') as f:
            f.write('# rule: each quotation found word for word by pdftotext in the PDF itself (kept outside the entry: company document), page by page; page = the PDF page\n')
            w = csv.writer(f, delimiter='\t', lineterminator='\n'); w.writerow(['id', 'quote', 'pdf_file', 'pdf_sha256', 'pdf_page', 'pdf_pages']); w.writerows(res)
    sys.exit(1 if not res or any(x[4] == 'NOT FOUND' for x in res) else 0)
