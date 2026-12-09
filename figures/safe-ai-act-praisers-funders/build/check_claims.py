"""Tests claims.tsv: every sentence stands word for word as its element's text in record/elements.tsv (or the rebuilt one), and every fact it
names (a key of record.json's "values") appears in the sentence as record.json gives it, as a whole token ("4" is not found in "2014"). A sentence whose fact is changed in record.json, or
whose words differ from the drawn string, fails.
Usage: python3 -I -B build/check_claims.py [--record <record.json>] [--claims <claims.tsv>]   (elements.tsv is read beside record.json)
Last line 'check_claims: PASS (...)' or FAIL; exit 0 only on PASS. Reads only."""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def tsv(p):
    lines = Path(p).read_text(encoding='utf-8').rstrip('\n').split('\n')
    h = lines[0].split('\t')
    return [dict(zip(h, ln.split('\t'))) for ln in lines[1:] if ln.strip()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--record', default=str(ROOT / 'record' / 'record.json'))
    ap.add_argument('--claims', default=str(ROOT / 'claims.tsv'))
    a = ap.parse_args()
    rec = json.loads(Path(a.record).read_text())
    E = {e['element']: e['text'] for e in tsv(Path(a.record).parent / 'elements.tsv')}
    F = []
    claims = tsv(a.claims)
    for c in claims:
        if E.get(c['element']) != c['sentence']:
            F.append(f'{c["claim_id"]}: the drawn {c["element"]} differs from the sentence')
        for k in c['facts'].split(';'):
            val = str(rec['values'][k])
            if not re.search(r'(?<![0-9A-Za-z])' + re.escape(val) + r'(?![0-9A-Za-z])', c['sentence']):
                F.append(f'{c["claim_id"]}: fact {k} = {val!r} not in the sentence')
    for f in F:
        print('FAULT', f)
    if F:
        print(f'check_claims: FAIL ({len(F)} faults)')
        sys.exit(1)
    print(f'check_claims: PASS ({len(claims)} claims; every fact found as record.json gives it)')


if __name__ == '__main__':
    main()
