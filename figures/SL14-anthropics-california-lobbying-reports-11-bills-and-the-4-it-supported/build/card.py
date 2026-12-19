#!/usr/bin/env python3
"""card.py : draws the three cards of this entry from tables/ and crops/ (and the fonts in build/fonts). Run from the entry's folder:
python3 -I -B build/card.py . ; writes card_*.png and layout.tsv. Needs Pillow and numpy. Same inputs, same bytes."""
import csv, json, os, re, sys
from PIL import Image, ImageDraw, ImageFont
E = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else '.')
def P(*a): return os.path.join(E, *a)
PAPER, INK, SECOND, MUTED, HAIR, PANEL, ACCENT, ACCENT_TEXT = '#faf9f5', '#141413', '#4a4843', '#77736a', '#e1dcd0', '#eeebe2', '#c96442', '#9a3e20'
W, M = 3000, 135
WEIGHTS = {'r': ('inter.woff2', 400), 'b': ('inter.woff2', 600), 'x': ('inter.woff2', 700), 'h': ('newsreader.woff2', 650), 'N': ('newsreader.woff2', 700), 's': ('newsreader.woff2', 450)}
MIN_SIZE = 72   # every label at least 9.4 px tall at 390 px wide (72 * 390 / 3000)
XH_TARGET = 5.05 * W / 390   # x-height of a crop's lower-case letters drawn on the card (5.05 px at 390 wide; the floor is 5.0)
CARDS = ['card_1_eleven_bills_on_its_lobbying_reports_four_printed_supports.png',
         'card_2_the_four_supported_bills_and_what_each_asks_of_an_ai_developer.png',
         'card_3_what_its_reports_name_quarter_by_quarter.png']
KICK = "Anthropic's California lobbying reports, July 2024 to September 2026"
_f = {}
def font(kind, size):
    if (kind, size) not in _f:
        fn, wt = WEIGHTS[kind]; f = ImageFont.truetype(P('build', 'fonts', fn), size); vals = []
        for a in f.get_variation_axes():
            n = a['name'].decode() if isinstance(a['name'], bytes) else a['name']
            vals.append(wt if n == 'Weight' else max(a['minimum'], min(a['maximum'], size / 4 if 'newsreader' in fn else 32)))
        f.set_variation_by_axes(vals); _f[(kind, size)] = f
    return _f[(kind, size)]
LAYOUT = []
def tsv(p):
    with open(p, encoding='utf-8', newline='') as f: return list(csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE))
def text(d, card, xy, s, kind, size, fill=INK):
    assert size >= MIN_SIZE or kind in ('N',), (s, size)
    d.text(xy, s, font=font(kind, size), fill=fill); LAYOUT.append([card, 'text', int(xy[0]), int(xy[1]), size, s])
def runs_wrap(d, toks, width):
    """toks: [(word, kind, size, fill, mark)]; returns lines of tokens (a word never split)."""
    lines, cur, cw = [], [], 0
    for t in toks:
        w = d.textlength(t[0], font=font(t[1], t[2])); sp = d.textlength(' ', font=font(t[1], t[2]))
        if cur and cw + sp + w > width: lines.append(cur); cur, cw = [], 0
        cw += (sp if cur else 0) + w; cur.append(t)
    if cur: lines.append(cur)
    return lines
def draw_runs(d, card, x, y, toks, width, lh=1.2):
    for line in runs_wrap(d, toks, width):
        cx = x; size = max(t[2] for t in line)
        for i, (w, kind, sz, fill, mark) in enumerate(line):
            if i: cx += d.textlength(' ', font=font(kind, sz))
            tw = d.textlength(w, font=font(kind, sz))
            d.text((cx, y), w, font=font(kind, sz), fill=fill); LAYOUT.append([card, 'text', int(cx), int(y), sz, w])
            if mark == 'u': d.rectangle([cx, y + sz * 1.08, cx + tw, y + sz * 1.08 + 7], fill=ACCENT)
            cx += tw
        y += int(size * lh)
    return y
