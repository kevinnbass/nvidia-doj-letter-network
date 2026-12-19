#!/usr/bin/env python3
"""card.py: draws the five cards of this entry (round 3) from its tables, the official bill XML under pages/ and the crops
under crops/ (made by tools/make_pdf_crops.py and tools/make_company_crops.py; the build runs without the pages they were cut from).
  python3 -I -B build/build_cards.py --out <folder>
Writes the cards (upload order in CARDS) and layout.tsv (every drawn text, its card, place and size). The bills' sentences
are set in type from the official XML (re-found there by this script; a miss stops the build). Needs Pillow and numpy."""
import csv, json, os, re, sys
from PIL import Image, ImageDraw, ImageFont
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(H, 'tools'))
import textlib as T  # noqa: E402

PAPER, INK, SECOND, MUTED, HAIR, PANEL, ACCENT, ACCENT_TEXT = (
    '#faf9f5', '#141413', '#4a4843', '#77736a', '#e1dcd0', '#eeebe2', '#c96442', '#9a3e20')
HIGHLIGHT = (244, 208, 188)
W, MARGIN, MAXH = 3000, 135, 3750
CW = W - 2 * MARGIN
WEIGHTS = {'r': ('inter', 400), 'b': ('inter', 600), 'x': ('inter', 700), 'h': ('newsreader', 650), 'N': ('newsreader', 700),
           'q': ('newsreader', 450)}
FONT_FILES = {'inter': 'inter.woff2', 'newsreader': 'newsreader.woff2'}
AB1 = 'pages/ca_202720280AB1_from_bulk_2027/PRINT__2026-12-07__Introduced__version_99.xml'
SB27 = 'pages/ca_202720280SB27_from_bulk_2027/PRINT__2026-12-07__Introduced__version_99.xml'
CARDS = ['card_0_what_anthropic_asked_of_testing_in_2024_and_what_it_asks_now.png', 'card_1_one_term_counted_in_the_documents_by_date.png',
         'card_2_the_evaluators_sentence_beside_sentence.png', 'card_3_anthropics_words_in_the_legislatures_analysis_of_the_auditor_law.png',
         'card_4_the_five_against_the_two_bills.png']
LAYOUT = []
_f = {}


def font(kind, size):
    k = (kind, size)
    if k not in _f:
        fam, wt = WEIGHTS[kind]
        f = ImageFont.truetype(os.path.join(H, 'build', 'fonts', FONT_FILES[fam]), size)
        vals = []
        for a in f.get_variation_axes():
            n = a['name'].decode() if isinstance(a['name'], bytes) else a['name']
            vals.append(wt if n == 'Weight' else max(a['minimum'], min(a['maximum'], size / 4 if fam == 'newsreader' else 32)))
        f.set_variation_by_axes(vals)
        _f[k] = f
    return _f[k]


def tsv(p):
    with open(os.path.join(H, p), encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE))


def wrap(d, s, fnt, width):
    lines, cur = [], ''
    for w in s.split():
        t = (cur + ' ' + w).strip()
        if d.textlength(t, font=fnt) <= width or not cur:
            cur = t
        else:
            lines.append(cur); cur = w
    if cur:
        lines.append(cur)
    return lines


def text(d, xy, s, kind, size, fill=INK, card=''):
    if xy[0] + d.textlength(s, font=font(kind, size)) > W - MARGIN + 1:  # round 3: no text runs past the right margin
        raise SystemExit(f'{card}: text runs past the right margin: {s[:50]}')
    d.text(xy, s, font=font(kind, size), fill=fill)
    LAYOUT.append([card, 'text', int(xy[0]), int(xy[1]), size, s])


def para(d, x, y, s, kind, size, width, fill=INK, lh=1.25, card=''):
    for ln in wrap(d, s, font(kind, size), width):
        text(d, (x, y), ln, kind, size, fill, card)
        y += int(size * lh)
    return y


def _norm(w):
    return re.sub(r"[^a-z]", '', T.straight(w).lower().replace("'s", ''))


