"""Draws the three cards from record/numbers.json and tables/; crops are taken from crops/<name>.png when present.
usage: python3 -B -I build/cards.py <entry_dir>"""
import csv, json, os, sys
from datetime import date
from PIL import Image, ImageDraw, ImageFont

E = os.path.abspath(sys.argv[1]); F = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts')
# ONE table of colours and type (LOOK.md section 2)
PAPER, INK, INK2, MUTED, LINE, PANEL, ACC, ACCT = '#faf9f5', '#141413', '#4a4843', '#77736a', '#e1dcd0', '#eeebe2', '#c96442', '#9a3e20'
W, M = 3000, 135
N = json.load(open(os.path.join(E, 'record', 'numbers.json')))
TL = list(csv.DictReader(open(os.path.join(E, 'tables', 'timeline.tsv'), encoding='utf-8'), delimiter='\t'))


def font(kind, size, wt):
    f = ImageFont.truetype(os.path.join(F, 'newsreader.woff2' if kind == 'serif' else 'inter.woff2'), size)
    axes = f.get_variation_axes()
    f.set_variation_by_axes([wt if a['name'] in (b'Weight', 'Weight') else max(a['minimum'], min(a['maximum'], size if size < a['maximum'] else a['maximum'])) for a in axes])
    return f


def wrap(d, text, f, width):
    words, lines, cur = text.split(), [], ''
    for w_ in words:
        t = (cur + ' ' + w_).strip()
        if d.textlength(t, font=f) <= width: cur = t
        else: lines.append(cur); cur = w_
    if cur: lines.append(cur)
    return lines


def para(d, xy, text, f, fill, width, lh=1.3):
    x, y = xy
    for l in wrap(d, text, f, width):
        d.text((x, y), l, font=f, fill=fill); y += int(f.size * lh)
    return y


def head(d, kicker, n, title_parts, sub, y=110):
    fk = font('sans', 54, 600)
    d.text((M, y), kicker.upper(), font=fk, fill=MUTED)
    d.text((W - M - d.textlength(f'{n} / 3', font=fk), y), f'{n} / 3', font=fk, fill=MUTED)
    y += 90; d.line((M, y, W - M, y), fill=LINE, width=4); y += 50
    fh = font('serif', 132, 650)
    # title_parts: list of (text, accent?) drawn word by word with wrapping
    x = M
    for text, acc in title_parts:
        for w_ in text.split():
            tw = d.textlength(w_ + ' ', font=fh)
            if x + tw > W - M: x = M; y += 142
            d.text((x, y), w_, font=fh, fill=ACCT if acc else INK); x += tw
    y += 170
    return para(d, (M, y), sub, font('sans', 70, 400), INK2, W - 2 * M) + 40


def foot(d, y, bold, src):
    d.line((M, y, W - M, y), fill=LINE, width=4); y += 40
    y = para(d, (M, y), bold, font('sans', 66, 700), INK, W - 2 * M)
    return para(d, (M, y + 10), src, font('sans', 60, 400), MUTED, W - 2 * M) + 90


def crop_slot(img, d, names, label, x0, y0, x1, scale_max=1.6):
    """Sets the crops named (stacked, in order) at their own aspect, full width at most scale_max, then the label; returns the y below."""
    y = y0
    for name in names:
        p = os.path.join(E, 'crops', name + '.png')
        if os.path.exists(p):
            c = Image.open(p).convert('RGB'); s = min((x1 - x0) / c.width, scale_max)
            c = c.resize((int(c.width * s), int(c.height * s)), Image.LANCZOS); img.paste(c, (x0, y)); y += c.height + 16
        else:
            d.rectangle((x0, y, x1, y + 250), fill=PANEL)
            para(d, (x0 + 30, y + 30), f'[marked crop {name} of the saved page goes here; see crops/CROPS_WANTED.tsv]', font('sans', 50, 400), MUTED, x1 - x0 - 60); y += 266
    return para(d, (x0, y + 10), label, font('sans', 54, 600), MUTED, x1 - x0)


def save(img, name, h):
    img = img.crop((0, 0, W, h)); img.save(os.path.join(E, 'cards', name))
    for vw in (390, 430):
        img.resize((vw, int(h * vw / W)), Image.LANCZOS).save(os.path.join(E, 'views', name.replace('.png', f'_{vw}.png')))


def x_of(dt, x0, x1, a=date(2023, 1, 1), b=date(2027, 1, 1)):
    return x0 + (x1 - x0) * (dt - a).days / (b - a).days

# ---------------- CARD 1: the line of time with the count
img = Image.new('RGB', (W, 5200), PAPER); d = ImageDraw.Draw(img)
y = head(d, "Anthropic's written rules, version by version", 1,
         [(f"{N['versions']} versions of Anthropic's rules since {N['first_year']}.", False), (f"{N['with_research']} mention AI research.", True)],
         'Every version bars what a customer does with the answers: train a model on them, or build a competing product. On Dec. 18, 2026 a news page announced a block on what you may ask.')
