# Draws the cards from tables/ and crops/. Run from the entry root: python3 -B -I build/cards.py
# Every figure printed comes from tables/; the quotations come from record/quotes.tsv (checked by build/check_quotes.py).
import csv, json, os, sys
from PIL import Image, ImageDraw, ImageFont

W = 3000; M = 135
PAPER = '#faf9f5'; INK = '#141413'; INK2 = '#4a4843'; MUTED = '#77736a'; LINE = '#e1dcd0'; PANEL = '#eeebe2'; ACC = '#c96442'; ACCT = '#9a3e20'
F = 'build/fonts/'


def font(kind, size, wt):
    f = ImageFont.truetype(F + ('newsreader.woff2' if kind == 'serif' else 'inter.woff2'), size)
    try:
        f.set_variation_by_axes([wt, min(72, size)] if kind == 'serif' else [min(32, size), wt])
    except Exception:
        pass
    return f


def tsv(p):
    return [r for r in csv.DictReader((l for l in open(p, encoding='utf-8') if not l.startswith('# rule')), delimiter='\t')]


TN = {r['id']: r for r in tsv('tables/then_and_now.tsv')}
GY = tsv('tables/congress_gifts_by_year.tsv')
Q = {r['id']: r for r in tsv('record/quotes.tsv')}
PL = {r['item']: r for r in tsv('tables/prospectus_lines.tsv')}
DATED = 'prospectus dated Nov. 18, 2026 (Form 424B4)'


def wrap(d, text, f, width):
    out = []; line = ''
    for wd in text.split(' '):
        t = (line + ' ' + wd).strip()
        if d.textlength(t, font=f) <= width: line = t
        else: out.append(line); line = wd
    out.append(line); return out


class Card:
    def __init__(s, h=3750):
        s.im = Image.new('RGB', (W, h), PAPER); s.d = ImageDraw.Draw(s.im); s.y = 110

    def kicker(s, left, right):
        f = font('sans', 72, 600)
        s.d.text((M, s.y), left, font=f, fill=MUTED); s.d.text((W - M - s.d.textlength(right, font=f), s.y), right, font=f, fill=MUTED)
        s.y += 112; s.d.rectangle([M, s.y, W - M, s.y + 3], fill=LINE); s.y += 60

    def text(s, t, f, fill=INK, width=W - 2 * M, lh=1.12, x=M):
        for ln in wrap(s.d, t, f, width):
            s.d.text((x, s.y), ln, font=f, fill=fill); s.y += int(f.size * lh)

    def rule(s, gap=46):
        s.y += gap; s.d.rectangle([M, s.y, W - M, s.y + 3], fill=LINE); s.y += gap

    def crop(s):
        assert s.y + 40 <= s.im.height, ('content overflows the card', s.y)
        return s.im.crop((0, 0, W, min(s.im.height, s.y + 40)))


def datefmt(iso):
    y, m, d = iso.split('-'); return ['Jan.', 'Feb.', 'March', 'April', 'May', 'June', 'July', 'Aug.', 'Sept.', 'Oct.', 'Nov.', 'Dec.'][int(m) - 1] + f' {int(d)}, {y}'


def money_short(v):
    v = float(v)
    return f'${v / 1e6:,.2f} million' if v >= 1e6 else f'${v:,.0f}'


BARS = []  # card 3's bars as drawn, written to record/card3_bars.tsv for the ladder to measure against the pixels


