"""Draws the three cards from record/numbers.json, tables/ and crops/. usage: python3 -B -I build/cards.py <entry_dir>
Each card is drawn on a tall canvas and cut to its content; if a card would be taller than 1.25 times its width the crops are set smaller and it is drawn again."""
import csv, json, os, sys
from PIL import Image, ImageDraw, ImageFont

E = os.path.abspath(sys.argv[1]); F = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts')
PAPER, INK, INK2, MUTED, LINE, PANEL, ACC, ACCT = '#faf9f5', '#141413', '#4a4843', '#77736a', '#e1dcd0', '#eeebe2', '#c96442', '#9a3e20'
W, M, HMAX = 3000, 135, 3750
N = json.load(open(os.path.join(E, 'record', 'numbers.json')))
ST = list(csv.DictReader(open(os.path.join(E, 'tables', 'steps.tsv'), encoding='utf-8'), delimiter='\t'))
QT = {r['id']: r['quote'] for r in csv.DictReader(open(os.path.join(E, 'record', 'quotes.tsv'), encoding='utf-8'), delimiter='\t')}
DEC = 'Anthropic, "Expanding our safeguards on AI research", Dec. 18, 2026'
SHORT = {'January': 'Jan.', 'February': 'Feb.', 'August': 'Aug.', 'September': 'Sept.', 'October': 'Oct.', 'November': 'Nov.', 'December': 'Dec.'}


def font(kind, size, wt):
    f = ImageFont.truetype(os.path.join(F, 'newsreader.woff2' if kind == 'serif' else 'inter.woff2'), size)
    axes = f.get_variation_axes()
    f.set_variation_by_axes([wt if a['name'] in (b'Weight', 'Weight') else max(a['minimum'], min(a['maximum'], size)) for a in axes])
    return f


def wrap(d, text, f, width):
    lines, cur = [], ''
    for w_ in text.split():
        t = (cur + ' ' + w_).strip()
        if d.textlength(t, font=f) <= width: cur = t
        else: lines.append(cur); cur = w_
    if cur: lines.append(cur)
    return lines


def para(d, xy, text, f, fill, width, lh=1.28):
    x, y = xy
    for l in wrap(d, text, f, width):
        d.text((x, y), l, font=f, fill=fill); y += int(f.size * lh)
    return y


def head(d, kicker, n, parts, sub, hs=124):
    y = 110; fk = font('sans', 56, 600)
    d.text((M, y), kicker.upper(), font=fk, fill=MUTED)
    d.text((W - M - d.textlength(f'{n} / 3', font=fk), y), f'{n} / 3', font=fk, fill=MUTED)
    y += 90; d.line((M, y, W - M, y), fill=LINE, width=4); y += 50
    fh = font('serif', hs, 650); x = M
    for text, acc in parts:
        for w_ in text.split():
            tw = d.textlength(w_ + ' ', font=fh)
            if x + tw > W - M: x = M; y += int(hs * 1.1)
            d.text((x, y), w_, font=fh, fill=ACCT if acc else INK); x += tw
        x = M; y += int(hs * 1.1)   # each part starts a new line
    y += 30
    return para(d, (M, y), sub, font('sans', 70, 400), INK2, W - 2 * M) + 40 if sub else y + 20


def foot(d, y, bold, src):
    d.line((M, y, W - M, y), fill=LINE, width=4); y += 36
    y = para(d, (M, y), bold, font('sans', 68, 700), INK, W - 2 * M)
    return para(d, (M, y + 8), src, font('sans', 60, 400), MUTED, W - 2 * M) + 80


def crop(img, d, name, y, scale):
    p = os.path.join(E, 'crops', name + '.png')
    c = Image.open(p).convert('RGB'); s = min((W - 2 * M) / c.width, scale)
    c = c.resize((int(c.width * s), int(c.height * s)), Image.LANCZOS); img.paste(c, (M, y))
    return y + c.height


def label(d, y, text, fill=MUTED, size=60, wt=600):
    return para(d, (M, y), text, font('sans', size, wt), fill, W - 2 * M)


def kick(d, y, text, fill=MUTED, rule=LINE, rw=4):
    d.line((M, y, W - M, y), fill=rule, width=rw); y += 34
    d.text((M, y), text.upper(), font=font('sans', 58, 700), fill=fill)
    return y + 92


