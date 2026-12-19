"""Draws the three cards from tables/ and record/numbers.json (no figure typed here: every number is read from a table).
usage: python3 -B -I build/cards.py <entry_dir>
Writes cards/*.png, views/*_390.png and *_430.png, record/layout.tsv (every text drawn, with its card).
Colours and type in ONE table below (LOOK.md, sections 2 and 7). Crops: crops/<name>.png is placed when present
(crops/CROPS_WANTED.tsv lists those the host cuts); a missing crop leaves a labelled slot and is reported."""
import csv, json, os, re, sys, collections
from PIL import Image, ImageDraw, ImageFont

PAPER, INK, SECOND, MUTED, HAIR, PANEL, ACCENT, ACCENT_TEXT = (
    '#faf9f5', '#141413', '#4a4843', '#77736a', '#e1dcd0', '#eeebe2', '#c96442', '#9a3e20')
W, M = 3000, 135
WEIGHTS = {'r': ('inter', 400), 'b': ('inter', 600), 'x': ('inter', 700), 'h': ('newsreader', 650)}
E = sys.argv[1]
# five cards: card 4 cannot hold the name beside the name within 1.25 (it would be about 4,360 px tall); the script checks it again below
TOTAL = 5
P = lambda *p: os.path.join(E, *p)
N = json.load(open(P('record', 'numbers.json'), encoding='utf-8'))
LAYOUT, MISSING = [], []
_f = {}


def rtsv(name):
    with open(P('tables', name), encoding='utf-8') as f:
        return list(csv.DictReader((l for l in f if not l.startswith('#')), delimiter='\t'))


def font(kind, size):
    if (kind, size) not in _f:
        fam, wt = WEIGHTS[kind]
        f = ImageFont.truetype(P('build', 'fonts', fam + '.woff2'), size)
        vals = []
        for a in f.get_variation_axes():
            n = a['name'].decode() if isinstance(a['name'], bytes) else a['name']
            vals.append(wt if n == 'Weight' else max(a['minimum'], min(a['maximum'], 32)))
        f.set_variation_by_axes(vals); _f[(kind, size)] = f
    return _f[(kind, size)]


def wrap(d, s, f, width):
    out, cur = [], ''
    for w in s.split():
        t = (cur + ' ' + w).strip()
        if d.textlength(t, font=f) <= width or not cur: cur = t
        else: out.append(cur); cur = w
    return out + ([cur] if cur else [])


def text(d, card, xy, s, kind, size, fill=INK, anchor='la'):
    d.text(xy, s, font=font(kind, size), fill=fill, anchor=anchor); LAYOUT.append([card, int(xy[0]), int(xy[1]), size, s])


def para(d, card, x, y, s, kind, size, width, fill=INK, lh=1.22):
    for ln in wrap(d, s, font(kind, size), width):
        text(d, card, (x, y), ln, kind, size, fill); y += int(size * lh)
    return y


def head(d, card, n, tot):
    text(d, card, (M, 110), 'THE NAMED SOURCES OF CALIFORNIA\'S AI SAFETY BILL, IN THREE STATES', 'b', 70, MUTED)
    text(d, card, (W - M, 110), f'{n} / {tot}', 'b', 70, MUTED, anchor='ra')
    d.rectangle([M, 210, W - M, 214], fill=HAIR)


def foot(d, card, y, bold, src):
    d.rectangle([M, y, W - M, y + 4], fill=HAIR); y += 40
    y = para(d, card, M, y, bold, 'b', 72, W - 2 * M, INK)
    y = para(d, card, M, y + 10, src, 'r', 70, W - 2 * M, MUTED)
    return y


def place_crop(img, d, card, name, x, y, w, h, label):
    path = P('crops', name + '.png')
    d.rectangle([x, y, x + w, y + h], fill=PANEL)
    if os.path.exists(path):
        c = Image.open(path).convert('RGB'); s = min((w - 40) / c.width, (h - 40) / c.height)
        c = c.resize((int(c.width * s), int(c.height * s)), Image.LANCZOS); img.paste(c, (x + 20, y + 20))
    else:
        MISSING.append(name)
        para(d, card, x + 30, y + 30, f'[crop {name}: wanted from the host, crops/CROPS_WANTED.tsv]', 'r', 70, w - 60, MUTED)
    return para(d, card, x, y + h + 18, label, 'r', 70, w, MUTED) + 30