# the big number
fb = font('serif', 360, 650)
d.rectangle((M, y + 40, M + 16, y + 380), fill=ACC)
d.text((M + 60, y), f"{N['with_research']} of {N['versions']}", font=fb, fill=INK)
para(d, (M + 60 + d.textlength(f"{N['with_research']} of {N['versions']}", font=fb) + 60, y + 110),
     f"versions of the Usage Policy ({N['up_versions']}) and the Commercial Terms ({N['ct_versions']}) that mention AI research, pretraining or LLM research",
     font('sans', 68, 600), INK2, 1250)
y += 470
# the line of time
x0, x1 = M + 760, W - M - 40
rows = [('Train a model on the outputs', 'c2', 'c2_changed'), ('Build a competing product', 'c1', 'c1_changed'), ('AI research, pretraining', 'research', None)]
fl = font('sans', 62, 600)
for yr in range(2023, 2027):
    xx = x_of(date(yr, 1, 1), x0, x1); d.line((xx, y, xx, y + 3 * 190 + 30), fill=LINE, width=3)
    d.text((xx + 12, y - 10), str(yr), font=font('sans', 58, 600), fill=MUTED)
y += 90
for i, (lab, key, chg) in enumerate(rows):
    yy = y + i * 190
    para(d, (M, yy - 34), lab, fl, INK if key != 'research' else ACCT, 700)
    d.line((x0, yy, x1, yy), fill=LINE, width=4)
    for m in N['marks']:
        if not m[key]: continue
        xx = x_of(date.fromisoformat(m['date']), x0, x1); r = 30
        if chg and m[chg]: d.ellipse((xx - r, yy - r, xx + r, yy + r), outline=INK, width=10, fill=PAPER)
        else: d.ellipse((xx - r, yy - r, xx + r, yy + r), fill=INK)
# Dec. 18 marked beside the line
xd = x_of(date(2026, 12, 18), x0, x1)
yy = y + 2 * 190
d.line((xd, y - 100, xd, yy + 40), fill=ACC, width=8)
d.polygon([(xd, yy - 40), (xd + 40, yy), (xd, yy + 40), (xd - 40, yy)], fill=ACC)
ye = para(d, (x0 + 20, yy + 60), 'Dec. 18, 2026: a news page, outside both rulebooks: "block work on LLM pretraining" for "all users by default"', font('sans', 62, 600), ACCT, xd - x0 - 120)
y = max(ye, yy + 140) + 50
# legend
fs = font('sans', 62, 400)
d.ellipse((M, y + 8, M + 50, y + 58), fill=INK); d.text((M + 70, y), 'a version holds the clause', font=fs, fill=INK2)
d.ellipse((M + 900, y + 8, M + 950, y + 58), outline=INK, width=9); d.text((M + 970, y), 'the wording changed', font=fs, fill=INK2)
d.text((M + 1700, y), 'nothing: absent from every version', font=fs, fill=INK2)
y += 130
# count panel
counts = [(f"{N['versions']}", f"versions counted ({N['up_versions']} Usage Policy, {N['ct_versions']} Commercial Terms or console Terms; {N['captures_counted_once']} second capture of one version counted once)"),
          (f"{N['with_training']} of {N['versions']}", 'bar training a model on the outputs (in the Terms, inside the competing clause)'),
          (f"{N['with_competing']} of {N['versions']}", 'bar building a competing product (all of them Terms versions)'),
          (f"{N['with_research']} of {N['versions']}", f"mention AI research; the live pages of Dec. 19, 2026: {N['live_with_research']} of 2. The same search finds {N['control_terms_found_dec18']} of its terms in the Dec. 18 page")]
for big, lab in counts:
    d.line((M, y, W - M, y), fill=LINE, width=3); y += 30
    d.text((M, y - 6), big, font=font('serif', 96, 650), fill=ACCT if big.startswith(str(N['with_research']) + ' of') else INK)
    y = max(y + 110, para(d, (M + 520, y + 6), lab, font('sans', 60, 400), INK2, W - 2 * M - 520)) + 20
VS = [v for v in csv.DictReader(open(os.path.join(E, 'tables', 'versions.tsv'), encoding='utf-8'), delimiter='\t') if v['document'] == 'Usage Policy' and v['counted_as'] == 'counted']
nm = {}
for v in VS: nm.setdefault(v['name_the_version_prints'], []).append(v['effective_as_the_page_prints_it'])
if len(nm) > 1:
    y = para(d, (M, y + 10), 'The Usage Policy printed its own name as ' + ' and as '.join(f'"{k}" (versions effective {", ".join(nm[k][:1])} to {nm[k][-1]})' if len(nm[k]) > 1 else f'"{k}" (version effective {nm[k][0]})' for k in nm) + '.', font('sans', 56, 400), MUTED, W - 2 * M) + 20
y = foot(d, y + 20, 'Since 2023 the rules have been about the answers. The new block is about the question.',
         "Sources: Anthropic's Usage Policy and Commercial Terms, each version as saved from Anthropic's legal archive or the Internet Archive; Anthropic, \"Expanding our safeguards on AI research\", Dec. 18, 2026. Counts: tables/clauses.tsv, tables/research_search.tsv.")
