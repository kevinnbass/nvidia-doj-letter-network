#!/usr/bin/env python3
"""card.py: draws the one card of this entry from ranked.tsv, counts.tsv and crops/ (the look and helpers of the entry SL5's card.py).
  python3 -I -B build/build_cards.py --out <folder>
Writes the card and layout.tsv (every text, bar and crop drawn, with its place). Needs Pillow."""
import csv, json, os
from PIL import Image, ImageDraw, ImageFont

PAPER, INK, SECOND, MUTED, HAIR, ACCENT, ACCENT_TEXT = '#faf9f5', '#141413', '#4a4843', '#77736a', '#e1dcd0', '#c96442', '#9a3e20'
GREY = '#8a867d'
W, MARGIN = 3000, 110
FONT_FILES = {'inter': 'inter.woff2', 'newsreader': 'newsreader.woff2'}
WEIGHTS = {'r': ('inter', 400), 'b': ('inter', 600), 'x': ('inter', 700), 'h': ('newsreader', 650), 'N': ('newsreader', 700)}
CARD = 'card_1_the_bills_on_the_secure_ai_projects_list_against_californias_law.png'
XH_TARGET = 5.15 * W / 390
LAYOUT = []


def here(*p):
    return os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), *p)


def tsv(path):
    with open(path, encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE))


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


def wrap(d, s, fnt, width):
    lines, cur = [], ''
    for w in s.split(' '):  # a no-break space keeps "2 of 24" on one line
        t = (cur + ' ' + w).strip(' ')
        if d.textlength(t, font=fnt) <= width or not cur:
            cur = t
        else:
            lines.append(cur); cur = w
    if cur:
        lines.append(cur)
    return lines


def text(d, xy, s, kind, size, fill=INK):
    d.text(xy, s, font=font(kind, size), fill=fill)
    LAYOUT.append(['card1', 'text', int(xy[0]), int(xy[1]), size, s])


def para(d, x, y, s, kind, size, width, fill=INK, lh=1.25):
    for ln in wrap(d, s, font(kind, size), width):
        text(d, (x, y), ln, kind, size, fill)
        y += int(size * lh)
    return y


def put_crop(img, d, name, x, y, width, label):
    meta = json.load(open(here('crops', name + '.json'), encoding='utf-8'))
    y = para(d, x, y, label, 'r', 70, width, SECOND, 1.08) + 6
    im = Image.open(here('crops', meta['file'])).convert('RGB')
    sc = (width - 6) / im.width
    im = im.resize((round(im.width * sc), round(im.height * sc)), Image.LANCZOS)
    img.paste(im, (x + 3, y + 3))
    d.rectangle([x, y, x + im.width + 5, y + im.height + 5], outline=HAIR, width=3)
    LAYOUT.append(['card1', 'crop', x + 3, y + 3, im.width, f"{name}|xh={meta['x_height_px_as_cut'] * sc:.1f}|pitch={im.height / meta['printed_lines']:.1f}|lines={meta['printed_lines']}|h={im.height}"])
    return y + im.height + 6


def n(c, k):
    return int(c[k]['value'])


