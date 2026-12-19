#!/usr/bin/env python3
"""card.py: draws the three cards of this entry from counts.tsv, tables/ and crops/ (the helpers are the posted entries SL4's and SL8's).
  python3 -I -B build/build_cards.py --out <folder>
Writes the cards named in CARDS (upload order) and layout.tsv (every text, bar and crop drawn, with its place).
Crops are read from crops/ (one PNG per crop, a JSON beside it; tools/make_crops.py makes them). On the card a crop is set whole,
at the scale that brings its printed x-height to XH_TARGET (over 5 px at 390 px wide), with a hairline border. Needs Pillow, numpy."""
import csv, json, os, re, subprocess, tempfile, html as _html
from PIL import Image, ImageDraw, ImageFont
import numpy as np

PAPER, INK, SECOND, MUTED, HAIR, PANEL, ACCENT, ACCENT_TEXT = (
    '#faf9f5', '#141413', '#4a4843', '#77736a', '#e1dcd0', '#eeebe2', '#c96442', '#9a3e20')
LIGHT = '#e8b39d'   # the lighter step of the accent ("mostly the same words")
HIGHLIGHT = (244, 208, 188)
W, MARGIN = 3000, 135
MIN_PX = 70  # every text at least 9 px tall at 390 px wide (70 * 390 / 3000 = 9.1; FIX I2)
FONT_FILES = {'inter': 'inter.woff2', 'newsreader': 'newsreader.woff2'}
WEIGHTS = {'r': ('inter', 400), 'b': ('inter', 600), 'x': ('inter', 700), 'h': ('newsreader', 650), 'N': ('newsreader', 700)}
CARDS = ['card_1_illinois_print_by_print_the_share_in_californias_words.png', 'card_2_calcompute_and_ilcompute.png',
         'card_3_which_california_text.png']
KICKS = {1: "ILLINOIS' AI SAFETY LAW, PRINT BY PRINT", 2: "ILLINOIS' AI SAFETY LAW: CALCOMPUTE AND ILCOMPUTE",
         3: "ILLINOIS' AI SAFETY LAW: WHICH CALIFORNIA TEXT"}


def here(*p):
    return os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), *p)


def tsv(path):
    with open(path, encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE, escapechar='\\'))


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


LAYOUT = []


def text(d, xy, s, kind, size, fill=INK, card=''):
    size = max(size, MIN_PX)
    d.text(xy, s, font=font(kind, size), fill=fill)
    LAYOUT.append([card, 'text', int(xy[0]), int(xy[1]), size, s])


def para(d, x, y, s, kind, size, width, fill=INK, lh=1.25, card=''):
    size = max(size, MIN_PX)
    for ln in wrap(d, s, font(kind, size), width):
        text(d, (x, y), ln, kind, size, fill, card)
        y += int(size * lh)
    return y


def kicker(d, card, n):
    text(d, (MARGIN, 110), KICKS[n], 'b', 70, MUTED, card)
    s = f'{n} / {len(CARDS)}'
    d.text((W - MARGIN - d.textlength(s, font=font('b', 70)), 110), s, font=font('b', 70), fill=MUTED)
    d.rectangle([MARGIN, 210, W - MARGIN, 213], fill=HAIR)


