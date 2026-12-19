#!/usr/bin/env python3
"""card.py: draws the four cards of this entry from counts.tsv, tables/neither_by_kind.tsv and crops/.
  python3 -I -B build/build_cards.py --out <folder>
Writes the cards named in CARDS (upload order) and layout.tsv (every text, bar and crop drawn, with its place).
The drawing and crop tools are build/card_tools.py (the model entry's, unchanged). A crop is set whole, at the scale that
brings its printed x-height to XH_TARGET (over 5 px at 390 px wide), with a hairline border. Needs Pillow, numpy."""
import os
from PIL import Image, ImageDraw
import card_tools as ct
from card_tools import *  # noqa: F401,F403  (the tools, for tools/make_crops.py and the ladder)
from card_tools import PAPER, INK, SECOND, MUTED, HAIR, ACCENT, ACCENT_TEXT, LIGHT, W, MARGIN, text, para, font, put_crop, crop_meta, tsv, here, LAYOUT

BLUE, TEAL = '#275a82', '#31736b'   # the site's own side colours: California's words; in both texts
PALE = '#f3dcd0'                    # the palest step of the accent ("partly")
CARDS = ['card_1_the_count_63_sentences_and_items_11_stand_in_the_new_text.png', 'card_2_the_sponsor_on_the_assembly_floor.png',
         'card_3_the_top_civil_penalty_and_who_is_covered_as_printed.png', 'card_4_the_harm_line_and_what_stands_in_neither_text.png']
KICKS = {k: "NEW YORK'S AI SAFETY LAW, PRINT BY PRINT" for k in (1, 2, 3, 4)}  # round 2: "law", not "article" (a reader took "article" for a news article)
ct.CARDS, ct.KICKS = CARDS, KICKS
H_MAX = 3750

# ------------------------------------------------------------------ the crops (tools/make_crops.py reads this list)
NY_HOW = "the Senate's PDF rendered by pdftoppm at 300 dpi"
MEMO_HOW = ("the saved Assembly page printed to PDF by headless Chrome with every network name blocked (its memo is set in fixed "
            "lines, a pre block, so its lines are the page's own), that PDF rendered by pdftoppm at 300 dpi")
A25 = dict(source='gov', file='pages/new_york/S6953B.pdf', source_file='pages/new_york/S6953B.pdf', lines='margin', how=NY_HOW)
A26 = dict(source='gov', file='pages/new_york/S8828.pdf', source_file='pages/new_york/S8828.pdf', lines='margin', how=NY_HOW)
FLOOR_HOW = "the Assembly's PDF of its transcript rendered by pdftoppm at 300 dpi"
FLOOR = dict(source='gov', file='pages/new_york_assembly/asm_transcript_2026-03-11.pdf', source_file='pages/new_york_assembly/asm_transcript_2026-03-11.pdf',
             lines='foot', how=FLOOR_HOW)  # the transcript prints no line numbers; its page number is printed at the foot of each page
MEMO = dict(source='gov', file='pages/new_york_assembly/a9449_memo.rendered.pdf', source_file='pages/new_york_assembly/a9449_summary_actions_memo.html',
            lines='', how=MEMO_HOW)
