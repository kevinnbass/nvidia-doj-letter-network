#!/usr/bin/env python3
"""card.py: draws the three cards of entry SL2 (New York's RAISE Act: the memo that cites Anthropic) from tables/, counts.tsv
and crops/.  python3 -I -B build/build_cards.py --out <folder>
Card 1, the clock: Anthropic's eighteen months on one month bar, the dated steps that official pages print, and three crops in
the order of time. Card 2: the sponsor's memo AS PRINTED (head, the Anthropic paragraph, footnotes 8 and 9) at the full width of
the card, and the count of its ten footnotes by host. Card 3: the page the footnotes point to, its two passages in the page's order.
Every crop is ONE rectangle cut once from a rendering, on the page's own ground, pasted whole under a hairline border; no line of
a crop is moved. Crops are the pages' own pixels: the memo crops are the co-supervisor's shared crops (copied with their JSON),
one of them marked here (tools/make_memo_crops.py), and card 1's re-wrapped excerpt; the company crops come from crops/company
(tools/make_company_crops.py makes them from saved copies kept outside the entry). Needs Pillow, numpy, poppler-utils."""
import csv, datetime as dt, json, os, re, subprocess, tempfile, html as _html
from PIL import Image, ImageDraw, ImageFont
import numpy as np

PAPER, INK, SECOND, MUTED, HAIR, PANEL, ACCENT, ACCENT_TEXT = (
    '#faf9f5', '#141413', '#4a4843', '#77736a', '#e1dcd0', '#eeebe2', '#c96442', '#9a3e20')
SHADE = '#f1d8cb'
HIGHLIGHT = (244, 208, 188)
W, MARGIN = 3000, 135
FONT_FILES = {'inter': 'inter.woff2', 'newsreader': 'newsreader.woff2'}
WEIGHTS = {'r': ('inter', 400), 'b': ('inter', 600), 'x': ('inter', 700), 'h': ('newsreader', 650), 'N': ('newsreader', 700)}
CARDS = ['card_1_the_clock_eighteen_months_and_three_laws.png', 'card_2_the_memos_footnote_and_the_page_it_points_to.png',
         'card_3_the_page_the_footnotes_point_to.png']
KICK = 'NEW YORK\u2019S RAISE ACT'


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


def wrap(d, text, fnt, width):
    lines, cur = [], ''
    for w in [w for w in text.split(' ') if w]:  # a no-break space keeps (n) with its host
        t = (cur + ' ' + w).strip(' ')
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
    d.text(xy, s, font=font(kind, size), fill=fill)
    LAYOUT.append([card, 'text', int(xy[0]), int(xy[1]), size, s])


def para(d, x, y, s, kind, size, width, fill=INK, lh=1.22, card=''):
    for ln in wrap(d, s, font(kind, size), width):
        text(d, (x, y), ln, kind, size, fill, card)
        y += int(size * lh)
    return y


def kicker(d, card, n):
    text(d, (MARGIN, 80), KICK, 'b', 70, MUTED, card)
    s = f'{n} / {len(CARDS)}'
    text(d, (W - MARGIN - d.textlength(s, font=font('b', 70)), 80), s, 'b', 70, MUTED, card)
    d.rectangle([MARGIN, 178, W - MARGIN, 181], fill=HAIR)


# ------------------------------------------------------------------ crops from PDFs (company documents; the memo's further crops)
def words_of(pdf):
    tmp = tempfile.mkdtemp(dir=os.environ.get('CARD_TMP'))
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


def find(pages, sentence, start=0):
    target = alnum(sentence)
    for pi, (pw, ph, ws) in enumerate(pages):
        if pi < start:
            continue
        stream, idx = '', []
        for k, w in enumerate(ws):
            a = alnum(w[4])
            stream += a
            idx += [k] * len(a)
        j = stream.find(target)
        if j >= 0:
            return pi, pw, ph, ws[idx[j]:idx[j + len(target) - 1] + 1]
    return None


def render(pdf, page, dpi=300):
    tmp = tempfile.mkdtemp(dir=os.environ.get('CARD_TMP'))
    subprocess.run(['pdftoppm', '-r', str(dpi), '-f', str(page + 1), '-l', str(page + 1), '-png', pdf, os.path.join(tmp, 'p')], check=True)
    f = [x for x in os.listdir(tmp) if x.endswith('.png')][0]
    return Image.open(os.path.join(tmp, f)).convert('RGB')


