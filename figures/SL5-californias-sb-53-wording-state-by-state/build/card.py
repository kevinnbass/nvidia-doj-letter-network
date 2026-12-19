#!/usr/bin/env python3
"""card.py: draws the cards of this entry from counts.tsv and crops/.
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
CARDS = ['card_1_californias_ai_safety_law_state_by_state.png', 'card_2_one_item_in_three_more_states_bills.png',
         'card_3_what_louisianas_bill_holds_of_its_own.png']
KICKS = {1: "CALIFORNIA'S AI SAFETY LAW, STATE BY STATE", 2: "CALIFORNIA'S AI SAFETY LAW, STATE BY STATE", 3: "CALIFORNIA'S AI SAFETY LAW, STATE BY STATE"}
TN_DRAWN = True  # set by build_cards.py from counts.tsv (tn_drawn)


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


def put_crop(img, d, card, name, x, y, width, label=None, label_size=70, count_line=None):
    """A crop, whole, its label above it (and, round 2, the bill's whole count in one line under the label), a hairline around it."""
    meta = crop_meta(name)
    lab = label or meta['label']
    y = para(d, x, y, lab, 'b', label_size, width, SECOND, 1.08, card) + 6
    if count_line:
        text(d, (x, y), count_line, 'x', label_size, ACCENT_TEXT, card)
        LAYOUT.append([card, 'countline', x, y, label_size, name + '|' + count_line])
        y += int(label_size * 1.15) + 4
    im = Image.open(here('crops', meta['file'])).convert('RGB')
    sc = min(XH_TARGET / meta['x_height_px_as_cut'], (width - 6) / im.width)
    im = im.resize((round(im.width * sc), round(im.height * sc)), Image.LANCZOS)
    img.paste(im, (x + 3, y + 3))
    d.rectangle([x, y, x + im.width + 5, y + im.height + 5], outline=HAIR, width=3)
    h = im.height + 6
    LAYOUT.append([card, 'crop', x + 3, y + 3, im.width, f"{name}|{meta['passage'][:60]}|h={im.height}"])
    return y + h


# ------------------------------------------------------------------ the crops (tools/make_crops.py reads this list)
HOW = 'the official PDF rendered by pdftoppm at 300 dpi'
DECEPTIVE = ('A frontier model that uses deceptive techniques against the frontier developer to subvert the controls or monitoring of '
             '{its} frontier developer outside of the context of an evaluation designed to elicit this behavior and in a manner that '
             'demonstrates materially increased catastrophic risk.')
KEY = 'uses deceptive techniques against the frontier developer to subvert the controls or monitoring'
CROPS = [
    dict(name='c2_ma_deceptive', card=2, file='pages/bills/MA-S2630-194.pdf', printed_page='4 of 23', how=HOW, mark=KEY,
         label="Massachusetts S. 2630, ch. 93M, section 1(d)(4), page 4 of 23, {l}",
         passage=DECEPTIVE.format(its='its')),
    dict(name='c2_la_deceptive', card=2, file='pages/bills/LA-SB474-engrossed.pdf', printed_page='4 of 17', how=HOW, mark=KEY,
         label="Louisiana SB 474 (engrossed), R.S. 51:3111.2(5)(e), page 4 of 17, {l}",
         passage=DECEPTIVE.format(its='its')),
    dict(name='c2_ut_deceptive', card=2, file='pages/bills/UT-HB0286S01-first-substitute.pdf', printed_page='4', how=HOW, mark=KEY,
         label="Utah H.B. 286 (first substitute), 13-72b-101(10)(d), page 4, {l}",
         passage=DECEPTIVE.format(its='the').replace('A frontier model', 'a frontier model')),
    dict(name='c3_la_audit', card=3, file='pages/bills/LA-SB474-engrossed.pdf', printed_page='8 of 17', how=HOW,
         mark=['Beginning on July 1, 2028, and at least annually thereafter', 'retain a third-party auditor'],
         label="Louisiana SB 474 (engrossed), R.S. 51:3111.3(F)(1), page 8 of 17, {l}",
         passage=("F.(1) Beginning on July 1, 2028, and at least annually thereafter, a large frontier developer shall retain a third-party "
                  "auditor to produce a report signed and certified by the auditor that contains but is not limited to both of the following: "
                  "(a) A detailed assessment of whether the large frontier developer has substantially complied with its frontier AI framework "
                  "during the prior year, including cybersecurity and biochemical risk management provisions.")),  # round 2: cut at line 11, item (a) whole (item (b) is "partly")
]


def crop_label(name):
    meta = crop_meta(name)
    first = int(meta['printed_line_of_first_line'])
    k = meta['printed_lines']
    ln = f'line {first}' if k == 1 else f'lines {first}-{first + k - 1}'
    return meta['label'].replace('{l}', ln)


def split_note(names):
    return ' Long printed lines shown in two parts.' if any(crop_meta(nm)['long_lines_in_two_parts'] for nm in names) else ''


# ------------------------------------------------------------------ the cards
def C():
    return {r['key']: r for r in tsv(here('counts.tsv'))}


def n(c, k):
    return int(c[k]['value'])


ROWS = [  # (key, label, status in the record's words), ranked by the share "the same words"; round 2: Massachusetts' later text
    # stands directly under Massachusetts' first row (whatever its share), no status opens on a doubled "bill;" or "law;"
    ('ma', "Massachusetts' bill (S. 2630)", 'reported favorably and referred to Senate Ways and Means, Oct. 2025'),
    ('ma2', "Massachusetts, the Senate's later text", "Section 164 of the Senate's economic development bill, July 2026"),
    ('ny2026', "New York's law (2026)", 'signed March 2026'),
    ('il', "Illinois' law", 'approved July 2026'),
    ('tn', "Tennessee's bill", 'as introduced; in April 2026 the House passed a substitute without the frontier-developer duties'),
    ('la', "Louisiana's bill", 'amended on the Senate floor and returned to the calendar, April 2026'),
    ('ut', "Utah's bill", 'did not pass, March 2026'),
]
LOW = [('ny2025', "New York's first text (2025)", 'signed Dec. 2025'),
       ('s5856', 'A federal bill (S. 5856), the control', 'as introduced')]
STATUS_PX = 80  # round 2: the status labels larger (at least 60 px at 3000 wide)
LOW_IN_ONE_LINE = False  # set by card1 when the card would pass 1.25 to 1


def bar_row(im, d, cd, c, y, key, lab, status, ink, BW):
    same, mostly, tot = n(c, key + '_same'), n(c, key + '_mostly'), n(c, key + '_total')
    text(d, (MARGIN, y), lab, 'x', 80, ink, cd)
    sx = MARGIN + d.textlength(lab, font=font('x', 80)) + 30
    if W - MARGIN - sx < 1300:  # round 2: a long row name puts its status on the line below, full width
        yy = para(d, MARGIN, y + 92, status, 'r', STATUS_PX, W - 2 * MARGIN, SECOND, 1.06, cd)
    else:
        yy = para(d, sx, y + 2, status, 'r', STATUS_PX, W - MARGIN - sx, SECOND, 1.06, cd)
    y = max(y + 92, yy + 4)
    d.rectangle([MARGIN, y, MARGIN + BW, y + 58], fill=HAIR)
    w1 = round(BW * same / tot)
    w2 = round(BW * mostly / tot)
    d.rectangle([MARGIN, y, MARGIN + w1, y + 58], fill=ACCENT)
    d.rectangle([MARGIN + w1, y, MARGIN + w1 + w2, y + 58], fill=LIGHT)
    LAYOUT.append([cd, 'bar', MARGIN, y, w1, f'{key}:same={same}:mostly={mostly}:total={tot}'])
    vx = MARGIN + BW + 40
    text(d, (vx, y - 16), f'{same} of {tot}', 'x', 84, ACCENT_TEXT if key == 'ma' else INK, cd)
    text(d, (vx + d.textlength(f'{same} of {tot}', font=font('x', 84)) + 24, y - 4), f'+{mostly} mostly', 'r', 70, SECOND, cd)
    return y + 84


def card1(out):
    c = C()
    H = 3750
    im = Image.new('RGB', (W, H), PAPER)
    d = ImageDraw.Draw(im)
    cd = 'card1'
    kicker(d, cd, 1)
    y = para(d, MARGIN, 250, "California's AI safety law, State by State.", 'h', 124, W - 2 * MARGIN, INK, 1.06, cd) + 60
    d.rectangle([MARGIN, y + 14, MARGIN + 16, y + 190], fill=ACCENT)
    big = f"{n(c, 'ma_same')} of {n(c, 'ma_total')}"
    text(d, (MARGIN + 46, y - 14), big, 'N', 180, ACCENT_TEXT, cd)
    bx = MARGIN + 46 + d.textlength(big, font=font('N', 180)) + 50
    yy = para(d, bx, y + 14, "sentences and numbered items of Massachusetts' bill S. 2630 repeat the wording of California's AI safety law",
              'b', 70, W - MARGIN - bx, SECOND, 1.1, cd)
    y = max(yy, y + 190) + 20
    d.rectangle([MARGIN, y, W - MARGIN, y + 3], fill=HAIR)
    y += 26
    BW = W - 2 * MARGIN - 900
    rows = [r for r in ROWS if r[0] != 'tn' or TN_DRAWN]
    for key, lab, status in rows:
        y = bar_row(im, d, cd, c, y, key, lab, status, INK, BW)
    d.rectangle([MARGIN, y, W - MARGIN, y + 3], fill=HAIR)
    y += 22
    if LOW_IN_ONE_LINE:
        s = 'The low end, measured the same way: ' + '; '.join(
            f"{lab}, {n(c, key + '_same')} of {n(c, key + '_total')}" for key, lab, status in LOW) + '.'
        y = para(d, MARGIN, y, s, 'b', 70, W - 2 * MARGIN, MUTED, 1.1, cd) + 16
        for key, lab, status in LOW:
            LAYOUT.append([cd, 'lowline', MARGIN, y, 0, f"{key}:same={n(c, key + '_same')}:total={n(c, key + '_total')}"])
    else:
        text(d, (MARGIN, y), 'The low end, measured the same way', 'b', 70, MUTED, cd)
        y += 86
        for key, lab, status in LOW:
            y = bar_row(im, d, cd, c, y, key, lab, status, MUTED, BW)
    y = para(d, MARGIN, y + 4, ("Dark: 90% or more of an item's words stand in runs of six or more words, in order, in its closest SB 53 "
                                "sentence. Light, \"mostly\": half or more. New York's and Illinois' names and offices read as California's, as the rule fixes; the other States' as printed."),
             'r', 70, W - 2 * MARGIN, SECOND, 1.12, cd) + 18
    d.rectangle([MARGIN, y, W - MARGIN, y + 3], fill=HAIR)
    y += 20
    foot = ("Counted: each measure's part that sets frontier developers' duties. Prints: Massachusetts S. 2630 (Oct. 16, 2025 cover) and "
            "S.3228 (July 24, 2026), its chapter 93M; Louisiana SB 474 as engrossed; Utah H.B. 286, first substitute; "
            + ("Tennessee SB 2171 as introduced; " if TN_DRAWN else "") +
            "New York S8828, S6953-B; Illinois P.A. 104-0538; SB 53 as chaptered. "
            "Dated actions for Massachusetts, Louisiana and Utah: AI Legislation Project"
            + ("; for Tennessee: the General Assembly's bill page." if TN_DRAWN else "."))
    y = para(d, MARGIN, y, foot, 'r', 70, W - 2 * MARGIN, MUTED, 1.1, cd)
    if y + 50 > H:
        raise SystemExit(f'card 1 runs to {y + 50} px')
    if (y + 50) / W > 1.25 and not LOW_IN_ONE_LINE:
        return 'retry'
    im.crop((0, 0, W, y + 50)).save(os.path.join(out, CARDS[0]))


WHOLE_COUNT = {  # round 2 (the co-supervisor's ruling, option B): each bill's whole count under its crop's label
    'c2_ma_deceptive': 'Massachusetts S. 2630: {ma_same} of {ma_total} in the same words',
    'c2_la_deceptive': 'Louisiana: {la_same} of {la_total}', 'c2_ut_deceptive': 'Utah: {ut_same} of {ut_total}'}


def card2(out):
    c = C()
    H = 3750
    im = Image.new('RGB', (W, H), PAPER)
    d = ImageDraw.Draw(im)
    cd = 'card2'
    kicker(d, cd, 2)
    y = para(d, MARGIN, 250, "One item of California's law in three more States' bills.", 'h', 100, W - 2 * MARGIN, INK, 1.06, cd) + 8
    # round 2: the typeset SB 53 item gives way to one line naming it (the whole-count lines under the labels need the room; the
    # crops print the item's words three times)
    y = para(d, MARGIN, y, "The item: California's SB 53, section 22757.11(d)(4), a kind of critical safety incident. Shaded: its key words.",
             'r', 70, W - 2 * MARGIN, SECOND, 1.1, cd) + 12
    names = ('c2_ma_deceptive', 'c2_la_deceptive', 'c2_ut_deceptive')
    for nm in names:
        d.rectangle([MARGIN, y, W - MARGIN, y + 3], fill=HAIR)
        y += 18
        y = put_crop(im, d, cd, nm, MARGIN, y, W - 2 * MARGIN, label=crop_label(nm), label_size=70,
                     count_line=WHOLE_COUNT[nm].format(**{k: n(c, k) for k in c if k.endswith(('_same', '_total'))})) + 14
    d.rectangle([MARGIN, y, W - MARGIN, y + 3], fill=HAIR)
    y += 18
    foot = ("Utah's print reads \"the\" where the others read \"its\" (line 110). "
            "Underlining and bold are the prints' own." + split_note(names))
    y = para(d, MARGIN, y, foot, 'r', 70, W - 2 * MARGIN, MUTED, 1.12, cd)
    if y + 50 > H:  # H = 3750, 1.25 x 3000
        raise SystemExit(f'card 2 runs to {y + 50} px')
    im.crop((0, 0, W, y + 50)).save(os.path.join(out, CARDS[1]))


def card3(out):
    c = C()
    H = 3750
    im = Image.new('RGB', (W, H), PAPER)
    d = ImageDraw.Draw(im)
    cd = 'card3'
    kicker(d, cd, 3)
    y = para(d, MARGIN, 250, "What Louisiana's bill holds of its own.", 'h', 112, W - 2 * MARGIN, INK, 1.06, cd) + 10
    y = para(d, MARGIN, y, (f"{n(c, 'la_own')} of the bill's {n(c, 'la_total')} sentences and numbered items are its own (under 20% of their words in runs "
                            "shared with any one SB 53 sentence). One of them: from July 1, 2028, a yearly third-party audit of each large frontier developer."),
             'r', 70, W - 2 * MARGIN, SECOND, 1.12, cd) + 24
    names = ('c3_la_audit',)
    d.rectangle([MARGIN, y, W - MARGIN, y + 3], fill=HAIR)
    y += 18
    y = put_crop(im, d, cd, 'c3_la_audit', MARGIN, y, W - 2 * MARGIN, label=crop_label('c3_la_audit')) + 22
    d.rectangle([MARGIN, y, W - MARGIN, y + 3], fill=HAIR)
    y += 22
    foot = ("The print counted is the engrossed bill, before the Senate's later floor amendments (April 21, 2026)." + split_note(names))
    y = para(d, MARGIN, y, foot, 'r', 70, W - 2 * MARGIN, MUTED, 1.1, cd)
    if y + 50 > H:
        raise SystemExit(f'card 3 runs to {y + 50} px')
    im.crop((0, 0, W, y + 50)).save(os.path.join(out, CARDS[2]))


def draw_all(out):
    global TN_DRAWN
    LAYOUT.clear()
    c = C()
    TN_DRAWN = c.get('tn_drawn', {}).get('value') == '1'
    global LOW_IN_ONE_LINE
    LOW_IN_ONE_LINE = False
    if card1(out) == 'retry':
        del LAYOUT[:]
        LOW_IN_ONE_LINE = True
        card1(out)
    card2(out); card3(out)
    with open(os.path.join(out, 'layout.tsv'), 'w', encoding='utf-8') as f:
        f.write('card\tkind\tx\ty\tsize\ttext\n')
        for r in LAYOUT:
            f.write('\t'.join(str(v).replace('\t', ' ') for v in r) + '\n')