def marked_tokens(tokens, phrases):
    on = [False] * len(tokens)
    for ph in phrases:
        pw = [_norm(x) for x in ph.split()]
        for i in range(len(tokens) - len(pw) + 1):
            ok = all(_norm(tokens[i + j]) == pw[j] or (j == len(pw) - 1 and _norm(tokens[i + j]).startswith(pw[j]))
                     for j in range(len(pw)))
            if ok:
                for j in range(len(pw)):
                    on[i + j] = True
    return on


def para_marked(d, x, y, s, kind, size, width, phrases, fill=INK, lh=1.3, card=''):
    """Type set with the key words under a translucent band (drawn first, so every letter stays as dark as set)."""
    fnt = font(kind, size)
    toks = s.split()
    on = marked_tokens(toks, phrases)
    lines, cur = [], []
    for i, w in enumerate(toks):
        t = ' '.join(toks[k] for k in cur + [i])
        if d.textlength(t, font=fnt) <= width or not cur:
            cur.append(i)
        else:
            lines.append(cur); cur = [i]
    if cur:
        lines.append(cur)
    sp = d.textlength(' ', font=fnt)
    for ln in lines:
        xx = x
        for n, i in enumerate(ln):
            wl = d.textlength(toks[i], font=fnt)
            if on[i]:
                ext = sp if (n + 1 < len(ln) and on[ln[n + 1]]) else 0
                d.rectangle([xx - 4, y + int(size * 0.12), xx + wl + ext + 4, y + int(size * 1.2)], fill=HIGHLIGHT)
            xx += wl + sp
        text(d, (x, y), ' '.join(toks[i] for i in ln), kind, size, fill, card)
        y += int(size * lh)
    return y


def kicker(d, card, n, label='SAFEGUARDS, BY LAW: CALIFORNIA, DEC. 2026'):
    text(d, (MARGIN, 110), label, 'b', 70, MUTED, card)
    s = f'{n + 1} / {len(CARDS)}'
    d.text((W - MARGIN - d.textlength(s, font=font('b', 70)), 110), s, font=font('b', 70), fill=MUTED)
    d.rectangle([MARGIN, 210, W - MARGIN, 213], fill=HAIR)


def finish(img, y, out, name):
    h = y + 110
    if h > MAXH:
        raise SystemExit(f'{name}: {h} px tall, over {MAXH}')
    img.crop((0, 0, W, max(h, 2400))).save(os.path.join(out, name), optimize=True)


def foot(d, y, lines, card):
    d.rectangle([MARGIN, y, W - MARGIN, y + 3], fill=HAIR)
    y += 40
    for s in lines:
        y = para(d, MARGIN, y, s, 'r', 70, CW, MUTED, 1.28, card)
        y += 8
    return y


def bill_sentence(path, start, must_end=None):
    """The whole sentence (paragraph) of the bill text beginning with `start`, as the official XML holds it."""
    t = T.straight(T.flat_xml(os.path.join(H, path), 'bill'))
    i = t.find(start)
    if i < 0:
        raise SystemExit('not found in the official XML: ' + start[:60])
    j = t.find('.', i + len(start) - 1 if must_end is None else t.find(must_end, i) + len(must_end) - 1)
    return t[i:j + 1]


def counts():
    return {r['count']: int(r['value']) for r in tsv('counts.tsv')}


# ------------------------------------------------------------------ card 0 (round 2: the lead)
def crop_side(img, d, y, date, label, name, card, crop_w):
    """A crop drawn at the right at crop_w px wide; its date (large) and its label (small) in the column to its left."""
    lw = CW - crop_w - 50
    size = 100
    while d.textlength(date, font=font('N', size)) > lw and size > 70:
        size -= 2
    text(d, (MARGIN, y - 10), date, 'N', size, ACCENT_TEXT, card)
    yl = para(d, MARGIN, y + size + 10, label, 'b', 70, lw, SECOND, 1.2, card)
    meta = json.load(open(os.path.join(H, 'crops', name + '.json'), encoding='utf-8'))
    im = Image.open(os.path.join(H, 'crops', meta['file'])).convert('RGB')
    im2 = im.resize((crop_w, int(im.height * crop_w / im.width)), Image.LANCZOS)
    x = W - MARGIN - crop_w
    img.paste(im2, (x, y))
    d.rectangle([x - 2, y - 2, x + crop_w + 1, y + im2.height + 1], outline=HAIR, width=3)
    LAYOUT.append([card, 'crop', x, y, im2.height, meta['file']])
    return max(yl, y + im2.height) + 50