def card1():
    c = Card(); d = c.d
    c.kicker('ANTHROPIC IN 2024 AND IN 2026, IN NUMBERS', '1 / 4')
    m1 = TN['M01']
    c.text(f"Revenue: {m1['figure_2024']} in {m1['period_2024'].replace('year ', '')}. {m1['figure_2026']} in the {m1['period_2026']}.", font('serif', 120, 650), lh=1.06)
    c.y += 26
    c.y += 10
    # the two position lines
    for qid in ('Q_JUL2024', 'Q_DEC2026'):
        q = Q[qid]; c.d.rectangle([M, c.y + 8, M + 14, c.y + 170], fill=ACC)
        c.text(q['date_label'], font('sans', 70, 700), fill=ACCT, x=M + 50, width=W - 2 * M - 50, lh=1.3)
        c.text('"' + q['quote'] + '"', font('serif', 84, 600), x=M + 50, width=W - 2 * M - 50, lh=1.1)
        c.y += 12
    c.rule(24)
    # column heads
    fh = font('sans', 70, 700); xl = M + 1140; xr = M + 2000
    d.text((xl, c.y), '2024', font=fh, fill=MUTED); d.text((xr, c.y), '2026', font=fh, fill=MUTED); c.y += 92
    rows = ['M01', 'M02', 'M06', 'M03', 'M04', 'M05']
    fl = font('sans', 70, 600); fv = font('sans', 84, 700); fp = font('sans', 70, 400)
    for rid in rows:
        r = TN[rid]; y0 = c.y
        lab = {'M01': 'Revenue', 'M02': 'Customers with $100,000 or more of revenue (trailing twelve months)', 'M06': "Gifts to members of Congress from people who list Anthropic as their employer, as the study counts them. The givers' own money.",
               'M03': 'In-house federal lobbying', 'M04': 'Federal lobbyists named', 'M05': 'Outside federal lobbying firms', 'M07': 'Public First Action'}[rid]
        yy = c.y
        for ln in wrap(d, lab, fl, 1040): d.text((M, yy), ln, font=fl, fill=INK); yy += 82
        num = lambda x: money_short(x.replace('$', '').replace(',', ''))
        v24 = num(r['figure_2024']) if rid == 'M06' else ('not on record' if rid == 'M07' else r['figure_2024'])
        v26 = num(r['figure_2026']) if rid == 'M06' else r['figure_2026']
        p24 = {'M07': 'the 2026 page calls it "new"'}.get(rid, r['period_2024'].replace('year 2024 (Q1+Q2+Q3+Q4)', 'year 2024'))
        g6 = {x['year']: x for x in GY}
        p26 = {'M07': 'announced by Jul. 21, 2026', 'M06': f"{datefmt(g6['2026']['first_date']).replace(', 2026', '')} to {datefmt(g6['2026']['last_date'])}: {int(g6['2026']['gifts']):,} gifts, {g6['2026']['givers']} givers"}.get(rid, r['period_2026'].replace(' (Q4 not yet due)', ''))
        if rid == 'M06': p24 = f"year 2024: {g6['2024']['gifts']} gifts, {g6['2024']['givers']} givers"
        d.text((xl, c.y), v24, font=fv, fill=INK); d.text((xr, c.y), v26, font=fv, fill=ACC if rid == 'M06' else INK)
        y1 = c.y + 104
        for ln in wrap(d, p24, fp, 820): d.text((xl, y1), ln, font=fp, fill=MUTED); y1 += 80
        y2 = c.y + 104
        for ln in wrap(d, p26, fp, W - M - xr): d.text((xr, y2), ln, font=fp, fill=MUTED); y2 += 80
        ratio = r['ratio_2026_over_2024']
        c.y = max(yy, y1, y2) + 16
        if ratio:
            rt = float(ratio)
            if rt <= 50:  # bars to scale on one shared track per row
                full = W - 2 * M - 1140; x0 = xl
                d.rectangle([x0, c.y, x0 + full, c.y + 22], fill=LINE)
                d.rectangle([x0, c.y, x0 + max(6, int(full / rt)), c.y + 22], fill=INK2)
                d.rectangle([x0, c.y + 28, x0 + full, c.y + 50], fill=INK)
                c.y += 58
            else:
                t = f'{ratio.split(".")[0]} times the 2024 figure'
                c.text(t, font('sans', 70, 600), fill=INK2, x=xl, width=W - M - xl, lh=1.12)
        c.rule(18)
    c.text('Each figure as its filing or register prints it, with its own period. No line joins a figure to a position.', font('sans', 70, 700), lh=1.15)
    c.text(f"Sources: {DATED}, pp. {PL['customers_100k']['printed_page']} and {PL['revenue_row']['printed_page']}; Senate LD-2s (2026: Q1 to Q3; Q4 not yet due); the Congress study's table of gifts to members, from FEC reports, corrected Dec. 18, 2026.",
           font('sans', 70, 400), fill=MUTED, lh=1.15)
    return c.crop()


