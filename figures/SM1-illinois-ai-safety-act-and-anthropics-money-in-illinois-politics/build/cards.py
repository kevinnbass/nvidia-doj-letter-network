"""Draws the four cards from the entry's tables, record/numbers.json, pages/ and crops/.
usage: python3 -B -I build/cards.py <entry_dir> [<folder of the third-party pages>]
Writes cards/*.png, views/*_390.png and *_430.png, crops/b_risk_report_p170.png (+ .json), crops/c_receipt_rows.png (+ .json),
record/layout.tsv (every text drawn, with its card). Colours and type in ONE table below (LOOK.md, section 2 and 7).
Needs Pillow and poppler (pdftoppm, pdftotext)."""
import csv, json, os, re, subprocess, sys, tempfile
from PIL import Image, ImageDraw, ImageFont

PAPER, INK, SECOND, MUTED, HAIR, PANEL, ACCENT, ACCENT_TEXT, SLATE = (
    '#faf9f5', '#141413', '#4a4843', '#77736a', '#e1dcd0', '#eeebe2', '#c96442', '#9a3e20', '#3b4a5e')
HIGHLIGHT = (244, 208, 188)
W, M = 3000, 135
WEIGHTS = {'r': ('inter', 400), 'b': ('inter', 600), 'x': ('inter', 700), 'h': ('newsreader', 650)}
E = sys.argv[1]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import third_party as TP
OUTSIDE = TP.find_outside(E, sys.argv[2] if len(sys.argv) > 2 else None)
P = lambda *p: os.path.join(E, *p)
N = json.load(open(P('record', 'numbers.json')))
LAYOUT = []
_f = {}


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


def flow(d, card, x, y, parts, size, width, lh=1.18):
    """parts: (text, colour, kind); words flow left to right, separated by ' · '"""
    cx = x; sep = ' · '
    for k, (t, col, kind) in enumerate(parts):
        piece = t + (sep if k < len(parts) - 1 else '')
        for w in piece.split(' '):
            if not w: continue
            ww = d.textlength(w + ' ', font=font(kind, size))
            if cx + d.textlength(w, font=font(kind, size)) > x + width and cx > x: cx = x; y += int(size * lh)
            text(d, card, (cx, y), w, kind, size, col if w != '·' else MUTED); cx += ww
    return y + int(size * lh)


def head(d, card, n, kick, lines, accent_words=()):
    text(d, card, (M, 105), kick, 'b', 70, MUTED); text(d, card, (W - M, 105), f'{n} / 5', 'b', 70, MUTED, 'ra')
    d.rectangle([M, 205, W - M, 209], fill=HAIR)
    y = 260
    for i, s in enumerate(lines):
        y = para(d, card, M, y, s, 'h', 128 if i == 0 else 104, W - 2 * M, INK if i == 0 else ACCENT_TEXT, 1.08) + 24
    return y


def foot(d, card, y, lines, H, lh=1.25):
    d.rectangle([M, y, W - M, y + 3], fill=HAIR); y += 40
    for i, s in enumerate(lines):
        y = para(d, card, M, y, s, 'b' if i == 0 else 'r', 70, W - 2 * M, INK if i == 0 else MUTED, lh) + 12
    return y


money = lambda a: f'${float(a):,.0f}'
DATE = lambda s: ['Jan.', 'Feb.', 'March', 'April', 'May', 'June', 'July', 'Aug.', 'Sept.', 'Oct.', 'Nov.', 'Dec.'][int(s[5:7]) - 1] + ' ' + str(int(s[8:10]))
SOURCE = ('Illinois State Board of Elections, bulk file Receipts.txt, file of Dec. 18, 2026. A gift\'s date is the date the committee reports it received it. '
          'Rows printed twice (on an A-1 report and again on the quarterly report) are counted once.')