def card0(out, c):
    card = 'card0'
    img = Image.new('RGB', (W, 5000), PAPER); d = ImageDraw.Draw(img)
    kicker(d, card, 0)
    head = ('In 2024 Anthropic asked California to expect less exact testing procedures. In 2026 its chief executive '
            'said the law should require embedded evaluators.')
    y = para(d, MARGIN, 260, head, 'h', 80, CW, INK, 1.16, card) + 24
    y = crop_side(img, d, y, 'July 23, 2024', 'Anthropic, letter on SB 1047 ("SUPPORT IF AMENDED"), page 6: the change it asked for, shaded, and the letter\'s next two sentences', 'card0_letter_20240723_p6_testing', card, 1700)
    y = crop_side(img, d, y, 'June 30, 2026', 'The Legislature\'s table date. Assembly Committee on Privacy and Consumer Protection, SB 813 analysis, printed "Date of Hearing: July 1, 2026"', 'card0_committee_20260630_shifted', card, 1600)
    y = date_head(d, y, 'Nov. 2026', 'Dario Amodei\'s essay: all frontier AI companies "should be required to grant roughly employee-like access to embedded evaluators"', card)
    y = crop_block(img, d, y, 'card0_essay_already_begun', '', card, width=int(CW * 0.86)) - 14
    text(d, (MARGIN, y), '"Embedded evaluator", counted in each whole print (the 2025 law as chaptered)', 'x', 72, INK, card)
    y += 94
    y = bar_rows(d, y, [('California\'s AI safety law of 2025 (as chaptered)', c['term_sb53']),
                        ('The bill of Dec. 7, 2026, as introduced', c['term_ab1'])], c['term_ab1'], card, lab_w=1900)
    y = foot(d, y, ['Analysis rendered from the Legislature\'s .docx; key words shaded; long printed lines in two parts; '
                    'the essay\'s underline is its link. No Anthropic document found names the bill.'], card)
    finish(img, y, out, CARDS[0])


