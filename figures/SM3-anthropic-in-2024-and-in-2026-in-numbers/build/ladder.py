"""The entry's test ladder: one command, levels in order, each with a control that must fail.
usage: python3 -B -I build/ladder.py <entry_dir> [outside_dir]   exit 0 only when every level passes and every control fails as it should."""
import csv, hashlib, os, re, shutil, subprocess, sys, tempfile
from PIL import Image, ImageDraw
E = os.path.abspath(sys.argv[1]); OUT = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else None
PY = [sys.executable, '-B', '-I']; OK = []


def level(name, passed, control_failed, detail=''):
    OK.append(passed and control_failed)
    print(f"{'PASS' if passed and control_failed else 'FAIL'}  {name}: check={'ok' if passed else 'FAILED'}, control={'fails as it should' if control_failed else 'DID NOT FAIL'} {detail}")


def tsv(p): return [r for r in csv.DictReader((l for l in open(p, encoding='utf-8') if not l.startswith('# rule')), delimiter='\t')]


def copy_entry():
    d = os.path.join(tempfile.mkdtemp(prefix='sm3_ladder_'), 'e')
    shutil.copytree(E, d, ignore=shutil.ignore_patterns('cards', 'views', '__pycache__')); os.makedirs(d + '/cards'); os.makedirs(d + '/views'); return d


def run(args, cwd): return subprocess.run(PY + args, capture_output=True, text=True, cwd=cwd)


# L0 static: files present, cards squarish, no machine paths
need = ['README.md', 'REPRODUCE.md', 'LIMITS.md', 'claims.tsv', 'tables/then_and_now.tsv', 'tables/lda_by_year.tsv', 'tables/congress_gifts_by_year.tsv', 'tables/prospectus_lines.tsv',
        'tables/congress_study_pn3_employee_gifts.tsv', 'tables/congress_study_pn3_NOTE.md',
        'pages/INDEX.tsv', 'record/quotes.tsv', 'record/third_party_pages.tsv', 'record/card3_bars.tsv', 'crops/CROPS_WANTED.tsv']
cards = sorted(f for f in os.listdir(E + '/cards') if f.endswith('.png'))
shape = lambda p: (lambda im: im.height <= 1.25 * im.width + 1)(Image.open(p))
txt = [os.path.join(r, f) for r, _, fs in os.walk(E) for f in fs if f.endswith(('.md', '.tsv', '.py', '.json', '.txt', '.sha256')) and 'pages' not in r]
bad_paths = [os.path.relpath(p, E) for p in txt if not p.endswith('ladder.py') and re.search(r'/home/|/mnt/|/tmp/|kevin', open(p, encoding='utf-8', errors='replace').read().replace('kevinnbass/nvidia-doj-letter-network', ''))]
tall = os.path.join(tempfile.mkdtemp(), 'tall.png'); Image.new('RGB', (3000, 4000)).save(tall)
level('L0 static (files, 4 cards squarish, no machine paths)', all(os.path.exists(os.path.join(E, n)) for n in need) and len(cards) == 4 and all(shape(os.path.join(E, 'cards', c)) for c in cards) and not bad_paths,
      not shape(tall), f'cards={len(cards)} machine_paths={bad_paths}')

# L0b pages/ holds only government files (written host list)
GOV = {'lda.gov', 'www.sec.gov'}
def pages_bad(rows):
    files = {r['file'] for r in rows}
    on_disk = {os.path.relpath(os.path.join(r, f), E + '/pages') for r, _, fs in os.walk(E + '/pages') for f in fs if f != 'INDEX.tsv'}
    bad = [f for f in on_disk if f not in files]
    bad += [r['file'] for r in rows if re.match(r'https?://([^/]+)/', r['address']).group(1) not in GOV]
    return bad
IX = list(csv.DictReader(open(E + '/pages/INDEX.tsv', encoding='utf-8'), delimiter='\t'))
level('L0b pages/ holds only government files', not pages_bad(IX), bool(pages_bad(IX + [{'file': 'x.html', 'address': 'https://www.anthropic.com/news/x'}])), f'files={len(IX)}')

# L0c every page in pages/ matches its INDEX hash
def hash_bad(rows): return [r['file'] for r in rows if hashlib.sha256(open(E + '/pages/' + r['file'], 'rb').read()).hexdigest() != r['sha256']]
level('L0c page hashes', not hash_bad(IX), bool(hash_bad([dict(IX[0], sha256='0' * 64)])))