def para(d, card, x, y, s, kind, size, width, fill=INK, lh=1.2):
    return draw_runs(d, card, x, y, [(w, kind, size, fill, '') for w in s.split()], width, lh)
def head(d, card, n):
    text(d, card, (M, 110), KICK, 'b', 72, MUTED)
    s = f'{n} / 3'; f = font('b', 72); d.text((W - M - d.textlength(s, font=f), 110), s, font=f, fill=MUTED)
    LAYOUT.append([card, 'text', int(W - M - d.textlength(s, font=f)), 110, 72, s])
    d.rectangle([M, 215, W - M, 218], fill=HAIR)
def crop(img, d, card, name, x, y, width, list_scale=False):
    meta = json.load(open(P('crops', name + '.json'), encoding='utf-8'))
    im = Image.open(P('crops', meta['file'])).convert('RGB')
    xh = 27 if list_scale else meta['x_height_px_as_cut']   # list crops: scaled by the x-height of the lower-case entry line
    sc = min(XH_TARGET / xh, (width - 6) / im.width)
    im = im.resize((round(im.width * sc), round(im.height * sc)), Image.LANCZOS)
    img.paste(im, (x + 3, y + 3)); d.rectangle([x, y, x + im.width + 5, y + im.height + 5], outline=HAIR, width=3)
    LAYOUT.append([card, 'crop', x + 3, y + 3, im.width, f"{name}|scale={sc:.3f}|xh390={xh * sc * 390 / W:.2f}|h={im.height}"])
    return x + im.width + 6, y + im.height + 6
def foot(d, card, y, lines):
    d.rectangle([M, y, W - M, y + 3], fill=HAIR); y += 30
    for s in lines: y = para(d, card, M, y, s, 'r', 72, W - 2 * M, MUTED, 1.15)
    return y
def finish(img, card, y, pad=60):   # cards 1 and 2 of round 2: pad 48
    H = max(y + pad, 2400)
    if H > int(W * 1.25): print('TOO TALL', card, H)
    img = img.crop((0, 0, W, H))
    img.save(P(card), optimize=True); return H
B = {r['bill']: r for r in tsv(P('tables', 'the_11_bills_and_the_printed_positions.tsv'))}
DUTY = {r['bill']: r for r in tsv(P('tables', 'the_four_supported_laws_whom_each_binds.tsv'))}
REP = tsv(P('tables', 'reports.tsv'))
COUNTS = {r['count']: r['value'] for r in tsv(P('counts.tsv'))}
QUARTERS = ['2024 Q3', '2024 Q4', '2025 Q1', '2025 Q2', '2025 Q3', '2025 Q4', '2026 Q1', '2026 Q2', '2026 Q3']
held = [r['quarter'] for r in REP]
n_bills = int(COUNTS['bills named on the reports']); n_sup = int(COUNTS['bills where the Legislature prints Anthropic in support'])
n_none = int(COUNTS['supported bills whose chaptered text never uses the word developer'])
# ================================================================== CARD 1
card = CARDS[0]; img = Image.new('RGB', (W, 4000), PAPER); d = ImageDraw.Draw(img); head(d, card, 1)
y = para(d, card, M, 260, f"Anthropic's California lobbying reports name {n_bills} bills. The Legislature prints its support on {n_sup}.", 'h', 118, W - 2 * M, INK, 1.1)
y += 28
d.rectangle([M, y + 20, M + 16, y + 250], fill=ACCENT)
big = f'{n_sup} of {n_bills}'; text(d, card, (M + 60, y - 10), big, 'N', 280, ACCENT_TEXT)
bx = M + 60 + d.textlength(big, font=font('N', 280)) + 60
para(d, card, int(bx), y + 50, "bills on its reports where the Legislature prints Anthropic in support", 'b', 80, W - M - int(bx), SECOND, 1.15)
y += 300
X_NAME, X_STRIP, X_PRINT, X_DUTY = M, 1175, 1745, 2190
CELL, GAP = 46, 14
para(d, card, X_NAME, y, 'The bill', 'b', 72, 1000, MUTED)
para(d, card, X_STRIP, y, 'Quarters its reports name it', 'b', 72, 540, MUTED, 1.08)
para(d, card, X_PRINT, y, 'The Legislature prints', 'b', 72, 420, MUTED, 1.08)
para(d, card, X_DUTY, y, "Duty on an AI developer, by the bill's words", 'b', 72, W - M - X_DUTY, MUTED, 1.08)
y += 2 * 78 + 10
# year labels over the strip
for yr, a, b in (('2024', 0, 1), ('2025', 2, 5), ('2026', 6, 8)):
    x0 = X_STRIP + a * (CELL + GAP); x1 = X_STRIP + b * (CELL + GAP) + CELL
    d.rectangle([x0, y + 84, x1, y + 87], fill=MUTED)
    t = yr; tw = d.textlength(t, font=font('b', 72)); text(d, card, (int((x0 + x1 - tw) / 2), y), t, 'b', 72, MUTED)