def draw_all(out):
    c = {r['key']: r for r in tsv(here('counts.tsv'))}
    rows = tsv(here('ranked.tsv'))
    LAYOUT.clear()
    H = 4400
    im = Image.new('RGB', (W, H), PAPER)
    d = ImageDraw.Draw(im)
    lw = n(c, 'laws_outside_california')
    head = ('The Secure AI Project says it has "advised on and promoted" state AI bills, and lists %d. Outside California, %s are now law, '
            "about half in the words of California's AI safety law." % (n(c, 'list_rows'), {2: 'two'}.get(lw, str(lw))))
    y = para(d, MARGIN, 84, head, 'h', 104, W - 2 * MARGIN, INK, 1.06) + 26
    y = put_crop(im, d, 'c1_list_advised_on_and_promoted', MARGIN, y, W - 2 * MARGIN, 'Secure AI Project, "Bills We Support (updated 8 December 2026)", saved Dec. 10, 2026') + 20
    y = put_crop(im, d, 'c2_list_nine_states', MARGIN, y, W - 2 * MARGIN, 'The same page, its next sentence') + 28
    d.rectangle([MARGIN, y, W - MARGIN, y + 3], fill=HAIR); y += 22
    y = para(d, MARGIN, y, 'Sentences and numbered items in "the same words" as California\'s SB 53', 'b', 70, W - 2 * MARGIN, MUTED, 1.1) + 16
    BW = 1500
    for r in rows:
        if r['kind'] != 'frontier':
            continue
        same, tot = int(r['same']), int(r['total'])
        name = f"{r['state']}, {r['name_as_the_list_names_it']}"
        f1, f2 = font('x', 76), font('r', 70)
        nx = d.textlength(name, font=f1)
        text(d, (MARGIN, y), name, 'x', 76, INK)
        st = r['status_short']
        if nx + 40 + d.textlength(st, font=f2) <= W - 2 * MARGIN:
            text(d, (MARGIN + nx + 40, y + 6), st, 'r', 70, SECOND); y += 100
        else:
            y += 90; y = para(d, MARGIN, y, st, 'r', 70, W - 2 * MARGIN, SECOND, 1.1) + 16
        d.rectangle([MARGIN, y, MARGIN + BW, y + 44], fill=HAIR)
        w1 = round(BW * same / tot)
        d.rectangle([MARGIN, y, MARGIN + w1, y + 44], fill=ACCENT)
        LAYOUT.append(['card1', 'bar', MARGIN, y, w1, f"{r['key']}:same={same}:total={tot}"])
        text(d, (MARGIN + BW + 40, y - 22), f'{same} of {tot}', 'x', 84, ACCENT_TEXT)
        y += 62
        if r['key'] == 'ma':
            text(d, (MARGIN, y - 6), f"an earlier Massachusetts text, S. 2630: {n(c, 's2630_same')} of {n(c, 's2630_total')}", 'r', 70, SECOND)
            y += 84
        y += 12
    d.rectangle([MARGIN, y, W - MARGIN, y + 3], fill=HAIR); y += 22
    oth = {r['key']: r for r in rows}
    y = para(d, MARGIN, y, ('California: the list names the law itself (the base of this count) and two 2027 bills that amend it. Three listed bills are of another kind (gene synthesis; whistleblower protections): '
                            f"{oth['ab1864']['same']}\u00a0of\u00a0{oth['ab1864']['total']}, {oth['a3283']['same']}\u00a0of\u00a0{oth['a3283']['total']}, "
                            f"{oth['co']['same']}\u00a0of\u00a0{oth['co']['total']}."), 'r', 70, W - 2 * MARGIN, GREY, 1.1) + 14
    d.rectangle([MARGIN, y, W - MARGIN, y + 3], fill=HAIR); y += 20
    y = para(d, MARGIN, y, ('"The same words": 90%% or more of a sentence\'s or item\'s words in runs of six or more, in order, as in SB 53. '
                            "New York's and Illinois' names and offices read as California's, as the rule fixes; other States' as printed. "
                            'The list says "nine states"; its table has %d rows in %d States (New Jersey\'s bill is in the table, not in the sentence). '
                            'The count shows which words two official texts share, and nothing on who wrote either.')
             % (n(c, 'list_rows'), n(c, 'list_states_in_table')), 'r', 70, W - 2 * MARGIN, MUTED, 1.1)
    if y + 60 > H:
        raise SystemExit(f'the card runs to {y + 60} px')
    im.crop((0, 0, W, y + 60)).save(os.path.join(out, CARD))
    with open(os.path.join(out, 'layout.tsv'), 'w', encoding='utf-8') as f:
        f.write('card\tkind\tx\ty\tsize_or_width\ttext\n')
        for r in LAYOUT:
            f.write('\t'.join(str(x) for x in r) + '\n')