def big(d, card, y, number, label):
    d.rectangle([M, y + 36, M + 14, y + 290], fill=ACCENT)
    text(d, card, (M + 60, y), number, 'h', 300, INK)
    nw = d.textlength(number, font=font('h', 300))
    para(d, card, M + 60 + nw + 70, y + 70, label, 'b', 84, W - 2 * M - nw - 140, SECOND)
    return y + 350


def save(img, name, hgt):
    img = img.crop((0, 0, W, hgt)); img.save(P('cards', name + '.png'), optimize=True)
    for vw in (390, 430):
        img.resize((vw, int(hgt * vw / W)), Image.LANCZOS).save(P('views', f'{name}_{vw}.png'))
    print(name, W, hgt)


# ================= card 1: the count =================
counts = {r['organisation']: r for r in rtsv('presence_counts.tsv')}
pres = rtsv('presence.tsv')
NAMED = ['Economic Security California Action', 'Encode', 'Secure AI Project']
three = [o for o in N['orgs_three_any_names'] if o not in NAMED]
two = N['orgs_two_any_names']
order = NAMED + three + two


def cell(org, st):
    ks = [(r['kind_of_record'], r['detail'], r['names_the_bill']) for r in pres if r['organisation'] == org and r['state'] == st]
    if not ks: return None, ''
    k = [x[0] for x in ks]
    names_bill = any(x[2] == 'yes' for x in ks)
    if st == 'CA':
        if any('source' in x for x in k): w = 'source'
        elif any('in support' in x for x in k): w = 'support'
        elif any('in opposition' in x for x in k): w = 'opposed'
        elif any('amendments' in x for x in k): w = 'amend asked'
        else: w = 'report'
    elif st == 'IL':
        pos = sorted({x.split(': ', 1)[1] for x in k if x.startswith('witness slip')})
        ab = {'Proponent': 'pro', 'Opponent': 'opp', 'No Position On Merits': 'no pos.'}
        w = (' / '.join(ab.get(p, p) for p in pos)) if pos else 'registered'
    else:
        w = 'report' if any('RAISE' in x for x in k) else 'registered'
    return ('bill' if names_bill else 'reg'), w


img = Image.new('RGB', (W, 4000), PAPER); d = ImageDraw.Draw(img); C = 'card_1'
head(d, C, 1, TOTAL)
y = para(d, C, M, 290, f"California names three groups as the source of its AI safety bill. Two of them stand in the bill's record in all three States.", 'h', 112, W - 2 * M, INK, 1.06)
y = para(d, C, M, y + 30, f"The source line names Economic Security California Action, Encode and Secure AI Project together in {N['ca_source_all_three']} of the {N['ca_analyses']} analyses of SB 53 held.", 'r', 80, W - 2 * M, SECOND)
y = big(d, C, y + 60, str(N['orgs_three_bill']), 'organisations stand in a record that names the bill in California, Illinois and New York')
cols = [M + 1230, M + 1780, M + 2330]
for x, s in zip(cols, ['California', 'Illinois', 'New York']):
    text(d, C, (x, y), s, 'b', 72, MUTED)
y += 110
d.rectangle([M, y - 10, W - M, y - 7], fill=HAIR)
for i, org in enumerate(order):
    if org == three[0] or org == two[0]:
        y += 12
        text(d, C, (M, y), 'Also in all three States' if org == three[0] else 'In two States', 'b', 70, MUTED); y += 88
    nm = org if org != 'economic security project action' else 'Economic Security Project Action'
    fill = ACCENT_TEXT if org in NAMED else INK
    nl = wrap(d, nm, font('b', 70), 1180)
    for j, ln in enumerate(nl): text(d, C, (M, y + j * 76), ln, 'b', 70, fill)
    for x, st in zip(cols, ['CA', 'IL', 'NY']):
        m, w = cell(org, st)
        col = ACCENT if org in NAMED else INK
        if m == 'bill': d.rectangle([x, y + 14, x + 52, y + 66], fill=col)
        elif m == 'reg': d.rectangle([x, y + 14, x + 52, y + 66], outline=col, width=7)
        else: d.rectangle([x, y + 38, x + 52, y + 44], fill=HAIR)
        if w: text(d, C, (x + 75, y + 4), w, 'r', 70, SECOND)
    y += 84 + 76 * (len(nl) - 1)
    d.rectangle([M, y - 8, W - M, y - 5], fill=HAIR)