y += 110
SB53_CELL = 'Frontier developers report safety incidents to the State; penalties. Its letter: these requirements would formalize practices it already follows.'
order = ['SB 53', 'AB 1405', 'SB 813', 'AB 1864', 'AB 2013', 'SB 1047', 'SB 420', 'AB 2023', 'SB 1119', 'SB 503', 'SB 1106']
for i, b in enumerate(order):
    r = B[b]
    if i == 4:
        d.rectangle([M, y - 6, W - M, y - 1], fill=SECOND); y += 10
    toks = [(w, 'b' if i < 4 else 'r', 72, INK, '') for w in r['plain_words_on_the_card'].split()] + [(b.replace(' ', '\u00a0'), 'r', 72, MUTED, '')]
    y1 = draw_runs(d, card, X_NAME, y, toks, 1000, 1.1)
    qs = r['quarters_named_on_its_reports'].split(', ')
    for k, q in enumerate(QUARTERS):
        x0 = X_STRIP + k * (CELL + GAP); yy = y + 12
        if q not in held:
            d.rectangle([x0, yy, x0 + CELL, yy + 58], fill=PAPER, outline=HAIR, width=3)
            d.line([x0, yy + 58, x0 + CELL, yy], fill=HAIR, width=3)
        else:
            d.rectangle([x0, yy, x0 + CELL, yy + 58], fill=(INK if q in qs else HAIR))
    LAYOUT.append([card, 'strip', X_STRIP, y, 0, f"{b}: {' '.join('1' if q in qs else ('x' if q not in held else '0') for q in QUARTERS)}"])
    if r['legislature_prints'] == 'SUPPORT':
        text(d, card, (X_PRINT, y - 6), 'SUPPORT', 'x', 84, ACCENT_TEXT); y2 = y + 90
        du = DUTY[b]
        if b == 'SB 53':   # ruling 1 of FIX L2: the law's duties first, then the letter's sentence; set across the row under the name
            text(d, card, (X_DUTY, y - 6), 'YES', 'x', 84, INK)
            y1 = draw_runs(d, card, X_NAME, y1 + 4, [(w, 'b', 72, INK, '') for w in SB53_CELL.split()], W - 2 * M, 1.1)
            y3 = y + 90
        else:
            text(d, card, (X_DUTY, y - 6), du['duty_on_an_ai_developer_by_the_bills_words'], 'x', 84, INK); y3 = y + 90
    else:
        y2 = para(d, card, X_PRINT, y, 'no position printed', 'r', 72, 420, MUTED, 1.08); y3 = y
    y = max(y1, y2, y3) + 10
    d.rectangle([M, y - 9, W - M, y - 7], fill=HAIR)
