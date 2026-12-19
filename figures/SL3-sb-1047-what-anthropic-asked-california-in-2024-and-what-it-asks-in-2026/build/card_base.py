#!/usr/bin/env python3
"""card_base.py (taken from the model pack SL1, unchanged in its functions): drawing and crop helpers for pack SL3.
Original note follows. card.py: draws the cards of pack SL1 from data/input/, crops/ and pages/.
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


