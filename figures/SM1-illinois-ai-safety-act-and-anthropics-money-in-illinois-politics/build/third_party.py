"""Third-party pages: not in this repository. record/third_party_pages.tsv names each by address and sha256 with the sentence used.
usage: python3 -B -I build/third_party.py <entry_dir> [<folder holding the saved pages>]
If the folder of saved pages stands beside the entry (sources_kept_outside_the_entry/pages/ next to the entry or its parent), each file's
sha256 is checked against the row and each sentence is found again in the file by script. Without it (a reader's clone) only the rows are
checked: an address, a sha256 of 64 hex characters and a sentence. Exit 0 when the check passes."""
import csv, hashlib, html, os, re, subprocess, sys
RECORD = os.path.join('record', 'third_party_pages.tsv')
NOTE = "not in this repository: the page is its owner's; fetch it from the address and compare the sha256, or find the sentence on the live page"


def rows(E):
    return list(csv.DictReader(open(os.path.join(E, RECORD), encoding='utf-8'), delimiter='\t', quoting=csv.QUOTE_NONE))


def find_outside(E, explicit=None):
    if explicit: return explicit if os.path.isdir(explicit) else None
    E = os.path.abspath(E)
    for up in (os.path.dirname(E), os.path.dirname(os.path.dirname(E))):
        p = os.path.join(up, 'sources_kept_outside_the_entry', 'pages')
        if os.path.isdir(p): return p
    return None


norm = lambda s: ' '.join(s.replace('\u200b', ' ').split())


def text_of(p):
    if p.endswith('.pdf'):
        return norm(subprocess.run(['pdftotext', '-layout', p, '-'], capture_output=True, text=True).stdout)
    t = re.sub(r'(?s)<(script|style)[^>]*>.*?</\1>', ' ', open(p, encoding='utf-8', errors='replace').read())
    return norm(html.unescape(re.sub(r'<[^>]+>', ' ', t)).replace('\u2019', "'"))


def check(R, outside):
    """returns (ok, line)"""
    bad = []
    if outside:
        for r in R:
            p = os.path.join(outside, r['saved_as'])
            if not os.path.exists(p): bad.append(r['saved_as'] + ': file absent'); continue
            if hashlib.sha256(open(p, 'rb').read()).hexdigest() != r['sha256']: bad.append(r['saved_as'] + ': sha256 differs')
            if norm(r['sentence_used']) not in text_of(p): bad.append(r['saved_as'] + ': sentence not found')
        return not bad, f"third-party pages present beside the entry: {len(R)} files, sha256 and sentence checked {bad}"
    for r in R:
        if not r['address'].startswith('http') or not re.fullmatch(r'[0-9a-f]{64}', r['sha256']) or not r['sentence_used'].strip(): bad.append(r['saved_as'])
    return not bad and bool(R), f"third-party pages not present: hash and address only ({len(R)} rows) {bad}"


if __name__ == '__main__':
    E = sys.argv[1]; ok, line = check(rows(E), find_outside(E, sys.argv[2] if len(sys.argv) > 2 else None))
    print(line); sys.exit(0 if ok else 1)
