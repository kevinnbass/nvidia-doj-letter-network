#!/usr/bin/env python3
"""card.py: draws the three cards of entry SL7 from ask_by_ask.tsv, counts.tsv, searches.tsv and crops/ (no page is read here).
  python3 -I -B build/build_cards.py --out <folder>
Card 1: the count (17 marks in the letter's order, coloured by the drawn class; the letter's three framework points apart).
Card 2: the letter's words and the law's words for two asks (crops). Card 3: what the law does not hold (crops and a search count).
Crops are laid out so the printed x-height is about 5.4 px when the card is shown 390 px wide; a printed line of the letter too
long for the card at that scale is shown in two parts, cut once at the word gap nearest its middle, in the order printed.
Needs Pillow and numpy."""
import csv, json, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

PAPER, INK, SECOND, MUTED, HAIR, PANEL, ACCENT, ACCENT_TEXT = (
    '#faf9f5', '#141413', '#4a4843', '#77736a', '#e1dcd0', '#eeebe2', '#c96442', '#9a3e20')
LIGHT = '#e8b39d'
NEUTRAL = '#b9b3a7'
CLASS_FILL = {'as asked': ACCENT, 'in part': LIGHT, 'not as asked or no counterpart': NEUTRAL}
W, MARGIN, MAXH = 3000, 135, 3750
XH_TARGET = 5.4 * W / 390
CARDS = ['card_1_the_count_17_asks_of_2024_in_californias_2025_law.png',
         'card_2_the_letters_words_and_the_laws_words.png',
         'card_3_what_the_law_does_not_hold.png']
KICKER = "CALIFORNIA'S AI SAFETY LAW AND ANTHROPIC'S 2024 ASKS"
FONT_FILES = {'inter': 'inter.woff2', 'newsreader': 'newsreader.woff2'}
WEIGHTS = {'r': ('inter', 400), 'b': ('inter', 600), 'x': ('inter', 700), 'h': ('newsreader', 650), 'N': ('newsreader', 700)}
HEADLINES = {
    1: 'Anthropic\'s 2024 letter asked California for 17 changes to the state\'s AI safety bill. The law the Governor approved in 2025 is as the letter asked on 9 of them, and in part on 4.',
    2: 'Two of the 17, in the letter\'s words and the law\'s: 15 days to report an incident, and no contractors in the whistleblower rules.',
    3: 'What the law does not hold: the liability clause the letter called "the core of the proposal".',
}

# typeset beside the crop of 22757.13(c)(1); the paragraph's whole sentence is claim G17 (re-found in the official XML by the ladder)
PARA2 = ('Paragraph (2): within 24 hours to an authority where the incident poses an imminent risk of death or serious physical injury '
         '(22757.13(c)(2)).')


def here(*p):
    return os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), *p)


def tsv(name):
    with open(here(name), encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE, quotechar=None, escapechar='\\'))


_f = {}


def font(kind, size):
    k = (kind, size)
    if k not in _f:
        fam, wt = WEIGHTS[kind]
        f = ImageFont.truetype(here('build', 'fonts', FONT_FILES[fam]), size)
        vals = []
        for a in f.get_variation_axes():
            n = a['name'].decode() if isinstance(a['name'], bytes) else a['name']
            vals.append(wt if n == 'Weight' else max(a['minimum'], min(a['maximum'], size / 4 if fam == 'newsreader' else 32)))
        f.set_variation_by_axes(vals)
        _f[k] = f
    return _f[k]


LAYOUT = []


def text(d, xy, s, kind, size, fill=INK, card=''):
    d.text(xy, s, font=font(kind, size), fill=fill)
    LAYOUT.append([card, 'text', int(xy[0]), int(xy[1]), size, s])


def wrap(d, s, fnt, width):
    lines, cur = [], ''
    for w in s.split():
        t = (cur + ' ' + w).strip()
        if d.textlength(t, font=fnt) <= width or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def para(d, x, y, s, kind, size, width, fill=INK, lh=1.25, card=''):
    for ln in wrap(d, s, font(kind, size), width):
        text(d, (x, y), ln, kind, size, fill, card)
        y += int(size * lh)
    return y


