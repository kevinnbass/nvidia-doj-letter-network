#!/usr/bin/env python3
"""card.py: draws the three cards of entry SL13 from asks_at_the_next_print.tsv, markers_in_the_prints.tsv, dates.tsv, counts.tsv
and crops/ (no page is read here).
  python3 -I -B build/build_cards.py --out <folder>
Card 1: the count (17 marks in three classes, 4 / 8 / 5) and a line of time; its foot gives the base rate (base_rate.tsv). Card 2: what
each side said (two crops of the Senator's pages; Anthropic's letter to the Governor typeset, because its passages are crops of a
placed pair) tied to card 1 by a thin bar of the count. Card 3: three things the letter asked out, counted in the two prints (the
Frontier Model Division ask typeset, for the same reason), with a control row (D5, not made).
Every text on a card is at least 70 px tall on the 3000-px card (9 px at 390 px wide). Crops are scaled so the printed x-height is
about 5.4 px when the card is shown 390 px wide; a printed line too long for its column at that scale is shown in two parts, cut
once at the word gap nearest its middle, in the order printed. Needs Pillow and numpy."""
import csv, json, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

PAPER, INK, SECOND, MUTED, HAIR, PANEL, ACCENT, ACCENT_TEXT = (
    '#faf9f5', '#141413', '#4a4843', '#77736a', '#e1dcd0', '#eeebe2', '#c96442', '#9a3e20')
LIGHT = '#e8b39d'
NEUTRAL = '#b9b3a7'
CLASSES = [('made as asked', ACCENT, 'made as the letter asked'),
           ('in part or another way', LIGHT, 'changed in part, or another way'),
           ('not changed', NEUTRAL, 'not changed')]
FILL = {k: c for k, c, _ in CLASSES}
W, MARGIN, MAXH = 3000, 135, 3750
MINTEXT = 70
XH_TARGET = 5.4 * W / 390
CARDS = ['card_1_the_17_asks_4_made_as_asked_at_the_next_print.png',
         'card_2_what_each_side_said.png',
         'card_3_three_things_the_letter_asked_out_counted_in_the_two_prints.png']
KICKER = "CALIFORNIA'S 2024 AI SAFETY BILL, SB 1047"
FONT_FILES = {'inter': 'inter.woff2', 'newsreader': 'newsreader.woff2'}
WEIGHTS = {'r': ('inter', 400), 'b': ('inter', 600), 'x': ('inter', 700), 'h': ('newsreader', 650), 'N': ('newsreader', 700)}


def here(*p):
    return os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), *p)


def tsv(name):
    with open(here(name), encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE, quotechar=None))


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
    if size < MINTEXT:
        raise SystemExit('text below the legible size: ' + s)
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


def runs_para(d, x, y, runs, size, width, fill=INK, lh=1.3, card=''):
    """typeset text in runs [(text, kind)], wrapped word by word; kind 'r' plain, 'x' bold (the key words)"""
    words = []
    for t, k in runs:
        ws = t.split()
        if ws and words and t[:1].strip() and t[:1] in ',.;:)':  # punctuation that opens a run sticks to the word before it
            words.append((ws[0], k, True))
            ws = ws[1:]
        words += [(w, k, False) for w in ws]
    line, lines, cur = [], [], 0
    sp = d.textlength(' ', font=font('r', size))
    for w, k, glue in words:
        wl = d.textlength(w, font=font(k, size))
        if line and not glue and cur + sp + wl > width:
            lines.append(line); line, cur = [], 0
        cur += (sp if line and not glue else 0) + wl
        line.append((w, k, glue))
    if line:
        lines.append(line)
    for ln in lines:
        xx = x
        for i, (w, k, glue) in enumerate(ln):
            if size < MINTEXT:
                raise SystemExit('text below the legible size: ' + w)
            if glue and i:
                xx -= sp
            d.text((xx, y), w, font=font(k, size), fill=fill)
            xx += d.textlength(w, font=font(k, size)) + sp
        LAYOUT.append([card, 'text', int(x), int(y), size, ''.join((w if (g and i) else (' ' + w if i else w)) for i, (w, _, g) in enumerate(ln))])
        y += int(size * lh)
    return y