y += 30
d.rectangle([M, y + 12, M + 52, y + 64], fill=INK); text(d, C, (M + 75, y), 'a record that names the bill', 'r', 70, SECOND)
d.rectangle([M + 1150, y + 12, M + 1202, y + 64], outline=INK, width=7); text(d, C, (M + 1225, y), 'a registration with no bill printed', 'r', 70, SECOND)
y += 105
y = para(d, C, M, y, f"CA: analysis entry or Form 635 report. IL: witness slip or registration. NY: report naming RAISE or registration. By the rule: {N['orgs_three_any']} in three States, {N['orgs_two_any']} in two, {N['orgs_one_any']} in one.", 'r', 70, W - 2 * M, SECOND)
y = foot(d, C, y + 40, 'Presence in a record, as printed. No record read prints who wrote any text.',
         'Sources: California analyses of SB 53 and Cal-Access Form 635; Illinois SB 315 witness slips and lobbyist register; New York lobbying reports and registrations.')
save(img, 'card_1_the_count', y + 60)

# ================= card 2: the people =================
people = rtsv('people.tsv'); base = {r['employer']: r for r in rtsv('people_base_rate.tsv')}
img = Image.new('RGB', (W, 4800), PAPER); d = ImageDraw.Draw(img); C = 'card_2'
head(d, C, 2, TOTAL)
by = collections.OrderedDict()
for r in sorted(people, key=lambda r: (-N['people_by_employer'][r['employer']], r['employer'], r['person'])): by.setdefault(r['employer'], []).append(r)
nine = sum(v for k, v in N['people_by_employer'].items() if k in NAMED)
y = para(d, C, M, 290, f"{N['people_both']} people are printed on both the Illinois and the New York lobbying registers for the same employer. {nine} of them work for two of the groups California names as its bill's source.", 'h', 116, W - 2 * M, INK, 1.06)
y = big(d, C, y + 60, str(N['people_both']), 'people, same name and same employer, on both registers (in-house lobbyists, 2025-26)')
for emp, rows in by.items():
    fill = ACCENT_TEXT if emp in NAMED else INK
    text(d, C, (M, y), f"{emp}: {len(rows)} on both registers, of {base[emp]['in_house_names_IL']} in-house names in Illinois", 'b', 78, fill); y += 110
    for r in rows:
        il = re.search(r'lobbyist_id (\d+)', r['il_register_row']).group(1)
        ny = re.search(r'contract from ([\d-]+)', r['ny_register_row']).group(1)
        col = ACCENT if emp in NAMED else INK
        d.rectangle([M, y + 24, M + 30, y + 54], fill=col)
        text(d, C, (M + 60, y), r['person'], 'b', 74, INK)
        text(d, C, (M + 860, y + 2), f"IL lobbyist {il}  ·  NY in-house, contract from {ny}", 'r', 70, SECOND)
        y += 96
        if r['dated_acts_printed']:
            acts = [a.split(' (')[0] for a in r['dated_acts_printed'].split(' | ')]
            acts = [re.sub(r'witness slip SB 315, ([^,]+), \w+', r'\1', a).replace('No Position On Merits', 'no position') for a in acts]
            y = para(d, C, M + 860, y, 'Signed SB 315 slips: ' + '; '.join(acts), 'r', 70, W - 2 * M - 860, ACCENT_TEXT if emp in NAMED else SECOND)
            y += 6
    y += 20; d.rectangle([M, y, W - M, y + 3], fill=HAIR); y += 45
ind = [e for e in ('TechNet', 'OpenAI', 'Chamber of Progress') if e in base]
y = para(d, C, M, y, 'The industry side, the same two registers: ' + '; '.join(f"{e} {base[e]['on_both']} on both" for e in ind) + '.', 'b', 78, W - 2 * M, INK)
y = foot(d, C, y + 40, 'Names beside names, as the registers print them.',
         'Sources: Illinois Secretary of State lobbyist register (2025, 2026); New York State Commission on Ethics and Lobbying in Government, registrations 2025-2026; Illinois General Assembly, SB 315 witness slips.')
save(img, 'card_2_the_people', y + 60)