# ------------------------------------------------------------------ card 1
def card1(out, c):
    card = 'card1'
    img = Image.new('RGB', (W, 5000), PAPER); d = ImageDraw.Draw(img)
    kicker(d, card, 1)
    head = (f'A California bill introduced on Dec. 7, 2026 uses the words "embedded evaluator" {c["term_ab1"]} times. '
            f'California\'s 2025 AI safety law uses them {c["term_sb53"]} times. An essay by Anthropic\'s chief executive, '
            'dated November 2026, asks that all frontier AI companies be required to grant access to "embedded evaluators".')
    y = para(d, MARGIN, 260, head, 'h', 100, CW, INK, 1.18, card)
    y += 130
    big = str(c['term_ab1'])
    text(d, (MARGIN - 10, y - 70), big, 'N', 400, ACCENT, card)
    bx = MARGIN + d.textlength(big, font=font('N', 400)) + 50
    yy = para(d, bx, y + 70, 'times "embedded evaluator" stands in AB 1 as introduced (Dec. 7, 2026): '
              f'{c["term_ab1_bill"]} in the text the bill would enact, {c["term_ab1_digest"]} in its digest.', 'b', 80, W - MARGIN - bx, INK, 1.25, card)
    y = max(y + 380, yy + 20)
    text(d, (MARGIN, y), 'The term, counted in each document, in order of date', 'x', 76, INK, card)
    y += 115
    rows = [('Sept. 29, 2025', 'California\'s AI safety law (SB 53), approved', c['term_sb53']),
            ('Undated', 'Anthropic\'s 2026 public benefit report, undated: "we advocated that AI companies bring in embedded evaluators" (it gives September 2026 as the date of that call)', c['term_report']),
            ('November 2026', 'Essay by Dario Amodei, Anthropic\'s chief executive (the date as the page prints it)', c['term_essay']),
            ('Dec. 7, 2026', 'AB 1 as introduced (Assembly Member Bauer-Kahan)', c['term_ab1']),
            ('Dec. 7, 2026', 'SB 27 as introduced (Senator Becker)', c['term_sb27']),
            ('Dec. 18, 2026', 'Anthropic\'s page "Expanding our safeguards on AI research"', c['term_dec18'])]
    lx, bx0, bmax = MARGIN + 610, MARGIN + 700, 1650
    top = y
    ys = []
    for date, label, n in rows:
        ys.append(y)
        text(d, (MARGIN, y + 6), date, 'b', 74, SECOND, card)
        yl = para(d, bx0, y, label, 'r', 70, CW - 700, INK, 1.17, card)
        yb = yl + 6
        bw = max(8, int(bmax * n / max(1, c['term_ab1'])))
        d.rectangle([bx0, yb, bx0 + bw, yb + 72], fill=ACCENT if n else MUTED)
        text(d, (bx0 + bw + 30, yb - 8), str(n), 'x', 84, ACCENT_TEXT if n else SECOND, card)
        y = yb + 72 + 34
    d.line([lx, top + 40, lx, ys[-1] + 40], fill=HAIR, width=6)
    for yy in ys:
        d.ellipse([lx - 18, yy + 22, lx + 18, yy + 58], fill=INK)
    y += 10
    y = foot(d, y, ['How counted: the words "embedded evaluator" and "embedded evaluators", letters only, any case, in the whole official '
                    'print of each bill (digest and text) and in the 2025 law as chaptered (California\'s official bulk file); in the essay, the text '
                    'of the saved page as rendered; in the Dec. 18 page, its visible text; in the report, the PDF\'s text layer; counted twice by two '
                    'methods that agree. Both bills as introduced: first prints, pending referral. No Anthropic document found names either bill.'], card)
    finish(img, y, out, CARDS[1])


# ------------------------------------------------------------------ card 2
def crop_block(img, d, y, name, label, card, width=None):
    meta = json.load(open(os.path.join(H, 'crops', name + '.json'), encoding='utf-8'))
    if label:
        y = para(d, MARGIN, y, label, 'b', 70, CW, SECOND, 1.25, card) + 16
    im = Image.open(os.path.join(H, 'crops', meta['file'])).convert('RGB')
    cw = width or CW
    sc = cw / im.width
    im2 = im.resize((cw, int(im.height * sc)), Image.LANCZOS)
    img.paste(im2, (MARGIN, y))
    d.rectangle([MARGIN - 2, y - 2, MARGIN + cw + 1, y + im2.height + 1], outline=HAIR, width=3)
    LAYOUT.append([card, 'crop', MARGIN, y, im2.height, meta['file']])
    return y + im2.height + 50


def card2(out, c):
    card = 'card2'
    img = Image.new('RGB', (W, 5000), PAPER); d = ImageDraw.Draw(img)
    kicker(d, card, 2)
    head = ('The essay says all frontier AI companies should be required to grant embedded evaluators roughly employee-like access. '
            'The bill, as introduced: a large frontier developer may not use or release a frontier model "in a manner that could '
            'foreseeably affect a third party" until an embedded evaluator has reported.')
    y = para(d, MARGIN, 260, head, 'h', 96, CW, INK, 1.2, card) + 50
    y = para(d, MARGIN, y, 'November 2026: Dario Amodei, Anthropic\'s chief executive, "We Must Pace the Frontier, Part 2" (the date as the page prints it), its element 3, told in reported speech:', 'b', 70, CW, SECOND, 1.25, card) + 14
    y = para_marked(d, MARGIN, y, 'Dario Amodei\'s essay says all frontier AI companies should be required to grant roughly employee-like access to '
                    'embedded evaluators who can independently assess whether the company\'s safety practices and risk controls are adequate.',
                    'q', 80, CW, ['embedded evaluators'], INK, 1.25, card) + 50
    s1 = bill_sentence(AB1, '(b) (1) (A) Except as otherwise specified by this chapter')
    s2 = bill_sentence(AB1, '(4) A large frontier developer shall not use or release a frontier model in a manner that could foreseeably affect a third party until')
    s3 = bill_sentence(AB1, '(2) Beginning December 1, 2027, an AI auditor registered with the Government Operations Agency')
    for lab, s_, mk in (('Dec. 7, 2026: AB 1 as introduced, section 22757.12.7(b)(1)(A), as the bill would add it (set in type from the official print)', s1, ['embedded evaluator']),
                        ('AB 1 as introduced: section 22757.12.7(d)(4)', s2, ['embedded evaluator', 'in a manner that could foreseeably affect a third party']),
                        ('AB 1 as introduced: who may be an embedded evaluator from Dec. 1, 2027, section 22757.11(i)(2)', s3, ['AI auditor registered'])):
        y = para(d, MARGIN, y, lab, 'b', 70, CW, SECOND, 1.25, card) + 12
        y = para_marked(d, MARGIN, y, s_, 'r', 74, CW, mk, INK, 1.32, card) + 40
    y = foot(d, y, ['Marked: "embedded evaluator(s)", the bar\'s clause on a third party, and "AI auditor registered". The essay\'s sentence '
                    'goes on ("and verify that they operate as described"). The bill is a first print, as introduced, pending referral.'], card)
    finish(img, y, out, CARDS[2])


