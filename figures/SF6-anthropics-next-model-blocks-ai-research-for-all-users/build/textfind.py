#!/usr/bin/env python3
"""Find a quoted sentence again in its saved original, by script.
A quotation may hold ' ... ' (words left out): each part must be found, in order, in the same sentence region.
HTML: scripts and styles removed, tags to spaces, entities decoded. PDF: pdftotext's text layer (no OCR), words
broken by a hyphen at a line end joined. Both: curly quotes made straight, whitespace runs made one space.
  python3 -I textfind.py <saved file> "<quotation>"    exit 0 found, 1 not found"""
import html as H, re, subprocess, sys


def norm(s):
    s = s.replace('\u2019', "'").replace('\u2018', "'").replace('\u201c', '"').replace('\u201d', '"')
    s = s.replace('\u00a0', ' ').replace('\u200b', '').replace('\u2011', '-')
    return re.sub(r'\s+', ' ', s).strip()


def page_text(path):
    if path.lower().endswith('.pdf'):
        t = subprocess.run(['pdftotext', '-raw', path, '-'], capture_output=True, text=True, check=True).stdout
        if '--bill' in sys.argv or 'BILLS-' in path:   # a printed bill: its margin line number ends each raw line
            t = re.sub(r'(?m)\s\d{1,2}$', '', t)
        t = re.sub(r'(\w)-\n(\w)', r'\1\2', t)
        return norm(t)
    raw = open(path, encoding='utf-8', errors='replace').read()
    raw = re.sub(r'(?is)<(script|style)\b.*?</\1>', ' ', raw)
    raw = re.sub(r'(?s)<[^>]+>', ' ', raw)
    return norm(H.unescape(raw))


def found(path, quote, window=1200):
    t = page_text(path)
    parts = [norm(p) for p in quote.split(' ... ')]
    start = 0
    while True:
        i = t.find(parts[0], start)
        if i < 0:
            return False
        pos, ok = i + len(parts[0]), True
        for p in parts[1:]:
            j = t.find(p, pos)
            if j < 0 or j - pos > window:
                ok = False
                break
            pos = j + len(p)
        if ok:
            return True
        start = i + 1


if __name__ == '__main__':
    r = found(sys.argv[1], sys.argv[2])
    print('FOUND' if r else 'NOT FOUND')
    sys.exit(0 if r else 1)
