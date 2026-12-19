#!/usr/bin/env python3
"""card_tools.py: the drawing and crop tools of the model entry SL4 (its build/card.py up to its list of crops), unchanged but
for this docstring and the names of the cards (CARDS and KICKS are set by build/card.py). Needs Pillow, numpy, poppler-utils."""
import csv, json, os, re, subprocess, tempfile, html as _html
from PIL import Image, ImageDraw, ImageFont
import numpy as np

PAPER, INK, SECOND, MUTED, HAIR, PANEL, ACCENT, ACCENT_TEXT = (
    '#faf9f5', '#141413', '#4a4843', '#77736a', '#e1dcd0', '#eeebe2', '#c96442', '#9a3e20')
LIGHT = '#e8b39d'   # the lighter step of the accent ("mostly the same words")
HIGHLIGHT = (244, 208, 188)
W, MARGIN = 3000, 135
FONT_FILES = {'inter': 'inter.woff2', 'newsreader': 'newsreader.woff2'}
WEIGHTS = {'r': ('inter', 400), 'b': ('inter', 600), 'x': ('inter', 700), 'h': ('newsreader', 650), 'N': ('newsreader', 700)}
CARDS = []  # set by build/card.py
KICKS = {}  # set by build/card.py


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
    d.text(xy, s, font=font(kind, size), fill=fill)
    LAYOUT.append([card, 'text', int(xy[0]), int(xy[1]), size, s])


def para(d, x, y, s, kind, size, width, fill=INK, lh=1.25, card=''):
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




# ------------------------------------------------------------------ round 2: a transcript's text layer with its page breaks joined
def joined_pages(pdf, by_lines=False):
    """Letters and digits of each page of a PDF, in reading order, with the page furniture left out: a margin line number (digits
    alone, starting left of x=100), the running head (the page's top line when it prints ASSEMBLY, sits above y=45 or is a page
    number alone) and the page number
    printed alone on the page's lowest line. Returns (stream, page_of_each_character) so a sentence that runs over a page break is
    found whole, with the printed pages it spans."""
    stream, where = [], []
    for pi, (pw, ph, ws) in enumerate(words_of(pdf)):
        if not ws:
            continue
        top, low = min(w[1] for w in ws), max(w[1] for w in ws)
        head = [w for w in ws if abs(w[1] - top) < 2]
        foot = [w for w in ws if abs(w[1] - low) < 2]
        drop = set()
        if any('ASSEMBLY' in w[4] for w in head) or top < 45 or (len(head) == 1 and head[0][4].isdigit()):
            drop |= {id(w) for w in head}
        if len(foot) == 1 and foot[0][4].isdigit() and low > 0.85 * ph:
            drop |= {id(foot[0])}
        if by_lines:  # one column set in lines (a floor transcript): read each printed line left to right, lines top to bottom
            ws = sorted(ws, key=lambda w: (round((w[1] + w[3]) / 6), w[0]))
        for w in ws:
            if id(w) in drop or (w[4].isdigit() and len(w[4]) <= 2 and w[0] < 100):  # margin numbers: New York's prints, the Senate's transcript
                continue
            a = alnum(w[4].replace('\u2019', "'"))
            stream.append(a)
            where += [pi + 1] * len(a)
    return ''.join(stream), where


def find_joined(pdf, sentence, by_lines=False, _cache={}):
    """(found, first PDF page, last PDF page) of a sentence in the joined text layer."""
    if (pdf, by_lines) not in _cache:
        _cache[(pdf, by_lines)] = joined_pages(pdf, by_lines)
    s, where = _cache[(pdf, by_lines)]
    t = alnum(sentence.replace('\u2019', "'"))
    j = s.find(t)
    if j < 0 or not t:
        return False, None, None
    return True, where[j], where[j + len(t) - 1]
