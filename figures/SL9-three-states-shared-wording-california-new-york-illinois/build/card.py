#!/usr/bin/env python3
"""card.py: draws the three cards of this entry from counts.tsv and crops/ (the drawing tools: build/card_base.py, the model
entry SL4's own). python3 -I -B build/build_cards.py --out <folder>. Writes the cards in upload order and layout.tsv."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import card_base as cb
from card_base import (Image, ImageDraw, PAPER, INK, SECOND, MUTED, HAIR, PANEL, ACCENT, ACCENT_TEXT, LIGHT, W, MARGIN,
                       font, para, text, put_crop, crop_meta, tsv, here, LAYOUT, words_of, find, alnum, render, measure,
                       XH_MIN, PITCH_MIN, XH_TARGET, CROP_AVAIL, HIGHLIGHT)

CARDS = ['card_1_three_states_shared_wording_the_count.png', 'card_2_the_sponsors_on_their_floors.png',
         'card_3_a_section_californias_law_does_not_have_in_new_york_and_illinois.png']
cb.CARDS = CARDS
cb.KICKS = {1: 'THREE STATES, SHARED WORDING', 2: 'THREE STATES, SHARED WORDING', 3: 'THREE STATES, SHARED WORDING'}
LABEL = 70   # round 2: every text on a card at least 70 px of 3000 (9.1 px at 390 wide, as the models' labels)
NYONLY = '#5b4f45'   # "in New York's words only": the dark step of the scheme
THRESHOLD = 'THE SAME WORDS'

# ------------------------------------------------------------------ the crops (tools/make_crops.py reads this list)
TR_HOW = "the chamber's transcript PDF rendered by pdftoppm at 300 dpi"
NY_HOW = "the Senate's PDF rendered by pdftoppm at 300 dpi"
IL_HOW = "the General Assembly's PDF rendered by pdftoppm at 300 dpi"
ASM = dict(source='gov', file='pages/transcripts/asm_transcript_2026-03-11.pdf', source_file='pages/transcripts/asm_transcript_2026-03-11.pdf', lines='', how=TR_HOW)
SEN = dict(source='gov', file='pages/transcripts/il_senate_transcript_20260521.pdf', source_file='pages/transcripts/il_senate_transcript_20260521.pdf', lines='', how=TR_HOW)
HOU = dict(source='gov', file='pages/transcripts/il_house_transcript_20260527.pdf', source_file='pages/transcripts/il_house_transcript_20260527.pdf', lines='', how=TR_HOW)
S88 = dict(source='gov', file='pages/new_york/S8828.pdf', source_file='pages/new_york/S8828.pdf', lines='margin', how=NY_HOW)
PA = dict(source='gov', file='pages/illinois/public_act_104-0538.pdf', source_file='pages/illinois/public_act_104-0538.pdf', lines='body', how=IL_HOW)
CROPS = [
    dict(name='c2_a_assembly_bores', card=2, **ASM, printed_page='14',
         label='(a) NY Assembly, March 11, 2026, p. {p}: MR. BORES, New York\'s Assembly sponsor (A9449, "SAME AS S08828"). Opens a line above: "I will say that this -- we worked with"; runs on.',
         passage='California and legislators in a number of other states to make this bill quite similar to what has passed elsewhere',
         mark='California and legislators in a number of other states to make this bill quite similar to what has passed elsewhere'),
    dict(name='c2_b1_senate_p35', card=2, **SEN, printed_page='35',
         label='(b) Illinois Senate, May 21, 2026, p. {p}: SENATOR EDLY-ALLEN, chief sponsor.',
         passage='Together, our states would represent roughly 40 percent of the American market,',
         mark=None, nomark=True),
    dict(name='c2_b2_senate_p36', card=2, **SEN, printed_page='36',
         label='The same sentence, continued on transcript p. {p}; the next sentence runs on.',
         passage='creating what would effectively become a national standard for AI safety.',
         mark='creating what would effectively become a national standard for AI safety'),
    dict(name='c2_c_house_didech', card=2, **HOU, printed_page='50',
         label='(c) Illinois House, May 27, 2026, transcript p. {p}: Didech (Rep. Daniel Didech, House sponsor of SB 315), after listing the bill\'s three main duties.',
         passage='These provisions closely mirror what is already law in New York and California.',
         mark='These provisions closely mirror what is already law in New York and California.'),
    dict(name='c3_ny_public_list', card=3, **S88,
         label='New York S8828, section 1428.6, page {p}, {l}; signed March 27, 2026',
         passage='The office shall maintain and publish a list of large frontier developers who have filed disclosure statements, however such publication shall not include the contact information set forth in paragraph (d) of subdivision three of this section.',
         mark=['shall maintain and publish a list of large frontier developers who have filed disclosure statements', 'publication shall not include the contact information set forth in']),
    dict(name='c3_il_public_list', card=3, **PA,
         label='Illinois Public Act 104-0538 §18(f), PDF page {p} (the print has no page or line numbers)',
         passage='The Agency shall maintain and publish a list of large frontier developers who have filed disclosure statements; however, the publication shall not include the contact information set forth in subsection (c).',
         mark=['shall maintain and publish a list of large frontier developers who have filed disclosure statements', 'publication shall not include the contact information set forth in']),
]
# round 3: Anthropic's own sentence on the three laws (a company PDF, kept outside the entry; the build draws from the crop file)
PBR_HOW = "Anthropic's PDF (assets.claude.com), rendered by pdftoppm at 300 dpi"
CROPS.append(dict(name='c1_anthropic_report_p9', card=1, source='company', file='pages/anthropic/public_benefit_report_2026.pdf',
                  source_file='https://assets.claude.com/a9ceec76a54d28d27affffcdab6faf7c142cd587.pdf', lines='', how=PBR_HOW,
                  printed_page='', printed_pages_note='PDF pages 8 to 9; the page numbers printed in the feet are 8 and 9',
                  label=('Anthropic, 2026 Public Benefit Report, pages 8 to 9. The sentence opens at the foot of page 8 with '
                         '"In 2025 and 2026, we"; page 9 as printed:'),
                  passage="worked with lawmakers to strengthen and pass California\u2019s SB 53, New York\u2019s RAISE Act, and Illinois\u2019s SB 315.",
                  mark="strengthen and pass California\u2019s SB 53, New York\u2019s RAISE Act, and Illinois\u2019s SB 315"))
cb.CROPS = CROPS


def crop_label(name):
    meta = crop_meta(name)
    lab = meta['label'].replace('{p}', str(meta.get('printed_page') or meta['page_of_rendering']))
    if '{l}' in lab:
        a, b = meta['printed_line_of_first_line'], meta['printed_line_of_last_line']
        lab = lab.replace('{l}', f'line {a}' if a == b else f'lines {a}-{b}')
    return lab


def split_note(names):
    return ' Long printed lines shown in two parts.' if any(crop_meta(nm)['long_lines_in_two_parts'] for nm in names) else ''


def C():
    return {r['key']: r for r in tsv(here('counts.tsv'))}


def n(c, k):
    return int(c[k]['value'])


def hair(d, y):
    d.rectangle([MARGIN, y, W - MARGIN, y + 3], fill=HAIR)
    return y + 3


def segbar(d, cd, x, y, width, h, parts, tot):
    """One bar in parts (value, colour, key); solid marks."""
    xx = x
    for k, (v, col, key) in enumerate(parts):
        w = round(width * v / tot) if k < len(parts) - 1 else x + width - xx
        d.rectangle([xx, y, xx + w - 1, y + h], fill=col)
        LAYOUT.append([cd, 'bar', xx, y, w, f'{key}={v}:total={tot}'])
        xx += w
    return y + h


def legend(d, cd, x, y, rows, size=84, width=None):
    for v, col, words in rows:
        d.rectangle([x, y + 14, x + 70, y + 84], fill=col)
        s = str(v)
        text(d, (x + 100, y - 4), s, 'N', size + 10, ACCENT_TEXT if col == ACCENT else INK, cd)
        tx = x + 100 + d.textlength(s, font=font('N', size + 10)) + 30
        y = max(para(d, tx, y + 10, words, 'b', 72, (width or W - MARGIN - tx), SECOND, 1.1, cd), y + 100) + 18
    return y


def card1(out):
    c = C()
    H = 3750
    im = Image.new('RGB', (W, H), PAPER)
    d = ImageDraw.Draw(im)
    cd = 'card1'
    cb.kicker(d, cd, 1)
    tot = n(c, 'il_total')
    b, ca, ny, ne = n(c, 'il_both_90'), n(c, 'il_ca_only_90'), n(c, 'il_ny_only_90'), n(c, 'il_neither_90')
    k91 = b + ca + ny
    head = (f"{k91} of the {tot} sentences and numbered items in Illinois' AI safety law stand in "
            "the same words in California's law, New York's, or both.")
    y = para(d, MARGIN, 250, head, 'h', 112, W - 2 * MARGIN, INK, 1.06, cd) + 50
    # three dated boxes, left to right, in the order of their dates
    gap = 60
    bw = (W - 2 * MARGIN - 2 * gap) // 3
    boxes = [("California", "SB 53, approved by the Governor", "Sept. 29, 2025", ''),
             ("New York", "new text, S8828, signed", "March 27, 2026",
              f"{n(c, 'ny2026_same')} of its {n(c, 'ny2026_total')} in California's words"),
             ("Illinois", "Public Act 104-0538, approved", "July 6, 2026", f"{tot} sentences and numbered items")]
    bh = 610
    for i, (st, what, date, sub) in enumerate(boxes):
        x0 = MARGIN + i * (bw + gap)
        d.rectangle([x0, y, x0 + bw, y + bh], fill=PANEL)
        d.rectangle([x0, y, x0 + bw, y + 14], fill=INK if i == 2 else SECOND)
        yy = y + 50
        text(d, (x0 + 40, yy), st, 'h', 104, INK, cd)
        yy += 130
        text(d, (x0 + 40, yy), date, 'x', 76, ACCENT_TEXT, cd)
        yy += 92
        yy = para(d, x0 + 40, yy, what, 'r', LABEL, bw - 80, SECOND, 1.1, cd) + 8
        if sub:
            para(d, x0 + 40, yy, sub, 'b', LABEL, bw - 80, INK, 1.1, cd)
    y += bh + 70
    y = para(d, MARGIN, y, f"Illinois' {tot} sentences and numbered items, each set against both other laws:", 'x', 80,
             W - 2 * MARGIN, INK, 1.1, cd) + 24
    parts = [(b, ACCENT, 'both'), (ca, LIGHT, 'ca_only'), (ny, NYONLY, 'ny_only'), (ne, HAIR, 'neither')]
    y = segbar(d, cd, MARGIN, y, W - 2 * MARGIN, 150, parts, tot) + 46
    half = (W - 2 * MARGIN) // 2
    y0 = y
    ya = legend(d, cd, MARGIN, y0, [(b, ACCENT, "in the same words in both California's and New York's"),
                                    (ca, LIGHT, "in California's words only")], width=half - 260)
    yb = legend(d, cd, MARGIN + half + 30, y0, [(ny, NYONLY, "in New York's words only"),
                                                (ne, HAIR, "in neither, at this line")], width=half - 290)
    y = max(ya, yb) + 10
    # round 3: one band, Anthropic's own sentence on the same three laws (one marked crop of the report's page 9)
    y = hair(d, y) + 26
    y = para(d, MARGIN, y, "The same three laws, in Anthropic's own words:", 'x', 80, W - 2 * MARGIN, INK, 1.1, cd) + 14
    y = put_crop(im, d, cd, 'c1_anthropic_report_p9', MARGIN, y, W - 2 * MARGIN, label=crop_label('c1_anthropic_report_p9'),
                 label_size=LABEL) + 30
    y = hair(d, y) + 26
    rule = (f"The line, {THRESHOLD}: 90% or more of a sentence's words stand in runs of six or more words, in the same order, "
            "in its closest sentence of the other law. Case, punctuation and the States' and offices' names are read as equal.")
    y = para(d, MARGIN, y, rule, 'b', 70, W - 2 * MARGIN, INK, 1.15, cd) + 22
    foot = ("Units: the sentences and numbered items of each law's text (headings left out), cut by one fixed rule. "
            "Prints: California Legislature (SB 53, Chapter 138, Statutes of 2025); New York Senate (S8828, Chapter 96); "
            "Illinois General Assembly (Public Act 104-0538). Anthropic's sentence: its 2026 Public Benefit Report (PDF), "
            "pages 8 to 9, rendered at 300 dpi; shaded: the words this card is about; the dotted underlines are the report's own."
            + split_note(['c1_anthropic_report_p9']))
    y = para(d, MARGIN, y, foot, 'r', LABEL, W - 2 * MARGIN, MUTED, 1.12, cd)
    if y + 50 > H:
        raise SystemExit(f'card 1 runs to {y + 50} px')
    im.crop((0, 0, W, y + 50)).save(os.path.join(out, CARDS[0]))


def card2(out):
    c = C()
    H = 3750
    im = Image.new('RGB', (W, H), PAPER)
    d = ImageDraw.Draw(im)
    cd = 'card2'
    cb.kicker(d, cd, 2)
    head = ('Illinois\' Senate sponsor on the floor: joining New York and California would create '
            '"what would effectively become a national standard for AI safety."')
    y = para(d, MARGIN, 245, head, 'h', 96, W - 2 * MARGIN, INK, 1.04, cd) + 8
    # the small drawn count that ties the words to the count
    tot = n(c, 'il_total')
    b, ca, ny, ne = n(c, 'il_both_90'), n(c, 'il_ca_only_90'), n(c, 'il_ny_only_90'), n(c, 'il_neither_90')
    s = (f"{b} of Illinois' {tot} in the same words in both; {ca} in California's only; {ny} in New York's only.")
    y = para(d, MARGIN, y, s, 'r', LABEL, W - 2 * MARGIN, SECOND, 1.1, cd) + 10
    y = segbar(d, cd, MARGIN, y, W - 2 * MARGIN, 40, [(b, ACCENT, 'both'), (ca, LIGHT, 'ca_only'), (ny, NYONLY, 'ny_only'),
                                                      (ne, HAIR, 'neither')], tot) + 14
    names = [cr['name'] for cr in CROPS if cr['card'] == 2]
    for k, nm in enumerate(names):
        if k != 2:
            y = hair(d, y) + 6
        y = put_crop(im, d, cd, nm, MARGIN, y, W - 2 * MARGIN, label=crop_label(nm), label_size=LABEL) + 4
    y = hair(d, y) + 10
    foot = ("Official transcripts as printed; shaded: the words this card is about. Roles: A9449's page; SB 315's status page."
            + split_note(names))
    y = para(d, MARGIN, y, foot, 'r', LABEL, W - 2 * MARGIN, MUTED, 1.1, cd)
    if y + 50 > H:
        raise SystemExit(f'card 2 runs to {y + 50} px')
    im.crop((0, 0, W, y + 50)).save(os.path.join(out, CARDS[1]))


def card3(out):
    c = C()
    H = 3750
    im = Image.new('RGB', (W, H), PAPER)
    d = ImageDraw.Draw(im)
    cd = 'card3'
    cb.kicker(d, cd, 3)
    x18, t18, ca18 = n(c, 's18_ny_only_90'), n(c, 's18_total'), n(c, 's18_in_ca_any')
    head = (f"New York's new text added a section that California's law does not have: a disclosure statement every large frontier "
            f"developer must file. Illinois' law has one too, Section 18: {x18} of its {t18} sentences and numbered items stand in the "
            f"same words in New York's section 1428. {'None stands' if ca18 == 0 else str(ca18) + ' stand'} in California's law.")
    y = para(d, MARGIN, 245, head, 'h', 84, W - 2 * MARGIN, INK, 1.04, cd) + 8
    # the count: 14 solid squares a row
    sq, g = 150, 22
    for row, (lab, k, col) in enumerate(((f"In New York's words (section 1428), at the line {THRESHOLD}", x18, ACCENT),
                                         ("In California's law, at any line", ca18, ACCENT))):
        text(d, (MARGIN, y), lab, 'b', LABEL, SECOND, cd)
        y += 98
        for i in range(t18):
            x0 = MARGIN + i * (sq + g)
            d.rectangle([x0, y, x0 + sq, y + 70], fill=col if i < k else HAIR)
        LAYOUT.append([cd, 'bar', MARGIN, y, t18, f'row{row}:{k}_of_{t18}'])
        text(d, (MARGIN + t18 * (sq + g) + 10, y - 14), f'{k} of {t18}', 'N', 88, ACCENT_TEXT if k else INK, cd)
        y += 80
    y = hair(d, y) + 16
    y = para(d, MARGIN, y, f"One of the {x18}, the public list. Shaded: runs of six or more words in both prints.",
             'b', LABEL, W - 2 * MARGIN, INK, 1.08, cd) + 8
    names = [cr['name'] for cr in CROPS if cr['card'] == 3]
    for k, nm in enumerate(names):
        y = put_crop(im, d, cd, nm, MARGIN, y, W - 2 * MARGIN, label=crop_label(nm), label_size=LABEL) + 4
    y = hair(d, y) + 8
    foot = ("Section 18 first stands in Floor Amendment 2 (filed May 19, 2026), not in Amendment 1. New York's underlining "
            "is its own." + split_note(names))
    y = para(d, MARGIN, y, foot, 'r', LABEL, W - 2 * MARGIN, MUTED, 1.1, cd)
    if y + 50 > H:
        raise SystemExit(f'card 3 runs to {y + 50} px')
    im.crop((0, 0, W, y + 50)).save(os.path.join(out, CARDS[2]))


def draw_all(out):
    LAYOUT.clear()
    card1(out); card2(out); card3(out)
    with open(os.path.join(out, 'layout.tsv'), 'w', encoding='utf-8') as f:
        f.write('card\tkind\tx\ty\tsize\ttext\n')
        for r in LAYOUT:
            f.write('\t'.join(str(v).replace('\t', ' ') for v in r) + '\n')
