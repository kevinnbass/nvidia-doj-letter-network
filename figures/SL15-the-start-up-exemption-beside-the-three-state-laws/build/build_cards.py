#!/usr/bin/env python3
"""Draw the three cards from the pack's tables and crops (run from anywhere: python3 -I -B build/build_cards.py).
The numbers come from tables/both_readers_counts.tsv, tables/stricter_count_duties_of_conduct.tsv,
tables/revenue_line_print_by_print.tsv and tables/duties_under_the_revenue_line_print_by_print.tsv; the pictures of
pages from crops/*.png; nothing on a card is typed twice. Writes the cards and layout.tsv (every text element with
its font size in px at 3000 wide, every crop with its estimated x-height at 390 wide)."""
import csv, json, os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
PACK = os.path.dirname(HERE)
PAPER, INK, SEC, MUTED, HAIR, ACC = '#faf9f5', '#141413', '#4a4843', '#77736a', '#e1dcd0', '#c96442'
PALE = '#e8c9bb'
W, M = 3000, 135
FS = 70          # every text at least 70 px at 3000 wide (9 px at 390)
LAYOUT = []
CARDS = ['card_1_anthropic_says_the_law_exempts_any_company_under_500_million.png',
         'card_2_californias_revenue_line_print_by_print.png',
         'card_2_what_a_developer_under_the_revenue_line_must_still_do.png']   # the third card keeps round 1's file name


def font(fam, size, wt):
    f = ImageFont.truetype(os.path.join(HERE, 'fonts', fam + '.woff2'), size)
    f.set_variation_by_axes([wt, min(72, size)] if fam == 'newsreader' else [min(32, size), wt])
    return f


def wrap(d, s, f, width):
    out, line = [], ''
    for w in s.split(' '):
        t = (line + ' ' + w).strip()
        if d.textlength(t, font=f) <= width or not line:
            line = t
        else:
            out.append(line); line = w
    out.append(line)
    return out


def text(d, card, xy, s, f, fill, width=None, gap=1.2):
    x, y = xy
    for ln in (wrap(d, s, f, width) if width else [s]):
        d.text((x, y), ln, font=f, fill=fill)
        LAYOUT.append([CARDS[card - 1], 'text', x, y, f.size, ln])
        y += int(f.size * gap)
    return y


def kicker(d, card):
    f = font('inter', FS, 600)
    text(d, card, (M, 85), 'WHO THE STATE AI SAFETY LAWS BIND', f, MUTED)
    s = '%d / 3' % card
    text(d, card, (W - M - d.textlength(s, font=f), 85), s, f, MUTED)
    d.rectangle([M, 185, W - M, 189], fill=HAIR)


def crop(im, d, card, name, x, y, width, label, label_w=None):
    j = json.load(open(os.path.join(PACK, 'crops', name + '.json'), encoding='utf-8'))
    c = Image.open(os.path.join(PACK, 'crops', name + '.png'))
    s = width / c.width
    c = c.resize((int(c.width * s), int(c.height * s)), Image.LANCZOS)
    y = text(d, card, (x, y), label, font('inter', FS, 600), SEC, width=label_w or (W - x - M)) + 12
    im.paste(c, (x, y))
    d.rectangle([x - 3, y - 3, x + c.width + 2, y + c.height + 2], outline=HAIR, width=4)
    xh390 = 0.43 * j['median_word_box_height_px300'] * s * 390 / W
    LAYOUT.append([CARDS[card - 1], 'crop', x, y, c.width, '%s xh390=%.2f' % (name, xh390)])
    return y + c.height


def tsv(name):
    return list(csv.DictReader(open(os.path.join(PACK, 'tables', name), encoding='utf-8'), delimiter='\t'))


def finish(im, card, y):
    im = im.crop((0, 0, W, min(3750, y + 90)))
    im.save(os.path.join(PACK, CARDS[card - 1]), optimize=True)