y += 10
# key for the strip
kx = M; ky = y
d.rectangle([kx, ky + 14, kx + CELL, ky + 72], fill=INK); kx += CELL + 20
kx = draw_runs(d, card, kx, ky, [(w, 'r', 72, MUTED, '') for w in 'named'.split()], 400) and kx + d.textlength('named', font=font('r', 72)) + 60
d.rectangle([kx, ky + 14, kx + CELL, ky + 72], fill=HAIR); kx += CELL + 20
text(d, card, (kx, ky), 'not named', 'r', 72, MUTED); kx += d.textlength('not named', font=font('r', 72)) + 60
d.rectangle([kx, ky + 14, kx + CELL, ky + 72], fill=PAPER, outline=HAIR, width=3); d.line([kx, ky + 72, kx + CELL, ky + 14], fill=HAIR, width=3); kx += CELL + 20
text(d, card, (kx, ky), 'no report held (Oct. to Dec. 2024)', 'r', 72, MUTED)
y += 110
y = foot(d, card, y, ["Sources: the State's lobbying data (Cal-Access export, Anthropic PBC, 8 reports); the Legislature's bill analyses and chaptered texts.",
                      'A lobbying report prints no position. Period: July 2024 to September 2026.'])
finish(img, card, y, 48)
# ================================================================== CARD 2
card = CARDS[1]; img = Image.new('RGB', (W, 4600), PAPER); d = ImageDraw.Draw(img); head(d, card, 2)
y = para(d, card, M, 255, 'Three of the four put no duty on an AI developer as a developer. Of the fourth, Anthropic wrote its requirements would formalize practices it already follows.', 'h', 80, W - 2 * M, INK, 1.06) + 12
FULL = W - 2 * M
def lab(c): return json.load(open(P('crops', c + '.json'), encoding='utf-8'))['label']
def title(y, t, b):
    if not b: return draw_runs(d, card, M, y, [(w, 'h', 84, INK, '') for w in t.split()], FULL, 1.0) + 2
    return draw_runs(d, card, M, y, [(w, 'h', 84, INK, '') for w in t.split()] + [(b.replace(' ', '\u00a0'), 's', 76, MUTED, '')], FULL, 1.0) + 2
def bill_block(y, b, t, label, names, where, sents, extra=None, chap='', note=None, quote=None, number_on_label=False):
    y = title(y, t, b if not number_on_label else None)
    if number_on_label: y = draw_runs(d, card, M, y, [(b.replace(' ', '\u00a0'), 's', 76, MUTED, '')] + [(w, 'r', 72, SECOND, '') for w in label.split()], FULL, 1.08) + 4
    else: y = para(d, card, M, y, label, 'r', 72, FULL, SECOND, 1.08) + 2
    x = M; yb = y
    for nm in names:
        x2, y2 = crop(img, d, card, nm, x, y, FULL, list_scale=True); x = x2 + 34; yb = max(yb, y2)
    du = DUTY[b]
    yt = para(d, card, x + 26, y + 18, f'"Developer" in the law: {du["word_developer_in_the_law_text"]} times', 'x', 76, W - M - x - 26, INK, 1.08)
    if note: yt = para(d, card, x + 26, yt + 4, note, 'r', 72, W - M - x - 26, SECOND, 1.08)
    y = max(yb, yt) + 6
    toks = [(w, 'r', 72, SECOND, '') for w in f'Whom the law binds ({chap}, {where}):'.split()]   # the label runs into the sentences
    for s_ in sents: toks += [(w, 's', 72, INK, '') for w in s_.replace('\u2019', "'").split()]
    if extra: toks += [(w, 'r', 72, SECOND, '') for w in extra.split()]
    y = draw_runs(d, card, M, y, toks, FULL, 1.1) + 2
    if quote:
        y = draw_runs(d, card, M, y + 2, [(w, 'r', 72, SECOND, '') for w in quote[0].split()] + [(w, 's', 74, INK, '') for w in ('"' + quote[1] + '"').split()], FULL, 1.1)
    d.rectangle([M, y + 6, W - M, y + 9], fill=HAIR)
    return y + 18