def crop_box(img, d, card, name, x, y, w, label, keep_w=None):
    """Places crops/<name>.png scaled to width w (a blank right margin past keep_w trimmed, letters untouched); returns y below its label."""
    path = P('crops', name + '.png')
    if not os.path.exists(path):
        MISSING.append(name); return place_crop(img, d, card, name, x, y, w, 400, label)
    c = Image.open(path).convert('RGB')
    if keep_w: c = c.crop((0, 0, keep_w, c.height))
    s = (w - 12) / c.width; c = c.resize((int(c.width * s), int(c.height * s)), Image.LANCZOS)
    d.rectangle([x, y, x + w, y + c.height + 12], fill=HAIR); img.paste(c, (x + 6, y + 6))
    return para(d, card, x, y + c.height + 12 + 24, label, 'r', 64, w, MUTED) + 30



# ================= card 3: the funders (round 4: the fund's rows only, as bars and as crops; one calm line for the third group) =================
F = rtsv('funders.tsv')
agg = collections.OrderedDict()
def tc(s): return s.title().replace("'S", "'s") if s.isupper() else s
for r in F:
    fu = tc(r['funder_as_printed'].split(' (')[0])
    lab = 'recommended' if r['label_as_printed'].startswith('recommended') else 'grant paid'
    rn = 'March On Foundation' if re.match(r'march on foundation', r['recipient_as_printed'], re.I) else tc(r['recipient_as_printed'])
    k = (r['group'], fu, lab, rn)
    a = agg.setdefault(k, {'sum': 0, 'years': set(), 'rec': set()})
    a['sum'] += int(r['amount_usd']); a['years'].add(r['year']); a['rec'].add(tc(r['recipient_as_printed']))
TOT = TOTAL
NB = rtsv('name_beside_name.tsv')
img = Image.new('RGB', (W, 5200), PAPER); d = ImageDraw.Draw(img); C = 'card_3'
head(d, C, 3, TOT)
sff25 = N['sff_named_sum_2025_sap_encode']; b25 = N['sff_base']['2025']
funder_name = re.search(r'\(recommender as printed: ([^)]+)\)', [r for r in F if r['funder_as_printed'].startswith('Survival')][0]['funder_as_printed']).group(1)
y = para(d, C, M, 270, f"One fund's page recommends ${sff25:,} for Encode and Secure AI Project in 2025. The page names its funder: {funder_name}.", 'h', 98, W - 2 * M, INK, 1.06)
y += 30
d.rectangle([M, y + 30, M + 14, y + 230], fill=ACCENT)
text(d, C, (M + 60, y), f"${sff25:,}", 'h', 220, INK)
nw = d.textlength(f"${sff25:,}", font=font('h', 220))
lb = para(d, C, M + 60 + nw + 70, y + 50, f"Survival and Flourishing Fund, 2025: recommended (of {b25[0]} recommendations, ${b25[1]:,})", 'b', 74, W - 2 * M - nw - 140, SECOND)
y = max(y + 250, lb + 40)  # round 4: the group head never runs into the big number's label
# round 4: card 3 draws the Survival and Flourishing Fund's rows ONLY (no other funder of Encode or Secure AI Project is named on it)
FUND = [r for r in F if r['funder_as_printed'].startswith('Survival') and r['group'] in ('Secure AI Project', 'Encode')]
REV = rtsv('lake_irs_990ez_secure_ai_project.tsv')[0]
mx = max(int(r['amount_usd']) for r in FUND)
BX, BW = M + 1400, W - 2 * M - 1400 - 500
DRAWN = []
for g in ('Secure AI Project', 'Encode'):
    rows = sorted([r for r in FUND if r['group'] == g], key=lambda r: (-int(r['year']), -int(r['amount_usd'])))
    text(d, C, (M, y), f"{g}: the fund's {len(rows)} row{'s' if len(rows) != 1 else ''}", 'b', 70, ACCENT_TEXT); y += 96
    for r in rows:
        rn = 'March On Foundation' if re.match(r'march on foundation', r['recipient_as_printed'], re.I) else r['recipient_as_printed']
        amt = int(r['amount_usd'])
        text(d, C, (M + 40, y), f"{r['year']}, to {rn}", 'b', 60, INK)
        text(d, C, (M + 40, y + 70), r['purpose_as_printed'], 'r', 56, MUTED)
        d.rectangle([BX, y + 34, BX + BW, y + 90], fill=HAIR)
        d.rectangle([BX, y + 34, BX + max(6, int(BW * amt / mx)), y + 90], fill=ACCENT)
        text(d, C, (BX + BW + 30, y), f"${amt:,}", 'b', 60, INK)
        text(d, C, (BX + BW + 30, y + 70), 'recommended', 'r', 56, MUTED)
        DRAWN.append({'group': g, 'year': r['year'], 'recipient_as_printed': r['recipient_as_printed'], 'amount_usd': amt, 'funder_as_printed': r['funder_as_printed']})
        y += 144
        if g == 'Secure AI Project' and REV['name_as_printed'] == 'Secure AI Project':
            text(d, C, (M + 40, y - 4), f"Its return for {REV['tax_year']} prints revenue of ${int(REV['total_revenue_usd']):,}.", 'r', 56, MUTED); y += 80
        d.rectangle([M + 40, y - 14, W - M, y - 12], fill=HAIR)
    y += 14