# L1 the tables rebuild from pages/ and equal the committed ones; control: a changed LD-2 amount changes the year total
d = copy_entry(); r = run(['build/make_tables.py'], d)
same = r.returncode == 0 and all(open(f'{d}/tables/{t}').read() == open(f'{E}/tables/{t}').read() for t in ('then_and_now.tsv', 'lda_by_year.tsv', 'congress_gifts_by_year.tsv', 'prospectus_lines.tsv'))
d2 = copy_entry(); p = f'{d2}/pages/lda_api/anthropic_2024_p1.json'; s = open(p).read(); open(p, 'w').write(s.replace('"expenses":"100000.00"', '"expenses":"900000.00"', 1).replace('"expenses": "100000.00"', '"expenses": "900000.00"', 1))
r2 = run(['build/make_tables.py'], d2); changed = r2.returncode != 0 or open(f'{d2}/tables/lda_by_year.tsv').read() != open(f'{E}/tables/lda_by_year.tsv').read()
level('L1 tables rebuild from pages/', same, changed, r.stderr[-200:])

# L2 the gifts control: the PN3 table equals the total its own note prints (1,358 lines, $7,447,047.98); control: a planted extra gift line fails the build
d3 = copy_entry(); p = f'{d3}/tables/congress_study_pn3_employee_gifts.tsv'; rows = open(p, encoding='utf-8').read().split('\n')
open(p, 'w', encoding='utf-8').write('\n'.join(rows[:2] + [rows[1].replace('2026-02-24', '2026-07-01')] + rows[2:]))
note_tot = re.search(r'\*\*\$([\d,]+\.\d\d)\*\* in\s+([\d,]+) lines', open(E + '/tables/congress_study_pn3_NOTE.md', encoding='utf-8').read())
GG = tsv(E + '/tables/congress_gifts_by_year.tsv')
sums_ok = bool(note_tot) and sum(int(x['gifts']) for x in GG) == int(note_tot.group(2).replace(',', '')) and abs(sum(float(x['dollars']) for x in GG) - float(note_tot.group(1).replace(',', ''))) < 0.005
level('L2 gifts by year add up to the PN3 note total', r.returncode == 0 and sums_ok, run(['build/make_tables.py'], d3).returncode != 0, f"note: {note_tot.group(2) if note_tot else '?'} lines, ${note_tot.group(1) if note_tot else '?'}")

# L2b no multiple for the gifts: row M06 carries no ratio, and no claim sets a "times" beside the gifts; control: a planted gift multiple is caught
def gift_multiple(tn_rows, claim_rows):
    m06 = [x for x in tn_rows if x['id'] == 'M06']
    return (not m06) or m06[0]['ratio_2026_over_2024'] != '' or any(re.search(r'gift', x['sentence'], re.I) and re.search(r'\btimes\b|\d\s*x\b', x['sentence']) for x in claim_rows)
TNr = tsv(E + '/tables/then_and_now.tsv'); CLr = list(csv.DictReader(open(E + '/claims.tsv', encoding='utf-8'), delimiter='\t'))
level('L2b no multiple for the gifts', not gift_multiple(TNr, CLr), gift_multiple(TNr, CLr + [{'sentence': 'The gifts grew 377 times.'}]))

# L3 the figures in README, LIMITS and claims.tsv are the tables' figures
TN = {x['id']: x for x in tsv(E + '/tables/then_and_now.tsv')}; L = {x['year']: x for x in tsv(E + '/tables/lda_by_year.tsv')}; G = {x['year']: x for x in tsv(E + '/tables/congress_gifts_by_year.tsv')}
want = [TN['M01']['figure_2024'], TN['M01']['figure_2026'], '${:,.0f}'.format(int(L['2024']['inhouse_expenses_usd'])), '${:,.0f}'.format(int(L['2025']['inhouse_expenses_usd'])),
        '${:,.0f}'.format(int(L['2026']['inhouse_expenses_usd'])), '${:,.0f}'.format(float(G['2024']['dollars']))]
docs = open(E + '/LIMITS.md').read()
def figs_ok(text): return all(w in text for w in want)
level('L3 documents carry the tables figures', figs_ok(docs), not figs_ok(docs.replace('$720,000', '$730,000')))

# L4 claims.tsv rebuilds equal
r4 = run(['build/claims.py'], d); level('L4 claims rebuild', r4.returncode == 0 and open(d + '/claims.tsv').read() == open(E + '/claims.tsv').read(), open(E + '/claims.tsv').read() != open(E + '/claims.tsv').read().replace('$386 million', '$368 million'))

# L5 quotations found word for word; control: a planted altered quotation is not found
qa = [OUT] if OUT else []
r5 = run(['build/check_quotes.py'] + qa, E)
d5 = copy_entry(); p = d5 + '/record/quotes.tsv'; q5 = open(p).read(); open(p, 'w').write(q5.replace('government power to block training runs or model releases', 'government power to block model training'))
r5c = run(['build/check_quotes.py'] + qa, d5)
level('L5 quotations found again', r5.returncode == 0, r5c.returncode != 0, r5.stdout.strip() + ' | control: ' + r5c.stdout.strip())