def reflow(crop_json, scale, width):
    """Cuts the saved line strips at their recorded word gaps and sets the words again in lines no wider than width: the original pixels, reflowed."""
    j = json.load(open('crops/' + crop_json)); words = []
    for ln in j['lines']:
        im = Image.open('crops/' + ln['file']).convert('RGB'); xs = [0] + ln['word_gaps_px'] + [im.width]
        for a, b in zip(xs, xs[1:]):
            wim = im.crop((a, 0, b, im.height)); words.append(wim.resize((max(1, int(wim.width * scale)), int(im.height * scale)), Image.LANCZOS))
    lines = []; cur = []; cw = 0
    for wim in words:
        if cur and cw + wim.width > width: lines.append(cur); cur = []; cw = 0
        cur.append(wim); cw += wim.width
    lines.append(cur)
    lh = max(w.height for w in words) + int(18 * scale / 2)
    out = Image.new('RGB', (width, lh * len(lines)), 'white')
    for i, ln in enumerate(lines):
        x = 0
        for wim in ln: out.paste(wim, (x, i * lh)); x += wim.width
    return out, j


def card2():
    c = Card(); d = c.d
    c.kicker('THE PAGES BEHIND CARD 1', '2 / 4')
    c.text('The two positions, as the pages print them. Three passages, three documents.', font('serif', 116, 650), lh=1.06)
    c.y += 40
    blocks = [('c1_july_fmd.json', 'Anthropic, letter on SB 1047 to the Chair of the California Assembly Appropriations Committee, Jul. 23, 2024, p. 5'),
              ('c1_aug_timetable.json', 'Anthropic, letter on SB 1047 to the Governor, signed by its chief executive, Aug. 21, 2024, p. 4'),
              ('c1_dec18.json', 'Anthropic, "Expanding our safeguards on AI research", page of Dec. 18, 2026 (rendering, p. 4)')]
    for f, label in blocks:
        c.text(label, font('sans', 70, 600), fill=INK2, lh=1.15); c.y += 16
        if f.endswith('.json'):
            im, _ = reflow(f, 2.05, W - 2 * M - 80)
        else:
            im = Image.open('crops/' + f).convert('RGB'); s = (W - 2 * M - 80) / im.width; im = im.resize((W - 2 * M - 80, int(im.height * s)))
        d.rectangle([M, c.y, W - M, c.y + im.height + 80], fill=PANEL); c.im.paste(im, (M + 40, c.y + 40)); c.y += im.height + 80 + 70
    c.text('Copies: the letters and the page are kept as sentences and crops; the prospectus is in pages/ whole, and its own rows are on card 4.', font('sans', 70, 400), fill=MUTED, lh=1.15)
    return c.crop()


def card3():
    c = Card(); d = c.d
    BARS.clear()
    c.kicker('GIFTS TO MEMBERS OF CONGRESS, BY YEAR', '3 / 4')
    g = {r['year']: r for r in GY}
    c.text(f"{money_short(g['2024']['dollars'])} in 2024. {money_short(g['2026']['dollars'])} from {datefmt(g['2026']['first_date']).replace(', 2026', '')} to {datefmt(g['2026']['last_date'])}.", font('serif', 128, 650), lh=1.06)
    c.y += 26
    c.text("Gifts to members of Congress by people who list Anthropic as their employer, as the study counts them, by year of the gift. The givers' own money.", font('sans', 72, 400), fill=INK2)
    c.y += 60
    mx = max(float(r['dollars']) for r in GY); full = W - 2 * M - 360
    for r in GY:
        v = float(r['dollars'])
        d.text((M, c.y + 6), r['year'], font=font('serif', 110, 650), fill=INK)
        x0 = M + 360; true_px = full * v / mx; small = true_px < 1
        drawn = 1 if small else int(round(true_px))  # to scale; a bar thinner than a pixel is a hairline of one pixel at zero
        d.rectangle([x0, c.y + 20, x0 + full - 1, c.y + 90], fill=LINE)
        d.rectangle([x0, c.y + 20, x0 + drawn - 1, c.y + 90], fill=ACC if r['year'] == '2026' else INK2)
        note = 'too small to draw at this scale' if small else ''
        if note:
            fn = font('sans', 68, 500); d.text((x0 + 40, c.y + 55), note, font=fn, fill=MUTED, anchor='lm')
        BARS.append({'year': r['year'], 'y_mid': c.y + 55, 'x0': x0, 'full_px': full, 'true_px': f'{true_px:.4f}', 'drawn_px': drawn, 'note': note})
        c.y += 120
        per = f" ({datefmt(r['first_date']).replace(', ' + r['year'], '')} to {datefmt(r['last_date']).replace(', ' + r['year'], '')})" if r['year'] in ('2024', '2026') else ''
        c.text(f"{money_short(v)} · {int(r['gifts']):,} gift{'s' if r['gifts'] != '1' else ''} · {r['givers']} giver{'s' if r['givers'] != '1' else ''} · {r['members']} member{'s' if r['members'] != '1' else ''}{per}",
               font('sans', 76, 600), fill=INK, x=M + 360, width=full, lh=1.15)
        c.rule(34)
    m7 = TN['M07']
    c.text(f"Beside it, the company's own: {m7['figure_2026']} announced for Public First Action, a 501(c)(4), {m7['period_2026']}. Its Feb. 12 page calls it new.", font('sans', 76, 600), fill=INK, lh=1.15)
    c.rule(34)
    c.text("Bars to one scale. The table covers gifts to members' own committees only, not all giving.", font('sans', 70, 700), lh=1.15)
    n_all = sum(int(r['gifts']) for r in GY); usd_all = sum(float(r['dollars']) for r in GY)
    c.text(f"Source: the Congress study's public table of gifts to members, from FEC reports, corrected Dec. 18, 2026 (note PN3): {n_all:,} lines, ${usd_all:,.2f} in all, the total its note prints.", font('sans', 70, 400), fill=MUTED, lh=1.15)
    return c.crop()