S = {b: DUTY[b]['sentences_quoted_whole'].split(' || ') for b in DUTY}
AB1864_FIRST_CLAUSE = S['AB 1864'][0].split(' or sell ')[0]   # the card would pass 1.25 tall with the whole sentence (task FIX L2)
CL = {r['id']: r for r in tsv(P('claims.tsv'))}
SB813_MORE = CL['C30']['words_as_searched']
SB813_ITEM3_CUT = S['SB 813'][1].split(' as a condition of ')[0] + ' (cut)'   # analysis 406214, found again by tools/make_claims.py
y = bill_block(y, 'AB 1405', 'A State registry of AI auditors',
               'Senate floor analysis, Aug. 27, 2026, p. 6: the support list\'s heading and its line %d of %d' % (json.load(open(P('crops', 'c2_ab1405_entry.json')))['list_entry'], json.load(open(P('crops', 'c2_ab1405_entry.json')))['list_names']),
               ['c2_ab1405_head', 'c2_ab1405_entry'], 'Gov. Code 11549.82.5', S['AB 1405'], chap='Ch. 178 of 2026')
y = bill_block(y, 'SB 813', 'The State designates independent verification organizations',
               'Senate floor analysis, Sept. 22, 2026, p. 5: the support list, its heading and line 1 of %d' % json.load(open(P('crops', 'c2_sb813_list.json')))['list_names'],
               ['c2_sb813_list'], 'Gov. Code 8898.4(a), cut', [S['SB 813'][0], SB813_ITEM3_CUT], chap='Ch. 179 of 2026',
               note='The law says "develops"; it requires no one who develops AI to engage an IVO.',
               quote=("Same analysis, \"ARGUMENTS IN SUPPORT: Anthropic writes:\" (typeset):", SB813_MORE))
y = bill_block(y, 'AB 1864', 'The makers of gene synthesis machines and the providers of synthetic DNA',
               'Senate floor analysis, Aug. 17, 2026, p. 7: the list\'s heading and line %d of %d' % (json.load(open(P('crops', 'c2_ab1864_entry.json')))['list_entry'], json.load(open(P('crops', 'c2_ab1864_entry.json')))['list_names']),
               ['c2_ab1864_head', 'c2_ab1864_entry'], 'Health and Safety Code 24201(a), cut', [AB1864_FIRST_CLAUSE + ' (cut)'],
               '(b) sets the same rule for providers of synthetic nucleic acids.', chap='Ch. 852 of 2026', number_on_label=True)
y = title(y, "California's AI safety law of 2025, Chapter 138 of 2025", 'SB 53')
COLW = 1048
SB53_THESE = '"These requirements" (marked): the five the letter lists above it, among them reporting critical safety incidents to the State within 15 days and monetary penalties.'
yl = para(d, card, M, y, 'Assembly floor analysis, Sept. 11, 2025, page 4: the lead-in', 'r', 72, COLW, SECOND, 1.08) + 6
x2, yl = crop(img, d, card, 'c2_sb53_leadin', M, yl, COLW)
yl = para(d, card, M, yl + 14, f'"Developer" in the law: {DUTY["SB 53"]["word_developer_in_the_law_text"]} times', 'x', 76, COLW, INK, 1.08)
XR = M + COLW + 50
yr = para(d, card, XR, y, 'The same page, %d printed lines further down (the letter between, cut; long lines in two parts)' % json.load(open(P('crops', 'c2_sb53_formalize.json')))['printed_lines_between_this_and_the_crop_above'], 'r', 72, W - M - XR, SECOND, 1.08) + 6
_, yr = crop(img, d, card, 'c2_sb53_formalize', XR, yr, W - M - XR)
y = max(yl, yr) + 4
y = para(d, card, M, y, SB53_THESE, 'r', 72, FULL, SECOND, 1.08) + 10
y = foot(d, card, y, ["Crops: the Legislature's analysis files (LibreOffice rendering); marks ours. Law sentences from the chaptered XML; cuts marked; AB 1864 (b) described."])
finish(img, card, y, 48)
# ================================================================== CARD 3
card = CARDS[2]; img = Image.new('RGB', (W, 4200), PAPER); d = ImageDraw.Draw(img); head(d, card, 3)
y = para(d, card, M, 260, "What Anthropic's California lobbying reports name, quarter by quarter.", 'h', 112, W - 2 * M, INK, 1.12) + 24
first = {}
for r in REP:
    for it in r['bills_named'].split(', '):
        bb = it.split(' (')[0]
        first.setdefault(bb, r['quarter'])