BAR = 'A large developer shall not deploy a frontier model if doing so would create an unreasonable risk of critical harm.'
CROPS = [
    dict(name='c1_bar_2025', card=1, **A25, label='New York S6953-B, § 1421.2, page {p}, {l}; signed Dec. 19, 2025',
         passage='2. ' + BAR, mark=['shall not deploy a frontier model', 'unreasonable risk of critical harm']),
    dict(name='c2_penalty_2025', card=3, **A25, label='2025: S6953-B § 1422.1(a), page {p}, {l} (the sentence opens on line 4)',
         passage='article, a civil penalty in an amount not exceeding ten million dollars for a first violation and in an amount not exceeding thirty million dollars for any subsequent violation.',
         mark=['ten million dollars', 'thirty million dollars']),
    dict(name='c2_penalty_2026', card=3, **A26, label='2026: S8828 § 1427.1, page {p}, {l} (the sentence runs on)',
         passage='to recover a civil penalty in an amount not to exceed one million dollars for a first violation and in an amount not to exceed three million dollars per subsequent violation, determined based on the sever-',
         mark=['one million dollars', 'three million dollars']),
    dict(name='c2_covered_2025', card=3, **A25, label='2025: S6953-B § 1420.9, page {p}, {l}',
         passage='9. "Large developer" means a person that has trained at least one frontier model and has spent over one hundred million dollars in compute costs in aggregate in training frontier models. Accredited colleges and',
         mark='spent over one hundred million dollars in compute costs'),
    dict(name='c2_covered_2026', card=3, **A26, label='2026: S8828 § 1420.10, page {p}, {l}',
         passage='10. "Large frontier developer" means a frontier developer that togeth- er with its affiliates collectively had annual gross revenues in excess of five hundred million dollars in the preceding calendar year.',
         mark='annual gross revenues in excess of five hundred million dollars'),
    dict(name='c3_harm_2025', card=4, **A25, label='2025: S6953-B, § 1420.7, "critical harm", page {p}, {l} (the definition runs on)',
         passage='7. "Critical harm" means the death or serious injury of one hundred or more people or at least one billion dollars of damages to rights in',
         mark='one hundred or more people'),
    dict(name='c3_harm_2026', card=4, **A26, label='2026: S8828, § 1420.3(a), "catastrophic risk", page {p}, {l} (the definition opens on line 48 and runs on)',
         passage='frontier model will materially contribute to the death of, or serious injury to, more than fifty people or more than one billion dollars in',
         mark='more than fifty people'),
    dict(name='c3_disclosure_2026', card=4, **A26, label='2026: S8828, § 1428.1, page {p}, {l} (the sentence opens on line 24: "Except as otherwise provided in this section")',
         passage='provided in this section, no large frontier developer may develop, deploy, or operate a frontier model, in whole or in part in New York state, without having a current disclosure statement filed with the office and paying the required share.',
         mark=['without having a current disclosure statement filed with the', 'office and paying the required share']),
    dict(name='c3_memo_purpose', card=0, **MEMO,  # round 2: not drawn (round 1's card 4 left the pictures); kept in the pack's tables
         label='New York State Assembly, memorandum in support of A9449 (same as S8828), sponsor Bores: PURPOSE',
         passage='PURPOSE OR GENERAL IDEA OF BILL: The purpose of this bill is to effectuate an amendment to Chapter 699 of the laws of 2025 (approval memo 76) relating to implementing a frontier AI framework that establishes safety protocols and discloses potential risks to the State.',
         mark=['effectuate an amendment to Chapter 699 of the laws of 2025 (approval memo 76)']),
    dict(name='c3_memo_justification', card=0, **MEMO,  # round 2: not drawn
         label='The same memorandum: JUSTIFICATION',
         passage='This chapter makes amendments to clarify Chapter 699 of the laws of 2025.',
         mark='makes amendments to clarify'),
    # round 2: the sponsor on the Assembly floor (card 2), the transcript of March 11, 2026, as rendered from its PDF
    dict(name='f2_floor_p13', card=2, **FLOOR, label='(A) Assembly member Alex Bores, sponsor of the bill (the transcript prints "MR. BORES"). New York State Assembly, transcript of the session of March 11, 2026, page {pp} as printed at its foot',
         passage="There's now no requirement to not release dangerous models. That -- that bit of potential liability was removed. Our definition of catastrophic risk went from potentially causing 100 deaths to 50 deaths.",
         mark=["There's now no requirement to not release dangerous models."]),
    dict(name='f2_floor_p11', card=2, **FLOOR,
         label="(B) The transcript, page {pp} as printed at its foot; the line above opens \"MR. BORES: Thank you, Madam Speaker. This bill\"; the sentence that begins \"It keeps the intent\" ends on page 12: \"protections for New Yorkers.\"",
         passage="represents the chapter amendments to the RAISE Act as passed by the Legislature last year and has been negotiated with the Governor and the Senate. It keeps the intent of the original legislation while making amendments and restructuring it such that it is more consistent with California's SB 53 and establishes a nationwide standard for how we will regulate Frontier AI, while still maintaining seven or eight places where it goes beyond California's rules and provides real, new",
         mark=['negotiated with the Governor and the Senate', "more consistent with California's SB 53"]),
]
DRAWN = [c for c in CROPS if c['card']]   # the crops on the four cards