# ------------------------------------------------------------------ card 3 (round 2)
def date_head(d, y, date, label, card):
    text(d, (MARGIN, y - 16), date, 'N', 110, ACCENT_TEXT, card)
    x = MARGIN + d.textlength(date, font=font('N', 110)) + 50
    yy = para(d, x, y + 14, label, 'b', 70, W - MARGIN - x, SECOND, 1.2, card)
    return max(y + 120, yy + 6)


def bar_rows(d, y, rows, top, card, lab_w=1250):
    bx0, bmax = MARGIN + lab_w, CW - lab_w - 260
    for label, n in rows:
        yl = para(d, MARGIN, y, label, 'b', 72, lab_w - 40, INK, 1.15, card)
        bw = max(8, int(bmax * n / max(1, top)))
        d.rectangle([bx0, y + 4, bx0 + bw, y + 78], fill=ACCENT if n else MUTED)
        text(d, (bx0 + bw + 30, y - 6), str(n), 'x', 84, ACCENT_TEXT if n else SECOND, card)
        y = max(yl, y + 96) + 26
    return y


def card3(out, c):
    card = 'card3'
    img = Image.new('RGB', (W, 5000), PAPER); d = ImageDraw.Draw(img)
    kicker(d, card, 3)
    head = ('August 2026: an Assembly analysis of the AI auditor bill printed Anthropic\'s words in support. '
            'December 2026: the same author\'s new bill, as introduced, would draw its embedded evaluators from registered AI auditors from Dec. 1, 2027.')
    y = para(d, MARGIN, 260, head, 'h', 80, CW, INK, 1.16, card) + 40
    text(d, (MARGIN, y), 'Apr.-Sept. 2026', 'b', 70, ACCENT_TEXT, card)
    y = para(d, MARGIN + 600, y, 'Anthropic\'s California lobbying reports for April to June and for July to September 2026 name AB 1405; '
             'the second also names the subject "Independent Evaluations/ Audits".', 'r', 70, CW - 600, INK, 1.2, card) + 2
    y = para(d, MARGIN + 600, y, 'The State\'s lobbying data. A report prints no position.', 'r', 70, CW - 600, MUTED, 1.2, card) + 14
    text(d, (MARGIN, y), 'Aug. 25, 2026', 'b', 70, ACCENT_TEXT, card)
    y = para(d, MARGIN + 600, y, 'Anthropic on AB 1405\'s support list (Senate floor analysis: "SUPPORT: (Verified 8/25/26)")', 'r', 70, CW - 600, INK, 1.2, card) + 20
    y = crop_side(img, d, y, 'Aug. 30, 2026', 'Assembly floor analysis of AB 1405 (Assembly Member Bauer-Kahan), a bill on AI auditors; it prints no date: Aug. 30, 2026 is the Legislature\'s table date; rendered from its file', 'card3_floor_analysis_20260830_anthropic', card, 1800) - 10
    text(d, (MARGIN, y), 'Sept. 9, 2026', 'b', 70, ACCENT_TEXT, card)
    y = para(d, MARGIN + 600, y, 'AB 1405 approved: Chapter 178, a State registry of AI auditors', 'r', 70, CW - 600, INK, 1.2, card) + 14
    text(d, (MARGIN, y), 'Dec. 7, 2026', 'b', 70, ACCENT_TEXT, card)
    y = para(d, MARGIN + 600, y, 'AB 1 as introduced, by the same author: from Dec. 1, 2027, an embedded evaluator, assigned by the State, is an AI auditor registered with '
             'the Government Operations Agency (section 22757.11(i)(2))', 'r', 70, CW - 600, INK, 1.2, card) + 10
    text(d, (MARGIN, y), 'Two terms, counted in each whole print: AB 1405 as chaptered, AB 1 as introduced', 'x', 72, INK, card)
    y += 92
    y = bar_rows(d, y, [('"AI auditor", AB 1405', c['term_ai_auditor_ab1405']),
                        ('"embedded evaluator", AB 1405', c['term_ee_ab1405']),
                        ('"embedded evaluator", AB 1', c['term_ab1'])], max(c['term_ai_auditor_ab1405'], c['term_ab1']), card, lab_w=1150)
    y = para(d, MARGIN, y, 'No Anthropic document found names AB 1.', 'x', 76, CW, INK, card=card) + 16
    y = foot(d, y, ['Anthropic\'s paragraph is shown whole. Long printed lines shown in two parts. AB 1 is a first print, pending referral.'], card)
    finish(img, y, out, CARDS[3])