def typeset_block(d, card, x, y, label, runs, colw, size=70):
    """a label, then the document's words TYPESET (not a picture of the page) on a tinted panel with a left rule"""
    y = para(d, x, y, label, 'b', 70, colw, SECOND, 1.2, card) + 14
    h0 = y
    d0 = Image.new('RGB', (10, 10))
    yy = runs_para(ImageDraw.Draw(d0), x + 60, y + 24, runs, size, colw - 100, INK, 1.26, '')  # measure only
    LAYOUT[:] = [r for r in LAYOUT if r[0] != '']
    d.rectangle([x, h0, x + colw, yy + 20], fill=PANEL)
    d.rectangle([x, h0, x + 12, yy + 20], fill=SECOND)
    runs_para(d, x + 60, y + 24, runs, size, colw - 100, INK, 1.26, card)
    LAYOUT.append([card, 'typeset', x, h0, colw, label])
    return yy + 20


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
    """The crop's files scaled to XH_TARGET; a printed line too wide for `width` is cut once at the word gap nearest its middle."""
    meta = json.load(open(here('crops', name + '.json'), encoding='utf-8'))
    ims = []
    for f in meta['files']:  # every printed line starts 12 px before its own first ink, so all parts share one left edge
        im = Image.open(here('crops', f['file'])).convert('RGB')
        ink = np.where((np.asarray(im.convert('L')) < 110).any(axis=0))[0]
        off = max(0, int(ink[0]) - 12) if len(ink) and len(meta['files']) > 1 else 0
        ims.append((im.crop((off, 0, im.width, im.height)), [g - off for g in f['word_gaps_px'] if g > off]))
    xh = sorted(measure(im) for im, _ in ims)[len(ims) // 2]
    sc = XH_TARGET / xh
    # where a printed line's larger half is too wide at that scale, the whole crop is set smaller (never under 5.1 px x-height at 390)
    need = 0
    for im, gaps in ims:
        if im.width * sc > width and gaps:
            cut = min(gaps, key=lambda g: abs(g - im.width / 2))
            need = max(need, max(cut, im.width - cut))
    if need and need * sc > width:
        sc2 = width / need
        if sc2 < sc * 5.1 / 5.4:
            raise SystemExit('a half line is wider than its column even at 5.1 px: ' + name)
        sc = sc2
    pieces, split = [], False
    for im, gaps in ims:
        w = int(im.width * sc)
        if w <= width:
            pieces.append(im.resize((w, int(im.height * sc)), Image.LANCZOS))
            continue
        if not gaps:
            raise SystemExit('a rendered page crop is wider than its column at the legible scale: ' + name)
        mid = im.width / 2
        cut = min(gaps, key=lambda g: abs(g - mid))
        if max(cut, im.width - cut) * sc > width:
            raise SystemExit('a half line is wider than its column at the legible scale: ' + name)
        split = True
        for a2, b2 in [(0, cut), (cut, im.width)]:
            if a2:  # a second half starts at a word gap: move its cut to 12 px before its first ink, as every whole line is cut
                ink = np.where((np.asarray(im.crop((a2, 0, b2, im.height)).convert('L')) < 110).any(axis=0))[0]
                a2 = a2 + max(0, int(ink[0]) - 12) if len(ink) else a2
            p = im.crop((a2, 0, b2, im.height))
            pieces.append(p.resize((int(p.width * sc), int(p.height * sc)), Image.LANCZOS))
    return meta, pieces, split


def draw_crop(img, d, card, x, y, name, label, colw):
    """Label, then ONE bordered rectangle (one column) holding the crop's pieces in the order printed."""
    y = para(d, x, y, label, 'b', 70, colw, SECOND, 1.2, card) + 12
    meta, pieces, split = crop_pieces(name, colw - 40)
    bw = max(p.width for p in pieces) + 40
    bh = sum(p.height for p in pieces) + 4 * (len(pieces) - 1) + 30
    d.rectangle([x, y, x + bw, y + bh], fill='#ffffff', outline=HAIR, width=3)
    yy = y + 15
    for p in pieces:
        img.paste(p, (x + 20, yy))
        yy += p.height + 4
    LAYOUT.append([card, 'crop', x, y, bw, name + ('; long printed lines in two parts' if split else '')])
    LAYOUT.append([card, 'cropend', x, y + bh, bw, name])
    return y + bh, split


def counts():
    asks = tsv('asks_at_the_next_print.tsv')
    n = {k: sum(1 for r in asks if r['drawn_class'] == k) for k, _, _ in CLASSES}
    diff = sum(1 for r in asks if r['place_at_aug19'] == 'differs')
    return asks, n, diff


def card1(out):
    asks, n, diff = counts()
    days = {r['date']: r for r in tsv('dates.tsv')}
    d_print = int(days['2024-08-19']['days_after_the_letter'])
    img = Image.new('RGB', (W, MAXH + 600), PAPER)
    d = ImageDraw.Draw(img)
    c = 'card1'
    kicker(d, c, 1)
    head = (f"Anthropic asked California for {len(asks)} changes to the State's 2024 AI safety bill. "
            f"{d_print} days later, {n['made as asked']} were made as asked.")
    y = para(d, MARGIN, 260, head, 'h', 108, W - 2 * MARGIN, INK, 1.12, c) + 100
    big = f"{n['made as asked']} of {len(asks)}"
    text(d, (MARGIN, y - 40), big, 'N', 300, ACCENT_TEXT, c)
    bw = d.textlength(big, font=font('N', 300))
    para(d, MARGIN + bw + 80, y + 40, "asks of Anthropic's letter made as it asked in the bill's next print, Aug. 19, 2024",
         'b', 76, W - 2 * MARGIN - bw - 80, SECOND, 1.18, c)
    y += 330
    d.rectangle([MARGIN, y, W - MARGIN, y + 3], fill=HAIR)
    y += 40
    colw = (W - 2 * MARGIN - 60) // 2
    sq, rh = 96, 118
    for k, col, words in CLASSES:
        rows = [r for r in asks if r['drawn_class'] == k]
        d.rectangle([MARGIN, y + 12, MARGIN + 60, y + 72], fill=col)
        text(d, (MARGIN + 90, y - 20), str(len(rows)), 'N', 120, ACCENT_TEXT if k == 'made as asked' else INK, c)
        nw = d.textlength(str(len(rows)), font=font('N', 120))
        text(d, (MARGIN + 120 + nw, y + 8), words, 'x', 80, INK, c)
        y += 130
        for i, r in enumerate(rows):
            cc, rr = i % 2, i // 2
            x0 = MARGIN + cc * (colw + 60)
            y0 = y + rr * rh
            d.rectangle([x0, y0, x0 + sq, y0 + sq], fill=col)
            num = r['n']
            fw = d.textlength(num, font=font('x', 70))
            text(d, (x0 + (sq - fw) / 2, y0 + 8), num, 'x', 70, '#ffffff' if k == 'made as asked' else INK, c)
            text(d, (x0 + sq + 28, y0 + 6), r['card_label'], 'r', 76, INK, c)
            LAYOUT.append([c, 'mark', x0, y0, sq, r['ask_id'] + ' ' + k])
        y += ((len(rows) + 1) // 2) * rh + 30
    d.rectangle([MARGIN, y, W - MARGIN, y + 3], fill=HAIR)
    y += 40
    # the line of time: six steps, evenly spaced; the dates as the documents print them
    steps = [('July 3, 2024', 'the print before the letter'), ('July 23', "Anthropic's letter"),
             ('Aug. 15', 'committee: "Do pass as amended"'), ('Aug. 19', 'the next print'),
             ('Aug. 21', 'Anthropic to the Governor'), ('Sept. 29', '"Vetoed by the Governor."')]
    stepw = (W - 2 * MARGIN) // len(steps)
    xs = [MARGIN + stepw * i + 30 for i in range(len(steps))]
    # bracket: the letter to the next print
    by = y + 10
    d.line([xs[1] + 20, by + 80, xs[1] + 20, by + 40, xs[3] + 20, by + 40, xs[3] + 20, by + 80], fill=ACCENT_TEXT, width=6)
    lab = f'{d_print} days'
    lw = d.textlength(lab, font=font('x', 76))
    d.rectangle([(xs[1] + xs[3]) / 2 + 20 - lw / 2 - 20, by, (xs[1] + xs[3]) / 2 + 20 + lw / 2 + 20, by + 80], fill=PAPER)
    text(d, ((xs[1] + xs[3]) / 2 + 20 - lw / 2, by - 4), lab, 'x', 76, ACCENT_TEXT, c)
    ly = by + 140
    d.rectangle([xs[0], ly - 3, xs[-1] + 40, ly + 3], fill=SECOND)
    yb = ly
    for (dt, what), x0 in zip(steps, xs):
        d.ellipse([x0, ly - 20, x0 + 40, ly + 20], fill=ACCENT if dt in ('July 23', 'Aug. 19') else SECOND)
        text(d, (x0, ly + 40), dt, 'x', 72, INK, c)
        yb = max(yb, para(d, x0, ly + 130, what, 'r', 70, stepw - 50, SECOND, 1.18, c))
    y = yb + 50
    br = tsv('base_rate.tsv')[0]
    foot = ('Each ask read against the Legislature\'s prints of July 3 and Aug. 19, 2024, by three readers; where they differ, the stricter reading is drawn. '
            'The letter prints 15 items; two hold two asks each. '
            f"The Aug. 19 print rewrote much of the bill: {br['found_word_for_word_in_b']} of the July 3 print's {br['sentences_over_40_characters_in_a']} sentences stand word for word in it. "
            'Prints, dates and votes: the Legislature\'s official records.')
    y = para(d, MARGIN, y, foot, 'r', 70, W - 2 * MARGIN, MUTED, 1.2, c) + 60
    img.crop((0, 0, W, y)).save(os.path.join(out, CARDS[0]), optimize=True)
    LAYOUT.append([c, 'size', W, y, '', CARDS[0]])


def count_bar(d, c, y):
    """A thin bar of the 4 / 9 / 4 count, tying card 2 to card 1."""
    asks, n, diff = counts()
    text(d, (MARGIN, y), f'The next print, ask by ask (card 1), all {len(asks)}:', 'b', 72, SECOND, c)
    y += 105
    x = MARGIN
    unit = (W - 2 * MARGIN) / len(asks)
    for k, col, words in CLASSES:
        d.rectangle([x, y, x + unit * n[k] - 8, y + 60], fill=col)
        LAYOUT.append([c, 'mark', int(x), y, int(unit * n[k]), f'{k} {n[k]}'])
        x += unit * n[k]
    x = MARGIN
    for k, col, words in CLASSES:  # the legend, one line under the bar
        d.rectangle([x, y + 98, x + 50, y + 148], fill=col)
        lab = f'{n[k]} {words}'
        text(d, (x + 70, y + 82), lab, 'b', 70, INK, c)
        x += 70 + d.textlength(lab, font=font('b', 70)) + 70
    return y + 175


def card2(out):
    img = Image.new('RGB', (W, MAXH + 1500), PAPER)
    d = ImageDraw.Draw(img)
    c = 'card2'
    kicker(d, c, 2)
    y = para(d, MARGIN, 250, 'The bill\'s author: "we accepted a number of very reasonable amendments proposed".', 'h', 90, W - 2 * MARGIN, INK, 1.1, c) + 12
    y = para(d, MARGIN, y, 'Anthropic, to the Governor: the bill appeared "halfway between our suggested version and the original bill".', 'h', 90, W - 2 * MARGIN, INK, 1.1, c) + 24
    y = count_bar(d, c, y) + 20
    split_any = False
    colw = W - 2 * MARGIN
    for name, label in [('c2_release_aug15', "Senator Scott Wiener, the bill's author: release dated August 15, 2024 (the Senator's office website)"),
                        ('c2_release_aug17', "Senator Wiener's statement dated August 17, 2024 (the same website)")]:
        y, s = draw_crop(img, d, c, MARGIN, y, name, label, colw)
        split_any = split_any or s
        y += 22
    cl = {r['id']: r['text'] for r in tsv('claims.tsv')}
    a04 = cl['A04']
    key = 'In the amended SB 1047, the FMD is eliminated and pre-harm enforcement is substantially narrowed'
    i = a04.index(key)
    y = typeset_block(d, c, MARGIN, y, "Anthropic's letter to the Governor, August 21, 2024, p. 3 (typeset)",
                      [(a04[:i], 'r'), (key, 'x'), (a04[i + len(key):], 'r')], colw) + 26
    y = typeset_block(d, c, MARGIN, y, "The same letter, p. 1 (typeset)",
                      [('The bill "' + cl['A05'] + '"', 'r')], colw) + 32
    foot = ('Web pages: saved copies rendered 4.4 inches wide, network blocked; shaded: the key words. '
            "Anthropic's letter is typeset, word for word as printed; bold: the key words.")
    y = para(d, MARGIN, y, foot, 'r', 70, W - 2 * MARGIN, MUTED, 1.2, c) + 60
    img.crop((0, 0, W, y)).save(os.path.join(out, CARDS[1]), optimize=True)
    LAYOUT.append([c, 'size', W, y, '', CARDS[1]])


def card3(out):
    mk = {r['marker']: r for r in tsv('markers_in_the_prints.tsv')}
    img = Image.new('RGB', (W, MAXH + 1500), PAPER)
    d = ImageDraw.Draw(img)
    c = 'card3'
    kicker(d, c, 3)
    f = mk['Frontier Model Division']
    head = (f"The letter asked the Legislature to eliminate the bill's new State office. The print before the letter names it "
            f"{f['whole_2024-07-03']} times. The next print names it {f['whole_2024-08-19']} times.")
    y = para(d, MARGIN, 260, head, 'h', 104, W - 2 * MARGIN, INK, 1.12, c) + 50
    cropw = 1860
    barx = MARGIN + cropw + 70
    barw = W - MARGIN - barx
    mx = max(int(mk[m]['whole_2024-07-03']) for m in ('Frontier Model Division', 'price schedule', 'perjury', 'computing cluster'))
    split_any = False
    cl = {r['id']: r['text'] for r in tsv('claims.tsv')}
    rows = [('Frontier Model Division', None, "The letter, p. 5 (typeset)", False),
            ('price schedule', 'c3_letter_pricing', "The letter, p. 5", False),
            ('perjury', 'c3_letter_perjury', "The letter, p. 6", False),
            ('computing cluster', 'c3_letter_d5', "Control row: an ask not made. The letter, p. 5", True)]
    for m, crop, lab, ctl in rows:
        if ctl:
            d.rectangle([MARGIN - 30, y - 25, W - MARGIN + 30, y - 22], fill=HAIR)
        y0 = y
        if crop is None:
            y1, s = typeset_block(d, c, MARGIN, y, lab, [('"' + cl['L01'] + '"', 'r')], cropw, 76), False
        else:
            y1, s = draw_crop(img, d, c, MARGIN, y, crop, lab, cropw)
        split_any = split_any or s
        # the bars: the search term, then the two prints
        by = y0
        text(d, (barx, by), f'"{m}"', 'x', 70, MUTED if ctl else INK, c)
        by += 100
        for pr, key in [('July 3 print', 'whole_2024-07-03'), ('Aug. 19 print', 'whole_2024-08-19')]:
            v = int(mk[m][key])
            text(d, (barx, by), pr, 'r', 70, SECOND, c)
            by += 96
            L = int((barw - 180) * v / mx)
            col = NEUTRAL if ctl else (SECOND if key.endswith('07-03') else ACCENT)
            if v:
                d.rectangle([barx, by, barx + L, by + 56], fill=col)
            else:
                d.rectangle([barx, by, barx + 4, by + 56], fill=col)
            text(d, (barx + max(L, 4) + 20, by - 6), str(v), 'N', 72, MUTED if ctl else (INK if v else ACCENT_TEXT), c)
            LAYOUT.append([c, 'mark', barx, by, L, f'{m} {pr} {v}'])
            by += 90
        y = max(y1, by) + 60
    foot = ('Counted by script in the text of each print, the Legislature\'s official file (the Legislative Counsel\'s Digest and the bill; struck-out text left out). '
            'Control: "computing cluster", words of the section the letter asked to eliminate (know-your-customer rules), stands in both prints; a made-up word counts 0 in every print. '
            'The letter as printed, at 300 dpi; its first ask typeset.' + (' Long printed lines shown in two parts.' if split_any else '') + ' Shaded: the key words.')
    y = para(d, MARGIN, y, foot, 'r', 70, W - 2 * MARGIN, MUTED, 1.2, c) + 60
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