FLOOR_XH = 5.02 * W / 390   # round 2: the transcript crops drawn just over the 5 px floor at 390 wide (room for the lobbying rows)
MEMO_XH = 6.0 * W / 390   # the memo's own lines are set tight: drawn larger so its line pitch clears 11 px at 390 wide


def put_crop_xh(img, d, card, name, x, y, width, label, xh_target):
    """card_tools.put_crop with its own x-height target (the memo crops)."""
    meta = crop_meta(name)
    y = para(d, x, y, label, 'b', 70, width, SECOND, 1.08, card) + 6
    im = Image.open(here('crops', meta['file'])).convert('RGB')
    sc = min(xh_target / meta['x_height_px_as_cut'], (width - 6) / im.width)
    im = im.resize((round(im.width * sc), round(im.height * sc)), Image.LANCZOS)
    img.paste(im, (x + 3, y + 3))
    d.rectangle([x, y, x + im.width + 5, y + im.height + 5], outline=HAIR, width=3)
    LAYOUT.append([card, 'crop', x + 3, y + 3, im.width, f"{name}|{meta['passage'][:60]}|h={im.height}"])
    return y + im.height + 6


def crop_label(name):
    meta = crop_meta(name)
    lab = meta['label']
    if '{pp}' in lab:  # round 2: the page number printed at the foot of the transcript page, read from the rendered page's text layer
        lab = lab.replace('{pp}', str(meta['printed_page_at_foot']))
    if '{p}' in lab:
        first, last = int(meta['printed_line_of_first_line']), int(meta['printed_line_of_last_line'])
        ln = f'line {first}' if first == last else f'lines {first}-{last}'
        lab = lab.replace('{p}', str(meta['page_of_rendering'])).replace('{l}', ln)
    return lab


def split_note(names):
    return ' Long printed lines shown in two parts.' if any(crop_meta(nm)['long_lines_in_two_parts'] for nm in names) else ''


def C():
    return {r['key']: int(r['value']) for r in tsv(here('counts.tsv'))}


def new(k):
    im = Image.new('RGB', (W, H_MAX + 400), PAPER)
    d = ImageDraw.Draw(im)
    ct.kicker(d, f'card{k}', k)
    return im, d, f'card{k}'


def finish(im, y, k, out):
    if y + 50 > H_MAX:
        raise SystemExit(f'card {k} runs to {y + 50} px')
    im.crop((0, 0, W, y + 50)).save(os.path.join(out, CARDS[k - 1]))


def hair(d, y):
    d.rectangle([MARGIN, y, W - MARGIN, y + 3], fill=HAIR)
    return y + 3


def bar(d, cd, y, segs, total, key):
    BW = W - 2 * MARGIN
    x = MARGIN
    for v, col, _ in segs:
        w = round(BW * v / total)
        d.rectangle([x, y, x + w - 4, y + 96], fill=col)
        x += w
    LAYOUT.append([cd, 'bar', MARGIN, y, BW, key + ':' + ':'.join(f'{lab}={v}' for v, _, lab in segs) + f':total={total}'])
    return y + 96