def save(img, name, h):
    img = img.crop((0, 0, W, h)); img.save(os.path.join(E, 'cards', name))
    for vw in (390, 430):
        img.resize((vw, round(h * vw / W)), Image.LANCZOS).save(os.path.join(E, 'views', name.replace('.png', f'_{vw}.png')))


def mon(r):
    m, yr = r['month_as_anthropic_prints_it'].split()
    return f'{SHORT.get(m, m)} {yr}'


def day_label(r):
    d_ = r['exact_day_where_printed']
    if d_[:4].isdigit():
        y_, m_, dd = d_.split('-'); mm = ['Jan.', 'Feb.', 'March', 'April', 'May', 'June', 'July', 'Aug.', 'Sept.', 'Oct.', 'Nov.', 'Dec.'][int(m_) - 1]
        return f'{mm} {int(dd)}, {y_}'
    return mon(r)


steps = [r for r in ST if r['models'] == 'released']
exempt = [r for r in ST if r['models'] != 'released'][0]


# ---------------- CARD 1: the line of time
def card1(scale):
    img = Image.new('RGB', (W, 6000), PAPER); d = ImageDraw.Draw(img)
    y = head(d, 'The model held back for every customer', 1,
             [(f"In {N['months_word']} months Anthropic took {N['steps_word'].lower()} steps to hold back what the model it sells can do in AI research.", False),
              ('Its own research models have no such limits.', True)], None, 108)
    # the flow: one node a step, evenly set, arrows between, the month under each node
    n = len(steps); cw = (W - 2 * M) / n; yl = y + 40
    d.line((M + cw / 2, yl, M + cw * (n - 0.5), yl), fill=INK, width=8)
    for i, r in enumerate(steps):
        cx = M + cw * (i + 0.5)
        d.ellipse((cx - 34, yl - 34, cx + 34, yl + 34), fill=ACC if i == n - 1 else INK)
        if i < n - 1:
            ax = cx + cw / 2; d.polygon([(ax - 30, yl - 30), (ax + 20, yl), (ax - 30, yl + 30)], fill=INK)
        fd = font('sans', 74, 700); t = day_label(r) if i else mon(r)
        d.text((cx - d.textlength(t, font=fd) / 2, yl + 60), t, font=fd, fill=ACCT if i == n - 1 else INK)
        fl = font('sans', 66, 600); yy = yl + 160
        for l in wrap(d, r['label'], fl, cw - 60):
            d.text((cx - d.textlength(l, font=fl) / 2, yy), l, font=fl, fill=INK2); yy += 82
    nl = max(len(wrap(d, r['label'], font('sans', 66, 600), cw - 60)) for r in steps)
    y = yl + 160 + 82 * nl + 40
    # the steps, each with its marked crop
    for i, r in enumerate(steps):
        y = kick(d, y, f"Step {r['step']} · {day_label(r) if i else mon(r)} · {r['label']}", ACCT if i == n - 1 else INK)
        y = crop(img, d, r['crops'].split()[0], y, scale) + 26
    y = kick(d, y + 10, 'Set apart · ' + exempt['label'], ACCT, ACC, 8)
    y = crop(img, d, exempt['crops'].split()[0], y, scale) + 30
    y = label(d, y, 'Each passage: ' + DEC + ', by ' + N['author'] + '. The month of each step as the page prints it; ' +
              f"the day of step 2 from Anthropic's launch page of {day_label(steps[1])}.", MUTED, 58, 400) + 40
    y = foot(d, y, 'Released models: ' + ', '.join(r['label'][0].lower() + r['label'][1:] for r in steps) + '. Internal research models: "do not have these limits".',
             'Steps counted in tables/steps.tsv by a written rule (build/derive.py); months from the first step to the last.')
    return img, y