def kicker(d, card, n):
    text(d, (MARGIN, 110), KICKER, 'b', 70, MUTED, card)
    s = f'{n} / {len(CARDS)}'
    d.text((W - MARGIN - d.textlength(s, font=font('b', 70)), 110), s, font=font('b', 70), fill=MUTED)
    d.rectangle([MARGIN, 210, W - MARGIN, 213], fill=HAIR)


def measure(img, th=110):
    """x-height (median core height of the text lines) in the image's pixels; the same measure the ladder uses."""
    a = np.asarray(img.convert('L')) < th
    prof = a.sum(axis=1)
    runs, s = [], None
    for y, v in enumerate(prof):
        if v > 0 and s is None:
            s = y
        if v == 0 and s is not None:
            runs.append((s, y)); s = None
    if s is not None:
        runs.append((s, len(prof)))
    xs = []
    for s0, e in runs:
        if e - s0 < 6:
            continue
        m = prof[s0:e].max()
        core = [y for y in range(s0, e) if prof[y] >= 0.4 * m]
        xs.append(core[-1] - core[0] + 1)
    xs.sort()
    return xs[len(xs) // 2] if xs else 0


def crop_pieces(name, width):
    """The crop's files, scaled to XH_TARGET; a letter line too wide for `width` is cut once at the word gap nearest its middle."""
    meta = json.load(open(here('crops', name + '.json'), encoding='utf-8'))
    ims = [(Image.open(here('crops', f['file'])).convert('RGB'), f['word_gaps_px']) for f in meta['files']]
    xh = sorted(measure(im) for im, _ in ims)[len(ims) // 2]
    sc = XH_TARGET / xh
    pieces, split = [], False
    for im, gaps in ims:
        w = int(im.width * sc)
        if w <= width:
            pieces.append(im.resize((w, int(im.height * sc)), Image.LANCZOS))
            continue
        mid = im.width / 2
        cut = min(gaps, key=lambda g: abs(g - mid))
        if max(cut, im.width - cut) * sc > width:
            raise SystemExit('a half line is wider than the card at the legible scale: ' + name)
        split = True
        for a2, b2 in [(0, cut), (cut, im.width)]:
            p = im.crop((a2, 0, b2, im.height))
            pieces.append(p.resize((int(p.width * sc), int(p.height * sc)), Image.LANCZOS))
    return meta, pieces, split


def draw_crop(img, d, card, y, name, label, gap=0):
    """Label, then ONE bordered rectangle (one column) holding the crop's pieces in the order printed."""
    y = para(d, MARGIN, y, label, 'b', 70, W - 2 * MARGIN, SECOND, 1.2, card) + 12
    meta, pieces, split = crop_pieces(name, W - 2 * MARGIN - 40)
    bw = max(p.width for p in pieces) + 40
    bh = sum(p.height for p in pieces) + 4 * (len(pieces) - 1) + 30
    d.rectangle([MARGIN, y, MARGIN + bw, y + bh], fill='#ffffff', outline=HAIR, width=3)
    yy = y + 15
    for p in pieces:
        img.paste(p, (MARGIN + 20, yy))
        yy += p.height + 4
    LAYOUT.append([card, 'crop', MARGIN, y, bw, name + ('; long printed lines in two parts' if split else '')])
    return y + bh, split


def card1(out):
    rows = tsv('ask_by_ask.tsv')
    img = Image.new('RGB', (W, MAXH), PAPER)
    d = ImageDraw.Draw(img)
    c = 'card1'
    kicker(d, c, 1)
    y = para(d, MARGIN, 260, HEADLINES[1], 'h', 112, W - 2 * MARGIN, INK, 1.12, c) + 40
    asks = [r for r in rows if r['group'] == 'ask']
    n = {k: sum(1 for r in asks if r['drawn_class'] == k) for k in CLASS_FILL}
    # three tallies
    x = MARGIN
    for k, word in [('as asked', 'as asked'), ('in part', 'in part'), ('not as asked or no counterpart', 'not as asked, or no counterpart')]:
        num = str(n[k])
        d.rectangle([x, y + 30, x + 22, y + 200], fill=CLASS_FILL[k])
        text(d, (x + 50, y), num, 'N', 210, ACCENT_TEXT if k == 'as asked' else INK, c)
        nw = d.textlength(num, font=font('N', 210))
        yy = para(d, x + 70 + nw, y + 70, word, 'b', 72, 820 - nw - 70, SECOND, 1.15, c)
        x += 905
    y += 270
    # the kind of the 9 drawn "as asked" (ask_kind, judged from the letter's verb), counted from the table
    take = sum(1 for r in asks if r['drawn_class'] == 'as asked' and r['ask_kind'] == 'take out or loosen')
    y = para(d, MARGIN, y, f'{take} of the {n["as asked"]} are things the letter asked California to drop or loosen. The law leaves them out.',
             'x', 80, W - 2 * MARGIN, ACCENT_TEXT, 1.2, c) + 30
    d.rectangle([MARGIN, y, W - MARGIN, y + 3], fill=HAIR)
    y += 40
    text(d, (MARGIN, y), 'What the letter of July 23, 2024 asked, in its order', 'b', 70, SECOND, c)
    y += 120
    colw = (W - 2 * MARGIN - 60) // 2
    per = 9
    sq, rh = 104, 140
    lsize = 78
    while max(d.textlength(r['card_label'], font=font('r', lsize)) for r in asks) > colw - sq - 40:
        lsize -= 2
    for i, r in enumerate(asks):
        col, row = divmod(i, per)
        x0 = MARGIN + col * (colw + 60)
        y0 = y + row * rh
        d.rectangle([x0, y0, x0 + sq, y0 + sq], fill=CLASS_FILL[r['drawn_class']])
        num = str(i + 1)
        fw = d.textlength(num, font=font('b', 56))
        d.text((x0 + (sq - fw) / 2, y0 + 18), num, font=font('b', 56), fill='#ffffff' if r['drawn_class'] == 'as asked' else INK)
        text(d, (x0 + sq + 30, y0 + 6 + (78 - lsize) // 2), r['card_label'], 'r', lsize, INK, c)
        LAYOUT.append([c, 'mark', x0, y0, sq, r['ask_id'] + ' ' + r['drawn_class']])
    y += per * rh + 20
    d.rectangle([MARGIN, y, W - MARGIN, y + 3], fill=HAIR)
    y += 40
    fw = [r for r in rows if r['group'] != 'ask']
    x0 = MARGIN
    for r in fw:
        d.rectangle([x0, y + 8, x0 + 70, y + 78], fill=CLASS_FILL[r['drawn_class']])
        LAYOUT.append([c, 'mark', x0, y, 70, r['ask_id'] + ' ' + r['drawn_class']])
        x0 += 90
    y = para(d, MARGIN + 300, y, 'The letter\'s own three-point framework: two points in part; the third, liability after a catastrophe, is not in the law.',
             'b', 74, W - 2 * MARGIN - 300, INK, 1.2, c) + 40
    foot = ('The letter prints 15 bullets (6 detailed, 9 minor; the minor list opens "such as"); two bullets each hold two asks, counted apart: 17. '
            'Read by two readers apart, ask by ask, by a rule fixed before the reading (in the repository entry); where they differed, the stricter reading is drawn. '
            'The letter: Anthropic to the Assembly Appropriations chair, "SUPPORT IF AMENDED", signed by its State and Local Policy Lead; a copy hosted by DocumentCloud. '
            'The 2024 bill was vetoed on Sept. 29, 2024; the 2025 law, SB 53, was approved on Sept. 29, 2025 (official histories: AI Legislation Project).')
    y = para(d, MARGIN, y, foot, 'r', 64, W - 2 * MARGIN, MUTED, 1.25, c) + 70
    img.crop((0, 0, W, y)).save(os.path.join(out, CARDS[0]), optimize=True)
    LAYOUT.append([c, 'size', W, y, '', CARDS[0]])


def card2(out):
    img = Image.new('RGB', (W, MAXH + 1500), PAPER)
    d = ImageDraw.Draw(img)
    c = 'card2'
    kicker(d, c, 2)
    y = para(d, MARGIN, 260, HEADLINES[2], 'h', 100, W - 2 * MARGIN, INK, 1.12, c) + 50
    split_any = False
    for tag, letter, law, l1, l2 in [
            ('Ask 17', 'c2_letter_72h', 'c2_law_15days', 'Ask 17, the letter, p. 7 (the next sentence begins on this line)', 'The law: SB 53, Business and Professions Code section 22757.13(c)(1)'),
            ('Ask 14', 'c2_letter_contractor', 'c2_law_covered_employee', 'Ask 14, the letter, p. 6 (the next sentence begins on the last line)', 'The law: SB 53, Labor Code section 1107(b)')]:
        y, s1 = draw_crop(img, d, c, y, letter, l1)
        y += 30
        y, s2 = draw_crop(img, d, c, y, law, l2)
        if law == 'c2_law_15days':
            y = para(d, MARGIN, y + 24, PARA2, 'b', 72, W - 2 * MARGIN, INK, 1.2, c) - 10
        split_any = split_any or s1 or s2
        y += 70
    foot = ('The letter: Anthropic, July 23, 2024, "SUPPORT IF AMENDED", a copy hosted by DocumentCloud; its pages at 300 dpi.'
            + (' Long printed lines shown in two parts.' if split_any else '')
            + ' The law: SB 53, Chapter 138, Statutes of 2025, approved Sept. 29, 2025, set from the Legislature\'s official XML, which has no page or line numbers. '
            'Shaded: the key words.')
    y = para(d, MARGIN, y, foot, 'r', 64, W - 2 * MARGIN, MUTED, 1.25, c) + 70
    img.crop((0, 0, W, y)).save(os.path.join(out, CARDS[1]), optimize=True)
    LAYOUT.append([c, 'size', W, y, '', CARDS[1]])


def card3(out):
    img = Image.new('RGB', (W, MAXH + 1500), PAPER)
    d = ImageDraw.Draw(img)
    c = 'card3'
    kicker(d, c, 3)
    y = para(d, MARGIN, 260, HEADLINES[3], 'h', 108, W - 2 * MARGIN, INK, 1.12, c) + 50
    y, s1 = draw_crop(img, d, c, y, 'c3_letter_liability', 'The letter, p. 4, the third point of its framework')
    y += 30
    y, s2 = draw_crop(img, d, c, y, 'c3_letter_core', 'The letter, p. 4, the next paragraph')
    y += 70
    srch = {(r['ask_id'], r['term (case-insensitive, substring)']): r for r in tsv('searches.tsv')}
    r = srch[('F3', 'liab')]
    text(d, (MARGIN, y), 'Searched for the letters "liab" in each text:', 'b', 72, SECOND, c)
    y += 110
    bars = [('The 2024 bill, as amended July 3, 2024', int(r['hits_sb1047_july3_print']), INK),
            ('The 2024 bill, as enrolled', int(r['hits_sb1047_enrolled']), INK),
            ('The 2025 law, SB 53', int(r['hits_sb53_act']), ACCENT_TEXT)]
    mx = max(b[1] for b in bars) or 1
    unit = 150
    for lab, v, col in bars:
        text(d, (MARGIN, y), lab, 'b' if 'SB 53' in lab else 'r', 76, col, c)
        bx = MARGIN + 1500
        if v:
            for k in range(v):
                d.rectangle([bx + k * unit, y + 4, bx + k * unit + unit - 24, y + 80], fill=SECOND)
        tx = bx + v * unit + 20
        text(d, (tx, y - 6), f'{v} hits' if v != 1 else '1 hit', 'x', 80, col, c)
        y += 115
    y += 30
    foot = ('The letter: Anthropic, July 23, 2024, "SUPPORT IF AMENDED", a copy hosted by DocumentCloud; its pages at 300 dpi.'
            + (' Long printed lines shown in two parts.' if (s1 or s2) else '')
            + ' The counts: every place the letters "liab" stand in the text of each print, from the Legislature\'s official XML (the 2024 bill was vetoed on Sept. 29, 2024). '
            'The same search finds nothing for a made-up name in any of the three. Shaded: the key words.')
    y = para(d, MARGIN, y, foot, 'r', 64, W - 2 * MARGIN, MUTED, 1.25, c) + 70
    img.crop((0, 0, W, y)).save(os.path.join(out, CARDS[2]), optimize=True)
    LAYOUT.append([c, 'size', W, y, '', CARDS[2]])


def draw_all(out):
    LAYOUT.clear()
    card1(out)
    card2(out)
    card3(out)
    with open(os.path.join(out, 'layout.tsv'), 'w', encoding='utf-8') as f:
        f.write('card\tkind\tx\ty\tsize\ttext_or_name\n')
        for r in LAYOUT:
            f.write('\t'.join(str(x) for x in r) + '\n')
