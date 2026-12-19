#!/usr/bin/env python3
"""card.py: draws the two cards of pack SL3 (SB 1047: what Anthropic asked California in 2024, what it asks in 2026).
  python3 -I -B build/build_cards.py --out <folder>
Writes card_1_the_timetable.png and card_2_the_two_letters_and_the_reason_given.png (upload order) and layout.tsv.
Every quotation drawn is held in claims.tsv; the dates on the bar are in dates.tsv; the month counts in counts.tsv.
The crops are read from crops/ (each printed line as cut, a PNG, with a JSON beside it); they are cut by
tools/make_company_crops.py from saved copies that are not in this entry (company documents). Crops are laid out line by
line at a scale where the printed x-height is at least 5 px at 390 wide; a printed line too wide for the card at that scale
is shown in two parts, one under the other. Needs Pillow and numpy."""
import csv, datetime, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from card_base import (Image, ImageDraw, PAPER, INK, SECOND, MUTED, HAIR, PANEL, ACCENT, ACCENT_TEXT, W, MARGIN, font, wrap,  # noqa: E402
                       LAYOUT, text, para, lay_lines, PITCH_TARGET, here, tsv, words_of, find, render, HIGHLIGHT, np)

NCARDS = 2
CARDS = ['card_1_the_timetable.png', 'card_2_the_two_letters_and_the_reason_given.png']
CW_CROP = W - 2 * 80
WINDOW = '#f3dccf'   # the accent, light: the window the August letter names

# (crop name, document of record/company_documents.tsv the crop is cut from, the claims marked, in order)
COMPANY_CROPS = [
    ('c1_july_fmd', 'july_letter', ['Q01']),
    ('c1_aug_timetable', 'aug_letter', ['Q14']),
    ('c1_dec18', 'dec18_page.rendered', ['Q31', 'Q32']),
    ('c2_aug_adoption_and_verdict', 'aug_letter', ['Q09', 'Q10', 'Q11']),
    ('c2_aug_what_stayed', 'aug_letter', ['Q12', 'Q13']),
    ('c2_aug_fmd_eliminated', 'aug_letter', ['Q17']),
    ('c2_june_transparency', 'june_essay.rendered', ['Q21']),
    ('c2_june_now', 'june_essay.rendered', ['Q22', 'Q23']),
]
# round 2: the words marked in each crop (a translucent band over these words only; everything else in the crop unshaded).
# A crop not named here is marked over its whole sentences (c2_aug_what_stayed, which no card draws: card 2 sets it in type).
KEY_WORDS = {
    'c1_july_fmd': ['Eliminate the Frontier Model Division (Section 11547.6).'],
    'c1_aug_timetable': ['(perhaps in as little as 2-3 years)', 'a prescriptive framework could make more sense'],
    'c1_dec18': ['government power to block training runs or model releases'],
    'c2_aug_adoption_and_verdict': ['halfway between our suggested version and the original bill: many of our amendments were adopted while many others were not',
                                    'its benefits likely outweigh its costs', 'However, we are not certain of this'],
    'c2_aug_fmd_eliminated': ['the FMD is eliminated'],
    'c2_june_transparency': [],
    'c2_june_now': ['now the risks are clearly here', 'It is time to go beyond transparency to more serious and binding regulation of AI.'],
}


def claims():
    return {c['claim']: c for c in tsv(here('claims.tsv'))}


def crop_sentence(ids):
    c = claims()
    return ' '.join(c[i]['quoted_passage'] for i in ids)


def load_crop(name):
    meta = json.load(open(here('crops', name + '.json'), encoding='utf-8'))
    lines = [(Image.open(here('crops', ln['file'])).convert('RGB'), ln['word_gaps_px']) for ln in meta['lines']]
    return lines, meta['page']


def key_boxes(ws, phrase):
    """The word boxes of `phrase` inside the words `ws` (the sentence's words, in reading order): [(x0, y0, x1, y1, line)].
    A word that holds more than the phrase (a trailing comma, a closing bracket) is cut by its share of letters."""
    toks = phrase.split()
    target = alnum_(phrase)
    stream, idx = '', []
    for k, w in enumerate(ws):
        a = alnum_(w[4])
        stream += a
        idx += [k] * len(a)
    j = stream.find(target)
    if j < 0 or not target:
        raise SystemExit('key words not found in the crop: ' + phrase[:60])
    a, b = idx[j], idx[j + len(target) - 1]
    out = []
    for k in range(a, b + 1):
        x0, y0, x1, y1, t, lid = ws[k]
        if k == a and t != toks[0] and t.endswith(toks[0]):
            x0 = x1 - (x1 - x0) * len(toks[0]) / len(t)
        if k == b and t != toks[-1] and t.startswith(toks[-1]):
            x1 = x0 + (x1 - x0) * len(toks[-1]) / len(t)
        out.append((x0, y0, x1, y1, lid))
    return out


