#!/usr/bin/env python3
"""search_raise.py: does any saved Anthropic document dated before Dec. 19, 2025 name New York's RAISE Act?
  python3 -I -B tools/search_raise.py --copies <folder of the A2 saved copies> > tables/search_raise_before_signing.tsv
Searches each saved copy's text (HTML: tags stripped; PDF: pdftotext) for: RAISE (capitals, a whole word), New York, S6953,
S. 6953, A6453, A. 6453, Bores. Controls: the same search over two documents dated later (the policy page, read as saved
2026-11-26, and the 2026 Public Benefit Report) must find RAISE; a planted term (RAISE Act of Quokka) must find nothing."""
import argparse, hashlib, html, os, re, subprocess, sys
TERMS = [('RAISE', r'\bRAISE\b'), ('New York', r'New York'), ('S6953', r'S\.? ?6953'), ('A6453', r'A\.? ?6453'), ('Bores', r'\bBores\b')]
PLANTED = ('RAISE Act of Quokka', r'RAISE Act of Quokka')
BEFORE = [('charting_20230613', '2023-06-13'), ('testimony_20230725', '2023-07-25'), ('sia_letter_20240723', '2024-07-23'),
          ('letter_newsom_20240821', '2024-08-21'), ('targeted_regulation_20241031', '2024-10-31'), ('transparency_20250707', '2025-07-07'),
          ('action_plan_20250723', '2025-07-23'), ('endorsing_sb53_20250908', '2025-09-08'), ('statement_20251021', '2025-10-21')]
CONTROLS = [('policy_page_undated', 'undated (saved 2026-11-26)'), ('public_benefit_report_2026', '2026')]


def text(folder):
    for f in ('body.html', 'body.pdf', 'body.txt'):
        p = os.path.join(folder, f)
        if os.path.exists(p):
            if f.endswith('.pdf'):
                t = subprocess.run(['pdftotext', p, '-'], capture_output=True, text=True, check=True).stdout
            else:
                t = open(p, encoding='utf-8', errors='replace').read()
                if f.endswith('.html'):
                    t = html.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'(?is)<(script|style)\b.*?</\1>', ' ', t)))
            return f, hashlib.sha256(open(p, 'rb').read()).hexdigest(), re.sub(r'\s+', ' ', t)
    raise SystemExit('no saved copy in ' + folder)


ap = argparse.ArgumentParser(); ap.add_argument('--copies', required=True); a = ap.parse_args()
print('document\tdate\trole\tfile\tsha256\t' + '\t'.join(n for n, _ in TERMS) + '\tplanted')
bad = 0
for doc, date in BEFORE + CONTROLS:
    role = 'searched (dated before Dec. 19, 2025)' if (doc, date) in BEFORE else 'control (dated later)'
    f, h, t = text(os.path.join(a.copies, doc))
    hits = [len(re.findall(rx, t)) for _, rx in TERMS]
    pl = len(re.findall(PLANTED[1], t))
    print(f'{doc}\t{date}\t{role}\t{f}\t{h}\t' + '\t'.join(map(str, hits)) + f'\t{pl}')
    if role.startswith('control') and hits[0] == 0:
        bad += 1
    bad += pl > 0
sys.exit(1 if bad else 0)