# ---------------- CARD 2: what you are sold and what it keeps
def card2(scale):
    img = Image.new('RGB', (W, 6000), PAPER); d = ImageDraw.Draw(img)
    y = head(d, 'The model held back for every customer', 2, [('What you can buy,', False), ('and what Anthropic keeps.', True)],
             'Each passage as Anthropic\'s page of Dec. 18, 2026 prints it.', 124)
    y = kick(d, y, 'The model you can buy', INK, INK, 6)
    # the three limits as one row
    n = len(steps); cw = (W - 2 * M) / n
    for i, r in enumerate(steps):
        x = M + cw * i
        d.text((x, y), day_label(r) if i else mon(r), font=font('sans', 66, 700), fill=INK)
        para(d, (x, y + 84), r['label'], font('serif', 76, 600), INK, cw - 50, 1.08)
    nl = max(len(wrap(d, r['label'], font('serif', 76, 600), cw - 50)) for r in steps)
    y += 84 + nl * int(76 * 1.08) + 40
    for name in ('N2_dec18_ceiling', 'N4_dec18_part_of_the_model', 'N8_dec18_more_blocks'):
        y = crop(img, d, name, y, scale) + 22
    y = label(d, y, DEC, MUTED, 58, 400) + 50
    y = kick(d, y, 'The models Anthropic keeps', ACCT, ACC, 8)
    for name in ('N3_dec18_internal_models', 'N6_dec18_keeping_a_capability'):
        y = crop(img, d, name, y, scale) + 22
    y = label(d, y, DEC, MUTED, 58, 400) + 40
    y = foot(d, y, 'Released models: limits "part of the model itself". Internal research models: "do not have these limits".',
             'Sources: ' + DEC + ', by ' + N['author'] + '. Quotations: record/quotes.tsv.')
    return img, y


# ---------------- CARD 3: who it covers
def card3(scale):
    img = Image.new('RGB', (W, 6000), PAPER); d = ImageDraw.Draw(img)
    y = head(d, 'The model held back for every customer', 3, [('"All users by default".', True), ("Anthropic's own count of its customers:", False)], None, 124)
    fb = font('serif', 300, 650)
    d.rectangle((M, y + 40, M + 16, y + 340), fill=ACC)
    d.text((M + 60, y), N['customers'], font=fb, fill=INK)
    xw = M + 120 + d.textlength(N['customers'], font=fb)
    para(d, (xw, y + 40), f"customers, each under $100,000 of revenue a year, and more than {N['customers_100k']} at $100,000 or more, as of Sept. 30, 2026",
         font('sans', 64, 600), INK2, W - M - xw)
    y += 400
    y = crop(img, d, 'K4_dec18_all_users', y, scale) + 14
    y = label(d, y, DEC, MUTED, 58, 400) + 40
    y = crop(img, d, 'P1_prospectus_customers', y, scale) + 14
    y = label(d, y, 'Anthropic PBC, prospectus (Form 424B4), dated Nov. 18, 2026, p. 148, as filed at the SEC', MUTED, 58, 400) + 50
    # the one calm band: the Usage Policy itself separates a block from a violation
    y = kick(d, y, 'The rules customers agree to', MUTED)
    y = para(d, (M, y), f'"{QT_AU}"', font('serif', 70, 600), INK, W - 2 * M, 1.16) + 16
    y = crop(img, d, 'U1_usage_policy_block_sentence', y, scale) + 14
    y = label(d, y, f"Anthropic, {N['block_sentence_doc']}, version {N['block_sentence_first']}; the same sentence in each of the {N['block_sentence_versions']} saved texts since", MUTED, 58, 400) + 30
    y = para(d, (M, y), f"Of {N['versions_not_live']} versions of the Usage Policy and the Terms read, {N['versions_with_services_change']} (the Consumer Terms) reserve a right to "
             f"\"modify, suspend, or discontinue the Services\". None of them, nor the {N['live_pages']} live pages, mentions AI research, pretraining or a research model.",
             font('sans', 64, 400), INK2, W - 2 * M) + 30
    y = foot(d, y, 'The blocks apply to all users by default. The Usage Policy: a block is not by itself a violation.',
             'Sources: ' + DEC + '; prospectus, SEC EDGAR, p. 148; the Usage Policy and Terms, every version saved. Tables: reserved_rights.tsv, terms_in_every_version.tsv.')
    return img, y


QT_AU = next(r for r in csv.DictReader(open(os.path.join(E, 'tables', 'block_sentence.tsv'), encoding='utf-8'), delimiter='\t'))['sentence_word_for_word']
os.makedirs(os.path.join(E, 'cards'), exist_ok=True); os.makedirs(os.path.join(E, 'views'), exist_ok=True)
for fn, name in ((card1, 'card_1_the_line_of_time.png'), (card2, 'card_2_what_you_buy_and_what_it_keeps.png'), (card3, 'card_3_who_it_covers.png')):
    s = 1.37
    while True:
        img, h = fn(s)
        if h <= HMAX or s < 0.9: break
        s -= 0.03
    save(img, name, h)
    print(name, W, h, round(h / W, 3), 'crop scale', round(s, 2))