save(img, 'card_1_the_line_of_time.png', y)

# ---------------- CARD 2: the words
img = Image.new('RGB', (W, 5200), PAPER); d = ImageDraw.Draw(img)
y = head(d, "Anthropic's written rules, version by version", 2,
         [('The rules were about the answers.', False), ('The block is about the question.', True)],
         'Three passages, three documents. Each in its own words, as saved.')
Q = [('"Acceptable Use Policy", version 1.3, effective July 8, 2023', next(r for r in TL if r['date'] == '2023-07-08')['fact_word_for_word'].split(': ', 1)[1], ['K1b_aup_2023_version_line', 'K1_aup_2023_train'],
      'Anthropic, "Acceptable Use Policy", Version 1.3, effective July 8, 2023. Internet Archive capture of July 11, 2023 (the capture carries the document as page data; rendered from that, scripts off)'),
     ('Usage Policy, effective Sep. 15, 2025', next(r for r in TL if r['date'] == '2025-09-15')['fact_word_for_word'].split('-> ')[1].strip('"'), ['K2_aup_2025_train'],
      'Anthropic, Usage Policy. Internet Archive capture of Sept. 17, 2025; the capture prints its title "Usage Policy \\ Anthropic" and "Effective September 15, 2025"'),
     ('Anthropic, news page, Dec. 18, 2026', next(r for r in TL if 'block work on LLM pretraining' in r['fact_word_for_word'])['fact_word_for_word'].split(': ', 1)[1].strip('"'), ['K3_dec18_block'],
      'Anthropic, "Expanding our safeguards on AI research", news page, Dec. 18, 2026')]
for i, (lab, q, crops, clab) in enumerate(Q):
    d.line((M, y, W - M, y), fill=LINE if i < 2 else ACC, width=4 if i < 2 else 8); y += 40
    d.text((M, y), lab.upper(), font=font('sans', 54, 700), fill=MUTED if i < 2 else ACCT); y += 90
    y = para(d, (M, y), '"' + q + '"', font('serif', 74, 600), INK if i < 2 else ACCT, W - 2 * M, 1.18) + 24
    y = crop_slot(img, d, crops, clab, M, y, W - M) + 50
y = foot(d, y, 'Before: what you do with the outputs. After: what you may work on.',
         'Usage Policy versions as saved from the Internet Archive (July 11, 2023 capture) and Anthropic\'s legal archive; Anthropic, Dec. 18, 2026. Wording: tables/clauses.tsv.')
save(img, 'card_2_the_words.png', y)

# ---------------- CARD 3: who it covers
img = Image.new('RGB', (W, 5200), PAPER); d = ImageDraw.Draw(img)
y = head(d, "Anthropic's written rules, version by version", 3,
         [('"All users by default".', True), ("Anthropic's own count of its customers:", False)],
         'The Dec. 18 page applies the block to all users. Anthropic\'s prospectus counts its customers as of Sept. 30, 2026.')
fb = font('serif', 300, 650)
d.rectangle((M, y + 40, M + 16, y + 350), fill=ACC)
d.text((M + 60, y), N['customers_40m'], font=fb, fill=INK)
para(d, (M + 60 + d.textlength(N['customers_40m'], font=fb) + 60, y + 70),
     f"customers, each under $100,000 of revenue a year, plus more than {N['customers_100k']} at $100,000 or more (prospectus, p. 148)", font('sans', 64, 600), INK2, W - M - (M + 120 + d.textlength(N['customers_40m'], font=fb)))
y += 400
for name, lab, q in (('K4_dec18_all_users', 'Anthropic, news page, Dec. 18, 2026', next(r for r in TL if 'all users by default' in r['fact_word_for_word'])['fact_word_for_word'].split(': ', 1)[1].strip('"')),
                     ('K5_dec18_june', 'Anthropic, news page, Dec. 18, 2026, on June 2026', next(r for r in TL if 'in June, we launched' in r['fact_word_for_word'])['fact_word_for_word'].split(': ', 1)[1].strip('"')),
                     ('P1_prospectus_customers', 'Anthropic PBC, prospectus (Form 424B4), dated Nov. 18, 2026, p. 148', 'approximately 40 million customers, each with less than $100,000 of revenue on a TTM basis')):
    d.line((M, y, W - M, y), fill=LINE, width=4); y += 40
    d.text((M, y), lab.upper(), font=font('sans', 54, 700), fill=MUTED); y += 90
    y = para(d, (M, y), '"' + q + '"', font('serif', 72, 600), INK, W - 2 * M, 1.18) + 24
    y = crop_slot(img, d, [name], lab + ' (marked crop of the saved page)', M, y, W - M, 1.15) + 40
y = foot(d, y, 'The rulebooks say nothing about AI research. The block applies to all users by default.',
         'Anthropic, "Expanding our safeguards on AI research", Dec. 18, 2026; Anthropic PBC, prospectus, SEC EDGAR, pp. 148 (customers) and 150. Lines: tables/timeline.tsv.')
save(img, 'card_3_who_it_covers.png', y)
print('cards drawn')