json.dump(DRAWN, open(P('record', 'card3_rows.json'), 'w'), indent=1)
y = crop_box(img, d, C, 'w4_sff2025_funder_line', M, y, 2300,
             "The fund's sentence above its table (SFF-2025 S-Process Recommendations, read Dec. 19, 2026).")
cw = 660
CROPLAB = "the row's six cells in the page's order (Source, Organization, Track Rec., Total Funding Rec., Receiving Charity, Purpose), one to a line: the page's style sheets are not saved"
y0 = y
y1 = crop_box(img, d, C, 'w2_sff2025_encode', M, y, cw, 'Encode AI Corporation', keep_w=640)
y2 = crop_box(img, d, C, 'w3_sff2025_secureai', M + cw + 40, y, cw, 'Secure AI Project, Inc.', keep_w=640)
RX = M + 2 * cw + 110; RW = W - M - RX
yr_ = para(d, C, RX, y0, "The fund's two rows of 2025: " + CROPLAB + '. A recommendation is the page\'s label; payment is not printed.', 'r', 56, RW, MUTED) + 40
esp = sorted([(a['sum'], fu, sorted(a['years'])) for (g, fu, lab, rn), a in agg.items() if g.startswith('Economic')], reverse=True)
d.rectangle([RX, yr_, RX + RW, yr_ + 3], fill=HAIR); yr_ += 30
yr_ = para(d, C, RX, yr_, f"The third group California names, Economic Security California Action: its parent's printed funders are of another kind ({esp[0][1]}, {esp[1][1]} and {len(esp) - 2} others; grants paid).", 'r', 60, RW, SECOND) + 10
y = max(y1, y2, yr_)
d.rectangle([M, y, W - M, y + 4], fill=HAIR); y += 36
y = para(d, C, M, y, "Encode's other printed funders are in tables/funders.tsv.", 'r', 62, W - 2 * M, MUTED)
y = para(d, C, M, y + 10, f"Sums beside names, each with its source's own label. Sources: SFF 2024 and 2025 pages; IRS filings, tax years 2020-2024; Secure AI Project's Form 990-EZ for {REV['tax_year']} (IRS e-file data, object {REV['efile_object_id']}).", 'r', 62, W - 2 * M, MUTED)
save(img, 'card_3_the_funders', y + 60)

# ================= card 4: in their own words, and a name beside a name =================
own = {r['sentence_word_for_word']: r for r in rtsv('own_words.tsv')}
q1 = 'Thanks in part to our work and the work of many others, they are now required to publish such protocols and to follow them if they operate in California, Illinois, or New York.'
b1 = 'She previously served as the Legislative Director for New York State Senator Andrew Gounardes'
b2 = 'passing the RAISE Act with former Assemblymember Alex Bores in 2025'
q2 = 'We do not accept corporate funding or funds from foreign governments.'
q3 = 'Encode has a strict policy against accepting funding from corporations, foreign governments, or executives at frontier AI companies.'
for s in (q1, b1, b2, q2, q3) + tuple(r['sentence_word_for_word'] for r in NB): assert own[s]['found_by_script'] == 'found', s