SUPP = ['SB 53', 'AB 1405', 'SB 813', 'AB 1864']
CUT = {'2025 Q4': 'California Governors Office of Business', '2026 Q1': 'Governors Office', '2026 Q2': 'Governors Office', '2026 Q3': 'Artificial Intelligence Cybersecurity;'}
LBL = {'Q1': 'Jan. to Mar.', 'Q2': 'Apr. to June', 'Q3': 'July to Sept.', 'Q4': 'Oct. to Dec.'}
XD = M + 560
for q in QUARTERS:
    yq, qq = q.split()
    ylab = para(d, card, M, y, f'{LBL[qq]} {yq}', 'b', 72, 520, INK, 1.08)
    r = next((x for x in REP if x['quarter'] == q), None)
    if r is None:
        y = max(ylab, para(d, card, XD, y, 'no report held', 'r', 72, W - M - XD, MUTED, 1.12)) + 26
        d.rectangle([M, y - 12, W - M, y - 10], fill=HAIR); continue
    desc = re.sub(r'\s+', ' ', r['description_as_printed']).strip()
    cut = False
    if q in CUT:  # cut only at a semicolon, before the named words
        k = desc.find(CUT[q]); j = desc.rfind(';', 0, k)
        if j > 0: desc = desc[:j + 1]; cut = True
    toks = []; prefix = None; words = desc.split()
    marks_u = []
    for m in ('Artificial Intelligence Safety Standards/ Audits', 'Independent Evaluations/ Audits'):
        i = desc.find(m)
        if i >= 0: marks_u.append((i, i + len(m)))
    pos = 0
    for w in words:
        i = desc.find(w, pos); pos = i + len(w)
        core = w.strip(',;')
        if core in ('AB', 'SB'): prefix = core
        isnum = core.isdigit() and prefix is not None
        bill = f'{prefix} {core}' if isnum else None
        if not (core in ('AB', 'SB') or isnum): prefix = None if not core.isdigit() else prefix
        kind = 'x' if (core in ('AB', 'SB') or isnum) else 'r'
        fill = INK
        if bill in SUPP and first.get(bill) == q: fill = ACCENT_TEXT
        und = 'u' if any(a <= i < b for a, b in marks_u) else ''
        toks.append((w, kind, 72, fill, und))
    if cut: toks.append(('(cut)', 'r', 72, MUTED, ''))
    y = max(ylab, draw_runs(d, card, XD, y, toks, W - M - XD, 1.16)) + 26
    d.rectangle([M, y - 12, W - M, y - 10], fill=HAIR)
y += 16
y = draw_runs(d, card, M, y, [('In', 'r', 72, MUTED, ''), ('colour:', 'r', 72, MUTED, '')] + [(w, 'r', 72, MUTED, '') for w in 'the first report that names each of the four bills where the Legislature prints Anthropic in support. Underlined: two subject lines on standards and audits.'.split()], FULL, 1.15)
y = foot(d, card, y + 10, ["Source: the State's lobbying data (Cal-Access bulk export), each report's description of its lobbying as printed; bill numbers set bold. A report prints no position."])
finish(img, card, y)
with open(P('layout.tsv'), 'w', encoding='utf-8') as f:
    f.write('card\tkind\tx\ty\tsize_or_width\ttext\n')
    for r in LAYOUT: f.write('\t'.join(str(x).replace('\t', ' ') for x in r) + '\n')
print('cards drawn')