def alnum_(s):
    import re as _re
    return _re.sub(r'[^a-z0-9]', '', s.lower())


def line_crops_tight(pdf, sentence, pages=None, marks=None):
    """As card_base.line_crops, but the first and the last printed line are cut at the sentence's own start and end, and
    each line is trimmed to its ink rows (plus 3 px). Round 2: only the key words `marks` (phrases inside the sentence)
    are marked (None: the whole sentence, as in round 1). Returns [(image, word gaps)], page."""
    pages = pages or words_of(pdf)
    hit = find(pages, sentence)
    if hit is None:
        raise SystemExit('crop: sentence not found on page: ' + sentence[:60])
    pi, pw, ph, ws = hit
    img = render(pdf, pi)
    s = img.width / pw
    lids = []
    for w in ws:
        if w[5] not in lids:
            lids.append(w[5])
    if marks is None:
        groups = [[(w[0], w[1], w[2], w[3], w[5]) for w in ws]]
    else:
        groups = [key_boxes(ws, m) for m in marks]
    res = []
    for k, lid in enumerate(lids):
        allw = sorted(w for w in pages[pi][2] if w[5] == lid)
        mk = sorted(w for w in ws if w[5] == lid)
        use = mk if k in (0, len(lids) - 1) else allw
        L = int(min(w[0] for w in use) * s) - 10
        R = int(max(w[2] for w in use) * s) + 10
        T = int(min(w[1] for w in allw) * s) - 1
        B = int(max(w[3] for w in allw) * s) + 2
        im = img.crop((L, T, R, B))
        # keep the ink of this printed line only: the runs of inked rows that reach into the middle half of the word boxes
        prof = (np.asarray(im.convert('L')) < 150).sum(axis=1)
        runs, st = [], None
        for yy, v in enumerate(list(prof) + [0]):
            if v and st is None:
                st = yy
            if not v and st is not None:
                runs.append((st, yy)); st = None
        h = im.height
        keep = [r for r in runs if r[1] > 0.25 * h and r[0] < 0.75 * h]
        if keep:
            im = im.crop((0, max(0, keep[0][0] - 3), im.width, min(h, keep[-1][1] + 3)))
        # round 2: the band is laid on this line's own cut only (so no band of a neighbouring line shows), one band per key
        # phrase on the line, the full height of the cut, multiplied over the pixels (every letter as dark as printed)
        bands = [[w for w in g if w[4] == lid] for g in groups]
        arr = np.asarray(im).astype(np.float32)
        for r in [b for b in bands if b]:
            x0, x1 = max(0, int(min(w[0] for w in r) * s) - 3 - L), min(im.width, int(max(w[2] for w in r) * s) + 3 - L)
            arr[:, x0:x1] *= np.array(HIGHLIGHT, dtype=np.float32) / 255.0
        im = Image.fromarray(arr.clip(0, 255).astype(np.uint8))
        gaps = sorted(int(((a2[2] + b2[0]) / 2) * s) - L for a2, b2 in zip(use, use[1:]))
        res.append((im, gaps))
    return res, pi + 1


ROW_GAP = 4
import card_base as _cb  # noqa: E402
_cb.XH_TARGET = 5.2 * W / 390   # round 2: the crops' x-height nearer the floor of 5.0 px at 390 (was 5.4), so both cards stay squarish


def kicker(d, card, n):
    text(d, (MARGIN, 110), 'CALIFORNIA, SB 1047, 2024 TO 2026', 'b', 70, MUTED, card)
    s = f'{n} / {NCARDS}'
    d.text((W - MARGIN - d.textlength(s, font=font('b', 70)), 110), s, font=font('b', 70), fill=MUTED)
    d.rectangle([MARGIN, 210, W - MARGIN, 213], fill=HAIR)


PAD = 12          # the page's own ground around the printed lines inside one crop
BORDER = '#cdc6b6'  # the hairline round each crop