def card4(with_nbn, n, tot):
    img = Image.new('RGB', (W, 5600), PAPER); d = ImageDraw.Draw(img); C = 'card_4'
    head(d, C, n, tot)
    y = para(d, C, M, 280, 'In their own words: both groups say they take no corporate funding.', 'h', 104, W - 2 * M, INK, 1.06) + 30
    for who, s, fs in [('Secure AI Project\'s own page says:', q2, 78), ('Encode\'s own page says:', q3, 78), ('The Secure AI Project\'s own page says:', q1, 78)]:
        d.rectangle([M, y + 8, M + 14, y + 80], fill=ACCENT)
        text(d, C, (M + 50, y), who, 'b', 64, MUTED)
        y = para(d, C, M + 50, y + 84, '"' + s + '"', 'h', fs, W - 2 * M - 50, INK, 1.12) + 26
    d.rectangle([M, y + 8, M + 14, y + 80], fill=ACCENT)
    text(d, C, (M + 50, y), 'Its own team page says:', 'b', 64, MUTED)
    y = para(d, C, M + 50, y + 84, '"' + b1[len('She previously served as '):] + '" ... "' + b2 + '"', 'h', 78, W - 2 * M - 50, ACCENT_TEXT, 1.12) + 20
    y = crop_box(img, d, C, 'w1_white_bio', M, y, W - 2 * M,
                 'Secure AI Project, its own team page for Becky White, read Dec. 19, 2026. The group\'s own page, not an official record.')
    if with_nbn:
        y = nbn_block(img, d, C, y)
    y = foot(d, C, y, 'Their words, as their pages print them. A page is its owner\'s own account, not an official record.',
             'Sources: secureaiproject.org (About; team page); encodeai.org (Who we are)' + ('; survivalandflourishing.fund/2025/recommendations; anthropic.com/news, May 28, 2021.' if with_nbn else '; all read Dec. 19, 2026.'))
    return img, y


def nbn_block(img, d, C, y):
    d.rectangle([M, y, W - M, y + 4], fill=HAIR); y += 40
    text(d, C, (M, y), 'A NAME BESIDE A NAME', 'b', 70, MUTED); y += 110
    s, a = NB[0], NB[1]
    y = crop_box(img, d, C, 'w4_sff2025_funder_line', M, y, W - 2 * M, f"{s['body']}, {s['document']}, saved {s['saved_utc'][:10]}.")
    y = crop_box(img, d, C, 'w5b_anthropic_series_a_two_sentences', M, y, W - 2 * M, f"{a['body']}, news page \"{a['document']}\", printed {a['printed_on_the_page']}, saved {a['saved_utc'][:10]}.")
    return y


n_lay0 = len(LAYOUT)
img4, y4 = card4(True, 4, TOTAL)
if y4 + 60 <= int(1.25 * W):
    raise SystemExit('card 4 now holds the name beside the name: set TOTAL = 4')
else:
    print('card 4 with the name beside the name would be', y4 + 60, 'tall: a fifth card holds it')
    N_CARDS = 5
    del LAYOUT[n_lay0:]  # the trial render's texts are not on any card
    img4, y4 = card4(False, 4, TOTAL); save(img4, 'card_4_in_their_own_words', y4 + 60)
    img = Image.new('RGB', (W, 4000), PAPER); d = ImageDraw.Draw(img); C = 'card_5'
    head(d, C, 5, TOTAL)
    y = para(d, C, M, 280, f"Two pages print the same name: the fund's page of 2025 and Anthropic's page of {NB[1]['printed_on_the_page']}.", 'h', 104, W - 2 * M, INK, 1.06) + 30
    y = nbn_block(img, d, C, y)
    y = foot(d, C, y, 'Names beside names, as the two pages print them. Nothing else joins them here.',
             'Sources: survivalandflourishing.fund/2025/recommendations, read Dec. 19, 2026; anthropic.com/news, printed May 28, 2021, saved 2026-11-30.')
    save(img, 'card_5_a_name_beside_a_name', y + 60)
json.dump({'cards': N_CARDS}, open(P('record', 'card_count.json'), 'w'))

with open(P('record', 'layout.tsv'), 'w', encoding='utf-8') as f:
    f.write('card\tx\ty\tsize\ttext\n')
    for r in LAYOUT: f.write('\t'.join(map(str, r)) + '\n')
json.dump({'missing_crops': sorted(set(MISSING))}, open(P('record', 'crops_status.json'), 'w'))
print('missing crops:', sorted(set(MISSING)))