def legend(d, cd, y, segs, nsize=88, lsize=80):
    """One entry per segment: a solid square in its colour, the number, the words; two columns where the words fit, else one."""
    col_w = (W - 2 * MARGIN) // 2
    fits = all(80 + d.textlength(str(v), font=font('x', nsize)) + 22 + d.textlength(lab, font=font('b', lsize)) <= col_w - 30
               for v, _, lab in segs)
    ncol = 2 if fits else 1
    pitch = int(nsize * 1.22)
    for i, (v, col, lab) in enumerate(segs):
        cx = MARGIN + (i % ncol) * col_w
        cy = y + (i // ncol) * pitch
        d.rectangle([cx, cy + 16, cx + 60, cy + 76], fill=col)
        text(d, (cx + 84, cy), str(v), 'x', nsize, INK, cd)
        nx = cx + 84 + d.textlength(str(v), font=font('x', nsize)) + 24
        text(d, (nx, cy + 6), lab, 'b', lsize, SECOND, cd)
    return y + ((len(segs) + ncol - 1) // ncol) * pitch


SUB, FOOT = 80, 76   # round 2: card 1's subline and legends, and every foot, set larger (the check read them at about 7 px at 390)


def card1(out):
    c = C()
    im, d, cd = new(1)
    head = (f"New York's first AI safety law had {c['a2025_total']} sentences and numbered items. "
            f"Three months later, {c['a2025_kept']} stand in the new text.")
    y = para(d, MARGIN, 250, head, 'h', 118, W - 2 * MARGIN, INK, 1.06, cd) + 56
    d.rectangle([MARGIN, y + 14, MARGIN + 16, y + 190], fill=ACCENT)
    big = f"{c['a2025_kept']} of {c['a2025_total']}"
    text(d, (MARGIN + 46, y - 14), big, 'N', 180, ACCENT_TEXT, cd)
    bx = MARGIN + 46 + d.textlength(big, font=font('N', 180)) + 50
    yy = para(d, bx, y + 10, "sentences and numbered items of the text signed Dec. 19, 2025 stand in the text signed March 27, 2026 "
              "in the same words or mostly", 'b', SUB, W - MARGIN - bx, SECOND, 1.1, cd)
    y = hair(d, max(yy, y + 190) + 20) + 30
    text(d, (MARGIN, y), f"THE 2025 TEXT ({c['a2025_total']}), each sentence against the 2026 text", 'x', 76, INK, cd)
    y += 104
    s1 = [(c['a2025_same'], ACCENT, 'the same words'), (c['a2025_mostly'], LIGHT, 'mostly the same words'),
          (c['a2025_partly'], PALE, 'partly'), (c['a2025_own'], HAIR, 'no twin')]
    y = bar(d, cd, y, s1, c['a2025_total'], 'a2025') + 26
    y = legend(d, cd, y, s1) + 30
    text(d, (MARGIN, y), f"THE 2026 TEXT ({c['a2026_total']}), where each sentence stands", 'x', 76, INK, cd)
    y += 104
    s2 = [(c['tw_ca'], BLUE, "in California's words only"), (c['tw_both'], TEAL, 'in both'),
          (c['tw_a2025'], ACCENT, "in the first text's words only"), (c['tw_neither'], HAIR, 'in neither')]
    y = bar(d, cd, y, s2, c['a2026_total'], 'a2026') + 26
    y = legend(d, cd, y, s2) + 12
    y = para(d, MARGIN, y, (f"{c['tw_ca_any']} of the {c['a2026_total']} stand in the words of California's law (SB 53, approved "
                            f"Sept. 29, 2025), the same or mostly; {c['sb53_same']} of them the same words: the published count."),
             'b', SUB, W - 2 * MARGIN, SECOND, 1.12, cd) + 18
    y = hair(d, y) + 18
    y = para(d, MARGIN, y, ("The rule: the same words when 90% or more of a sentence's words stand in runs of six or more words, in order, "
                            "in its closest sentence of the other text; mostly: half or more; partly: a fifth or more."),
             'r', FOOT, W - 2 * MARGIN, MUTED, 1.12, cd) + 18
    y = hair(d, y) + 18
    y = put_crop(im, d, cd, 'c1_bar_2025', MARGIN, y, W - 2 * MARGIN, label=crop_label('c1_bar_2025'), label_size=74) + 10
    y = para(d, MARGIN, y, 'No twin in the 2026 print.', 'x', 80, W - 2 * MARGIN, ACCENT_TEXT, 1.1, cd) + 18
    foot = ("Two of the 11 changed in substance: the penalty's amounts and the relief sentence, whose 'injunctive or declaratory relief' "
            "is in no sentence of the 2026 print. Each count includes its bill's enacting line. Green underlining is the print's own. "
            "Prints: New York Senate; California Legislature." + split_note(('c1_bar_2025',)))
    y = para(d, MARGIN, y, foot, 'r', FOOT, W - 2 * MARGIN, MUTED, 1.12, cd)
    finish(im, y, 1, out)


def count_bar(d, cd, x, y, segs, width):
    """A small drawn count: solid segments with their numbers in them."""
    tot = sum(v for v, _, _ in segs)
    xx = x
    for v, col, lab in segs:
        w = round(width * v / tot)
        d.rectangle([xx, y, xx + w - 4, y + 92], fill=col)
        text(d, (xx + 24, y + 4), str(v), 'x', 76, PAPER if col != HAIR else INK, cd)
        xx += w
    LAYOUT.append([cd, 'bar', x, y, width, 'floor_b:' + ':'.join(f'{lab}={v}' for v, _, lab in segs) + f':total={tot}'])
    return y + 92


def card2(out):
    """Round 2: the sponsor's own words on the Assembly floor, two crops of the transcript, each with one count line from the prints."""
    c = C()
    im, d, cd = new(2)
    y = para(d, MARGIN, 240, 'The sponsor said it on the Assembly floor: "There\'s now no requirement to not release dangerous models."',
             'h', 106, W - 2 * MARGIN, INK, 1.02, cd) + 6
    y = hair(d, y) + 10
    y = put_crop_xh(im, d, cd, 'f2_floor_p13', MARGIN, y, W - 2 * MARGIN, crop_label('f2_floor_p13'), FLOOR_XH) + 4
    d.rectangle([MARGIN, y + 8, MARGIN + 14, y + 150], fill=ACCENT)
    y = para(d, MARGIN + 44, y, ('In the prints: the sentence "A large developer shall not deploy a frontier model if doing so would '
                                 'create an unreasonable risk of critical harm." has no twin in the 2026 text.'),
             'x', 72, W - 2 * MARGIN - 44, INK, 1.06, cd) + 4
    y = hair(d, y) + 8
    y = put_crop_xh(im, d, cd, 'f2_floor_p11', MARGIN, y, W - 2 * MARGIN, crop_label('f2_floor_p11'), FLOOR_XH) + 4
    BWD = 760   # round 2: the small 84 | 42 bar stands to the right of its line (room for the lobbying rows)
    y0 = y
    y = para(d, MARGIN, y, (f"In the prints: {c['tw_ca_any']} of the 2026 text's {c['a2026_total']} sentences and numbered items stand "
                            "in the words of California's law, the same or mostly"), 'x', 72, W - 2 * MARGIN - BWD - 40, INK, 1.08, cd)
    rest = c['a2026_total'] - c['tw_ca_any']
    count_bar(d, cd, W - MARGIN - BWD, y0 + 4, [(c['tw_ca_any'], BLUE, "in California's words"), (rest, HAIR, 'not')], BWD)
    y = max(y, y0 + 100) + 8
    y = hair(d, y) + 10
    # round 2 (READ_THIS_2): the State's lobbying rows of January and February 2026, typeset (data rows, not a printed page)
    y = para(d, MARGIN, y, LOBBY_HEAD, 'b', 70, W - 2 * MARGIN, INK, 1.04, cd) + 2
    for row in LOBBY_ROWS:
        d.rectangle([MARGIN, y + 22, MARGIN + 18, y + 40], fill=SECOND)
        y = para(d, MARGIN + 40, y, row, 'r', 70, W - 2 * MARGIN - 40, INK, 1.04, cd) + 2
    y = para(d, MARGIN, y, "A report prints no position. Shaded: the words this card is about. Transcript cropped from the Assembly's PDF at 300 dpi.",
             'r', 70, W - 2 * MARGIN, MUTED, 1.06, cd)
    finish(im, y, 2, out)


LOBBY_HEAD = "The State's lobbying reports, Jan. and Feb. 2026 (data.ny.gov rows, typeset):"
LOBBY_ROWS = ["Anthropic PBC: bill A9449; party lobbied: Governor Kathy Hochul.",
              "Google Client Services LLC, a16z Capital Management, L.L.C., American Innovators Network, each through one firm: "
              "bills A9449 and S8828; parties: Assembly member Alex Bores, the Executive Chamber."]


def pair(im, d, cd, y, head, a, b, gap=(12, 8, 12)):
    y = hair(d, y) + gap[0]
    if head:
        y = para(d, MARGIN, y, head, 'x', 76, W - 2 * MARGIN, INK, 1.1, cd) + 2
    y = put_crop(im, d, cd, a, MARGIN, y, W - 2 * MARGIN, label=crop_label(a)) + gap[1]
    y = put_crop(im, d, cd, b, MARGIN, y, W - 2 * MARGIN, label=crop_label(b)) + gap[2]
    return y


def card3(out):
    im, d, cd = new(3)
    y = para(d, MARGIN, 240, 'The top civil penalty: thirty million dollars, then three million.', 'h', 112, W - 2 * MARGIN, INK, 1.03, cd)
    y = pair(im, d, cd, y, None, 'c2_penalty_2025', 'c2_penalty_2026', (6, 4, 4))  # round 2: the headline names the pair (no head line: room)
    y = pair(im, d, cd, y, 'And who is covered', 'c2_covered_2025', 'c2_covered_2026', (6, 4, 4))
    names = ('c2_penalty_2025', 'c2_penalty_2026', 'c2_covered_2025', 'c2_covered_2026')
    y = hair(d, y) + 8
    y = para(d, MARGIN, y, "Shaded: the words this card is about. Green underlining is the prints' own."
             + split_note(names), 'r', FOOT, W - 2 * MARGIN, MUTED, 1.1, cd)
    finish(im, y, 3, out)


SHOW = [('large frontier developer disclosure statement (filing, owners, contacts, assessments, per-day penalty, public list)',
         "the disclosure statement (owners, contacts, a share of the department's costs)"),
        ('what the office does with reports; its annual report', "the office: what it does with reports; its annual report"),
        ('definitions and who is covered', 'definitions: the department, the superintendent, the office'),
        ('exceptions (colleges and universities; Empire AI consortium)', 'exceptions: colleges; the Empire AI consortium'),
        ('rulemaking authority of the office', "the office's rules")]


def card4(out):
    c = C()
    im, d, cd = new(4)
    y = para(d, MARGIN, 240, "The harm line: one hundred people, then more than fifty. And what stands in neither text's words.",
             'h', 112, W - 2 * MARGIN, INK, 1.06, cd) + 6
    y = pair(im, d, cd, y, None, 'c3_harm_2025', 'c3_harm_2026')
    y = hair(d, y) + 16
    y = para(d, MARGIN, y, (f"{c['tw_neither']} sentences and numbered items of the 2026 text stand in neither the first text's "
                            "words nor California's:"), 'x', 76, W - 2 * MARGIN, INK, 1.1, cd) + 14
    nk = {r['kind']: int(r['units_of_the_2026_article_in_neither_text']) for r in tsv(here('tables', 'neither_by_kind.tsv'))}
    rows = [(nk[k], lab) for k, lab in SHOW]
    rows.append((sum(nk.values()) - sum(v for v, _ in rows), 'other items'))
    assert sum(v for v, _ in rows) == c['tw_neither']
    BW = 560
    for i, (v, lab) in enumerate(rows):
        w = round(BW * v / rows[0][0])
        d.rectangle([MARGIN, y + 10, MARGIN + w, y + 66], fill=ACCENT if i == 0 else SECOND)
        text(d, (MARGIN + w + 20, y), str(v), 'x', 72, INK, cd)
        LAYOUT.append([cd, 'bar', MARGIN, y, w, f'neither:{lab}={v}'])
        para(d, MARGIN + BW + 170, y + 2, lab, 'r', 70, W - 2 * MARGIN - BW - 170, SECOND, 1.05, cd)
        y += 84 if d.textlength(lab, font=font('r', 70)) <= W - 2 * MARGIN - BW - 170 else 158
    y += 12
    y = put_crop(im, d, cd, 'c3_disclosure_2026', MARGIN, y, W - 2 * MARGIN, label=crop_label('c3_disclosure_2026')) + 18
    names = ('c3_harm_2025', 'c3_harm_2026', 'c3_disclosure_2026')
    y = para(d, MARGIN, y, "\"Office\": an office within the Department of Financial Services (S8828 § 1420.16). Shaded: the words this card is about. "
             "Green underlining is the prints' own." + split_note(names), 'r', FOOT, W - 2 * MARGIN, MUTED, 1.1, cd)
    finish(im, y, 4, out)


def draw_all(out):
    LAYOUT.clear()
    card1(out); card2(out); card3(out); card4(out)
    with open(os.path.join(out, 'layout.tsv'), 'w', encoding='utf-8') as f:
        f.write('card\tkind\tx\ty\tsize\ttext\n')
        for r in LAYOUT:
            f.write('\t'.join(str(v).replace('\t', ' ') for v in r) + '\n')
