#!/usr/bin/env python3
"""card.py: draws the three cards of this entry from counts.tsv, tables/ and crops/ (the helpers are the posted entry SL4's).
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
FONT_FILES = {'inter': 'inter.woff2', 'newsreader': 'newsreader.woff2'}
WEIGHTS = {'r': ('inter', 400), 'b': ('inter', 600), 'x': ('inter', 700), 'h': ('newsreader', 650), 'N': ('newsreader', 700)}
CARDS = ['card_1_the_line_of_time_the_framework_points_by_print.png', 'card_2_the_legislatures_own_words.png',
         'card_3_the_frameworks_point_and_the_bills_sentence.png']
KICKS = {1: "CALIFORNIA'S AI SAFETY LAW, PRINT BY PRINT", 2: "CALIFORNIA'S AI SAFETY LAW: THE LEGISLATURE'S ANALYSES",
         3: "CALIFORNIA'S AI SAFETY LAW: POINT AND SENTENCE"}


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


# ------------------------------------------------------------------ the crops (tools/make_crops.py reads this list)
# source gov: file in this entry (the rendering cut), source_file (the official file); company: a document of record/company_documents.tsv
ANALYSIS_HOW = "the Legislature's .docx file as filed, rendered unchanged to PDF by LibreOffice headless, then pdftoppm at 300 dpi"
PRINT_HOW = ("the print's official XML (its processing instructions, which hold the struck-out matter, removed) set as plain HTML "
             "(build/plain_print.py; the XML holds no line breaks, so each sentence is set to start a line), printed to PDF by headless Chrome, "
             "rendered by pdftoppm at 300 dpi")
A390544 = dict(file='pages/california/analyses_rendered/ANALYSIS__2025-07-08__Assembly_Privacy_and_Consumer_Protection__id_390544.pdf',
               source_file='pages/california/sb53/ANALYSIS__2025-07-08__Assembly_Privacy_and_Consumer_Protection__id_390544.docx')
A387496 = dict(file='pages/california/analyses_rendered/ANALYSIS__2025-05-23__Sen_Floor_Analyses__id_387496.pdf',
               source_file='pages/california/sb53/ANALYSIS__2025-05-23__Sen_Floor_Analyses__id_387496.docx')
P0717 = dict(file='pages/california/plain/PRINT__2025-07-17__Amended_Assembly__version_94.plain.pdf',
             source_file='pages/california/sb53/PRINT__2025-07-17__Amended_Assembly__version_94.xml')
BEFORE = "In response to these concerns, the author has agreed to amendments that add a second threshold to better define the intended scope."
THRESHOLD = ("Under the amendments, a \u201clarge developer\u201d must also have annual gross revenues exceeding $100,000,000, a threshold "
             "recently referenced by Anthropic in its description of their transparency framework.")
IMPLEMENT = "This bill seeks to implement the recommendations of the Working Group Report."
SOURCE_LINE = "SOURCE: Economic Security California Action Encode Secure AI Project"
FALSE_0717 = ("A large developer shall not make a materially false or misleading statement about catastrophic risk from its foundation "
              "models, its management of catastrophic risk, or its implementation of or compliance with its safety and security protocol.")
CURE_0717 = ("If the violation is a first violation subject to a civil penalty pursuant to subparagraph (A), a large developer shall be "
             "provided with a 30-day period to cure the violation after notification by the Attorney General.")
CROPS = [
    dict(name='c2_a_threshold', card=2, source='gov', how=ANALYSIS_HOW, **A390544,
         label='(a) Assembly Committee on Privacy and Consumer Protection, analysis for the hearing of July 16, 2025, of the print amended July 8, 2025; PDF page {p} of the rendering',
         passage=BEFORE + ' ' + THRESHOLD,
         mark=('the author has agreed to amendments', 'a threshold recently referenced by Anthropic in its description of their transparency framework')),
    dict(name='c2_b_source', card=2, source='gov', how=ANALYSIS_HOW, **A387496,
         label='(b) Senate Rules Committee, Office of Senate Floor Analyses, third reading, of the print amended May 23, 2025; PDF page {p} of the rendering',
         passage=SOURCE_LINE, mark=('Economic Security California Action', 'Encode', 'Secure AI Project')),
    dict(name='c2_c_implement', card=2, source='gov', how=ANALYSIS_HOW, **A390544,
         label='(c) The same Assembly committee analysis as (a), hearing of July 16, 2025; PDF page {p} of the rendering',
         passage=IMPLEMENT, mark='seeks to implement the recommendations of the Working Group Report'),
    dict(name='c3_a_framework', card=3, source='company', file='anthropic_framework',
         label='Anthropic, "Proposed Frontier Model Transparency Framework", point IV.A, PDF page {p}',
         passage='Prohibit intentionally false or materially misleading statements related to SDF compliance',
         mark='Prohibit intentionally false or materially misleading statements related to SDF compliance'),
    dict(name='c3_a_bill', card=3, source='gov', how=PRINT_HOW, **P0717,
         label="California's bill (SB 53) as amended in the Assembly July 17, 2025, \u00a7 22757.12(e), rendered from the Legislature's official XML",
         passage=FALSE_0717, mark=('materially false or misleading statement', 'its implementation of or compliance with its safety and security protocol')),
    dict(name='c3_b_framework', card=3, source='company', file='anthropic_framework',
         label='Anthropic, "Proposed Frontier Model Transparency Framework", point IV.C, PDF page {p}',
         passage='30-day right to cure', mark='30-day right to cure'),
    dict(name='c3_b_bill', card=3, source='gov', how=PRINT_HOW, **P0717,
         label="California's bill (SB 53) as amended in the Assembly July 17, 2025, \u00a7 22757.16(a)(1)(B)(i), rendered from the Legislature's official XML",
         passage=CURE_0717, mark='a 30-day period to cure the violation after notification by the Attorney General'),
]


def crop_label(name):
    meta = crop_meta(name)
    return meta['label'].replace('{p}', str(meta['page_of_rendering']))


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
# the line of time: (date as printed, short date, what, kind, key of the print or '')
TIMELINE = [
    ('2025-01-07', 'Jan. 7', "The bill is introduced", 'print', 'P01'),
    ('2025-02-27', 'Feb. 27', 'Print amended in the Senate', 'print', 'P02'),
    ('2025-03-27', 'Mar. 27', 'Print amended in the Senate', 'print', 'P03'),
    ('2025-05-23', 'May 23', 'Print amended in the Senate', 'print', 'P04'),
    ('2025-06-17', 'June 17', "The Governor's working group publishes its report; it holds {rb} or {ra} of the {pts} points (two readers), {both} of them among the {p05} that first stand on July 8", 'event', ''),
    ('2025-07-07', 'July 7', 'Anthropic posts a two-page framework for a transparency law: {pts} points', 'anthropic', ''),
    ('2025-07-08', 'July 8', 'Print amended in the Assembly', 'print', 'P05'),
    ('2025-07-16', 'July 16', 'An Assembly committee\'s analysis: the author agreed to add a revenue line, "a threshold recently referenced by Anthropic"', 'anthropic', ''),
    ('2025-07-17', 'July 17', 'Print amended in the Assembly; the revenue line first stands here', 'print', 'P06'),
    ('2025-09-02', 'Sept. 2', 'Print amended in the Assembly', 'print', 'P07'),
    ('2025-09-05', 'Sept. 5', 'Print amended in the Assembly', 'print', 'P08'),
    ('2025-09-08', 'Sept. 8', 'Anthropic endorses the bill', 'anthropic', ''),
    ('2025-09-17', 'Sept. 17', 'Enrolled print', 'print', 'P09'),
    ('2025-09-29', 'Sept. 29', 'The Governor approves it; the chaptered print', 'print', 'P10'),
]
SQ, GAP = 58, 12  # round 2: smaller squares, a wider text column (card 1 stays squarish with its new row)
LH = 74
NOT_NAMES = {'II.C.4': 'a named responsible officer', 'II.C.6': 'a separate confirmation before deployment', 'IV.C': 'a 30-day right to cure',
             'I.A': 'scope by thresholds', 'I.B': 'no duties for small companies', 'II.A': 'a development framework', 'II.B': 'the risks defined',
             'II.C.1': 'the models covered', 'II.C.2': 'how risks are assessed', 'II.C.3': 'how the framework is modified', 'II.C.5': 'whistleblower processes',
             'II.C.7': 'five years of copies', 'III.A.1': 'the framework published', 'III.A.2': 'a system card', 'III.A.3': 'compliance certified',
             'III.B': 'redactions', 'IV.A': 'no false statements', 'IV.B': 'Attorney General penalties'}


def card1():
    c = C()
    im, d, cd = new_card(1)
    head = ("July 7, 2025: Anthropic posts a two-page framework for an AI law. July 8: California's bill is amended. "
            f"{n(c, 'fw_first_P05')} of the framework's {n(c, 'fw_points')} points first stand in that print.")
    y = para(d, MARGIN, 250, head, 'h', 100, W - 2 * MARGIN, INK, 1.08, cd) + 40
    d.rectangle([MARGIN, y + 14, MARGIN + 16, y + 170], fill=ACCENT)
    big = f"{n(c, 'fw_held')} of {n(c, 'fw_points')}"
    text(d, (MARGIN + 46, y - 14), big, 'N', 170, ACCENT_TEXT, cd)
    bx = MARGIN + 46 + d.textlength(big, font=font('N', 170)) + 50
    yy = para(d, bx, y + 10, (f"of the framework's points are in the law as signed, {n(c, 'fw_whole')} whole and {n(c, 'fw_part')} in part. "
                              "Each square below is one point."),
              'b', 70, W - MARGIN - bx, SECOND, 1.1, cd)
    y = max(yy, y + 175) + 20
    d.rectangle([MARGIN, y, W - MARGIN, y + 3], fill=HAIR)
    y += 24
    XD, XL, XT, XS, XB = MARGIN, MARGIN + 330, MARGIN + 390, 1850, 2450
    BWMAX = W - MARGIN - XB - 170
    y1 = para(d, XS, y, "Framework points first here", 'b', 70, XB - XS - 30, SECOND, 1.06, cd)
    y2 = para(d, XB, y, "Law's sentences first here", 'b', 70, W - MARGIN - XB, MUTED, 1.06, cd)
    y = max(y1, y2) + 30
    top = y
    centres = []
    lawmax = max(n(c, 'law_first_' + k) for *_, k in TIMELINE if k)
    for date, short, what, kind, key in TIMELINE:
        what = what.format(rb=n(c, 'report_holds_reader_b'), ra=n(c, 'report_holds_reader_a'), pts=n(c, 'fw_points'),
                           both=n(c, 'fw_first_P05_in_report_both'), p05=n(c, 'fw_first_P05'))
        ink = ACCENT_TEXT if kind == 'anthropic' else (INK if kind == 'print' else SECOND)
        kd = 'x' if kind != 'print' else 'b'
        lines = wrap(d, what, font(kd, 70), XS - XT - 40)
        rh = max(len(lines) * LH, SQ) + 10
        cy = y + 37
        text(d, (XD, y), short, 'x', 70, ink, cd)
        yy = y
        for ln in lines:
            text(d, (XT, yy), ln, kd, 70, ink, cd); yy += LH
        centres.append((cy, kind))
        if key:
            pts = n(c, 'fw_first_' + key)
            for i in range(pts):
                x = XS + i * (SQ + GAP)
                d.rectangle([x, y + 4, x + SQ, y + 4 + SQ], fill=ACCENT)
            if pts:
                LAYOUT.append([cd, 'squares', XS, y + 4, pts, f'{key}:framework points first here={pts}'])
                text(d, (XS + pts * (SQ + GAP) + 10, y - 2), str(pts), 'x', 70, ACCENT_TEXT, cd)
            lu = n(c, 'law_first_' + key)
            bw = round(BWMAX * lu / lawmax)
            if lu:
                d.rectangle([XB, y + 18, XB + bw, y + 18 + 40], fill=MUTED)
            LAYOUT.append([cd, 'bar', XB, y + 18, bw, f'{key}:law units first here={lu}'])
            text(d, (XB + bw + (16 if lu else 0), y - 2), str(lu), 'b', 70, SECOND, cd)
        y += rh
    # the line of time, with a dated mark at each row
    d.rectangle([XL - 3, top + 20, XL + 3, y - 50], fill=SECOND)
    for cy, kind in centres:
        r = 22 if kind != 'print' else 15
        col = ACCENT if kind == 'anthropic' else (INK if kind == 'print' else SECOND)
        if kind == 'event':
            d.rectangle([XL - r, cy - r, XL + r, cy + r], fill=col)
        else:
            d.ellipse([XL - r, cy - r, XL + r, cy + r], fill=col)
    d.rectangle([MARGIN, y, W - MARGIN, y + 3], fill=HAIR)
    y += 22
    text(d, (XD, y), 'Never', 'x', 70, INK, cd)
    nots = [NOT_NAMES[r['point']] for r in tsv(here('tables', 'framework_point_by_point.tsv')) if r['drawn_verdict'] not in ('IN THE LAW', 'IN THE LAW IN PART')]
    lines = wrap(d, 'Not in the law: ' + '; '.join(nots), font('b', 70), XS - XT - 40)
    yy = y
    for ln in lines:
        text(d, (XT, yy), ln, 'b', 70, INK, cd); yy += LH
    for i in range(n(c, 'fw_not')):
        x = XS + i * (SQ + GAP)
        d.rectangle([x, y + 4, x + SQ, y + 4 + SQ], fill=MUTED)
    LAYOUT.append([cd, 'squares', XS, y + 4, n(c, 'fw_not'), f"not in the law={n(c, 'fw_not')}"])
    text(d, (XS + n(c, 'fw_not') * (SQ + GAP) + 10, y - 2), str(n(c, 'fw_not')), 'x', 70, SECOND, cd)
    y = max(yy, y + SQ) + 30
    d.rectangle([MARGIN, y, W - MARGIN, y + 3], fill=HAIR)
    y += 22
    foot = (f"Dates as printed. A date shows order, not who wrote what. The framework's wording is not the law's: no run of six words is shared. "
            f"Two readers matched the points by a fixed rule; the later print and the weaker verdict are drawn. "
            f"Grey bars: the law's {n(c, 'law_units')} sentences and numbered items, by first print. Prints: the Legislature's official files.")
    y = para(d, MARGIN, y, foot, 'r', 70, W - 2 * MARGIN, MUTED, 1.12, cd)
    finish(im, y, 1)


REVENUE_LINE_NOTE = ('The line first stands in the print of July 17, 2025: "annual gross revenues in excess of one hundred million dollars '
                     '($100,000,000)"; the print of July 8 does not hold it.')


def card2():
    im, d, cd = new_card(2)
    y = para(d, MARGIN, 250, 'A California Assembly committee, on the bill\'s revenue line: "a threshold recently referenced by Anthropic"',
             'h', 104, W - 2 * MARGIN, INK, 1.08, cd) + 10
    y = para(d, MARGIN, y, "Three passages, as the committees' files print them. Shaded: the words this card is about.",
             'r', 70, W - 2 * MARGIN, SECOND, 1.12, cd) + 16
    names = ('c2_a_threshold', 'c2_b_source', 'c2_c_implement')
    for nm in names:
        d.rectangle([MARGIN, y, W - MARGIN, y + 3], fill=HAIR)
        y += 16
        y = put_crop(im, d, cd, nm, MARGIN, y, W - 2 * MARGIN, label=crop_label(nm), label_size=70) + 18
        if nm == 'c2_a_threshold':
            y = para(d, MARGIN, y, REVENUE_LINE_NOTE, 'x', 72, W - 2 * MARGIN, ACCENT_TEXT, 1.1, cd) + 18
    d.rectangle([MARGIN, y, W - MARGIN, y + 3], fill=HAIR)
    y += 18
    foot = ("The analyses are the Legislature's own .docx files, rendered to PDF unchanged; the footnote number in (a) is the analysis's own. "
            "(b): the same three names stand under SOURCE in the later Senate floor analysis that prints \"Amended: 9/29/25\"." + split_note(names))
    y = para(d, MARGIN, y, foot, 'r', 70, W - 2 * MARGIN, MUTED, 1.12, cd)
    finish(im, y, 2)


def card3():
    im, d, cd = new_card(3)
    y = para(d, MARGIN, 250, "The framework's point, and the bill's sentence.", 'h', 104, W - 2 * MARGIN, INK, 1.08, cd) + 10
    y = para(d, MARGIN, y, f"Two of the {n(C(), 'fw_points')} points, each above the print in which both readers find it first. Shaded: the words compared.",
             'r', 70, W - 2 * MARGIN, SECOND, 1.12, cd) + 16
    for a, b, after in (('c3_a_framework', 'c3_a_bill', ''),
                        ('c3_b_framework', 'c3_b_bill', 'Gone from the print of Sept. 5, 2025; not in the law.')):
        d.rectangle([MARGIN, y, W - MARGIN, y + 3], fill=HAIR)
        y += 16
        y = put_crop(im, d, cd, a, MARGIN, y, W - 2 * MARGIN, label=crop_label(a), label_size=70) + 14
        y = put_crop(im, d, cd, b, MARGIN, y, W - 2 * MARGIN, label=crop_label(b), label_size=70) + 12
        if after:
            y = para(d, MARGIN, y, after, 'x', 72, W - 2 * MARGIN, ACCENT_TEXT, 1.1, cd) + 8
        y += 8
    d.rectangle([MARGIN, y, W - MARGIN, y + 3], fill=HAIR)
    y += 18
    foot = ("The print of July 8 already holds a bar on a \"materially false or misleading statement about catastrophic risk\"; the words on the developer's "
            "own protocol (\"its implementation of or compliance with its safety and security protocol\") first stand on July 17: the point is drawn at July 17 "
            "by both readers. The framework is cut from its PDF as printed; the bill is rendered from the Legislature's official XML, which holds no page "
            "or line (set here one sentence to a line). The two say it in different words: a point is matched, not a sentence." + split_note(('c3_a_framework', 'c3_a_bill', 'c3_b_framework', 'c3_b_bill')))
    y = para(d, MARGIN, y, foot, 'r', 70, W - 2 * MARGIN, MUTED, 1.12, cd)
    finish(im, y, 3)


def draw_all(out):
    OUT[0] = out
    LAYOUT.clear()
    card1(); card2(); card3()
    with open(os.path.join(out, 'layout.tsv'), 'w', encoding='utf-8') as f:
        f.write('card\tkind\tx\ty\tsize\ttext\n')
        for r in LAYOUT:
            f.write('\t'.join(str(v).replace('\t', ' ') for v in r) + '\n')