# ------------------------------------------------------------------ card 4
def mark(d, x, y, kind, r=44):
    if kind == 'as asked':
        d.ellipse([x - r, y - r, x + r, y + r], fill=ACCENT)
    elif kind == 'in part':
        d.ellipse([x - r, y - r, x + r, y + r], fill=PANEL, outline=ACCENT, width=8)
        d.pieslice([x - r, y - r, x + r, y + r], 90, 270, fill=ACCENT)
    else:
        d.ellipse([x - r, y - r, x + r, y + r], fill=HAIR)


def card4(out, c):
    card = 'card4'
    img = Image.new('RGB', (W, 5000), PAPER); d = ImageDraw.Draw(img)
    kicker(d, card, 4)
    nw = ['none', 'one', 'two', 'three', 'four', 'five']
    head = (f'Of the five things the essay asks, the Assembly bill as introduced holds {nw[c["ab1_as_asked"]]} as asked and '
            f'{nw[c["ab1_in_part"]]} more in part.')
    y = para(d, MARGIN, 260, head, 'h', 98, CW, INK, 1.2, card) + 40
    five = tsv('five_elements_against_the_two_bills.tsv')
    c1, c2 = MARGIN + 1500, MARGIN + 2180
    text(d, (c1 - 60, y), 'AB 1', 'x', 78, INK, card)
    text(d, (c2 - 60, y), 'SB 27', 'x', 78, INK, card)
    y += 95
    text(d, (c1 - 60, y), 'Bauer-Kahan', 'r', 70, SECOND, card)
    text(d, (c2 - 60, y), 'Becker', 'r', 70, SECOND, card)
    text(d, (MARGIN, y), 'The essay\'s five elements', 'b', 70, SECOND, card)
    y += 100
    d.rectangle([MARGIN, y, W - MARGIN, y + 3], fill=HAIR)
    y += 30
    for e in ('E1', 'E2', 'E3', 'E4', 'E5'):
        rr = {r['bill']: r for r in five if r['element'] == e}
        text(d, (MARGIN, y + 30), e[1] + '. ' + rr['AB 1']['label_on_card'], 'b', 74, INK, card)
        for b, cx in (('AB 1', c1), ('SB 27', c2)):
            m = rr[b]['mark_on_card']
            mark(d, cx, y + 75, m)
            text(d, (cx + 70, y + 38), m, 'r', 70, INK if m != 'not' else SECOND, card)
        y += 146
        d.rectangle([MARGIN, y - 10, W - MARGIN, y - 8], fill=PANEL)
    for b, cx, k in (('AB 1', c1, 'ab1'), ('SB 27', c2, 'sb27')):
        para(d, cx - 60, y + 10, f'{c[k + "_as_asked"]} as asked,', 'x', 70, W - MARGIN - cx + 60, ACCENT_TEXT, 1.2, card)
        para(d, cx - 60, y + 85, f'{c[k + "_in_part"]} in part, {c[k + "_not"]} not', 'x', 70, W - MARGIN - cx + 60, ACCENT_TEXT, 1.2, card)
    y += 175
    y = para(d, MARGIN, y, 'The stricter of two readers is drawn; they read apart and differ on one of these ten cells (SB 27, element 2: not, or in part). '
             'Both bills are first prints, as introduced, with blanks left in them.',
             'r', 70, CW, SECOND, 1.28, card) + 50
    d.rectangle([MARGIN, y, W - MARGIN, y + 3], fill=HAIR)
    y += 40
    undo = [r for r in tsv('asks_of_2024_the_bill_would_undo.tsv') if r['in_the_floor (both NOT AS ASKED and at least one reader sure)'] == 'yes']
    fourth = [r for r in tsv('asks_of_2024_the_bill_would_undo.tsv') if r['would_undo (met in 2025, NOT AS ASKED in AB 1 by both readers)'] == 'yes'
              and r['in_the_floor (both NOT AS ASKED and at least one reader sure)'] != 'yes']
    if len(undo) != c['would_undo_at_least']:
        raise SystemExit('would-undo rows differ from counts.tsv')
    y = para(d, MARGIN, y, f'What cuts the other way: the same bill, as introduced, would undo at least {nw[len(undo)]} changes that Anthropic proposed to California in 2024 and that the 2025 law made '
             f'({nw[c["would_undo_left_out_in_2025"]]} by leaving a thing out, {nw[c["would_undo_changed_in_2025"]]} by changing one).', 'b', 76, CW, INK, 1.25, card) + 20
    short = {'M9': 'Time to report a safety incident: 15 days in the 2025 law, the time the letter asked for; 24 hours in the bill.',
             'M6': 'Contractors as whistleblowers: left out of the 2025 law, as the letter asked; written into the bill.',
             'D3a': 'A fourth, not in the number (both readers: a reader could differ): a new State body. The 2024 bill\'s division is not in the 2025 law, as the letter asked; the bill sets up a California Frontier AI Preparedness Center.',
             'F2': 'Enforcement before any harm: the letter proposed it be limited to honesty; the bill fines any failure to comply.'}
    for r in undo:
        d.rectangle([MARGIN, y + 30, MARGIN + 22, y + 52], fill=ACCENT)
        y = para(d, MARGIN + 60, y, short[r['ask_id']], 'r', 70, CW - 60, INK, 1.25, card) + 14
    for r in fourth:
        d.rectangle([MARGIN, y + 30, MARGIN + 22, y + 52], outline=ACCENT, width=4)
        y = para(d, MARGIN + 60, y, short[r['ask_id']], 'r', 70, CW - 60, SECOND, 1.25, card) + 14
    y += 20
    y = para(d, MARGIN, y, 'No Anthropic document found names either bill.', 'x', 76, CW, INK, card=card) + 30
    y = foot(d, y, ['Bills as introduced Dec. 7, 2026, first prints, pending referral. Elements: Dario Amodei, "We Must Pace the Frontier, '
                    'Part 2" (November 2026). The letter: Anthropic\'s letter on SB 1047, July 23, 2024.'], card)
    finish(img, y, out, CARDS[4])


def draw_all(out):
    LAYOUT.clear()
    c = counts()
    card0(out, c); card1(out, c); card2(out, c); card3(out, c); card4(out, c)
    with open(os.path.join(out, 'layout.tsv'), 'w', encoding='utf-8') as f:
        f.write('card\tkind\tx\ty\tsize\ttext\n')
        for r in LAYOUT:
            f.write('\t'.join(str(v) for v in r) + '\n')