def crop_box(im, d, y, name, card, label, x0=80, width=CW_CROP):
    """Round 2: one crop is ONE rectangle on the page's own ground (its colour taken from the crop's own pixels), with a
    hairline border; the printed lines (a line too wide for a phone cut in two, its parts in the order printed) stand in it
    one under the other at one pitch. Returns the y under the rectangle."""
    lines, _ = load_crop(name)
    pieces, sc = lay_lines(lines, width - 2 * PAD)
    px = np.concatenate([np.asarray(p).reshape(-1, 3) for p in pieces])
    bright = px[px.min(axis=1) > 235]
    ground = tuple(int(v) for v in np.median(bright, axis=0)) if len(bright) else (255, 255, 255)
    pitch = max(int(PITCH_TARGET), max(p.height for p in pieces) + ROW_GAP)
    h = 2 * PAD + pitch * (len(pieces) - 1) + pieces[-1].height
    rw = max(p.width for p in pieces) + 2 * PAD   # the rectangle as wide as its widest printed line, not the card
    d.rectangle([x0, y, x0 + rw, y + h], fill=ground, outline=BORDER, width=3)
    yy = y + PAD
    for p in pieces:
        im.paste(p, (x0 + PAD, yy))
        yy += pitch
    LAYOUT.append([card, 'crop', x0, y, rw, f'{label}|h={h}'])
    return y + h


def draw_crop(im, d, y, label, name, card, x0=80, width=CW_CROP):
    for ln in wrap(d, label, font('b', 70), W - 2 * MARGIN):
        text(d, (MARGIN, y), ln, 'b', 70, ACCENT_TEXT, card); y += 78
    y += 4
    y = crop_box(im, d, y, name, card, label, x0, width)
    return y + 20


# ------------------------------------------------------------------ card 1: the timetable
T0, T1 = datetime.date(2024, 7, 1), datetime.date(2027, 9, 1)
BX0, BX1 = MARGIN, W - MARGIN


def bx(day):
    return int(BX0 + (day - T0).days / (T1 - T0).days * (BX1 - BX0))


# the marks on the bar: (date or (first, last day), label date, who, quotation drawn, claim holding it, above?, label x)
MARKS = [
    (datetime.date(2024, 7, 23), 'July 23, 2024', 'Anthropic\'s letter to the Assembly:', 'Eliminate the Frontier Model Division', 'Q01', True, MARGIN),
    (datetime.date(2024, 8, 21), 'Aug. 21, 2024', 'Its chief executive\'s letter:', 'perhaps in as little as 2-3 years', 'Q14', False, MARGIN),
    (datetime.date(2025, 9, 8), 'Sept. 8, 2025', 'Anthropic endorses SB 53:', '... disclosure requirements rather than the prescriptive technical mandates that plagued last year\'s efforts.', 'Q19', True, 1060),
    ((datetime.date(2026, 6, 1), datetime.date(2026, 6, 30)), 'June 2026', 'Its chief executive\'s essay:', 'It is time to go beyond transparency', 'Q23', False, 1110),
    (datetime.date(2026, 12, 18), 'Dec. 18, 2026', 'Anthropic\'s page:', 'government power to block training runs or model releases', 'Q32', True, W - MARGIN - 840),
]
LABEL_W = 840
BAR_PX = 76   # round 2: the bar's labels at 76 px, so their x-height is at least 5 px at 390 (at 70 px it measured 4.68)


def label_lines(d, m):
    lw = 950 if m[4] in ('Q19', 'Q14', 'Q23') else LABEL_W   # round 2: the labels under the bar as wide as the one above it
    return ([(m[1], 'x', INK)] + [(ln, 'r', SECOND) for ln in wrap(d, m[2], font('r', BAR_PX), lw)] +
            [(ln, 'r', INK) for ln in wrap(d, '"' + m[3] + '"', font('r', BAR_PX), lw)])


def mark_x(m):
    return bx(m[0]) if not isinstance(m[0], tuple) else (bx(m[0][0]) + bx(m[0][1])) // 2