def card1(c, strict):
    im = Image.new('RGB', (W, 3750), PAPER); d = ImageDraw.Draw(im)
    kicker(d, 1)
    n = c[('CA', 'both_every_covered_developer')]
    y = text(d, 1, (M, 235), 'Anthropic: California\'s AI safety law "is written to exempt any company with an annual gross revenue below $500M". The law puts %d duty sentences on frontier developers under that line.' % n, font('newsreader', 116, 650), INK, width=W - 2 * M, gap=1.08) + 35
    y = crop(im, d, 1, 'c1_statement_2025_exempt_and_early_version', M, y, 2730, 'Anthropic, statement of its chief executive, Oct. 21, 2025 (its news page, the saved copy rendered offline)') + 55
    d.rectangle([M, y, W - M, y + 4], fill=HAIR); y += 40
    y = text(d, 1, (M, y), 'Duty sentences in each law, by whom they bind:', font('inter', 76, 700), INK) + 10
    fl = font('inter', FS, 600)
    d.rectangle([M, y + 14, M + 56, y + 70], fill=ACC); text(d, 1, (M + 80, y), 'every frontier developer, whatever its revenue', fl, SEC)
    y += 95
    d.rectangle([M, y + 14, M + 56, y + 70], fill=PALE); text(d, 1, (M + 80, y), 'only those over $500 million in revenue a year', fl, SEC)
    y += 125
    unit = 54
    for law, name, sub in (('CA', "California's law", 'chaptered 2025'), ('NY', "New York's law", 'signed March 27, 2026'), ('IL', "Illinois' law", 'Public Act 104-0538')):
        ev, lg = c[(law, 'both_every_covered_developer')], c[(law, 'both_only_over_the_revenue_line')]
        text(d, 1, (M, y), name, font('inter', 76, 700), INK)
        text(d, 1, (M, y + 92), sub, font('inter', FS, 500), MUTED)
        bx = M + 1000
        d.rectangle([bx, y + 10, bx + ev * unit, y + 160], fill=ACC)
        d.rectangle([bx + ev * unit + 8, y + 10, bx + (ev + lg) * unit + 8, y + 160], fill=PALE)
        text(d, 1, (bx + 26, y + 26), str(ev), font('newsreader', 116, 700), '#ffffff')
        text(d, 1, (bx + ev * unit + 34, y + 44), str(lg), font('inter', 80, 700), SEC)
        y += 230
        d.rectangle([M, y - 32, W - M, y - 29], fill=HAIR)
    y += 5
    y = text(d, 1, (M, y), 'In each law, the civil penalty for these duties names only a large frontier developer; New York and Illinois add a daily penalty on anyone who runs a "large frontier model" without the large developer\'s disclosure.', font('inter', FS, 700), INK, width=W - 2 * M) + 15
    s = strict
    y = text(d, 1, (M, y), "Two of the sentences in each law bind only a developer that chooses the federal-compliance route (California 22757.13(i); New York 1422(9); Illinois 17(b)), and one of California's sets the burden of proof in an employee's lawsuit (Labor Code 1107.1(g)): duties of conduct alone, %d, %d and %d." % (s['CA'], s['NY'], s['IL']), font('inter', FS, 500), SEC, width=W - 2 * M) + 15
    y = text(d, 1, (M, y), "Unit: duty sentences, a sentence with its list counted once; two readers sorted them apart; the number where both agree. Sources: the three laws as printed; Anthropic's news page of Oct. 21, 2025.", font('inter', FS, 500), MUTED, width=W - 2 * M)
    finish(im, 1, y)


def card2(c, strict):
    im = Image.new('RGB', (W, 3750), PAPER); d = ImageDraw.Draw(im)
    kicker(d, 2)
    y = text(d, 2, (M, 235), "California's revenue line came in at $100 million, \"a threshold recently referenced by Anthropic\", and stood at $500 million from Sept. 2, 2025.", font('newsreader', 116, 650), INK, width=W - 2 * M, gap=1.08) + 35
    y0 = y
    yc = crop(im, d, 2, 'c2_ca_committee_threshold_and_next_sentence', M, y, 1620, "California Assembly Privacy and Consumer Protection Committee, analysis of SB 53 for the hearing of July 16, 2025, page 26 (lines in two parts)", label_w=1620)
    fx = M + 1620 + 80
    yf = text(d, 2, (fx, y0), "Anthropic's framework, July 7, 2025, I. Scope, B:", font('inter', FS, 600), SEC, width=W - fx - M) + 20
    yf = text(d, 2, (fx, yf), '"Should not apply to start-ups and very small companies, based on either an annual revenue or aggregate R&D expenditure threshold."', font('newsreader', 80, 500), INK, width=W - fx - M)
    y = max(yc, yf) + 55
    d.rectangle([M, y, W - M, y + 4], fill=HAIR); y += 40
    fh = font('inter', FS, 700)
    text(d, 2, (M, y + 84), "The bill's print", fh, INK)
    text(d, 2, (M + 680, y + 84), 'its revenue line', fh, INK)
    text(d, 2, (M + 1900, y), 'duty sentences on a', fh, ACC)
    y = text(d, 2, (M + 1900, y + 84), 'developer under the line', fh, ACC) + 20
    rev = {r['saved_copy'].split('/')[-1]: r for r in tsv('revenue_line_print_by_print.tsv')}
    dut = {r['print'].split('/')[-1]: r for r in tsv('duties_under_the_revenue_line_print_by_print.tsv')}
    seq = [('PRINT__2025-07-08__Amended_Assembly__version_95.xml', 'July 8, 2025'),
           ('PRINT__2025-07-17__Amended_Assembly__version_94.xml', 'July 17, 2025'),
           ('PRINT__2025-09-02__Amended_Assembly__version_93.xml', 'Sept. 2, 2025'),
           ('PRINT__2025-09-05__Amended_Assembly__version_92.xml', 'Sept. 5, 2025'),
           ('CA-SB53-2025-CHP.xml', 'The law, chaptered')]
    for fn, label in seq:
        r = rev[fn]
        shown = 0 if int(r['annual gross revenues']) == 0 else (500 if int(r['($500,000,000)']) else 100)
        if fn in dut:
            want = {'one hundred million dollars ($100,000,000)': 100, 'five hundred million dollars ($500,000,000)': 500}[dut[fn]['revenue line as printed']]
            assert want == shown, (fn, want, shown)
        text(d, 2, (M, y + 12), label, font('inter', 76, 700), INK)
        bx = M + 680
        if shown:
            d.rectangle([bx, y + 10, bx + int(shown * 1.25), y + 100], fill=PALE)
            text(d, 2, (bx + int(shown * 1.25) + 25, y + 16), '$%d million' % shown, font('inter', 76, 700), SEC)
        else:
            text(d, 2, (bx, y + 20), 'no revenue line', font('inter', FS, 500), MUTED)
        if fn in dut:
            text(d, 2, (M + 2150, y - 4), dut[fn]['duty sentences on a developer under the revenue line: n'], font('newsreader', 110, 700), ACC)
        y += 122
    y += 10
    y = text(d, 2, (M, y), "Sept. 8, 2025: Anthropic's page: \"Anthropic is endorsing SB 53\".", font('inter', FS, 600), INK, width=W - 2 * M) + 12
    y = text(d, 2, (M, y), "2026: Anthropic's Public Benefit Report sets California's, New York's and Illinois' laws under the heading \"Supported laws that apply to every frontier developer\".", font('inter', FS, 600), INK, width=W - 2 * M) + 25
    y = text(d, 2, (M, y), "A date shows order, not authorship: the Legislature's files give each amendment's date and no author of an amendment. No operative sentence of the three laws names start-ups or small companies; California's findings name smaller companies (SEC. 1(k), 1(n)).", font('inter', FS, 500), MUTED, width=W - 2 * M) + 10
    y = text(d, 2, (M, y), "Sources: the Legislature's bulk file (analysis id 390563; the prints' XML); Anthropic's framework PDF and pages. Duty sentence: a sentence with its list counted once.", font('inter', FS, 500), MUTED, width=W - 2 * M)
    finish(im, 2, y)