def rect_crop(pdf, page, hit, marks, dpi, pages):
    """ONE rectangle cut once from the page rendered by pdftoppm at `dpi`: the whole printed lines that hold the words `hit`
    (left and right at the outermost words of those lines, plus 6 pt; top and bottom halfway to the neighbouring lines, at most
    6 pt), on the page's own ground. The words of each string in `marks` lie under a translucent band multiplied over the
    pixels (every letter as dark as printed). Returns (image, rectangle in pt)."""
    pw, ph, ws = pages[page]
    lids = list(dict.fromkeys(w[5] for w in hit))
    whole = [w for w in ws if w[5] in lids]
    x0, x1 = min(w[0] for w in whole) - 6, max(w[2] for w in whole) + 6
    y0, y1 = min(w[1] for w in whole), max(w[3] for w in whole)
    above = [w[3] for w in ws if w[5] not in lids and w[3] <= y0 + 0.5]
    below = [w[1] for w in ws if w[5] not in lids and w[1] >= y1 - 0.5]
    y0 -= min(6, (y0 - max(above)) / 2) if above else 6
    y1 += min(6, (min(below) - y1) / 2) if below else 6
    s = dpi / 72
    X, Y, Wd, Hd = int(x0 * s), int(y0 * s), int((x1 - x0) * s), int((y1 - y0) * s)
    tmp = tempfile.mkdtemp(dir=os.environ.get('CARD_TMP'))
    subprocess.run(['pdftoppm', '-r', str(dpi), '-f', str(page + 1), '-l', str(page + 1), '-x', str(X), '-y', str(Y), '-W', str(Wd),
                    '-H', str(Hd), '-png', '-singlefile', pdf, os.path.join(tmp, 'r')], check=True)
    img = Image.open(os.path.join(tmp, 'r.png')).convert('RGB')
    hm = np.zeros((img.height, img.width), dtype=bool)
    for m in marks:
        got = find([(pw, ph, hit)], m)
        if got is None:
            raise SystemExit('mark not found in the crop: ' + m)
        mw = got[3]
        for lid in dict.fromkeys(w[5] for w in mw):
            l = [w for w in mw if w[5] == lid]
            hm[max(0, int((min(w[1] for w in l) - 0.5) * s) - Y):int((max(w[3] for w in l) + 0.5) * s) - Y,
               max(0, int((min(w[0] for w in l) - 1) * s) - X):int((max(w[2] for w in l) + 1) * s) - X] = True
    return mark_over(img, hm), [round(x0, 2), round(y0, 2), round(x1, 2), round(y1, 2)]


def mark_shared(im, pdf_words, para_hit, marks, dpi=300, pad=6):
    """A mark on a shared crop of the memo's rendering (the crop is not cut again): the crop's printed rows (rows_of) give each
    line's height; the words' left and right come from the rendering's word boxes, moved by the offset between the first word's
    left edge and the crop's first ink column. A translucent band multiplied over the pixels."""
    s = dpi / 72
    a = np.asarray(im.convert('L')) < 110
    ys, xs = np.where(a)
    dx = xs.min() - para_hit[0][0] * s
    lids = list(dict.fromkeys(w[5] for w in para_hit))
    bands, y = [], 0
    for r in rows_of(im):
        ra = np.asarray(r.convert('L')) < 110
        ry = np.where(ra.any(axis=1))[0]
        bands.append((y + ry.min() - pad, y + ry.max() + pad))
        y += r.height
    if len(bands) != len(lids):
        raise SystemExit(f'shared crop: {len(bands)} rows, {len(lids)} printed lines')
    hm = np.zeros((im.height, im.width), dtype=bool)
    for m in marks:
        got = find([(0, 0, para_hit)], m)
        if got is None:
            raise SystemExit('mark not found in the memo: ' + m)
        for lid in dict.fromkeys(w[5] for w in got[3]):
            l = [w for w in got[3] if w[5] == lid]
            t, b = bands[lids.index(lid)]
            hm[max(0, t):b, max(0, int(min(w[0] for w in l) * s + dx) - pad):int(max(w[2] for w in l) * s + dx) + pad] = True
    return mark_over(im, hm)