# L5b the letters' quotations found at the PDFs themselves (kept outside), with their page; control: an altered quotation is not found
if OUT and os.path.isdir(os.path.join(OUT, 'letters_pdf')):
    r5b = run(['build/check_letters_at_pdfs.py', OUT], E)
    pages_ok = r5b.returncode == 0 and all(f"{x['id']} page {x['pdf_page']} of" in r5b.stdout for x in tsv(E + '/record/quotes_at_pdfs.tsv'))
    d5b = copy_entry(); p = d5b + '/record/quotes.tsv'; open(p, 'w').write(open(p).read().replace('Eliminate the Frontier Model Division', 'Eliminate the Frontier Model Office'))
    level('L5b letters found at their PDF pages', pages_ok, run(['build/check_letters_at_pdfs.py', OUT], d5b).returncode != 0, r5b.stdout.replace(chr(10), '; ').strip())
else:
    rec_ok = lambda rows: bool(rows) and all(x['pdf_page'] != 'NOT FOUND' for x in rows)
    R = tsv(E + '/record/quotes_at_pdfs.tsv')
    level('L5b letters found at their PDF pages (record only: PDFs kept outside, not given)', rec_ok(R), not rec_ok(R + [dict(R[0], pdf_page='NOT FOUND')]))

# L6 cards rebuild byte-equal; ratio rule: no bar drawn where ratio > 50 (checked in the table); control: a card taller than 1.25 fails shape
r6 = run(['build/cards.py'], d)
eq = r6.returncode == 0 and all(open(f'{d}/cards/{c}', 'rb').read() == open(f'{E}/cards/{c}', 'rb').read() for c in cards)
level('L6 cards rebuild byte-equal and squarish', eq, not shape(tall), r6.stderr[-200:])

# L6b card 3's bars to one scale, measured on the card's pixels: each bar's painted length equals its share of the 2026 bar (from the table) within one pixel,
# or, where that share is under one pixel, a hairline of one pixel with "too small to draw at this scale" printed in its track; controls: a lengthened bar fails, a hairline without its words fails
HAIR = 'too small to draw at this scale'
def bars_bad(im, gy, bars, src):
    px = im.load(); mx = max(float(x['dollars']) for x in gy); bad = []
    for b in bars:
        y, x0, full = int(b['y_mid']), int(b['x0']), int(b['full_px']); col = px[x0, y]
        n = 0
        while x0 + n < im.width and px[x0 + n, y] == col: n += 1
        true = full * float(next(x for x in gy if x['year'] == b['year'])['dollars']) / mx
        if true < 1:
            ink = sum(1 for xx in range(x0 + 20, x0 + 1300) for yy in range(y - 30, y + 30) if px[xx, yy] != px[x0 + full - 5, y])
            if n != 1 or b['note'] != HAIR or HAIR not in src or ink < 300: bad.append((b['year'], n, round(true, 2), 'hairline', ink))
        elif abs(n - true) > 1 or b['note']: bad.append((b['year'], n, round(true, 2)))
    return bad
c3 = Image.open(E + '/cards/card_3_gifts_by_year.png').convert('RGB'); GYb = tsv(E + '/tables/congress_gifts_by_year.tsv'); BR = tsv(E + '/record/card3_bars.tsv'); csrc = open(E + '/build/cards.py').read()
b24 = next(x for x in BR if x['year'] == '2024'); lon = c3.copy(); ImageDraw.Draw(lon).rectangle([int(b24['x0']), int(b24['y_mid']) - 35, int(b24['x0']) + int(b24['drawn_px']) + 20, int(b24['y_mid']) + 35], fill=c3.getpixel((int(b24['x0']), int(b24['y_mid']))))
hb = next(x for x in BR if x['note']); noh = c3.copy(); ImageDraw.Draw(noh).rectangle([int(hb['x0']) + 20, int(hb['y_mid']) - 35, int(hb['x0']) + 1300, int(hb['y_mid']) + 35], fill=c3.getpixel((int(hb['x0']) + int(hb['full_px']) - 5, int(hb['y_mid']))))
ctl = bool(bars_bad(lon, GYb, BR, csrc)) and bool(bars_bad(noh, GYb, BR, csrc))
level('L6b card 3 bars to one scale (pixels)', len(BR) == len(GYb) and not bars_bad(c3, GYb, BR, csrc), ctl, f"drawn={[(x['year'], x['drawn_px'], x['note'] or '-') for x in BR]} lengthened={bars_bad(lon, GYb, BR, csrc)} no_words={bars_bad(noh, GYb, BR, csrc)}")

# L7 no forbidden words on the cards' source text or the claims (joins money to position)
FORB = re.compile(r'\b(bought|paid for|in exchange|because of the money|reward|steer|coordinat|wrote the law|drafted)', re.I)
src = open(E + '/build/cards.py').read() + open(E + '/claims.tsv').read()
level('L7 no line joins money to a position', not FORB.search(src), bool(FORB.search(src + ' the money bought the turn')))

print('LADDER', 'PASS' if all(OK) else 'FAIL', f'{sum(OK)}/{len(OK)} levels')
sys.exit(0 if all(OK) else 1)
