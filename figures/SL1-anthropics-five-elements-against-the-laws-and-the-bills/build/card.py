#!/usr/bin/env python3
"""card.py: draws the cards of pack SL1 from data/input/, crops/ and pages/.
  python3 -I -B build/build_cards.py --out <folder>
Writes the eight cards named in CARDS (upload order), counts.tsv, layout.tsv.
Round 4: the crops of company documents (the two essays of Dario Amodei, cards 2, 4, 5 and 6) are read from crops/
(each printed line as cut, a PNG, with a JSON beside it); the company pages are not in the entry, and
tools/make_company_crops.py makes those crop files again from saved copies. Crops of government documents (cards 3, 7, 8)
are cut here from pages/. Crops are laid out line by line at a scale where the printed x-height is at least 5 px at 390 wide;
a printed line too wide for the card at that scale is shown in two parts, one under the other. Crops are the pages' own
pixels (pdftoppm at 300 dpi), with a translucent highlight multiplied over the marked words (every letter stays as dark
as printed). Needs Pillow, numpy, poppler-utils."""
import csv, json, os, re, subprocess, tempfile, html as _html
from PIL import Image, ImageDraw, ImageFont
import numpy as np

PAPER, INK, SECOND, MUTED, HAIR, PANEL, ACCENT, ACCENT_TEXT = (
    '#faf9f5', '#141413', '#4a4843', '#77736a', '#e1dcd0', '#eeebe2', '#c96442', '#9a3e20')
HIGHLIGHT = (244, 208, 188)
W, MARGIN = 3000, 135
FONT_FILES = {'inter': 'inter.woff2', 'newsreader': 'newsreader.woff2'}
WEIGHTS = {'r': ('inter', 400), 'b': ('inter', 600), 'x': ('inter', 700), 'h': ('newsreader', 650), 'N': ('newsreader', 700)}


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
    for w in text.split():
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
    d.text(xy, s, font=font(kind, size), fill=fill)
    LAYOUT.append([card, 'text', xy[0], xy[1], size, s])


def para(d, x, y, s, kind, size, width, fill=INK, lh=1.25, card=''):
    for ln in wrap(d, s, font(kind, size), width):
        text(d, (x, y), ln, kind, size, fill, card)
        y += int(size * lh)
    return y


def kicker(d, card, n, N, label):
    text(d, (MARGIN, 110), label, 'b', 70, MUTED, card)
    s = f'{n} / {N}'
    d.text((W - MARGIN - d.textlength(s, font=font('b', 70)), 110), s, font=font('b', 70), fill=MUTED)
    d.rectangle([MARGIN, 210, W - MARGIN, 213], fill=HAIR)


# ------------------------------------------------------------------ counts
def counts(cells, rows):
    out = []
    for r in rows:
        cs = [c for c in cells if c['row'] == r['row']]
        full = sum(c['mark'] == 'full' for c in cs)
        half = sum(c['mark'] == 'half' for c in cs)
        pend = sum(c['mark'] == 'pending' for c in cs)
        out.append({'row': r['row'], 'label': r['label'], 'full_marks': full, 'half_marks': half,
                    'pending_cells': pend, 'of': len(cs)})
    return out


# ------------------------------------------------------------------ crops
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
    # standalone numbers (and footnote markers set between words) are left out of both sides of the match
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


def render(pdf, page, dpi=300):
    tmp = tempfile.mkdtemp()
    subprocess.run(['pdftoppm', '-r', str(dpi), '-f', str(page + 1), '-l', str(page + 1), '-png', pdf, os.path.join(tmp, 'p')], check=True)
    f = [x for x in os.listdir(tmp) if x.endswith('.png')][0]
    return Image.open(os.path.join(tmp, f)).convert('RGB')


# ------------------------------------------------------------------ legibility (the same measure the ladder uses)
XH_MIN, PITCH_MIN = 5.0, 11.0        # at 390 px wide
XH_TARGET = 5.4 * W / 390            # x-height drawn on the card, in card pixels (margin over the floor)
PITCH_TARGET = 11.8 * W / 390