def save(img, name, H):
    img = img.crop((0, 0, W, H)); img.save(P('cards', name))
    for w in (390, 430):
        img.resize((w, int(H * w / W)), Image.LANCZOS).save(P('views', name.replace('.png', f'_{w}.png')))


def new(H):
    img = Image.new('RGB', (W, 4200), PAPER); return img, ImageDraw.Draw(img)


def card1():
    c = 'card_1'; img, d = new(3000)
    y = head(d, c, 1, "ILLINOIS' AI SAFETY ACT AND THE MONEY",
             [f"Anthropic and its people gave at least {money(N['total'])} to Illinois political committees in 2026.",
              f"{money(N['after_dollars'])} of it is dated after the Governor signed the state's AI safety act."])
    months = [m for m in N['months'] if '2026-02' <= m['month'] <= '2026-12']
    x0, x1 = M + 40, W - M; top, base = y + 250, y + 980
    mx = max(float(m['dollars']) for m in months); span = (x1 - x0) / len(months)
    # legend
    d.rectangle([M, y + 20, M + 50, y + 70], fill=ACCENT); text(d, c, (M + 70, y + 12), 'Anthropic PBC', 'b', 70, INK)
    lx = M + 70 + d.textlength('Anthropic PBC', font=font('b', 70)) + 90
    d.rectangle([lx, y + 20, lx + 50, y + 70], fill=SLATE); text(d, c, (lx + 70, y + 12), f"{['no', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve'][N['people']]} people who list Anthropic as their employer", 'b', 70, INK)
    for i, m in enumerate(months):
        cx = x0 + span * (i + .5); bw = span * .62
        a, b = float(m['company_dollars']), float(m['people_dollars'])
        hb = (base - top) * b / mx; ha = (base - top) * a / mx
        if b: d.rectangle([cx - bw / 2, base - hb, cx + bw / 2, base], fill=SLATE)
        if a: d.rectangle([cx - bw / 2, base - hb - ha, cx + bw / 2, base - hb], fill=ACCENT)
        lab = money(a + b) if a + b else 'none'
        lab = lab.replace(',000', 'K') if a + b < 1000000 and lab.endswith(',000') else lab
        text(d, c, (cx, base - hb - ha - 18), lab if a + b < 100000 else lab, 'b', 70 if a + b < 100000 else 76, INK, 'md')
        text(d, c, (cx, base + 22), DATE(m['month'] + '-01').split()[0], 'r', 70, SECOND, 'ma')
    d.rectangle([x0, base, x1, base + 3], fill=INK)
    # the act's dates on the same axis (day of the month places the mark)
    import calendar
    def xday(s):
        mi = int(s[5:7]) - 2; dd = int(s[8:10]); return x0 + span * (mi + (dd - .5) / calendar.monthrange(2026, int(s[5:7]))[1])
    act = N['act']
    an = [s for s in N['slips'] if s['organisation'] == 'Anthropic' and s['position'] == 'Proponent']
    marks = [('2026-05-11', 'May 11: the AI text is filed'), (min(s['scheduled'][:10] for s in an), 'May 13: Anthropic files in favour'),
             ('2026-05-21', 'May 21: Senate passes it'), ('2026-05-27', 'May 27: House passes it'),
             ('2026-07-06', 'July 6: Governor approves it'), ('2026-11-03', 'Nov. 3: general election')]
    ty = base + 120
    prev = -999; lvl = 0
    for k, (s, lab) in enumerate(marks):
        x = xday(s); lvl = lvl + 1 if x - prev < 70 else 0; prev = x
        cy = ty + 30 + lvl * 86; col = ACCENT if k == 1 else INK
        d.rectangle([x - 2, top - 20, x + 2, base], fill=MUTED if k != 1 else ACCENT)
        d.rectangle([x - 2, base, x + 2, cy], fill=HAIR)
        d.ellipse([x - 34, cy - 34, x + 34, cy + 34], fill=col)
        text(d, c, (x, cy), str(k + 1), 'x', 52, PAPER, 'mm')
    ky = ty + 30 + 3 * 86 + 70
    for k, (s, lab) in enumerate(marks):
        kx = M + (k % 2) * ((W - 2 * M) / 2); kyy = ky + (k // 2) * 86
        col = ACCENT if k == 1 else INK
        d.ellipse([kx, kyy + 8, kx + 60, kyy + 68], fill=col); text(d, c, (kx + 30, kyy + 38), str(k + 1), 'x', 46, PAPER, 'mm')
        text(d, c, (kx + 85, kyy), lab, 'b', 70, ACCENT_TEXT if k == 1 else INK)
    ty = ky + 3 * 86 - 400 + 30
    y = ty + 400
    rows = [f"Anthropic PBC: {N['company_gifts']} gifts, {money(N['company_dollars'])}, the first dated {DATE(N['company_first_date'])}",
            f"{N['people']} people who list Anthropic as their employer: {N['people_gifts']} gifts, {money(N['people_dollars'])}; {N['people_gifts_not_IL']} of the {N['people_gifts']} print a state other than Illinois",
            f"{N['committees']} committees received them. Before the AI text was filed (May 11): {money(N['before_dollars'])}."]
    for s in rows:
        y = para(d, c, M, y, s, 'b', 70, W - 2 * M, INK, 1.18) + 6
    y = foot(d, c, y + 10, ['A floor: the sums the state prints where it printed the word Anthropic, by received date.',
                            SOURCE + f" The split is by the contributor's name (the state labels the company's gifts Individual Contribution too). One {money(N['possible_extra_dollars'])} gift from Anthropic PBC on Oct. 19 is printed on two A-1 reports and counted once; counted twice the total is {money(N['total_both'])}."], 3000)
    save(img, 'card_1_the_count_by_month.png', max(3000, y + 60))


LIMITS_LINE = ('The Board\'s limits (Effective 1/1/25): "$7,300 from an individual", "$14,600 from a corporation" to a candidate committee; its 2026 general-election list prints '
               '"Limits Off for Race" for Don Harmon and Emanuel "Chris" Welch and "IE Committee Disclosure" for Kwame Raoul.')


def card2():
    c = 'card_2'; img, d = new(3600)
    t5 = N['top_dollars']
    y = head(d, c, 2, "ILLINOIS' AI SAFETY ACT AND THE MONEY",
             ["The largest sums went to the Senate President, the Speaker, the bill's House sponsor and the Attorney General.",
              f"{["", "One", "Two", "Three", "Four", "Five", "Six", "Seven"][N["top_count"]]} committees received {money(t5)} of the {money(N['total'])}."])
    OFF = {r['committee_id']: r['office_on_card'] for r in csv.DictReader(open(P('tables', 'offices.tsv'), encoding='utf-8').readlines()[1:], delimiter='\t', quoting=csv.QUOTE_NONE)}
    mx = max(float(r['dollars']) for r in N['top'] + [dict(dollars=N['rest_dollars'])])
    LD = lambda md: DATE('%04d-%02d-%02d' % (int(md.split('/')[2]), int(md.split('/')[0]), int(md.split('/')[1]))) + ', ' + md.split('/')[2]
    R_ = {}
    for r in N['roles']: R_.setdefault((r['committee_id'], re.sub(r'\s+(by\s+)?(Rep\.|Sen\.) .*$', '', r['role_as_printed'])), r['date'])
    g = lambda cid, a: R_[(cid, a)]
    role = {'16283': [f"Filed the bill, {LD(g('16283', 'Filed with Secretary'))} (then a one-line change to a loan law)"],
            '19328': [f"Chief House Sponsor, {LD(g('19328', 'Chief House Sponsor'))}; Alternate Chief Co-Sponsor, {LD(g('19328', 'Added Alternate Chief Co-Sponsor')).rsplit(', ', 1)[0]}"],
            '34241': [f"Alternate Chief Sponsor from {LD(g('34241', 'Alternate Chief Sponsor Changed to'))}"],
            '34008': [f"Alternate Chief Co-Sponsor, {LD(g('34008', 'Added Alternate Chief Co-Sponsor'))}"]}
    ag = [s for s in N['slips'] if 'Attorney General' in s['organisation']]
    bw = W - 2 * M - 760
    for r in N['top']:
        cand = r['candidates'].split(' | ')[-1]; nm = cand.split(', ', 1)[0]; off = OFF[r['committee_id']]
        y += 4
        text(d, c, (M, y), nm, 'x', 84, INK); text(d, c, (M + d.textlength(nm, font=font('x', 84)) + 30, y + 12), off, 'r', 70, MUTED)
        y += 86
        rl = '; '.join(role.get(r['committee_id'], ['no role printed']))
        if r['committee_id'] in [x['committee_id'] for x in N['roles'] if x['role_as_printed'] == 'no role printed'] and ag:
            fd = lambda x: DATE(x) + ', ' + x[:4]
            rl = (f"His office filed in favour ({fd(ag[0]['scheduled'][:10])}). The act, Section 25(b): its civil penalty is "
                  f"\"recovered in a civil action brought exclusively by the Attorney General\". Gifts dated {DATE(r['first_date'])} to {fd(r['last_date'])}.")
        y = para(d, c, M, y, rl, 'r', 70, W - 2 * M, SECOND, 1.15) + 4
        L = bw * float(r['dollars']) / mx
        d.rectangle([M, y, M + bw, y + 70], fill=HAIR); d.rectangle([M, y, M + L, y + 70], fill=ACCENT)
        text(d, c, (M + bw + 30, y - 6), f"{money(r['dollars'])}", 'x', 80, INK)
        text(d, c, (W - M, y + 2), f"{r['gifts']} gift" + ('s' if int(r['gifts']) != 1 else ''), 'r', 70, MUTED, 'ra')
        if int(r['possible_duplicate_rows']):
            text(d, c, (M, y + 84), f"{money(r['dollars_both_prints'])} if a {money(N['possible_extra_dollars'])} gift printed on two A-1 reports is counted twice", 'r', 70, MUTED)
        y += 76 + (100 if int(r['possible_duplicate_rows']) else 0)
    text(d, c, (M, y), f"The other {N['rest_committees']} committees", 'x', 84, INK); y += 115
    L = bw * N['rest_dollars'] / mx
    d.rectangle([M, y, M + bw, y + 70], fill=HAIR); d.rectangle([M, y, M + L, y + 70], fill=SLATE)
    text(d, c, (M + bw + 30, y - 6), money(N['rest_dollars']), 'x', 80, INK); text(d, c, (W - M, y + 2), f"{N['rest_gifts']} gifts", 'r', 70, MUTED, 'ra')
    y += 104
    d.rectangle([M, y, W - M, y + 3], fill=HAIR); y += 30
    y = para(d, c, M, y, f"Sen. Mary Edly-Allen, who filed the AI text on May 11 (Senate Floor Amendment 1): {money(N['senator_dollars'])} from these givers in her two committees.", 'b', 74, W - 2 * M, INK) + 14
    oc = {(r['company'], r['giver'][:5]): r for r in N['other_companies']}
    base = ', '.join(f"{k} {money(oc[(k, 'the c')]['dollars_statewide'])}" for k in ('Meta', 'Google', 'Amazon', 'Anthropic', 'OpenAI'))
    ppl = ', '.join(f"{k} {money(oc[(k, 'peopl')]['dollars_statewide'])}" for k in ('Anthropic', 'Google', 'Microsoft', 'Amazon', 'OpenAI'))
    y = foot(d, c, y + 4, ['Under their own names, same file, 2025 on, raw rows: ' + base + '.',
                            'People who list the company as their employer, same file, same dates, raw rows: ' + ppl + '.',
                            LIMITS_LINE + ' Source: Illinois State Board of Elections (Receipts.txt of Dec. 18, 2026; limits pages; Candidates file); Senate President and Speaker: the House transcript of May 27, 2026; roles: the SB 315 status page.'], 3600, 1.16)
    save(img, 'card_2_who_received_it.png', max(3000, y + 60))


CA_SPONSORS = {'Secure AI Project'}            # exact name in California's analysis (claims.tsv C21)
CA_CLOSE = {'Encode AI': 'Encode'}             # California prints "Encode"; kept apart: no page shows the two names are one body


def card3():
    c = 'card_3'; img, d = new(3750)
    S = N['slips']; pro = [s for s in S if s['position'] == 'Proponent']; opp = [s for s in S if s['position'] == 'Opponent']
    an = [s for s in pro if s['organisation'] == 'Anthropic']
    y = head(d, c, 3, 'SB 315: WHO FILED FOR IT AND WHO FILED AGAINST',
             [f"At the hearings on SB 315, {len(pro)} witness slips were filed in favour and {len(opp)} against.",
              f"Anthropic filed {len(an)} of those in favour; OpenAI filed 1."
              if sum(1 for s in pro if s['organisation'] == 'OpenAI') == 1 else f"Anthropic filed {len(an)} of those in favour."])
    G = ['AI developers', 'organisations of the AI-safety field', 'state offices', 'technology trade associations', 'business chambers', 'others']
    cnt = lambda L, g: sum(1 for s in L if s['group'] == g)
    mx = max(max(cnt(pro, g), cnt(opp, g)) for g in G)
    lw = 1500; bw = (W - 2 * M - lw - 300) / 2
    text(d, c, (M + lw, y), 'in favour', 'b', 70, MUTED); text(d, c, (M + lw + bw + 150, y), 'against', 'b', 70, MUTED); y += 100
    for g in G:
        text(d, c, (M, y), g[0].upper() + g[1:], 'b', 70, INK)
        for k, L in enumerate((pro, opp)):
            x = M + lw + k * (bw + 150); n = cnt(L, g)
            d.rectangle([x, y + 8, x + bw, y + 68], fill=HAIR)
            if n: d.rectangle([x, y + 8, x + bw * n / mx, y + 68], fill=INK)
            na = sum(1 for s in L if s['group'] == g and s['organisation'] == 'Anthropic')
            if na: d.rectangle([x, y + 8, x + bw * na / mx, y + 68], fill=ACCENT)
            text(d, c, (x + bw * n / mx + 18, y), str(n), 'x', 70, INK)
        y += 90
    y += 10; d.rectangle([M, y, W - M, y + 3], fill=HAIR); y += 40
    colw = (W - 2 * M - 80) / 2; ys = [y, y]
    for k, (L, title) in enumerate(((pro, 'In favour, every organisation'), (opp, 'Against, every organisation'))):
        x = M + k * (colw + 80); yy = ys[k]
        text(d, c, (x, yy), title, 'x', 74, INK); yy += 100
        for g in G:
            orgs = []
            for s in L:
                if s['group'] == g and s['organisation'] not in orgs: orgs.append(s['organisation'])
            if not orgs: continue
            yy = para(d, c, x, yy, g.upper(), 'b', 70, colw, MUTED, 1.15) + 4
            parts = []
            for o in orgs:
                n = sum(1 for s in L if s['organisation'] == o)
                lab = o + (f' ({n} slips)' if n > 1 else '')
                if o in CA_SPONSORS: lab += ' †'
                if o in CA_CLOSE: lab += ' ‡'
                docs = sorted({s['document'] for s in L if s['organisation'] == o})
                if g == 'state offices': lab += ' (on ' + ', '.join(d_.replace('Senate Amendment 00', 'Senate Amendment ') for d_ in docs) + ', ' + ', '.join(sorted({DATE(s['scheduled'][:10]) for s in L if s['organisation'] == o})) + ')'
                parts.append((lab, ACCENT_TEXT if o == 'Anthropic' else INK, 'x' if o == 'Anthropic' else 'r'))
            yy = flow(d, c, x, yy, parts, 70, colw, 1.12)
            yy += 24
        ys[k] = yy
    y = max(ys) + 10
    hear = sorted({(s['committee'], s['scheduled'][:10]) for s in S})
    y = foot(d, c, y, ['† named by California\'s Legislature as a sponsor of SB 53; ‡ California\'s analysis names "Encode" (Senate Judiciary analysis of SB 53, print of March 27, 2025: "The bill is sponsored by Encode, Secure AI Project, and Economic Security California Action.").',
                       'Every row of the General Assembly\'s SB 315 slip exports (hearings of ' + ', '.join(DATE(h[1]) for h in hear) + ', 2026; "no position on merits": ' + str(sum(1 for s in S if s['position'] not in ('Proponent', 'Opponent'))) + '). A slip is a filed position, not testimony. Groups by the written rule of tables/slip_groups_rule.tsv.'], 3750)
    save(img, 'card_3_who_filed_for_and_against.png', max(3000, y + 60))


def crop_pdf_page(pdf, words, out, pad=(40, 22, 40, 26), more_lines=2, skip_digits=False):
    """render the PDF page, crop to the lines holding the sentence, highlight its words; returns json"""
    tmp = tempfile.mkdtemp()
    subprocess.run(['pdftoppm', '-r', '400', '-png', '-singlefile', pdf, os.path.join(tmp, 'p')], check=True, stderr=subprocess.DEVNULL)
    subprocess.run(['pdftotext', '-bbox', pdf, os.path.join(tmp, 'b.html')], check=True, stderr=subprocess.DEVNULL)
    B = re.findall(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">([^<]*)</word>', open(os.path.join(tmp, 'b.html'), encoding='utf-8').read())
    if skip_digits: B = [b for b in B if not re.fullmatch(r'\d+', b[4])]
    B = sorted(B, key=lambda b: (round(float(b[1]) / 3), float(b[0])))   # reading order: line by line, left to right
    toks = [b[4] for b in B]; n = len(words)
    i = next(k for k in range(len(toks) - n + 1) if toks[k:k + n] == words)
    hit = B[i:i + n]; s = 400 / 72
    x0 = min(float(b[0]) for b in hit); y0 = min(float(b[1]) for b in hit); y1 = max(float(b[3]) for b in hit)
    ys = sorted({round(float(b[1]), 1) for b in B if float(b[1]) > y1})[:more_lines]
    if ys: y1 = max(float(b[3]) for b in B if round(float(b[1]), 1) in ys)
    line_words = [b for b in B if float(b[1]) >= y0 - 1 and float(b[3]) <= y1 + 1]
    X0 = min(float(b[0]) for b in line_words) - pad[0] / s; X1 = max(float(b[2]) for b in line_words) + pad[2] / s
    img = Image.open(os.path.join(tmp, 'p.png')).convert('RGB')
    ov = Image.new('RGBA', img.size, (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
    for b in hit:
        od.rectangle([float(b[0]) * s - 4, float(b[1]) * s - 2, float(b[2]) * s + 4, float(b[3]) * s + 4], fill=HIGHLIGHT + (110,))
    img = Image.alpha_composite(img.convert('RGBA'), ov).convert('RGB')
    box = (int(X0 * s), int(y0 * s - pad[1]), int(X1 * s), int(y1 * s + pad[3]))
    img.crop(box).save(out)
    j = dict(pdf=os.path.basename(pdf), dpi=400, box_px=box, words_marked=' '.join(words), first_word_index=i, digit_tokens_skipped=skip_digits)
    json.dump(j, open(out.replace('.png', '.json'), 'w'), indent=1)
    return j


SEC25B = "(b) A civil penalty described in this Section shall be recovered in a civil action brought exclusively by the Attorney General.".split()
SENT = "In the past six months, we were the first frontier developer to endorse Illinois’s SB 315, signed in July.".split()


def crop_block(img, d, c, y, label, png, maxw=W - 2 * M):
    y = para(d, c, M, y, label, 'b', 70, W - 2 * M, MUTED) + 10
    im = Image.open(png).convert('RGB'); sc = maxw / im.width
    im = im.resize((int(im.width * sc), int(im.height * sc)), Image.LANCZOS)
    img.paste(im, (M, y)); d.rectangle([M, y, M + im.width, y + im.height], outline=HAIR, width=4)
    return y + im.height + 60


def card4():
    c = 'card_4'; img, d = new(3000)
    y = head(d, c, 4, 'THE PAGES', ['The record behind the cards, in its own print.'])
    a = P('crops', 'a_status_approval.png')
    if os.path.exists(a):
        y = crop_block(img, d, c, y, '(a) Illinois General Assembly, bill status of SB 315, Actions (the last rows; set in a serif because the page\'s own stylesheets are not saved)', a)
    else:
        y = para(d, c, M, y, '(a) Illinois General Assembly, bill status of SB 315: SLOT for the crop of the saved page', 'b', 70, W - 2 * M, MUTED) + 500
    b = P('crops', 'b_risk_report_p170.png')
    src = os.path.join(OUTSIDE, 'anthropic_risk_report_aug2026_pdf_page_170.pdf') if OUTSIDE else None   # Anthropic's page is not in this repository
    if src: crop_pdf_page(src, SENT, b)   # recut from the page when it stands beside the entry; otherwise the crop is used as it stands
    y = crop_block(img, d, c, y, "(b) Anthropic, Risk Report, August 2026, PDF page 170 (Anthropic's own account)", b)
    y = foot(d, c, y, ['Each document labelled beside its crop; the marks are ours, the words are the documents\'.',
                       'ilga.gov bill status page saved Dec. 19, 2026; Anthropic Risk Report, August 2026, PDF page 170. Addresses and sha256 in pages/INDEX.tsv.'], 3000)
    save(img, 'card_4_the_pages.png', max(3000, y + 60))


def card5():
    c = 'card_5'; img, d = new(3000)
    y = head(d, c, 5, 'THE PAGES, CONTINUED', ['The two largest single gifts as filed, and the act\'s Section 25(b).'])
    for png, com in (('c1_welch_lofgren_row.png', 'People for Emanuel Chris Welch'), ('c2_harmon_saunders_row.png', 'Friends of Don Harmon for State Senate')):
        y = crop_block(img, d, c, y, f'(c) Illinois State Board of Elections, Schedule A-1 of {com}, as filed (address cell masked)', P('crops', png))
    dpng = P('crops', 'd_public_act_section_25b.png')
    crop_pdf_page(P('pages', 'ilga_public_act_104_0538_pdf_page_22.pdf'), SEC25B, dpng, more_lines=0, skip_digits=True)
    y = crop_block(img, d, c, y, '(d) Public Act 104-0538 as the General Assembly prints it, PDF page 22, Section 25(b)', dpng)
    y = foot(d, c, y, ['Each document labelled beside its crop; no street, city or zip of a person is shown.',
                       'elections.il.gov Schedule A-1 lists saved Dec. 19, 2026; ilga.gov Public Act 104-0538. Addresses and sha256 in pages/INDEX.tsv.'], 3000)
    save(img, 'card_5_the_pages_continued.png', max(3000, y + 60))


for f in (card1, card2, card3, card4, card5): f()
with open(P('record', 'layout.tsv'), 'w', encoding='utf-8') as g:
    g.write('card\tx\ty\tsize\ttext\n')
    for r in LAYOUT: g.write('\t'.join(map(str, r)) + '\n')
print('cards drawn', len(LAYOUT), 'texts')