def card3(c, strict):
    im = Image.new('RGB', (W, 3750), PAPER); d = ImageDraw.Draw(im)
    kicker(d, 3)
    y = text(d, 3, (M, 235), "What a frontier developer under $500 million must still do, in the laws' sentences.", font('newsreader', 120, 650), INK, width=W - 2 * M, gap=1.08) + 35
    rows = [
        ('Publish a transparency report at each new frontier model.', 'CA 22757.12(c)(1); NY 1421(3)(a); IL 10(c)(1)'),
        ('Make no materially false or misleading statement about catastrophic risk.', 'CA 22757.12(e)(1)(A); NY 1421(4)(a)(i); IL 10(f)(1)'),
        ('Report critical safety incidents to the State: California 15 days; New York and Illinois 72 hours.', 'CA 22757.13(c)(1); NY 1422(3)(a); IL 15(c)'),
        ('Describe its redactions; keep the unredacted text five years.', 'CA 22757.12(f)(2); NY 1421(5)(b); IL 10(g)(2)'),
        ('California and Illinois: no gag on covered employees, and a notice of their rights.', 'CA Labor Code 1107.1(a), (b), (d); IL 20(a), (b), (d)'),
    ]
    for s, sec in rows:
        d.rectangle([M, y + 26, M + 26, y + 52], fill=ACC)
        y = text(d, 3, (M + 55, y), s, font('inter', FS, 600), INK, width=W - 2 * M - 55)
        y = text(d, 3, (M + 55, y), sec, font('inter', FS, 500), MUTED) + 25
    d.rectangle([M, y, W - M, y + 4], fill=HAIR); y += 35
    y = crop(im, d, 3, 'c2_ny_incident_72_hours', M, y, 2730, "New York's law, section 1422(3)(a), page 6, lines 8 to 10: \"a frontier developer\" (printed lines in two parts; the sentence runs on)") + 45
    y = crop(im, d, 3, 'c2_il_audit_large_only', M, y, 2300, "Illinois' law, Section 10(d), page 8: the yearly audit binds \"a large frontier developer\" (printed lines in two parts; the sentence runs on)") + 35
    y = text(d, 3, (M, y), "Sources: the New York Senate's PDF of S8828; the Illinois General Assembly's PDF; California's chaptered SB 53. The bands are this card's; every letter as printed.", font('inter', FS, 500), MUTED, width=W - 2 * M)
    finish(im, 3, y)


if __name__ == '__main__':
    c = {}
    for r in tsv('both_readers_counts.tsv'):
        c[(r['law'], r['measure'])] = int(r['count'])
    strict = {r['law']: int(r['duties_of_conduct']) for r in tsv('stricter_count_duties_of_conduct.tsv')}
    card1(c, strict); card2(c, strict); card3(c, strict)
    w = csv.writer(open(os.path.join(PACK, 'layout.tsv'), 'w', encoding='utf-8', newline=''), delimiter='\t', lineterminator='\n')
    w.writerow(['card', 'kind', 'x', 'y', 'size_or_width', 'text'])
    w.writerows(LAYOUT)