def card4():
    c = Card(); d = c.d
    c.kicker('THE PROSPECTUS, AS FILED', '4 / 4')
    m1 = TN['M01']
    c.text(f"Revenue: {m1['figure_2024']} in 2024. {m1['figure_2026']} in the {m1['period_2026']}. The rows as the filing prints them.", font('serif', 116, 650), lh=1.06)
    c.y += 40
    for f, item, what in (('p_revenue', 'revenue_row', 'Results of Operations, row Revenue (in millions)'),
                          ('p_customers', 'customers_100k', 'customers with $100,000 or more of revenue on a TTM basis')):
        j = json.load(open(f'crops/{f}.json')); assert j['ok'] and j['page_foot_as_found'] in (PL[item]['printed_page'], '9')
        c.text(f"Anthropic PBC, {DATED}, p. {PL[item]['printed_page']}: {what}", font('sans', 70, 600), fill=INK2, lh=1.15); c.y += 16
        im = Image.open(f'crops/{f}.png').convert('RGB'); s = (W - 2 * M - 80) / im.width; im = im.resize((W - 2 * M - 80, int(im.height * s)), Image.LANCZOS)
        d.rectangle([M, c.y, W - M, c.y + im.height + 80], fill=PANEL); c.im.paste(im, (M + 40, c.y + 40)); c.y += im.height + 80 + 70
    c.text('Cut from the filing\'s own HTML on EDGAR; the marked figures are shaded. The whole filing is in pages/.', font('sans', 70, 400), fill=MUTED, lh=1.15)
    return c.crop()


if __name__ == '__main__':
    os.makedirs('cards', exist_ok=True); os.makedirs('views', exist_ok=True)
    for name, fn in (('card_1_then_and_now', card1), ('card_2_the_pages', card2), ('card_3_gifts_by_year', card3), ('card_4_the_prospectus', card4)):
        im = fn(); assert im.height <= 1.25 * im.width, (name, im.size)
        im.save(f'cards/{name}.png', optimize=True)
        for px in (390, 430):
            im.resize((px, int(im.height * px / W)), Image.LANCZOS).save(f'views/{name}_{px}.png')
        print(name, im.size)
    with open('record/card3_bars.tsv', 'w', encoding='utf-8') as f:
        f.write('# rule: card 3, one row a bar: the bar starts at x0 on row y_mid; true_px = full_px x dollars / the 2026 dollars; drawn_px is what the build painted; a bar under one pixel is a hairline of one pixel with the note printed beside it\n')
        k = ['year', 'y_mid', 'x0', 'full_px', 'true_px', 'drawn_px', 'note']; f.write('\t'.join(k) + '\n')
        for b in BARS: f.write('\t'.join(str(b[x]) for x in k) + '\n')