def mark_over(im, mask):
    """The translucent highlight multiplied over the pixels under the mask (every letter stays as dark as printed)."""
    arr = np.asarray(im).astype(np.float32)
    arr[mask] *= np.array(HIGHLIGHT, dtype=np.float32) / 255.0
    return Image.fromarray(arr.clip(0, 255).astype(np.uint8))


# ------------------------------------------------------------------ legibility (the same measure the ladder uses)
XH_TARGET = 5.04 * W / 390           # x-height drawn on the card, in card pixels (over the floor of 5.0 at 390 wide)
PITCH_MIN_CARD = 11.1 * W / 390      # line pitch drawn (over the floor of 11 at 390 wide)


def measure(img, x0=0, y0=0, x1=None, y1=None, th=110):
    """x-height (median core height of the text lines) and the smallest line pitch, in the image's pixels. A run of ink that
    touches the top or bottom edge of the region (a part of a line cut by the crop's edge) is not counted as a line."""
    g = img.convert('L')
    x1 = g.width if x1 is None else x1
    y1 = g.height if y1 is None else y1
    a = np.asarray(g.crop((x0, y0, x1, y1))) < th
    prof = a.sum(axis=1)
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
    for s, e in runs:
        if e - s < 6 or prof[s:e].max() < floor or s == 0 or e == len(prof):
            continue  # a run touching the region's top or bottom edge is a sliver of a line the crop cut, not a line
        m = prof[s:e].max()
        core = [y for y in range(s, e) if prof[y] >= 0.4 * m]
        xs.append(core[-1] - core[0] + 1); tops.append(s)
    xs.sort()
    pitch = min((b2 - a2 for a2, b2 in zip(tops, tops[1:])), default=0)
    return (xs[len(xs) // 2] if xs else 0), pitch, len(xs)


def rows_of(img, th=110):
    """A block crop cut into its printed lines at the blank rows between them (the cut runs midway between two lines)."""
    a = np.asarray(img.convert('L')) < th
    prof = a.sum(axis=1)
    runs, s = [], None
    for y, v in enumerate(prof):
        if v > 0 and s is None:
            s = y
        if v == 0 and s is not None:
            runs.append([s, y]); s = None
    if s is not None:
        runs.append([s, len(prof)])
    merged = []
    for r in runs:
        if merged and r[0] - merged[-1][1] < 5:
            merged[-1][1] = r[1]
        else:
            merged.append(r)
    cuts = [0] + [(a2[1] + b2[0]) // 2 for a2, b2 in zip(merged, merged[1:])] + [img.height]
    return [img.crop((0, cuts[k], img.width, cuts[k + 1])) for k in range(len(cuts) - 1)]


# ------------------------------------------------------------------ the crops' files (each crop ONE rectangle, cut once)
CROP_DIRS = {'company': 'crops/company', 'rewrapped': 'crops/memo_rewrapped', 'marked': 'crops/memo_marked', 'shared': 'crops/memo_shared'}
BORDER = '#bdb6a6'


def crop_file(kind, name):
    p = here(CROP_DIRS[kind], name)
    return Image.open(p).convert('RGB'), CROP_DIRS[kind] + '/' + name


def block(img, d, crop, x, y, sc, card):
    """One crop pasted whole at scale sc (one rectangle, the page's own ground), a hairline border around it; logged in
    layout.tsv as a crop with its file (the ladder's legibility level measures it on the final picture)."""
    im, name = crop
    r = im.resize((max(1, round(im.width * sc)), max(1, round(im.height * sc))), Image.LANCZOS)
    img.paste(r, (int(x), int(y)))
    d.rectangle([int(x) - 3, int(y) - 3, int(x) + r.width + 2, int(y) + r.height + 2], outline=BORDER, width=3)
    LAYOUT.append([card, 'crop', int(x), int(y), r.width, f'{name}|h={r.height}'])
    return int(y) + r.height


def legible_scale(im, width):
    """The scale at which the crop's printed x-height reaches XH_TARGET and its line pitch PITCH_MIN_CARD."""
    xh, pitch, n = measure(im)
    sc = max(XH_TARGET / xh, PITCH_MIN_CARD / pitch if n > 1 else 0)
    if im.width * sc > width:
        raise SystemExit('a crop is wider than the card at the legible scale: shown smaller it would fall under the floor')
    return sc


TR = 'targeted_regulation_20241031.narrow360'
PBR = 'public_benefit_report_2026'
T03 = 'Governments should urgently take action on AI policy in the next eighteen months. The window for proactive risk prevention is closing fast.'
T04 = ('Unfortunately, we are concerned that the federal legislative process will not be fast enough to address risks on the timescale '
       'about which we\u2019re concerned. Thus, we believe the right strategy is to push on multiple avenues in parallel, with federal '
       'legislation as an ideal first-choice outcome, but state regulation serving as a backstop if necessary.')
T05PRE = ('It is critical over the next year that policymakers, the AI industry, safety advocates, civil society, and lawmakers work '
          'together to develop an effective regulatory framework that meets the conditions above and is agreeable to a wide range of stakeholders.')
T05 = 'In the US, this will ideally happen at the federal level, though urgency may demand it is instead developed by individual states.'
P01A = 'In 2025 and 2026, we'
P01B = 'worked with lawmakers to strengthen and pass California\u2019s SB 53, New York\u2019s RAISE Act, and Illinois\u2019s SB 315.'
COMPANY_CROPS = [  # file name, document (rendering or PDF), claim, the words the rectangle holds, the words marked, pdf page (1-based) or None
    ('c1_eighteen_months.png', TR, 'T03', T03, ['in the next eighteen months'], None),
    ('c1_worked_with_lawmakers_page8.png', PBR, 'P01', P01A, [], 8),
    ('c1_worked_with_lawmakers_page9.png', PBR, 'P01', P01B, ['worked with lawmakers to strengthen and pass'], 9),
    ('c3_1_individual_states.png', TR, 'T09, T05', T05PRE + ' ' + T05, ['urgency may demand it is instead developed by individual states'], None),
    ('c3_2_backstop.png', TR, 'T04', T04, ['state regulation serving as a backstop if necessary'], None),
]
HEAD_T04 = 'Q: Should there be state, federal, or a combination of state and federal regulation in the US?'
HEAD_T05 = 'The importance of getting this right - and soon'


# ------------------------------------------------------------------ card 1, the clock
def month_x(d, x0, x1, start, end):
    t = (d - start).days / (end - start).days
    return x0 + t * (x1 - x0)


def nice(d):
    m = ['Jan.', 'Feb.', 'March', 'April', 'May', 'June', 'July', 'Aug.', 'Sept.', 'Oct.', 'Nov.', 'Dec.'][d.month - 1]
    return f'{m} {d.day}, {d.year}'


MARKS = [  # dates step, label lines (what an official page prints), above or below the bar
    ('D1', ['Anthropic\u2019s page:', '\u201cnext eighteen months\u201d'], 'up'),
    ('D2', ['Memo revised; both', 'houses pass the bill'], 'down'),
    ('D3', ['California SB 53', 'approved'], 'up'),
    ('D5', ['New York RAISE Act', 'signed, Chapter 699'], 'down'),
    ('D7', ['New York amendment', 'signed, Chapter 96'], 'up'),
    ('D9', ['Illinois SB 315', 'approved'], 'down'),
]
HEAD1 = 'Anthropic told governments to act on AI within eighteen months. New York\u2019s bill memo cited it.'
FOOT1 = ('The page and the report are Anthropic\u2019s; a memorandum in support is its sponsor\u2019s document (Assemblymember Bores). '
         'Dates: the New York Assembly\u2019s Actions, California\u2019s and Illinois\u2019 official histories.')
LAB_C1 = [
    'Anthropic\u2019s page, \u201cThe case for targeted regulation,\u201d Oct. 31, 2024',
    'The sponsor\u2019s memo, revised June 12, 2025 (lines re-wrapped to read on a phone; as printed on card 2)',
    'Anthropic\u2019s 2026 Public Benefit Report',
]


def card1(out):
    c = 'card1'
    dates = {r['step']: dt.date.fromisoformat(r['date']) for r in tsv(here('tables', 'dates.tsv'))}
    cnt = {r['count']: r['value'] for r in tsv(here('counts.tsv'))}
    img = Image.new('RGB', (W, 3750), PAPER)
    d = ImageDraw.Draw(img)
    kicker(d, c, 1)
    para(d, MARGIN, 210, HEAD1, 'h', 112, W - 2 * MARGIN, INK, 1.1, c)
    hx, hy, hs = LAYOUT[-1][2], LAYOUT[-1][3], LAYOUT[-1][5]
    head_bottom = d.textbbox((hx, hy), hs, font=font('h', 112))[3]
    # the number, clear of the headline's last line (its ink top 70 px under the headline's lowest ink)
    n = cnt['state_laws_signed']
    yn = head_bottom + 70 - d.textbbox((0, 0), n, font=font('N', 260))[1]
    text(d, (MARGIN, yn), n, 'N', 260, ACCENT, c)
    nx = MARGIN + d.textlength(n, font=font('N', 260)) + 50
    text(d, (nx, yn + 45), f'state laws signed in the {cnt["months_page_to_last_signing"]} months after Anthropic\u2019s page.', 'b', 80, INK, c)
    text(d, (nx, yn + 145), 'Anthropic\u2019s 2026 report: it \u201cworked with lawmakers to strengthen and pass\u201d all three.', 'r', 70, SECOND, c)
    y = yn + 245
    # the bar
    start, end = dt.date(2024, 10, 1), dt.date(2026, 8, 1)
    x0, x1 = MARGIN + 10, W - MARGIN - 10
    end18 = dt.date.fromisoformat(cnt['eighteen_months_end'])
    xs, xe = month_x(dates['D1'], x0, x1, start, end), month_x(end18, x0, x1, start, end)
    cap = 'The eighteen months, to April 2026 (the memo\u2019s reckoning)'
    fw = d.textlength(cap, font=font('b', 70))
    text(d, ((xs + xe) / 2 - fw / 2, y), cap, 'b', 70, ACCENT_TEXT, c)
    yb = y + 95
    d.line([xs, yb, xe, yb], fill=ACCENT, width=6); d.line([xs, yb - 22, xs, yb + 22], fill=ACCENT, width=6); d.line([xe, yb - 22, xe, yb + 22], fill=ACCENT, width=6)
    up_h = 3 * 78
    ybar = yb + 30 + up_h + 20
    bh = 60
    d.rectangle([x0, ybar, x1, ybar + bh], fill=PANEL)
    d.rectangle([xs, ybar, xe, ybar + bh], fill=SHADE)
    for yr in (2025, 2026):
        xx = month_x(dt.date(yr, 1, 1), x0, x1, start, end)
        d.line([xx, ybar, xx, ybar + bh], fill=PAPER, width=5)
    boxes = []
    for step, lab, side in MARKS:
        dd = dates[step]
        xx = month_x(dd, x0, x1, start, end)
        lines = [nice(dd)] + lab
        wid = max(d.textlength(s, font=font('b' if k == 0 else 'r', 70)) for k, s in enumerate(lines))
        lx = max(MARGIN, min(xx - wid / 2, W - MARGIN - wid))
        if side == 'up':
            ly = yb + 30
            d.line([xx, ly + 3 * 78 - 6, xx, ybar], fill=INK, width=4)
        else:
            ly = ybar + bh + 30
            d.line([xx, ybar + bh, xx, ly + 4], fill=INK, width=4)
        d.ellipse([xx - 20, ybar + bh / 2 - 20, xx + 20, ybar + bh / 2 + 20], fill=ACCENT if dd <= end18 else INK, outline=PAPER, width=5)
        for k, s in enumerate(lines):
            text(d, (lx, ly + k * 78), s, 'b' if k == 0 else 'r', 70, INK if k == 0 else SECOND, c)
        boxes.append((side, lx, lx + wid))
        LAYOUT.append([c, 'mark', int(xx), int(ybar), 0, f'{step}:{dd.isoformat()}:{"inside" if dd <= end18 else "after"}'])
    for side in ('up', 'down'):
        bs = sorted(b[1:] for b in boxes if b[0] == side)
        for (a0, a1), (b0, b1) in zip(bs, bs[1:]):
            if b0 < a1 + 30:
                raise SystemExit(f'card 1: labels overlap ({side})')
    y = ybar + bh + 30 + 3 * 78 + 24
    d.rectangle([MARGIN, y, W - MARGIN, y + 3], fill=HAIR)
    y += 26
    avail = W - 2 * MARGIN
    # three crops, in the order of time; each one rectangle, one column
    for k, crop in enumerate([crop_file('company', 'c1_eighteen_months.png'), crop_file('rewrapped', 'c1_memo_two_sentences.png')]):
        y = para(d, MARGIN, y, LAB_C1[k], 'b', 70, avail, MUTED, 1.15, c) + 8
        y = block(img, d, crop, MARGIN + 3, y, legible_scale(crop[0], avail), c) + 24
    p8, p9 = crop_file('company', 'c1_worked_with_lawmakers_page8.png'), crop_file('company', 'c1_worked_with_lawmakers_page9.png')
    sc = max(legible_scale(p8[0], W), legible_scale(p9[0], W))  # one scale: one page design
    wide = max(p8[0].width, p9[0].width) * sc
    if wide > W - 2 * MEMO_MARGIN:
        raise SystemExit('card 1: the report crops are too wide at the legible scale')
    xr = min(MARGIN + 3, W - MEMO_MARGIN - wide)  # a report line runs wide: into the side margin, never under the floor
    text(d, (MARGIN, y), LAB_C1[2] + ', pages 8 and 9 (underlines: its own links)', 'b', 70, MUTED, c)
    y += 92
    for cr in (p8, p9):
        y = block(img, d, cr, xr, y, sc, c) + 16
    y = para(d, MARGIN, y + 10, FOOT1, 'r', 70, W - 2 * MARGIN, MUTED, 1.18, c) + 24
    img = img.crop((0, 0, W, max(y, 2400)))
    img.save(os.path.join(out, CARDS[0]), optimize=True)
    return y


# ------------------------------------------------------------------ card 2, the memo as printed, and its footnotes
HEAD2 = 'The New York memo\u2019s footnote, and the page it points to.'
LAB_A = 'The sponsor\u2019s memo, as the New York State Assembly\u2019s page prints it (A6453-B)'
FOOT2 = ('\u201cApril 2026,\u201d \u201cwarned\u201d and \u201cadmitted\u201d are the memo\u2019s words, not Anthropic\u2019s. '
         'The page it points to: card 3.')
MEMO_MARGIN = 14  # the memo as printed, at the full width of the card


def footnote_panel(d, y, c):
    """The count: the memo's ten footnotes as ten marks, the ones on Anthropic's page filled (tables/memo_footnotes.tsv)."""
    notes = tsv(here('tables', 'memo_footnotes.tsv'))
    cnt = {r['count']: r['value'] for r in tsv(here('counts.tsv'))}
    anth = [n for n in notes if n['host'] == 'anthropic.com']
    head = (f'The memo\u2019s {len(notes)} footnotes: Anthropic\u2019s page is the one source cited twice.')
    text(d, (MARGIN, y), head, 'b', 70, INK, c)
    y += 94
    gap = 14
    bw = (W - 2 * MARGIN - gap * (len(notes) - 1)) / len(notes)
    for k, n in enumerate(notes):
        x0 = MARGIN + k * (bw + gap)
        on = n['host'] == 'anthropic.com'
        d.rectangle([x0, y, x0 + bw, y + 90], fill=ACCENT if on else PANEL)
        s = f'({n["note"]})'
        tw = d.textlength(s, font=font('b', 70))
        text(d, (x0 + (bw - tw) / 2, y + 5), s, 'b', 70, PAPER if on else SECOND, c)
        LAYOUT.append([c, 'footnote', int(x0), y, int(bw), f'{n["note"]}:{n["host"]}:{"filled" if on else "open"}'])
    y += 90 + 14
    hosts = []
    for n in notes:
        if n['ibid']:
            continue
        nums = [m['note'] for m in notes if m['host'] == n['host']]
        hosts.append(f'({", ".join(nums)})\u00a0{n["host"]}')
    y = para(d, MARGIN, y, '  '.join(hosts) + ' (note 9 prints \u201cIbid\u201d)', 'r', 70, W - 2 * MARGIN, MUTED, 1.18, c)
    if len(anth) != int(cnt['memo_footnotes_most_cited_host'].split()[-1]):
        raise SystemExit('card 2: footnote count differs from counts.tsv')
    return y


def card2(out):
    c = 'card2'
    img = Image.new('RGB', (W, 3750), PAPER)
    d = ImageDraw.Draw(img)
    kicker(d, c, 2)
    y = para(d, MARGIN, 210, HEAD2, 'h', 104, W - 2 * MARGIN, INK, 1.12, c) + 16
    text(d, (MARGIN, y), LAB_A, 'b', 70, ACCENT_TEXT, c)
    y += 100
    full = W - 2 * MEMO_MARGIN
    head = crop_file('shared', '1_head__bill_number_revised_date_sponsor.png')
    parag = crop_file('marked', '2_anthropic_paragraph__second_sentence_marked.png')
    notes = crop_file('shared', '8_footnotes_8_and_9__clean_edges.png')
    y = block(img, d, head, MEMO_MARGIN, y, full / head[0].width, c) + 18
    sc = full / parag[0].width  # the paragraph and the footnotes: one font, one scale
    y = block(img, d, parag, MEMO_MARGIN, y, sc, c) + 18
    y = block(img, d, notes, MEMO_MARGIN, y, sc, c) + 34
    y = footnote_panel(d, y, c) + 20
    y = para(d, MARGIN, y, FOOT2, 'r', 70, W - 2 * MARGIN, MUTED, 1.18, c) + 40
    img = img.crop((0, 0, W, max(y, 2400)))
    img.save(os.path.join(out, CARDS[1]), optimize=True)
    return y


# ------------------------------------------------------------------ card 3, the page the footnotes point to
HEAD3 = 'The page the memo\u2019s footnotes (8) and (9) point to: Anthropic, Oct. 31, 2024.'
FOOT3 = ('Anthropic\u2019s page as saved, rendered in a browser window 360 pixels wide, as on a phone; the two passages in the page\u2019s '
         'order. The memo quotes from both: card 2.')


def card3(out):
    c = 'card3'
    img = Image.new('RGB', (W, 3750), PAPER)
    d = ImageDraw.Draw(img)
    kicker(d, c, 3)
    y = para(d, MARGIN, 210, HEAD3, 'h', 104, W - 2 * MARGIN, INK, 1.12, c) + 30
    avail = W - 2 * MARGIN
    crops = [crop_file('company', 'c3_1_individual_states.png'), crop_file('company', 'c3_2_backstop.png')]
    sc = min(avail / cr[0].width for cr in crops)  # one page: one scale, as large as the card allows
    for crop, (lead, headline) in zip(crops, (('Under the page\u2019s heading', HEAD_T05), ('Further down, under the page\u2019s FAQ question', HEAD_T04))):
        text(d, (MARGIN, y), lead, 'b', 70, MUTED, c)
        y = para(d, MARGIN, y + 90, headline, 'r', 70, avail, INK, 1.18, c) + 16
        y = block(img, d, crop, MARGIN + 3, y, sc, c) + 60
    y = para(d, MARGIN, y, FOOT3, 'r', 70, avail, MUTED, 1.18, c) + 40
    img = img.crop((0, 0, W, max(y, 2400)))
    img.save(os.path.join(out, CARDS[2]), optimize=True)
    return y


def draw_all(out):
    LAYOUT.clear()
    hs = [card1(out), card2(out), card3(out)]
    with open(here('layout.tsv'), 'w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, delimiter='\t', quoting=csv.QUOTE_NONE, escapechar='\\', lineterminator='\n')
        w.writerow(['card', 'kind', 'x', 'y', 'size', 'text'])
        for r in LAYOUT:
            w.writerow(r)
    with open(here('cards.tsv'), 'w', encoding='utf-8') as f:
        f.write('upload_order\tfile\theight_px\n')
        for k, n in enumerate(CARDS, 1):
            f.write(f'{k}\t{n}\t{Image.open(os.path.join(out, n)).height}\n')