def card1(out):
    c = 'card1'
    H = int(os.environ.get("CARD_H_DEBUG", 3750))
    im = Image.new('RGB', (W, H), PAPER)
    d = ImageDraw.Draw(im)
    kicker(d, c, 1)
    head = ('2024: Anthropic asked California to eliminate the Frontier Model Division, which its letter called "a new state agency". '
            '2026: Anthropic supports government power to block training runs or model releases.')
    y = para(d, MARGIN, 250, head, 'h', 87, W - 2 * MARGIN, INK, 1.06, c) + 20
    cnt = {r['what']: r for r in tsv(here('counts.tsv'))}
    rm = int(cnt['Aug. 21, 2024 to Dec. 18, 2026 rounded to the nearest whole month, in months (card 1: "2 years and 4 months"; texts: "two years and four months")']['count'])
    sub = (f'Its chief executive, 2024: a prescriptive framework could make more sense "perhaps in as little as 2-3 years". '
           f'Anthropic\'s Dec. 18, 2026 page came {rm // 12} years and {rm % 12} months later.')
    y = para(d, MARGIN, y, sub, 'b', 72, W - 2 * MARGIN, ACCENT_TEXT, 1.14, c) + 24
    LH = int(BAR_PX * 1.1)
    above = [m for m in MARKS if m[5]]
    below = [m for m in MARKS if not m[5]]
    ha = max(len(label_lines(d, m)) for m in above) * LH
    bar_y = y + ha + 40
    BH = 120
    d.rectangle([BX0, bar_y, BX1, bar_y + BH], fill=PANEL)
    w0, w1 = bx(datetime.date(2026, 8, 21)), bx(datetime.date(2027, 8, 21))
    d.rectangle([w0, bar_y, w1, bar_y + BH], fill=WINDOW)
    d.rectangle([w0, bar_y, w0 + 5, bar_y + BH], fill=ACCENT)
    d.rectangle([w1 - 5, bar_y, w1, bar_y + BH], fill=ACCENT)
    LAYOUT.append([c, 'window', w0, bar_y, w1 - w0, '2026-08-21 to 2027-08-21'])
    for yr in (2025, 2026):
        xt = bx(datetime.date(yr, 1, 1))
        d.rectangle([xt - 2, bar_y, xt + 2, bar_y + BH], fill=MUTED)
        text(d, (xt + 14, bar_y + 22), str(yr), 'b', 70, MUTED, c)
    xt = bx(datetime.date(2027, 1, 1))
    d.rectangle([xt - 2, bar_y, xt + 2, bar_y + BH], fill=MUTED)
    text(d, (bx(datetime.date(2024, 8, 21)) + 50, bar_y + 22), '2024', 'b', 70, MUTED, c)
    for m in above:
        ls = label_lines(d, m)
        xm = mark_x(m)
        ly = bar_y - 30 - len(ls) * LH
        for s, k, f in ls:
            text(d, (m[6], ly), s, k, BAR_PX, f, c); ly += LH
        d.rectangle([xm - 3, bar_y - 24, xm + 3, bar_y + BH // 2], fill=INK)
    yb = bar_y + BH + 30
    hb = 0
    for m in below:
        ls = label_lines(d, m)
        xm = mark_x(m)
        d.rectangle([xm - 3, bar_y + BH // 2, xm + 3, yb - 4], fill=INK)
        ly = yb
        for s, k, f in ls:
            text(d, (m[6], ly), s, k, BAR_PX, f, c); ly += LH
        hb = max(hb, ly - yb)
    wl = ['2 to 3 years after', 'the August letter']
    ww = max(d.textlength(t, font=font('b', BAR_PX)) for t in wl)
    ly = yb
    for t in wl:
        text(d, (W - MARGIN - int(ww), ly), t, 'b', BAR_PX, ACCENT_TEXT, c); ly += LH
    d.rectangle([(w0 + w1) // 2 + 120 - 3, bar_y + BH, (w0 + w1) // 2 + 120 + 3, yb - 4], fill=ACCENT)
    hb = max(hb, ly - yb)
    for m in MARKS:
        xm = mark_x(m)
        if True:  # round 2: every mark round, June 2026 too (its label "June 2026" and the foot say it prints no day)
            d.ellipse([xm - 28, bar_y + BH // 2 - 28, xm + 28, bar_y + BH // 2 + 28], fill=ACCENT if m[4] in ('Q14', 'Q32') else INK)
        LAYOUT.append([c, 'mark', xm, bar_y + BH // 2, 0, f'{m[1]}|{m[4]}'])
    y = yb + hb + 30
    d.rectangle([MARGIN, y, W - MARGIN, y + 3], fill=HAIR)
    y += 30
    y = draw_crop(im, d, y, 'July 23, 2024. Letter signed by Anthropic\'s State and Local Policy Lead, p. 5', 'c1_july_fmd', c)
    y = draw_crop(im, d, y, 'Aug. 21, 2024. To Governor Newsom, signed by Dario Amodei, chief executive, p. 4', 'c1_aug_timetable', c)
    y = draw_crop(im, d, y, 'Dec. 18, 2026. Anthropic\'s page; "These steps" are limits on its own work', 'c1_dec18', c)
    months = cnt['whole calendar months from August 2024 (the August letter) to June 2026 (the essay, which prints no day)']['count']
    foot = ('Orange: the letter that named the time and the page that came inside it; black: the other dated documents. '
            f'June 2026 (the essay prints no day) is {months} months after August 2024, counted from the printed months. '
            'The July letter is a copy hosted by DocumentCloud, a third party. Web pages rendered from saved copies; '
            'long printed lines in two parts.')
    y = para(d, MARGIN, y - 4, foot, 'r', 70, W - 2 * MARGIN, MUTED, 1.1, c)
    if y + 60 > H:
        raise SystemExit(f'card 1: content runs to {y + 60} px, over {H}')
    im.crop((0, 0, W, y + 60)).save(os.path.join(out, CARDS[0]))


# ------------------------------------------------------------------ card 2: the two letters and the reason given
def card2(out):
    c = 'card2'
    H = int(os.environ.get("CARD_H_DEBUG", 3750))
    im = Image.new('RGB', (W, H), PAPER)
    d = ImageDraw.Draw(im)
    kicker(d, c, 2)
    heads = ['Anthropic, August 2024: the amended bill was "halfway between our suggested version and the original bill".',
             'June 2026: "now the risks are clearly here."']
    y = 250
    for hd in heads:
        y = para(d, MARGIN, y, hd, 'h', 88, W - 2 * MARGIN, INK, 1.06, c) + 8
    y += 12
    # the count panel: the July letter's 17 asks, as marks (no mark says what became of any ask)
    cnt = {r['what']: r for r in tsv(here('counts.tsv'))}
    nask = int(cnt['asks in the July letter, the two two-part bullets split']['count'])
    nb = int(cnt['bullets in the July letter\'s two lists of changes']['count'])
    sq, gap = 60, 16
    x = MARGIN
    for i in range(nask):
        d.rectangle([x, y + 8, x + sq, y + 8 + sq], fill=SECOND)  # round 2: solid, the neutral ink
        x += sq + gap
    LAYOUT.append([c, 'count', MARGIN, y, nask, 'asks in the July 23, 2024 letter'])
    text(d, (x + 24, y - 6), f'{nask} asks in the July 23, 2024 letter', 'x', 76, INK, c)
    y += 92
    y = para(d, MARGIN, y, f'The July letter\'s {nb} listed changes, two of them in two parts. Then the August letter:', 'r', 70, W - 2 * MARGIN, SECOND, 1.12, c) + 14
    y = draw_crop(im, d, y, 'Aug. 21, 2024. Letter to Governor Newsom signed by Dario Amodei, p. 1', 'c2_aug_adoption_and_verdict', c)
    y = draw_crop(im, d, y, 'The same letter, p. 3', 'c2_aug_fmd_eliminated', c)
    y = draw_crop(im, d, y, 'June 2026. Dario Amodei, "Policy on the AI Exponential"', 'c2_june_transparency', c)
    y -= 6
    for ln in wrap(d, 'The next paragraph opens:', font('b', 70), W - 2 * MARGIN):
        text(d, (MARGIN, y), ln, 'b', 70, ACCENT_TEXT, c); y += 80
    y += 12
    y = crop_box(im, d, y, 'c2_june_now', c, 'the same essay, the next paragraph') + 20
    fn = claims()['Q24']['quoted_passage']
    y = para(d, MARGIN, y, 'Its footnote 2: "' + fn + '"', 'r', 70, W - 2 * MARGIN, INK, 1.1, c) + 6
    foot = 'SB 1047 was vetoed on Sept. 29, 2024 (official history). The essay rendered from its saved copy; long lines split in two.'
    y = para(d, MARGIN, y, foot, 'r', 70, W - 2 * MARGIN, MUTED, 1.12, c)
    if y + 60 > H:
        raise SystemExit(f'card 2: content runs to {y + 60} px, over {H}')
    im.crop((0, 0, W, y + 60)).save(os.path.join(out, CARDS[1]))


def draw_all(out):
    del LAYOUT[:]
    card1(out)
    card2(out)
    with open(os.path.join(out, 'layout.tsv'), 'w', encoding='utf-8') as f:
        f.write('card\tkind\tx\ty\tsize\ttext\n')
        for r in LAYOUT:
            f.write('\t'.join(str(v) for v in r) + '\n')