# ------------------------------------------------------------------ crop tools (used by tools/make_crops.py and the ladder)
def words_of(pdf):
    tmp = tempfile.mkdtemp()
    h = os.path.join(tmp, 'b.html')
    subprocess.run(['pdftotext', '-bbox-layout', pdf, h], check=True)
    s = open(h, encoding='utf-8').read()
    pages = []
    for pm in re.finditer(r'<page width="([\d.]+)" height="([\d.]+)">(.*?)</page>', s, re.S):
        ws = []
        for lm in re.finditer(r'<line[^>]*>(.*?)</line>', pm.group(3), re.S):
            lid = lm.start()
            for wm in re.finditer(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>', lm.group(1)):
                ws.append((float(wm.group(1)), float(wm.group(2)), float(wm.group(3)), float(wm.group(4)), _html.unescape(wm.group(5)), lid))
        pages.append((float(pm.group(1)), float(pm.group(2)), ws))
    return pages


def alnum(s):
    return re.sub(r'[^a-z0-9]', '', s.lower())


def find(pages, sentence):
    """The words of a page that hold the sentence (margin line numbers and footnote numbers left out of both sides)."""
    target = alnum(' '.join(t for t in sentence.split() if not t.strip('().,').isdigit()))
    for pi, (pw, ph, ws) in enumerate(pages):
        stream, idx = '', []
        for k, w in enumerate(ws):
            a = '' if w[4].strip('().,').isdigit() else alnum(w[4])
            stream += a
            idx += [k] * len(a)
        j = stream.find(target)
        if j >= 0:
            return pi, pw, ph, ws[idx[j]:idx[j + len(target) - 1] + 1]
    return None


def render(pdf, page, dpi=300):
    tmp = tempfile.mkdtemp()
    subprocess.run(['pdftoppm', '-r', str(dpi), '-f', str(page + 1), '-l', str(page + 1), '-png', pdf, os.path.join(tmp, 'p')], check=True)
    f = [x for x in os.listdir(tmp) if x.endswith('.png')][0]
    return Image.open(os.path.join(tmp, f)).convert('RGB')


XH_MIN, PITCH_MIN = 5.0, 11.0        # at 390 px wide
XH_TARGET = 5.15 * W / 390            # x-height drawn on the card, in card pixels


def measure(img, x0=0, y0=0, x1=None, y1=None, th=110):
    """x-height (median core height of the text lines) and the smallest line pitch, in the image's pixels."""
    g = img.convert('L')
    x1 = g.width if x1 is None else x1
    y1 = g.height if y1 is None else y1
    a = np.asarray(g.crop((x0, y0, x1, y1))) < th
    prof = a.sum(axis=1)
    prof[prof > 0.9 * a.shape[1]] = 0  # a rule or an underline across the crop is not a line of text
    longest = np.zeros(len(prof), dtype=int)
    for i in np.nonzero(prof)[0]:
        dd = np.diff(np.concatenate(([0], a[i].astype(np.int8), [0])))
        longest[i] = (np.nonzero(dd == -1)[0] - np.nonzero(dd == 1)[0]).max()
    prof[longest > 0.12 * a.shape[1]] = 0  # an underline row: one dark run longer than any letter
    runs, s = [], None
    for y, v in enumerate(prof):
        if v > 0 and s is None:
            s = y
        if v == 0 and s is not None:
            runs.append((s, y)); s = None
    if s is not None:
        runs.append((s, len(prof)))
    xs, tops = [], []
    peaks = sorted(prof[s:e].max() for s, e in runs) or [0]
    floor = 0.2 * peaks[len(peaks) // 2]
    tall = max((e - s for s, e in runs), default=0)
    for s, e in runs:
        if e - s < 6 or e - s < 0.3 * tall or prof[s:e].max() < floor:  # a thin band (an underline) is not a line
            continue
        m = prof[s:e].max()
        core = [y for y in range(s, e) if prof[y] >= 0.4 * m]
        xs.append(core[-1] - core[0] + 1); tops.append((core[0] + core[-1]) / 2)  # pitch between x-height bands
    xs.sort()
    pitch = round(min((b2 - a2 for a2, b2 in zip(tops, tops[1:])), default=0))
    return (xs[len(xs) // 2] if xs else 0), pitch, len(xs)


CROP_AVAIL = W - 2 * MARGIN - 6   # the widest a crop may be drawn, in card pixels


def crop_meta(name):
    return json.load(open(here('crops', name + '.json'), encoding='utf-8'))


def put_crop(img, d, card, name, x, y, width, label=None, label_size=70):
    """A crop, whole, its label above it, a hairline around it. Returns the y under it."""
    meta = crop_meta(name)
    lab = label or meta['label']
    y = para(d, x, y, lab, 'b', label_size, width, SECOND, 1.08, card) + 6
    im = Image.open(here('crops', meta['file'])).convert('RGB')
    sc = min(XH_TARGET / meta['x_height_px_as_cut'], (width - 6) / im.width)
    im = im.resize((round(im.width * sc), round(im.height * sc)), Image.LANCZOS)
    img.paste(im, (x + 3, y + 3))
    d.rectangle([x, y, x + im.width + 5, y + im.height + 5], outline=HAIR, width=3)
    h = im.height + 6
    LAYOUT.append([card, 'crop', x + 3, y + 3, im.width, f"{name}|{meta['passage'][:60]}|h={im.height}"])
    return y + h



# ------------------------------------------------------------------ the crops (tools/make_crops.py reads this list)
# every crop is of a government document held whole in pages/; marks: the words that stand in BOTH passages of a pair in runs of
# six or more words in the same order, word for word (case and punctuation aside), computed by tools/make_crops.py
CA_CHP = dict(file='pages/california/plain/CA-SB53-2025-CHP.plain.pdf', source_file='pages/california/CA-SB53-2025-CHP.xml',
              how="the Legislature's official XML of SB 53 as chaptered set as plain HTML (tools/sb53_plain_html.py, the posted entry SL4's), "
                  "printed to PDF by headless Chrome, rendered by pdftoppm at 300 dpi")
CA_0905 = dict(file='pages/california/plain/PRINT__2025-09-05__Amended_Assembly__version_92.plain.pdf',
               source_file='pages/california/PRINT__2025-09-05__Amended_Assembly__version_92.xml',
               how="the print's official XML set as plain HTML (build/plain_print.py), printed to PDF by headless Chrome, rendered by pdftoppm at 300 dpi")
IL_3312 = dict(file='pages/illinois_prints/il_sb3312_introduced.pdf', source_file='pages/illinois_prints/il_sb3312_introduced.pdf',
               how='the Illinois General Assembly\'s PDF as printed, rendered by pdftoppm at 300 dpi')
CA_CONSORTIUM = ('There is hereby established within the Government Operations Agency a consortium that shall develop, pursuant to this '
                 'section, a framework for the creation of a public cloud computing cluster to be known as \u201cCalCompute.\u201d')
IL_CONSORTIUM = ('There is hereby established within the Department of Innovation and Technology a consortium that shall develop, '
                 'pursuant to this Section, a framework for the creation of a public cloud computing cluster to be known as ILCompute.')
REVIEW = 'A large frontier developer shall review and, as appropriate, update its frontier AI framework at least once per year.'
CROPS = [
    dict(name='c2_ca_calcompute', card=2, source='gov', **CA_CHP, pair=IL_CONSORTIUM, lines='none',
         label="California's law (SB 53, approved Sept. 29, 2025), Government Code section 11546.8(a), set from the Legislature's official XML",
         passage=CA_CONSORTIUM, unmark=('CalCompute',)),
    dict(name='c2_il_ilcompute', card=2, source='gov', **IL_3312, pair=CA_CONSORTIUM, lines='margin',
         label="Illinois SB 3312 as introduced Feb. 3, 2026, Section 30(a), page {pp}, lines {l1} to {l2}",
         passage=IL_CONSORTIUM, unmark=('ILCompute',)),
    dict(name='c3_ca_0905', card=3, source='gov', **CA_0905, pair=REVIEW, lines='none',
         label="California's SB 53 as amended Sept. 5, 2025, section 22757.12(b)(1), set from the Legislature's official XML",
         passage=REVIEW),
    dict(name='c3_il_3312', card=3, source='gov', **IL_3312, pair=REVIEW, lines='margin',
         label="Illinois SB 3312 as introduced Feb. 3, 2026, Section 10(b)(1), page {pp}, lines {l1} to {l2}",
         passage=REVIEW),
]


def crop_label(name):
    meta = crop_meta(name)
    return meta['label'].format(pp=meta.get('printed_page', ''), l1=meta.get('printed_line_of_first_line', ''), l2=meta.get('printed_line_of_last_line', ''))


def split_note(names):
    return ' Long printed lines shown in two parts.' if any(crop_meta(nm)['long_lines_in_two_parts'] for nm in names) else ''


# ------------------------------------------------------------------ the cards
def C():
    return {r['key']: r for r in tsv(here('counts.tsv'))}


def n(c, k):
    return int(c[k]['value'])


def new_card(k):
    im = Image.new('RGB', (W, 3750), PAPER)
    d = ImageDraw.Draw(im)
    kicker(d, f'card{k}', k)
    return im, d, f'card{k}'


def finish(im, y, k):
    if y + 50 > 3750:
        raise SystemExit(f'card {k} runs to {y + 50} px')
    im.crop((0, 0, W, y + 50)).save(os.path.join(OUT[0], CARDS[k - 1]))


OUT = ['']
# the line of time: (short date as the page prints it, what, kind, key of the print in counts.tsv or '')
TIMELINE = [
    ('Feb. 7, 2025', 'HB 3506, filed by Rep. Daniel Didech', 'print', 'HB3506'),
    ('Sept. 29, 2025', "California's Governor approves SB 53, the state's AI safety law", 'ca', ''),
    ('Jan. 29, 2026', 'HB 4705, filed by Rep. Daniel Didech', 'print', 'HB4705'),
    ('Feb. 3, 2026', 'SB 3312, introduced by Sen. Mary Edly-Allen', 'print', 'SB3312'),
    ('May 11, 2026', 'SB 315, Senate Floor Amendment No. 1, filed by Sen. Mary Edly-Allen', 'print', 'SB315_FA1'),
    ('May 19, 2026', 'Senate Floor Amendment No. 2, filed by Sen. Mary Edly-Allen', 'print', 'SB315_FA2'),
    ('May 29, 2026', 'SB 315 passes both houses (bar: the law as published, Public Act 104-0538)', 'print', 'PA104_0538'),
    ('July 6, 2026', "Illinois' Governor approves it", 'il', ''),
]


def card1():
    c = C()
    im, d, cd = new_card(1)
    head = (f"In February 2026, an Illinois Senate bill held {n(c, 'SB3312_same')} of its {n(c, 'SB3312_units')} sentences and numbered items in the words of "
            f"California's AI safety law. The law Illinois approved in July holds {n(c, 'PA104_0538_same')} of {n(c, 'PA104_0538_units')}.")
    y = para(d, MARGIN, 250, head, 'h', 100, W - 2 * MARGIN, INK, 1.08, cd) + 50
    d.rectangle([MARGIN, y + 14, MARGIN + 16, y + 170], fill=ACCENT)
    big = f"{n(c, 'SB3312_same')} of {n(c, 'SB3312_units')}"
    text(d, (MARGIN + 46, y - 14), big, 'N', 170, ACCENT_TEXT, cd)
    bx = MARGIN + 46 + d.textlength(big, font=font('N', 170)) + 50
    yy = para(d, bx, y + 10, "sentences and numbered items of SB 3312, introduced Feb. 3, 2026, stand in the same words as California's law.",
              'b', 70, W - MARGIN - bx, SECOND, 1.1, cd)
    y = max(yy, y + 175) + 20
    d.rectangle([MARGIN, y, W - MARGIN, y + 3], fill=HAIR)
    y += 24
    XD, XL, XT, XB = MARGIN, MARGIN + 520, MARGIN + 580, 1700
    BW = W - MARGIN - XB - 330
    text(d, (XB, y), "In the same words as California's law", 'b', 66, SECOND, cd)
    y += 100
    top = y
    centres = []
    for short, what, kind, key in TIMELINE:
        ink = ACCENT_TEXT if kind == 'ca' else (INK if kind == 'print' else SECOND)
        kd = 'x' if kind != 'print' else 'b'
        lines = wrap(d, what, font(kd, 70), XB - XT - 50)
        rh = max(len(lines) * 80, 90) + 30
        text(d, (XD, y), short, 'x', 66, ink, cd)
        yy = y
        for ln in lines:
            text(d, (XT, yy), ln, kd, 70, ink, cd); yy += 80
        centres.append((y + 36, kind))
        if key:
            same, tot = n(c, key + '_same'), n(c, key + '_units')
            d.rectangle([XB, y + 10, XB + BW, y + 66], fill=PANEL)
            bw = round(BW * same / tot)
            d.rectangle([XB, y + 10, XB + bw, y + 66], fill=ACCENT)
            LAYOUT.append([cd, 'bar', XB, y + 10, bw, f'{key}:the same words={same} of {tot}'])
            text(d, (XB + BW + 24, y - 2), f'{same} of {tot}', 'x', 66, ACCENT_TEXT if key == 'SB3312' else INK, cd)
        y += rh
    d.rectangle([XL - 3, top + 20, XL + 3, y - 70], fill=SECOND)
    for cy, kind in centres:
        r = 22 if kind != 'print' else 15
        col = ACCENT if kind == 'ca' else (INK if kind == 'print' else SECOND)
        d.ellipse([XL - r, cy - r, XL + r, cy + r], fill=col)
    d.rectangle([MARGIN, y, W - MARGIN, y + 3], fill=HAIR)
    y += 22
    rule = ("The rule: a print is cut into sentences and numbered items; one stands in \"the same words\" when 90% or more of its words "
            "lie in runs of six or more words, in the same order, in one sentence of California's law as approved. "
            "State names and the emergency office's name are read alike.")
    y = para(d, MARGIN, y, rule, 'b', 66, W - 2 * MARGIN, INK, 1.12, cd) + 16
    foot = ("Counted in each print: the whole new Act it would enact; sections that amend other Illinois laws are left out. "
            "SB 3312's 134 include its computing-consortium section. "
            "Senate Floor Amendments No. 3 and No. 4 (filed May 20 and 21, 2026), also adopted, are not counted (not held). "
            "HB 4705 is another Act that also covers chatbots; SB 3261, filed Feb. 3, 2026, holds its text. "
            "Dates and sponsors as the General Assembly's pages print them. Prints: the Illinois General Assembly's; "
            "California's law: the Legislature's official file.")
    y = para(d, MARGIN, y, foot, 'r', 62, W - 2 * MARGIN, MUTED, 1.12, cd)
    finish(im, y, 1)


def squares(d, cd, x, y, cnt, col, size=60, gap=12, per_row=28):
    for i in range(cnt):
        xx = x + (i % per_row) * (size + gap)
        yy = y + (i // per_row) * (size + gap)
        d.rectangle([xx, yy, xx + size, yy + size], fill=col)
    return x + min(cnt, per_row) * (size + gap)


def card2():
    c = C()
    im, d, cd = new_card(2)
    y = para(d, MARGIN, 250, "California's law calls for a public cloud computing cluster to be known as \u201cCalCompute.\u201d "
             "The Illinois Senate bill of February 2026 called for one to be known as ILCompute.",
             'h', 84, W - 2 * MARGIN, INK, 1.06, cd) + 8
    for nm in ('c2_ca_calcompute', 'c2_il_ilcompute'):
        d.rectangle([MARGIN, y, W - MARGIN, y + 3], fill=HAIR)
        y += 12
        y = put_crop(im, d, cd, nm, MARGIN, y, W - 2 * MARGIN, label=crop_label(nm), label_size=70) + 10
    d.rectangle([MARGIN, y, W - MARGIN, y + 3], fill=HAIR)
    y += 14
    tot, same, mostly = n(c, 'ilc_units'), n(c, 'ilc_same'), n(c, 'ilc_mostly')
    rest = tot - same - mostly
    y = para(d, MARGIN, y, f"SB 3312's Section 30, \"Consortium for ILCompute\": {tot} sentences and numbered items", 'x', 70, W - 2 * MARGIN, INK, 1.1, cd) + 10
    x = MARGIN
    for lab, cnt, col in (('same', same, ACCENT), ('mostly', mostly, LIGHT), ('other', rest, MUTED)):
        x = squares(d, cd, x, y, cnt, col, size=66, gap=12, per_row=99)
        LAYOUT.append([cd, 'squares', x, y, cnt, f'Section 30 {lab}={cnt}'])
    y += 86
    x = MARGIN
    for lab, col in ((f'{same} in the same words', ACCENT), (f'{mostly} mostly the same', LIGHT), (f'{rest} other', MUTED)):
        d.rectangle([x, y + 14, x + 44, y + 58], fill=col)
        text(d, (x + 62, y - 6), lab, 'b', 70, INK, cd)
        x += 62 + d.textlength(lab, font=font('b', 70)) + 70
    y += 88
    y = para(d, MARGIN, y, f"The section is not in Floor Amendment No. 1 or in the law: \"ILCompute\" stands in neither print.",
             'x', 70, W - 2 * MARGIN, ACCENT_TEXT, 1.08, cd) + 8
    d.rectangle([MARGIN, y, W - MARGIN, y + 3], fill=HAIR)
    y += 14
    foot = ("Shaded: the words both passages print in runs of six or more, word for word; the two names are not shaded. California's passage is set from the Legislature's official XML, which holds no page or line; Illinois' is cut from its print as printed. "
            "Counted by the rule of card 1, each sentence against California's law." + split_note(('c2_ca_calcompute', 'c2_il_ilcompute')))
    y = para(d, MARGIN, y, foot, 'r', 70, W - 2 * MARGIN, MUTED, 1.1, cd)
    finish(im, y, 2)


def card3():
    c = C()
    im, d, cd = new_card(3)
    y = para(d, MARGIN, 250, "The Illinois bills repeat California's final text, amended Sept. 5, 2025, not its print of July 17, 2025.",
             'h', 100, W - 2 * MARGIN, INK, 1.08, cd) + 14
    y = para(d, MARGIN, y, "Sentences and numbered items in the same words as each California print, by the rule of card 1.",
             'r', 66, W - 2 * MARGIN, SECOND, 1.12, cd) + 24
    XB = MARGIN + 1060
    BW = W - MARGIN - XB - 330
    for key, lab in (('HB4705', 'HB 4705, Jan. 29, 2026'), ('SB3312', 'SB 3312, Feb. 3, 2026')):
        tot = n(c, key + '_units')
        text(d, (MARGIN, y), lab, 'x', 70, INK, cd)
        y += 96
        for ck, cl, col in (('jul17', "against California's print of July 17, 2025", MUTED), ('sep05', "against its print of Sept. 5, 2025", ACCENT)):
            v = n(c, f'{key}_{ck}_same')
            ye = para(d, MARGIN + 40, y, cl, 'b', 70, XB - MARGIN - 80, SECOND, 1.05, cd)
            d.rectangle([XB, y + 4, XB + BW, y + 60], fill=PANEL)
            bw = round(BW * v / tot)
            d.rectangle([XB, y + 4, XB + bw, y + 60], fill=col)
            LAYOUT.append([cd, 'bar', XB, y + 4, bw, f'{key} {ck}={v} of {tot}'])
            text(d, (XB + BW + 24, y - 4), f'{v} of {tot}', 'x', 70, INK, cd)
            y = max(ye, y + 70) + 30
        y += 10
    d.rectangle([MARGIN, y, W - MARGIN, y + 3], fill=HAIR)
    y += 16
    y = para(d, MARGIN, y, "A sentence in California's print of Sept. 5, 2025, and not in that of July 17, and its twin in SB 3312:",
             'x', 66, W - 2 * MARGIN, ACCENT_TEXT, 1.1, cd) + 12
    for nm in ('c3_ca_0905', 'c3_il_3312'):
        y = put_crop(im, d, cd, nm, MARGIN, y, W - 2 * MARGIN, label=crop_label(nm), label_size=60) + 16
    d.rectangle([MARGIN, y, W - MARGIN, y + 3], fill=HAIR)
    y += 18
    foot = ("Shaded: the words both print, word for word. California's prints are set from the Legislature's official XML; "
            "its print of Sept. 5 counts the same as the law as approved." + split_note(('c3_ca_0905', 'c3_il_3312')))
    y = para(d, MARGIN, y, foot, 'r', 62, W - 2 * MARGIN, MUTED, 1.12, cd)
    finish(im, y, 3)


def draw_all(out):
    OUT[0] = out
    LAYOUT.clear()
    card1(); card2(); card3()
    with open(os.path.join(out, 'layout.tsv'), 'w', encoding='utf-8') as f:
        f.write('card\tkind\tx\ty\tsize\ttext\n')
        for r in LAYOUT:
            f.write('\t'.join(str(v).replace('\t', ' ') for v in r) + '\n')