def measure(img, x0=0, y0=0, x1=None, y1=None, th=110):
    """x-height (median core height of the text lines) and the smallest line pitch, in the image's pixels.
    Row profile of dark pixels; the core of a line is the rows holding at least 40% of the line's peak."""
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
    floor = 0.2 * peaks[len(peaks) // 2]  # a stray fragment (a clipped descender, a dot) is not a line
    for s, e in runs:
        if e - s < 6 or prof[s:e].max() < floor:
            continue
        m = prof[s:e].max()
        core = [y for y in range(s, e) if prof[y] >= 0.4 * m]
        xs.append(core[-1] - core[0] + 1); tops.append(s)
    xs.sort()
    pitch = min((b2 - a2 for a2, b2 in zip(tops, tops[1:])), default=0)
    return (xs[len(xs) // 2] if xs else 0), pitch, len(xs)


# ------------------------------------------------------------------ crops, line by line
def line_crops(pdf, sentence, pages=None):
    """The printed lines that hold the sentence, each as (image, [word gaps in px]), highlighted.
    A sentence that runs over a page break is found in two parts on two pages."""
    pages = pages or words_of(pdf)
    hit = find(pages, sentence)
    if hit is None:
        words = sentence.split()
        for k in range(len(words) - 1, 0, -1):
            a1, b1 = ' '.join(words[:k]), ' '.join(words[k:])
            ha, hb = find(pages, a1), find(pages, b1)
            if ha and hb and hb[0] == ha[0] + 1:
                la, pa = line_crops(pdf, a1, pages)
                lb, _ = line_crops(pdf, b1, pages)
                return la + lb, pa
        raise SystemExit('crop: sentence not found on page: ' + sentence[:60])
    pi, pw, ph, ws = hit
    img = render(pdf, pi)
    s = img.width / pw
    arr = np.asarray(img).astype(np.float32)
    byline = {}
    for w in pages[pi][2]:
        byline.setdefault(w[5], []).append(w)

    def margin_no(w):  # a printed margin line number: digits alone on their line, or set well left of the line's text
        if not (w[4].isdigit() and len(w[4]) <= 2):
            return False
        rest = [v for v in byline[w[5]] if not (v[4].isdigit() and len(v[4]) <= 2)]
        return not rest or w[2] < min(v[0] for v in rest) - 3
    lids = []
    for w in ws:
        if not margin_no(w) and w[5] not in lids:
            lids.append(w[5])
    out = []
    for lid in lids:
        allw = [w for w in pages[pi][2] if w[5] == lid]
        txt = [w for w in allw if not margin_no(w)]  # margin line numbers left out
        mk = [w for w in ws if w[5] == lid and not margin_no(w)]
        x0, x1 = min(w[0] for w in mk), max(w[2] for w in mk)
        Y0, Y1 = int(min(w[1] for w in mk) * s) - 4, int(max(w[3] for w in mk) * s) + 6
        arr[Y0:Y1, int(x0 * s) - 4:int(x1 * s) + 4] *= np.array(HIGHLIGHT, dtype=np.float32) / 255.0
        out.append((lid, txt))
    hl = Image.fromarray(arr.clip(0, 255).astype(np.uint8))
    res = []
    for lid, txt in out:
        L = int(min(w[0] for w in txt) * s) - 10
        R = int(max(w[2] for w in txt) * s) + 10
        T = int(min(w[1] for w in txt) * s) - 2
        B = int(max(w[3] for w in txt) * s) + 3
        gaps = sorted(int(((a2[2] + b2[0]) / 2) * s) - L for a2, b2 in zip(sorted(txt), sorted(txt)[1:]))
        res.append((hl.crop((L, T, R, B)), gaps))
    return res, pi + 1


def lay_lines(lines, width):
    """Scale so the printed x-height reaches XH_TARGET; split a line too wide for `width` at the word gap
    nearest its middle. Returns the pieces (scaled) and the scale."""
    xh = sorted(measure(im)[0] for im, _ in lines)
    xh = xh[len(xh) // 2]
    sc = XH_TARGET / xh
    pieces = []
    for im, gaps in lines:
        w = int(im.width * sc)
        if w <= width:
            pieces.append(im.resize((w, int(im.height * sc)), Image.LANCZOS))
            continue
        segs, start = [], 0
        while (im.width - start) * sc > width:
            cands = [g for g in gaps if start < g and (g - start) * sc <= width]
            if not cands:
                raise SystemExit('a printed word is wider than the card at the legible scale')
            mid = start + (im.width - start) / max(2, int(np.ceil((im.width - start) * sc / width)))
            cut = min(cands, key=lambda g: abs(g - mid))
            segs.append((start, cut)); start = cut
        segs.append((start, im.width))
        for a2, b2 in segs:
            p = im.crop((a2, 0, b2, im.height))
            pieces.append(p.resize((max(1, int(p.width * sc)), int(p.height * sc)), Image.LANCZOS))
    return pieces, sc


# ------------------------------------------------------------------ counts
def counts(cells, rows):
    out = []
    for r in rows:
        cs = [c for c in cells if c['row'] == r['row']]
        out.append({'row': r['row'], 'label': r['label'], 'full_marks': sum(c['mark'] == 'full' for c in cs),
                    'half_marks': sum(c['mark'] == 'half' for c in cs), 'pending_cells': sum(c['mark'] == 'pending' for c in cs),
                    'of': len(cs)})
    return out


NCARDS = 8


def kicker(d, card, n, label='SAFEGUARDS, BY LAW'):
    text(d, (MARGIN, 110), label, 'b', 70, MUTED, card)
    s = f'{n} / {NCARDS}'
    d.text((W - MARGIN - d.textlength(s, font=font('b', 70)), 110), s, font=font('b', 70), fill=MUTED)
    d.rectangle([MARGIN, 210, W - MARGIN, 213], fill=HAIR)


NW = ['none', 'one', 'two', 'three', 'four', 'five']


# ------------------------------------------------------------------ card 1, the grid
def card1(out, el, rows, cells, cnt):
    H = 3750
    im = Image.new('RGB', (W, H), PAPER)
    d = ImageDraw.Draw(im)
    c = 'card1'
    kicker(d, c, 1)
    cn = {x['row']: x for x in cnt}
    fed = [x for x in cnt if x['row'] in {r['row'] for r in rows if r['group'] == 'federal'}]
    best = max(fed, key=lambda x: (x['full_marks'], x['half_marks']))
    st = [cn[r['row']] for r in rows if r['group'] == 'state']
    nlaws = len({LAW.get(r['row'], r['row']) for r in rows if r['group'] == 'state'})  # New York's law is shown in two texts
    stf = sorted({x['full_marks'] for x in st})
    if stf == [0]:
        st_line = 'do none in full'
        big_left, cap_left = '0 of 5', f"in each of the {NW[nlaws]} state laws"
    else:
        st_line = 'do ' + ', '.join(NW[x['full_marks']] for x in st) + ' in full'
        big_left, cap_left = '/'.join(str(x['full_marks']) for x in st) + ' of 5', 'the state laws Amodei says Anthropic helped pass'
    head = ("Dario Amodei, Anthropic's chief executive, lists five things an AI safety law should do. "
            f"The {NW[nlaws]} state laws Amodei says Anthropic helped pass {st_line}. "
            f"A bill in Congress would do {NW[best['full_marks']]}.")
    y = para(d, MARGIN, 256, head, 'h', 90, W - 2 * MARGIN, INK, 1.06, c) + 20
    # the two large numbers
    d.rectangle([MARGIN, y + 10, MARGIN + 16, y + 236], fill=ACCENT)
    text(d, (MARGIN + 46, y - 10), big_left, 'N', 160, ACCENT_TEXT, c)
    bx = MARGIN + 46 + d.textlength(big_left, font=font('N', 160)) + 40
    yy = y + 20
    for ln in wrap(d, cap_left, font('b', 70), 1500 - bx):
        text(d, (bx, yy), ln, 'b', 70, SECOND, c); yy += 74
    yy = max(yy, y + 180)
    x2 = 1640
    x2 = 1560
    text(d, (x2, y - 10), f"{best['full_marks']} of 5", 'N', 160, INK, c)
    bx2 = x2 + d.textlength(f"{best['full_marks']} of 5", font=font('N', 160)) + 40
    yy2 = y + 20
    for ln in wrap(d, f"{best['label']}, the MONITOR Act (+{best['half_marks']} in part)", font('b', 70), W - MARGIN - bx2):
        text(d, (bx2, yy2), ln, 'b', 70, SECOND, c); yy2 += 74
    yy2 = max(yy2, y + 180)
    y = max(yy, yy2) + 26
    d.rectangle([MARGIN, y, W - MARGIN, y + 3], fill=HAIR)
    y += 22
    # the key sits with the column heads, apart from the numbers
    LX, LW, CW = MARGIN, 864, 120  # round 3: wider labels (New York's two texts), narrower mark columns
    X0 = MARGIN + LW
    CX = X0 + 5 * CW + 20
    RX = CX + 150
    RW = W - MARGIN - RX
    key = 'Columns: ' + ' \u00b7 '.join(f"{i + 1} {e['short_head']}" for i, e in enumerate(el))
    y = para(d, MARGIN, y, key, 'b', 70, W - 2 * MARGIN, INK, 1.1, c) + 12
    lx = MARGIN
    d.ellipse([lx, y + 12, lx + 56, y + 68], fill=INK); text(d, (lx + 74, y), 'its text does it', 'r', 70, SECOND, c)
    lx += 600
    d.ellipse([lx, y + 12, lx + 56, y + 68], outline=INK, width=7); d.pieslice([lx, y + 12, lx + 56, y + 68], 90, 270, fill=INK)
    text(d, (lx + 74, y), 'part of it ("+" in the count)', 'r', 70, SECOND, c)
    lx += 1080
    d.ellipse([lx + 19, y + 31, lx + 37, y + 49], fill=HAIR)
    text(d, (lx + 74, y), 'neither', 'r', 70, SECOND, c)
    y += 96
    for i, e in enumerate(el):
        text(d, (X0 + i * CW + 40, y), str(i + 1), 'x', 76, INK, c)
    text(d, (CX, y), 'Of 5', 'b', 70, INK, c)
    text(d, (RX, y), 'Anthropic, by document', 'b', 70, INK, c)
    y += 92
    d.rectangle([MARGIN, y, W - MARGIN, y + 3], fill=INK)
    y += 14
    groups = [('state', 'STATE LAWS ITS CHIEF EXECUTIVE SAYS ANTHROPIC HELPED PASS', INK),
              ('earlier', 'AN EARLIER CALIFORNIA BILL THAT HELD MORE, VETOED SEPT. 29, 2024', MUTED),
              ('federal', 'BILLS IN CONGRESS, AS INTRODUCED (SELECTED BILLS FOUND SO FAR)', INK)]
    for g, gl, gink in groups:
        if g == 'earlier':
            d.rectangle([MARGIN, y + 4, W - MARGIN, y + 6], fill=HAIR)
            y += 10
        text(d, (MARGIN, y + 6), gl, 'b', 70, MUTED, c)
        y += 82
        grs = [r for r in rows if r['group'] == g]
        if g == 'federal':
            grs.sort(key=lambda r: (-(cn[r['row']]['full_marks'] * 10 + cn[r['row']]['half_marks']), int(r['order'])))
        for r in grs:
            point = r['row'] == best['row']
            ink = MUTED if g == 'earlier' else (ACCENT if point else INK)
            tink = MUTED if g == 'earlier' else (ACCENT_TEXT if point else INK)
            lab = wrap(d, r['label'], font('x', 70), LW - 24)
            rt = wrap(d, r['card_right'], font('r', 70), RW) if r['card_right'] else []
            nl = max(len(lab), len(rt), 1)
            RH = max(84, nl * 74 + 20)
            ly = y + 12
            for ln in lab:
                text(d, (LX, ly), ln, 'x', 70, tink, c); ly += 74
            cy = y + RH // 2 - 4
            for i, e in enumerate(el):
                cell = next(x for x in cells if x['row'] == r['row'] and x['element'] == e['element'])
                cx = X0 + i * CW + 60
                m = cell['mark']
                if m == 'full':
                    d.ellipse([cx - 34, cy - 34, cx + 34, cy + 34], fill=ink)
                elif m == 'half':
                    d.ellipse([cx - 34, cy - 34, cx + 34, cy + 34], outline=ink, width=7)
                    d.pieslice([cx - 34, cy - 34, cx + 34, cy + 34], 90, 270, fill=ink)
                elif m == 'pending':
                    d.ellipse([cx - 42, cy - 42, cx + 42, cy + 42], outline=HAIR, width=6)
                else:
                    d.ellipse([cx - 9, cy - 9, cx + 9, cy + 9], fill=HAIR)
                LAYOUT.append([c, 'mark', cx, cy, 0, r['row'] + ':' + e['element'] + ':' + m])
            k = cn[r['row']]
            text(d, (CX, cy - 44), f"{k['full_marks']}", 'x', 76, tink, c)
            if k['half_marks']:
                text(d, (CX + 50, cy - 36), f"+{k['half_marks']}", 'r', 70, MUTED if g == 'earlier' else SECOND, c)
            ry = y + 12
            for ln in rt:
                text(d, (RX, ry), ln, 'r', 70, MUTED if r['anthropic_kind'] not in ('own',) else SECOND, c); ry += 74
            y += RH
            d.rectangle([MARGIN, y - 4, W - MARGIN, y - 2], fill=HAIR)
        if g == 'earlier':
            y += 12
            y = para(d, MARGIN, y, LETTERS, 'r', 70, W - 2 * MARGIN, MUTED, 1.12, c) + 4
    y += 8
    y = para(d, MARGIN, y, FOOT1, 'r', 70, W - 2 * MARGIN, MUTED, 1.12, c)
    if y + 60 > H:
        raise SystemExit(f'card 1: content runs to {y + 60} px, over 3750')
    im = im.crop((0, 0, W, y + 60))
    im.save(os.path.join(out, CARDS[0]))


LAW = {'NY_S6953B': 'NY', 'NY_RAISE': 'NY'}
LETTERS = ('SB 1047: both letters predate the enrolled text. July 23, 2024, what its Aug. 21 letter calls "a Support if Amended letter": '
           '"Anthropic does not support SB 1047 in its current form." Aug. 21, 2024: "In our assessment the new SB 1047 is '
           'substantially improved, to the point where we believe its benefits likely outweigh its costs. However, we are not certain '
           'of this, and there are still some aspects of the bill which seem concerning or ambiguous to us."')
FOOT1 = ('Columns: Dario Amodei, "We Must Pace the Frontier, Part 2" (November 2026). New York\'s law is shown in both of its '
         'texts. California read in the legislature\'s official XML, '
         'not on a page image. S. 5856\'s pacing mark: deployment, not training. No Anthropic page or statement names any of the '
         'eight bills; its lobbying report for the third quarter of 2026 lists S. 5061 and H.R. 9925, without saying for or against.')


# ------------------------------------------------------------------ crop cards
CW_CROP = W - 2 * 100


def crop_card(out, name, n, title, blocks, foot, card):
    """blocks: (label, [line crops]) ; every block drawn at the legible scale; the card is cut to its content."""
    H = 3750
    im = Image.new('RGB', (W, H), PAPER)
    d = ImageDraw.Draw(im)
    kicker(d, card, n)
    y = para(d, MARGIN, 262, title, 'h', 96, W - 2 * MARGIN, INK, 1.08, card) + 30
    for label, lines in blocks:
        for ln in wrap(d, label, font('b', 70), W - 2 * MARGIN):
            text(d, (MARGIN, y), ln, 'b', 70, ACCENT_TEXT, card); y += 80
        y += 12
        pieces, sc = lay_lines(lines, CW_CROP)
        top = y
        x0 = 100
        for p in pieces:
            gap = max(0, int(PITCH_TARGET) - p.height)
            im.paste(p, (x0, y))
            y += p.height + gap
        LAYOUT.append([card, 'crop', x0, top, CW_CROP, label + f'|h={y - top}'])
        d.rectangle([x0, y + 4, W - x0, y + 7], fill=HAIR)
        y += 44
    y += 10
    y = para(d, MARGIN, y, foot, 'r', 70, W - 2 * MARGIN, MUTED, 1.12, card)
    if y + 90 > H:
        raise SystemExit(f'{name}: content runs to {y + 90} px, over 3750')
    im = im.crop((0, 0, W, y + 90))
    im.save(os.path.join(out, name))


CARDS = ['card_1_the_grid.png', 'card_2_helped_pass_in_amodeis_words.png', 'card_3_new_york_the_2025_text_and_the_repeal.png',
         'card_4_the_list_opens_element_1.png', 'card_5_the_list_elements_2_and_3.png', 'card_6_the_list_elements_4_and_5.png',
         'card_7_the_monitor_act_approval_before_deployment.png', 'card_8_the_monitor_act_halt_monitors_standards.png']
S8828_GATE = ('S8828 holds no bar tied to risk; its sec. 1428(1) bars developing, deploying or operating a frontier model without a '
              'current disclosure statement on file.')
SPLIT_NOTE = 'A printed line too long for the card at a legible size is shown in two parts, one under the other.'
ESSAY_SRC = ('Dario Amodei, "We Must Pace the Frontier, Part 2", darioamodei.com, printed November 2026; rendered from the saved '
             'page (headless Chrome, network blocked). ' + SPLIT_NOTE)
HELP_JUNE = ('Thus, in 2025, Anthropic supported transparency legislation, helping to pass SB 53 in California, RAISE in NY, '
             'SB 315 in Illinois (in early 2026),')
BEYOND = 'It is time to go beyond transparency to more serious and binding regulation of AI.'
NY_BAR = 'A large developer shall not deploy a frontier model if doing so would create an unreasonable risk of critical harm.'
NY_REPEAL = ('Article 44-B of the general business law, as added by a chapter of the laws of 2025 amending the general business law '
             'relating to the training and use of artificial intelligence frontier models, as proposed in legislative bills numbers '
             'S. 6953-B and A. 6453-B, is REPEALED and a new article 44-B is added to read as follows:')
S10C_LEAD = 'In exercising the authority granted under subsection (b), the Director may issue an emergency order to'
S10C1 = 'halt or limit training, testing, internal use, or deployment of an artificial intelligence model;'
S9F = 'the applicable standard that the proposed deployment fails to satisfy'
MONITOR_FOOT = ('S. 5856, MONITOR Act, introduced Dec. 3, 2026 by Sen. Adam B. Schiff (D-CA); read twice and referred to the '
                'Committee on Commerce, Science, and Transportation (status file). Printed bill from govinfo.gov, 300 dpi.')


# the crops of company documents: (crop name, document, sentence key). The sentence keys E1..E5 and E2_before are read
# from data/input/elements.tsv; tools/make_company_crops.py cuts each from the rendered saved copy and writes crops/.
COMPANY_CROPS = [('card2_help_june', 'policy_on_the_ai_exponential.rendered', 'HELP_JUNE'),
                 ('card2_beyond', 'policy_on_the_ai_exponential.rendered', 'BEYOND'),
                 ('card4_the_list_opens', 'pace_part_2.rendered', 'LIST_OPENS'),
                 ('card4_element_1', 'pace_part_2.rendered', 'E1'),
                 ('card5_element_2_testing', 'pace_part_2.rendered', 'E2_before'),
                 ('card5_element_2_block', 'pace_part_2.rendered', 'E2'),
                 ('card5_element_3', 'pace_part_2.rendered', 'E3'),
                 ('card6_element_4', 'pace_part_2.rendered', 'E4'),
                 ('card6_element_5', 'pace_part_2.rendered', 'E5')]
LIST_OPENS = 'I believe that effective AI safety legislation should have at least 5 central elements:'


def crop_sentence(key, el):
    e = {x['element']: x for x in el}
    if key == 'HELP_JUNE':
        return HELP_JUNE
    if key == 'BEYOND':
        return BEYOND
    if key == 'LIST_OPENS':
        return LIST_OPENS
    if key == 'E2_before':
        return e['E2']['sentence_before']
    return e[key]['sentence']


def load_crop(name):
    """A company crop as cut: its printed lines (images and word gaps) and the rendered page it is on."""
    meta = json.load(open(here('crops', name + '.json'), encoding='utf-8'))
    lines = [(Image.open(here('crops', ln['file'])).convert('RGB'), ln['word_gaps_px']) for ln in meta['lines']]
    return lines, meta['rendered_page']


def crop_cards(out, el, cells):
    ny1, ny2 = here('pages', 'new_york', 'S6953B.pdf'), here('pages', 'new_york', 'S8828.pdf')
    bill = here('pages', 'bills_printed', 'BILLS-119s5856is.pdf'); bp = words_of(bill)
    e = {x['element']: x for x in el}
    cs = {c['element']: c for c in cells if c['row'] == 'S5856'}
    L = lambda pdf, s, pg=None: line_crops(pdf, s, pg)
    C = load_crop
    l1, p1 = C('card2_help_june'); l2, p2 = C('card2_beyond')
    crop_card(out, CARDS[1], 2, 'Amodei says Anthropic helped pass SB 53, RAISE and SB 315, and that it is time to go beyond transparency.',
              [(f'Dario Amodei, "Policy on the AI Exponential", darioamodei.com, June 2026 (rendered page {p1})', l1),
               (f'The same essay (rendered page {p2})', l2)],
              'Rendered from the saved page (headless Chrome, network blocked); the first sentence goes on past the cut. ' + SPLIT_NOTE, 'card2')
    l3, p3 = L(ny1, NY_BAR); l4, p4 = L(ny2, NY_REPEAL)
    crop_card(out, CARDS[2], 3, 'New York\'s RAISE Act, as signed in 2025, barred a deployment at unreasonable risk of critical harm. S8828, signed in 2026, repeals that article and enacts a new one without the sentence.',
              [(f'S6953-B, signed Dec. 19, 2025 (Chapter 699): sec. 1421(2) (PDF page {p3})', l3),
               (f'S8828, signed March 27, 2026 (Chapter 96): sec. 2 (PDF page {p4})', l4)],
              'Both bills as the New York Senate\'s open legislation site serves them, 300 dpi. The Assembly\'s official pages print '
              'S6953-B "12/19/2025 SIGNED CHAP.699" and S8828 "03/27/2026 SIGNED CHAP.96". ' + S8828_GATE + ' ' + SPLIT_NOTE, 'card3')
    crop_card(out, CARDS[3], 4, 'The list, on the page Dario Amodei published: five elements an AI safety law should have.',
              [('The list opens', C('card4_the_list_opens')[0]),
               (f"1. {e['E1']['head']}", C('card4_element_1')[0])], ESSAY_SRC, 'card4')
    crop_card(out, CARDS[4], 5, 'Elements 2 and 3: mandatory testing with a power to block, and embedded evaluators.',
              [(f"2. {e['E2']['head']}: the testing", C('card5_element_2_testing')[0]),
               (f"2. {e['E2']['head']}: the power to block", C('card5_element_2_block')[0]),
               (f"3. {e['E3']['head']}", C('card5_element_3')[0])], ESSAY_SRC, 'card5')
    crop_card(out, CARDS[5], 6, 'Elements 4 and 5: a waiting period before a model improves its successors, and an agency that paces the frontier.',
              [(f"4. {e['E4']['head']}", C('card6_element_4')[0]),
               (f"5. {e['E5']['head']}", C('card6_element_5')[0])], ESSAY_SRC, 'card6')
    l9a, p9a = L(bill, cs['E2']['sentence'], bp)
    crop_card(out, CARDS[6], 7, 'The MONITOR Act, S. 5856, would bar deployment until an independent evaluation is complete and the government approves.',
              [(f'Element 2, testing with approval: sec. 9(a), the whole sentence (PDF page {p9a})', l9a)], MONITOR_FOOT, 'card7')
    lead, pl = L(bill, S10C_LEAD, bp); l10, _ = L(bill, S10C1, bp)
    l8, p8 = L(bill, cs['E3']['sentence'], bp); l4a, p4a = L(bill, cs['E5']['sentence'], bp); lf, pf = L(bill, S9F, bp)
    crop_card(out, CARDS[7], 8, 'Also in S. 5856: an emergency order that can halt training, a resident monitor for each developer, agency standards.',
              [(f'Element 2: sec. 10(c)(1), an emergency order (PDF page {pl})', lead + l10),
               (f'Element 3: sec. 8(a)(1) (PDF page {p8})', l8),
               (f'Element 5: sec. 4(a), agency standards (PDF page {p4a})', l4a),
               (f'Element 5: sec. 9(f)(2)(A), a restriction names the standard; for deployment, not training (PDF page {pf})', lf)],
              MONITOR_FOOT.replace('(status file).', '(status file). The emergency order needs a finding of imminent risk of severe harm (sec. 10(b)(1)).'), 'card8')


def draw_all(out):
    el = tsv(here('data', 'input', 'elements.tsv'))
    rows = tsv(here('data', 'input', 'rows.tsv'))
    cells = tsv(here('data', 'input', 'cells.tsv'))
    cnt = counts(cells, rows)
    with open(os.path.join(out, 'counts.tsv'), 'w', encoding='utf-8') as f:
        f.write('row\tlabel\tgroup\tfull_marks\thalf_marks\tpending_cells\tof\n')
        grp = {r['row']: r['group'] for r in rows}
        for x in cnt:
            f.write('\t'.join(str(v) for v in [x['row'], x['label'], grp[x['row']], x['full_marks'], x['half_marks'], x['pending_cells'], x['of']]) + '\n')
    card1(out, el, rows, cells, cnt)
    crop_cards(out, el, cells)
    with open(os.path.join(out, 'layout.tsv'), 'w', encoding='utf-8') as f:
        f.write('card\tkind\tx\ty\tsize\ttext\n')
        for r in LAYOUT:
            f.write('\t'.join(str(v) for v in r) + '\n')
