#!/usr/bin/env python3
"""card.py: draws the three cards of this entry from counts.tsv and crops/.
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
CARDS = ['card_1_the_count_new_york_illinois_and_californias_sb_53.png', 'card_2_the_same_sentence_three_states.png',
         'card_3_what_anthropic_says_it_did.png', 'card_4_what_anthropic_says_it_did_continued.png']
KICKS = {1: "CALIFORNIA'S WORDING IN THREE STATES", 2: "CALIFORNIA'S WORDING IN THREE STATES",
         3: "THE THREE LAWS: ANTHROPIC'S OWN ACCOUNT", 4: "THE THREE LAWS: ANTHROPIC'S OWN ACCOUNT"}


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
SB53_HOW = 'the official XML set as plain HTML on a narrow page (tools/sb53_plain_html.py), printed to PDF by headless Chrome, rendered by pdftoppm at 300 dpi'
NY_HOW = "the Senate's PDF rendered by pdftoppm at 300 dpi"
IL_HOW = "the General Assembly's PDF rendered by pdftoppm at 300 dpi"
CA_FILE = dict(file='pages/california/CA-SB53-2025-CHP.plain.pdf', source_file='pages/california/CA-SB53-2025-CHP.xml')
LEADING = "is leading the world in artificial intelligence innovation and research through companies large and small and through the state's remarkable public and private universities."
FALSE = "A large frontier developer shall not make a materially false or misleading statement about its implementation of, or compliance with, its frontier AI framework."
CROPS = [
    dict(name='c1_ca_leading', card=1, source='gov', how=SB53_HOW, unmark=('California',), **CA_FILE,
         label="California SB 53, SECTION 1, rendered from the Legislature's official XML; approved Sept. 29, 2025",
         passage='California ' + LEADING),
    dict(name='c1_ny_leading', card=1, source='gov', file='pages/new_york/S8828.pdf', source_file='pages/new_york/S8828.pdf', lines='margin',
         how=NY_HOW, unmark=('New', 'York'), label="New York S8828, section 1, page {p}, {l}; signed March 27, 2026",
         passage='New York ' + LEADING),
    dict(name='c2_false_ca', card=2, source='gov', how=SB53_HOW, **CA_FILE,
         label="California SB 53, § 22757.12(e)(1)(B), rendered from the Legislature's official XML; approved Sept. 29, 2025", passage=FALSE),
    dict(name='c2_false_ny', card=2, source='gov', file='pages/new_york/S8828.pdf', source_file='pages/new_york/S8828.pdf', lines='margin',
         how=NY_HOW, label='New York S8828, § 1421(4)(a)(ii), page {p}, {l}; signed March 27, 2026', passage=FALSE),
    dict(name='c2_false_il', card=2, source='gov', file='pages/illinois/public_act_104-0538.pdf', source_file='pages/illinois/public_act_104-0538.pdf',
         lines='body', how=IL_HOW, label='Illinois Public Act 104-0538, Section 10(f)(1), page {p}; approved July 6, 2026', passage=FALSE),
    dict(name='c3_a_endorsing', card=3, source='company', file='endorsing_sb53',
         label='(a) Anthropic, "Anthropic is endorsing SB 53", anthropic.com, published Sep 8, 2025',
         passage="Anthropic is endorsing SB 53 , the California bill that governs powerful AI systems built by frontier AI developers like Anthropic. We’ve long advocated for thoughtful AI regulation and our support for this bill comes after careful consideration of the lessons learned from California's previous attempt at AI regulation (SB 1047). While we believe that frontier AI safety is best addressed at the federal level instead of a patchwork of state regulations, powerful AI advancements won’t wait for consensus in Washington.",
         mark='Anthropic is endorsing SB 53'),
    dict(name='c3_b_adolescence', card=3, source='company', file='adolescence',
         label='(b) Dario Amodei, chief executive, "The Adolescence of Technology", darioamodei.com, January 2026',
         passage="California's SB 53 and New York's RAISE Act are examples of this kind of legislation, which Anthropic supported and which have successfully passed. In supporting and helping to craft these laws, we’ve put a particular focus on trying to minimize collateral damage, for example by exempting smaller companies unlikely to produce frontier models from the law. 19 SB 53 and RAISE do not apply at all to companies with under $500M in annual revenue.",
         mark="In supporting and helping to craft these laws"),
    dict(name='c3_c_policy', card=3, source='company', file='policy_page',
         label='(c) Anthropic, anthropic.com/policy (no date printed; saved Nov. 26, 2026)',
         passage="We publish our own Responsible Scaling Policy and Transparency Hub , and have advocated for laws that require similar transparency, including California's SB 53, New York's RAISE Act, Illinois' SB 315, and the EU Code of Practice .",
         mark='have advocated for laws that require similar transparency'),
    dict(name='c3_d_risk_report', card=3, source='company', file='risk_report_aug2026',
         label='(d) Anthropic, "Risk Report: August 2026", PDF page 170',
         passage="In the past six months, we were the first frontier developer to endorse Illinois’s SB 315, signed in July. We testified repeatedly in support and publicly opposed a competing bill that would have shielded developers from liability, contrasting with other AI developers. We endorsed Massachusetts legislation that would establish some of the strongest AI safeguards in the country.",
         mark="the first frontier developer to endorse Illinois’s SB 315"),
]


def crop_label(name):
    meta = crop_meta(name)
    lab = meta['label']
    if '{p}' in lab:
        first = int(meta['printed_line_of_first_line'])
        k = meta['printed_lines']
        ln = f'line {first}' if k == 1 else f'lines {first}-{first + k - 1}'
        lab = lab.replace('{p}', str(meta['page_of_rendering'])).replace('{l}', ln)
    return lab


# ------------------------------------------------------------------ the cards
def C():
    return {r['key']: r for r in tsv(here('counts.tsv'))}


def n(c, k):
    return int(c[k]['value'])


def card1(out):
    c = C()
    H = 3750
    im = Image.new('RGB', (W, H), PAPER)
    d = ImageDraw.Draw(im)
    cd = 'card1'
    kicker(d, cd, 1)
    head = (f"New York repealed its AI safety article and enacted one that repeats California's wording in "
            f"{n(c, 'ny2026_same')} of its {n(c, 'ny2026_total')} sentences and numbered items.")
    y = para(d, MARGIN, 250, head, 'h', 112, W - 2 * MARGIN, INK, 1.06, cd) + 56  # room between the headline and the number
    d.rectangle([MARGIN, y + 14, MARGIN + 16, y + 190], fill=ACCENT)
    big = f"{n(c, 'ny2026_same')} of {n(c, 'ny2026_total')}"
    text(d, (MARGIN + 46, y - 14), big, 'N', 180, ACCENT_TEXT, cd)
    bx = MARGIN + 46 + d.textlength(big, font=font('N', 180)) + 50
    yy = para(d, bx, y + 14, "sentences and numbered items of New York's 2026 article repeat the wording of California's SB 53",
              'b', 70, W - MARGIN - bx, SECOND, 1.1, cd)
    y = max(yy, y + 190) + 14
    d.rectangle([MARGIN, y, W - MARGIN, y + 3], fill=HAIR)
    y += 20
    y += 6
    rows = [('ny2025', "New York's 2025 article, signed Dec. 19, 2025", MUTED),
            ('ny2026', "New York's 2026 article, signed March 27, 2026", INK),
            ('il', "Illinois' act, approved July 6, 2026", INK),
            ('s5856', 'Control: a federal bill, S. 5856, as introduced', MUTED)]
    BW = W - 2 * MARGIN - 900
    for key, lab, ink in rows:
        same, mostly, tot = n(c, key + '_same'), n(c, key + '_mostly'), n(c, key + '_total')
        text(d, (MARGIN, y), lab, 'x', 72, ink, cd)
        y += 78
        d.rectangle([MARGIN, y, MARGIN + BW, y + 58], fill=HAIR)
        w1 = round(BW * same / tot)
        w2 = round(BW * mostly / tot)
        d.rectangle([MARGIN, y, MARGIN + w1, y + 58], fill=ACCENT)
        d.rectangle([MARGIN + w1, y, MARGIN + w1 + w2, y + 58], fill=LIGHT)
        LAYOUT.append([cd, 'bar', MARGIN, y, w1, f'{key}:same={same}:mostly={mostly}:total={tot}'])
        vx = MARGIN + BW + 40
        text(d, (vx, y - 16), f'{same} of {tot}', 'x', 84, ACCENT_TEXT if key == 'ny2026' else INK, cd)
        text(d, (vx + d.textlength(f'{same} of {tot}', font=font('x', 84)) + 24, y - 4), f'+{mostly} mostly', 'r', 70, SECOND, cd)
        y += 72
    y = para(d, MARGIN, y + 4, ("Dark: counted when 90% or more of an item's words stand in runs of six or more words, in the same order, "
                                "in its closest SB 53 sentence (an item of four or five words: when it stands whole in that sentence); the State's and the office's "
                                "names treated as equal; case and punctuation ignored. Light, \"mostly\": half or more."),
             'r', 70, W - 2 * MARGIN, SECOND, 1.15, cd) + 18
    d.rectangle([MARGIN, y, W - MARGIN, y + 3], fill=HAIR)
    y += 20
    y = para(d, MARGIN, y, 'One sentence, two prints. Shaded: the words they share. Unshaded: the State.',
             'x', 74, W - 2 * MARGIN, INK, 1.1, cd) + 10
    for nm in ('c1_ca_leading', 'c1_ny_leading'):
        y = put_crop(im, d, cd, nm, MARGIN, y, W - 2 * MARGIN, label=crop_label(nm)) + 8
    foot = ("Prints: California Legislature (SB 53, official XML, Chapter 138); New York Senate (S6953-B, Chapter 699; S8828, "
            "Chapter 96); Illinois General Assembly (Public Act 104-0538); govinfo (S. 5856). "
            "The 2026 act is a chapter amendment to the 2025 act (the Assembly sponsor's memo)." + split_note(('c1_ca_leading', 'c1_ny_leading')))
    y = para(d, MARGIN, y, foot, 'r', 70, W - 2 * MARGIN, MUTED, 1.12, cd)
    if y + 50 > H:
        raise SystemExit(f'card 1 runs to {y + 50} px')
    im.crop((0, 0, W, y + 50)).save(os.path.join(out, CARDS[0]))


def split_note(names):
    return ' Long printed lines shown in two parts.' if any(crop_meta(nm)['long_lines_in_two_parts'] for nm in names) else ''


def card2(out):
    c = C()
    H = 3750
    im = Image.new('RGB', (W, H), PAPER)
    d = ImageDraw.Draw(im)
    cd = 'card2'
    kicker(d, cd, 2)
    y = para(d, MARGIN, 250, 'The same sentence, three states.', 'h', 112, W - 2 * MARGIN, INK, 1.06, cd) + 10
    y = para(d, MARGIN, y, "One duty of the large developers, as each State printed it. Shaded: the words all three share.",
             'r', 70, W - 2 * MARGIN, SECOND, 1.12, cd) + 20
    names = ('c2_false_ca', 'c2_false_ny', 'c2_false_il')
    for nm in names:
        d.rectangle([MARGIN, y, W - MARGIN, y + 3], fill=HAIR)
        y += 18
        y = put_crop(im, d, cd, nm, MARGIN, y, W - 2 * MARGIN, label=crop_label(nm)) + 22
    d.rectangle([MARGIN, y, W - MARGIN, y + 3], fill=HAIR)
    y += 22
    diff = (f"What differs: New York's article keeps {n(c, 'ny2026_own')} sentences and numbered items of its own (an office in the "
            "Department of Financial Services, a disclosure statement, a share of the office's costs) and gives 72 hours to report a critical safety incident "
            "where California gives 15 days. Green underlining is the New York print's own (it marks new text)." + split_note(names))
    y = para(d, MARGIN, y, diff, 'r', 70, W - 2 * MARGIN, SECOND, 1.12, cd)
    if y + 50 > H:
        raise SystemExit(f'card 2 runs to {y + 50} px')
    im.crop((0, 0, W, y + 50)).save(os.path.join(out, CARDS[1]))


LINK_NOTE = " Underlines are the pages' own links."


def card_anthropic(out, k, names, head, sub, foot):
    H = 3750
    im = Image.new('RGB', (W, H), PAPER)
    d = ImageDraw.Draw(im)
    cd = f'card{k}'
    kicker(d, cd, k)
    y = para(d, MARGIN, 250, head, 'h', 112, W - 2 * MARGIN, INK, 1.06, cd) + 10
    y = para(d, MARGIN, y, sub, 'r', 70, W - 2 * MARGIN, SECOND, 1.12, cd) + 24
    for nm in names:
        d.rectangle([MARGIN, y, W - MARGIN, y + 3], fill=HAIR)
        y += 18
        y = put_crop(im, d, cd, nm, MARGIN, y, W - 2 * MARGIN) + 22
    y = para(d, MARGIN, y, foot + LINK_NOTE + split_note(names), 'r', 70, W - 2 * MARGIN, MUTED, 1.12, cd)
    if y + 50 > H:
        raise SystemExit(f'card {k} runs to {y + 50} px')
    im.crop((0, 0, W, y + 50)).save(os.path.join(out, CARDS[k - 1]))


def card3(out):
    card_anthropic(out, 3, ('c3_a_endorsing', 'c3_b_adolescence'), 'What Anthropic says it did.',
                   "Anthropic's own page and its chief executive's essay, in the order of their dates; (c) and (d) on the next card.",
                   "Cropped from renderings of the saved pages (network blocked). (b) names SB 53 and the RAISE Act; it is the chief "
                   "executive's account. Shaded: the words this card is about.")


def card4(out):
    card_anthropic(out, 4, ('c3_c_policy', 'c3_d_risk_report'), 'What Anthropic says it did, continued.',
                   "Anthropic's policy page and its Risk Report, after (a) and (b) on the card before.",
                   "Cropped from a rendering of the saved page (network blocked) and from the Risk Report's PDF. "
                   "Shaded: the words this card is about.")


def draw_all(out):
    LAYOUT.clear()
    card1(out); card2(out); card3(out); card4(out)
    with open(os.path.join(out, 'layout.tsv'), 'w', encoding='utf-8') as f:
        f.write('card\tkind\tx\ty\tsize\ttext\n')
        for r in LAYOUT:
            f.write('\t'.join(str(v).replace('\t', ' ') for v in r) + '\n')
