#!/usr/bin/env python3
"""Draw the two cards of SF8 (Anthropic's own count of the accounts it banned, and the bans it overturned on appeal)
from tables/series.tsv (the figures as Anthropic prints them), tables/counts.tsv (computed by build/counts.py),
record/quotes.tsv and the crops in crops/.
Look: the Frontier Ledger figures (paper, ink, one accent; Newsreader for headline and figures, Inter for labels).
Writes cards/card_SF8_{1,2}_of_2.png, views/card_SF8_{1,2}_of_2_{430,390}.png and tables/elements_SF8_{1,2}_of_2.tsv.
Refuses: a card taller than 1.25 times its width; a text under 64 px or past its column; a quotation (between curly
quotes) that is not a stretch of a row of record/quotes.tsv; counts.tsv not equal to what series.tsv gives; a bar not
drawn to scale from its figure; a printed figure that is not the figure of series.tsv.
  python3 -I -B build/build_card.py            (run from anywhere; writes into the folder above build/)"""
import csv, os, re, sys
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
sys.path.insert(0, os.path.join(ROOT, 'build'))
import counts as COUNTS  # noqa: E402

P = lambda *a: os.path.join(ROOT, *a)
FONTS = P('build', 'fonts')
C = dict(paper='#faf9f5', ink='#141413', ink2='#4a4843', ink3='#77736a', line='#e1dcd0', acc='#c96442', acc_t='#9a3e20', bar='#b9b2a3')
W, M, MIN_PX = 3000, 135, 64
FX = 'build/build_card.py (fixed text)'
_fc = {}
LH_WHO = 'Anthropic’s Lydia Hallie, in her post on X, on the recent account bans'
LH_REASON = '“we’re doing more to stop abuse on Claude, like account farms that resell access”, “large-scale distillation, and cyberattacks”'
LH_LEGIT = '“Some legit accounts got caught in these”'
HALF_WORDS = {'January - June': 'first half', 'July - December': 'second half'}
CROP_FOR = {'2024H2': 'h2_2024', '2025H1': 'h1_2025', '2025H2': 'h2_2025', '2026H1': 'h1_2026'}
# the live page's crops (cut from the host by the keeper of the cards) are wide with the words at left: use their left part
HOST_CLIP = {'h1_2026_banned': (4, 4, 640, 398), 'h1_2026_overturns': (4, 4, 640, 398), 'h1_2026_appeals': (4, 4, 640, 398)}


def font(fam, size, wght):
    k = (fam, size, wght)
    if k not in _fc:
        f = ImageFont.truetype(os.path.join(FONTS, 'inter.woff2' if fam == 'sans' else 'newsreader.woff2'), size)
        f.set_variation_by_axes([min(32, max(14, size / 3)), wght] if fam == 'sans' else [wght, 72])
        _fc[k] = f
    return _fc[k]


def rows(*name):
    with open(P(*name), encoding='utf-8') as f:
        return list(csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE))


QUOTES = {r['key']: r for r in rows('record', 'quotes.tsv')}


APOS = lambda s: s.replace('’', "'")   # the posts on X use straight apostrophes; the card sets them as ’


def must_quote(s, eid):
    for frag in re.findall(r'“(.+?)”', s):
        frag = frag.rstrip(',.')
        if not any(APOS(frag) in APOS(q['quote']) for q in QUOTES.values()):
            raise SystemExit(f'REFUSED: {eid}: “{frag}” is in no row of record/quotes.tsv')


class Card:
    def __init__(self, name):
        self.name, self.ops, self.el = name, [], []

    def add(self, eid, kind, text, x, y, w, h, src):
        self.el.append(dict(id=eid, kind=kind, text=text, x=round(x), y=round(y), w=round(w), h=round(h), source=src))

    def text(self, eid, x, y, s, fam, size, wght, col, src, maxw=W - 2 * M):
        if size < MIN_PX:
            raise SystemExit(f'REFUSED: {eid} {size}px')
        must_quote(s, eid)
        f = font(fam, size, wght); w = f.getlength(s)
        if x < M - 2 or x + w > W - M + 2 or w > maxw + 1:
            raise SystemExit(f'REFUSED: {eid} runs past its column: {s}')
        self.ops.append(('t', x, y, s, f, col)); self.add(eid, 'text', s, x, y, w, size, src)
        return w

    def para(self, eid, x, y, s, fam, size, wght, col, width, src, lh=1.22, marks=(), mcol=None, mw=None):
        if size < MIN_PX:
            raise SystemExit(f'REFUSED: {eid} {size}px')
        must_quote(s, eid)
        f = font(fam, size, wght); fm = font(fam, size, mw or wght)
        flag = [False] * len(s)
        for m in marks:
            i = s.find(m)
            if i < 0:
                raise SystemExit(f'REFUSED: mark "{m}" not in {eid}')
            for k in range(i, i + len(m)):
                flag[k] = True
        words, pos = [], 0
        for wd in s.split(' '):
            words.append((wd, any(flag[pos:pos + len(wd)]))); pos += len(wd) + 1
        sp = f.getlength(' ')
        def lw(ws):
            return sum((fm if m else f).getlength(t) for t, m in ws) + sp * (len(ws) - 1)
        lines, cur = [], []
        for wd in words:
            if cur and lw(cur + [wd]) > width:
                lines.append(cur); cur = [wd]
            else:
                cur.append(wd)
        lines.append(cur)
        for ln in lines:
            if lw(ln) > width + 1:
                raise SystemExit(f'REFUSED: {eid}: a word wider than its column')
        for li, ln in enumerate(lines):
            yy = y + li * size * lh; xx = x
            for t, m in ln:
                ff = fm if m else f
                self.ops.append(('t', xx, yy, t, ff, mcol if m else col)); xx += ff.getlength(t) + sp
        self.add(eid, 'text', s, x, y, width, len(lines) * size * lh, src)
        return len(lines) * size * lh

    def rect(self, eid, x0, y0, x1, y1, col, src, kind='mark', text=''):
        self.ops.append(('r', x0, y0, x1, y1, col)); self.add(eid, kind, text, x0, y0, x1 - x0, y1 - y0, src)

    def image(self, eid, name, x, y, w, src, maxh=None):
        path = P('crops', name + '.png')
        im = Image.open(path); clip = HOST_CLIP.get(name)
        if clip:
            im = im.crop(clip)
        w = round(w); h = round(im.height * w / im.width)
        if maxh and h > maxh:
            h = maxh; w = round(im.width * h / im.height)
        self.ops.append(('r', x - 4, y - 4, x + w + 4, y + h + 4, C['line']))
        self.ops.append(('i', path, clip, x, y, w, h))
        self.add(eid, 'image', f'crops/{name}.png' + (f' clip {clip}' if clip else ''), x, y, w, h, src)
        return w, h

    def render(self, H):
        if H > 1.25 * W:
            raise SystemExit(f'REFUSED: card {self.name} {W}x{H} is taller than 1.25 times its width')
        im = Image.new('RGB', (W, H), C['paper']); d = ImageDraw.Draw(im)
        for op in self.ops:
            if op[0] == 't':
                d.text((op[1], op[2]), op[3], font=op[4], fill=op[5], anchor='la')
            elif op[0] == 'r':
                d.rectangle([op[1], op[2], max(op[1], op[3] - 1), max(op[2], op[4] - 1)], fill=op[5])
            else:
                src = Image.open(op[1]).convert('RGB')
                if op[2]:
                    src = src.crop(op[2])
                im.paste(src.resize((op[5], op[6]), Image.LANCZOS), (round(op[3]), round(op[4])))
        ims = [e for e in self.el if e['kind'] == 'image']
        for e in self.el:
            if e['kind'] == 'text':
                for i in ims:
                    if e['x'] < i['x'] + i['w'] and i['x'] < e['x'] + e['w'] and e['y'] < i['y'] + i['h'] and i['y'] < e['y'] + e['h']:
                        raise SystemExit(f'REFUSED: {e["id"]} overlaps {i["id"]}')
            if e['y'] + e['h'] > H + 2:
                raise SystemExit(f'REFUSED: {e["id"]} runs past the foot')
        os.makedirs(P('cards'), exist_ok=True); os.makedirs(P('views'), exist_ok=True)
        out = P('cards', f'card_{self.name}.png'); im.save(out, optimize=True)
        for vw in (430, 390):
            im.resize((vw, round(H * vw / W)), Image.LANCZOS).save(P('views', f'card_{self.name}_{vw}.png'))
        with open(P('tables', f'elements_{self.name}.tsv'), 'w', encoding='utf-8') as f:
            cols = ['id', 'kind', 'text', 'x', 'y', 'w', 'h', 'source']
            f.write('\t'.join(cols) + '\n')
            for e in self.el:
                f.write('\t'.join(str(e[c]).replace('\t', ' ').replace('\n', ' ') for c in cols) + '\n')
        print(self.name, W, H, os.path.relpath(out, ROOT))


def kicker(c, part):
    c.text('kicker', M, 100, "ANTHROPIC'S OWN COUNT OF THE ACCOUNTS IT BANNED", 'sans', 70, 560, C['ink3'], FX)
    rt = f'{part} OF 2'; f = font('sans', 70, 560)
    c.text('kicker_right', W - M - f.getlength(rt), 100, rt, 'sans', 70, 560, C['ink3'], FX)
    c.rect('rule_top', M, 200, W - M, 204, C['line'], FX, 'rule')


def half_name(period):
    for k, v in HALF_WORDS.items():
        if period.startswith(k):
            return f'{v} of {period[-4:]}'
    raise SystemExit(f'REFUSED: period {period}')


def report_label(s):
    kind = 'its web page' if s['address'].startswith('https://www.anthropic.com/') else 'PDF linked from its page'
    return f"Anthropic’s report, last updated {s['last_updated']} ({kind}, anthropic.com)"


def main():
    S = COUNTS.series()
    order = sorted(S, key=lambda h: S[h]['order'])
    for h in order:   # the value drawn must be the figure printed
        for k in ('banned', 'appeals', 'overturns'):
            v = S[h][k + '_as_printed']
            m = re.fullmatch(r'([\d.]+)\s*(M|k| million)', v)
            if not m or round(float(m.group(1)) * {'M': 1e6, ' million': 1e6, 'k': 1e3}[m.group(2)]) != S[h][k]:
                raise SystemExit(f'REFUSED: series.tsv {h} {k}: {S[h][k]} is not the printed {v}')
    comp = {r['measure']: r for r in COUNTS.compute(S)}
    cn = {r['measure']: r for r in rows('tables', 'counts.tsv')}
    for k, r in comp.items():
        if k not in cn or cn[k]['value'] != r['value'] or cn[k]['shown'] != r['shown']:
            raise SystemExit(f'REFUSED: counts.tsv "{k}" is not what series.tsv gives ({r["value"]})')
    last, prev = S[order[-1]], S[order[-2]]
    colw = (W - 2 * M - 3 * 40) / 4
    # ================= card 1: banned accounts
    c = Card('SF8_1_of_2'); kicker(c, 1); y = 240
    head = (f"Anthropic banned {last['banned_as_printed']} accounts in the {half_name(last['period_as_printed'])}, by its own count. "
            f"The half-year before: {prev['banned_as_printed']}.")
    y += c.para('headline', M, y, head, 'serif', 112, 700, C['ink'], W - 2 * M, ('series.tsv', f"{last['half']} {prev['half']}", 'banned_as_printed'),
                lh=1.1, marks=[f"{last['banned_as_printed']} accounts"], mcol=C['acc_t'])
    y += 24
    ratio = cn['banned 2026H1 / banned 2025H2']['shown'].split('; ')[-1]
    sub = (f"{ratio[0].upper() + ratio[1:]} as many. Banned accounts, half-year by half-year, as Anthropic’s own reports print them; "
           f"each bar drawn to scale.")
    y += c.para('sub', M, y, sub, 'sans', 68, 450, C['ink2'], W - 2 * M, ('counts.tsv', 'banned 2026H1 / banned 2025H2', 'shown'), lh=1.3)
    y += 40
    c.rect('rule_count', M, y, W - M, y + 3, C['line'], FX, 'rule'); y += 50
    HB = 1050; vmax = max(S[h]['banned'] for h in order)
    top = y + 200; base = top + HB
    for i, h in enumerate(order):
        s = S[h]; x = M + i * (colw + 40); bw = 400; bx = x + (colw - bw) / 2
        bh = round(HB * s['banned'] / vmax)
        acc = h == order[-1]
        c.rect(f'bar_banned_{h}', bx, base - bh, bx + bw, base, C['acc'] if acc else C['bar'], ('series.tsv', h, 'banned'), 'bar', str(s['banned']))
        size = 150 if acc else 104
        while font('serif', size, 700).getlength(s['banned_as_printed']) > colw and size > 96:
            size -= 2
        f = font('serif', size, 700); tw = f.getlength(s['banned_as_printed'])
        c.text(f'fig_banned_{h}', x + (colw - tw) / 2, base - bh - size * 1.2, s['banned_as_printed'], 'serif', size, 700,
               C['acc_t'] if acc else C['ink'], ('series.tsv', h, 'banned_as_printed'), maxw=colw)
        p1, p2 = s['period_as_printed'][:-5], s['period_as_printed'][-4:]
        for j, t in enumerate((p1, p2)):
            f = font('sans', 66, 600); tw = f.getlength(t)
            c.text(f'period_{j}_{h}', x + (colw - tw) / 2, base + 30 + j * 84, t, 'sans', 66, 600, C['ink2'], ('series.tsv', h, 'period_as_printed'), maxw=colw)
    c.rect('baseline', M, base, W - M, base + 4, C['ink3'], FX, 'rule')
    y = base + 230
    c.text('crops_title', M, y, 'Each figure in its report, as Anthropic printed it (highlight added)', 'sans', 66, 600, C['ink3'], FX); y += 110
    ch_max = 0; crop_y = y
    for i, h in enumerate(order):
        x = M + i * (colw + 40)
        name = CROP_FOR[h] + '_banned'
        cw, chh = c.image(f'crop_banned_{h}', name, x + 4, crop_y, colw - 8, ('series.tsv', h, 'sha256'), maxh=300)
        ch_max = max(ch_max, chh)
    y = crop_y + ch_max + 26; ly = 0
    for i, h in enumerate(order):
        x = M + i * (colw + 40)
        ly = max(ly, c.para(f'crop_label_{h}', x, y, report_label(S[h]), 'sans', 64, 450, C['ink3'], colw, ('series.tsv', h, 'last_updated address'), lh=1.2))
    y += ly + 30
    c.rect('rule_foot', M, y, W - M, y + 3, C['line'], FX, 'rule'); y += 30
    y += c.para('foot', M, y, 'Figures as Anthropic prints them, rounded by Anthropic. An account is not a person. Continued on card 2 of 2: the appeals.',
                'sans', 64, 450, C['ink3'], W - 2 * M, FX, lh=1.25)
    c.render(round(y + 60))
    # ================= card 2: appeals and overturns
    c = Card('SF8_2_of_2'); kicker(c, 2); y = 240
    head2 = (f"In the {half_name(last['period_as_printed'])} Anthropic overturned {last['overturns']:,} bans on appeal. "
             f"The half-year before:\u00a0{prev['overturns']:,}.")   # no-break space: the figure never stands alone on a last line
    y += c.para('headline', M, y, head2, 'serif', 112, 700, C['ink'], W - 2 * M, ('series.tsv', f"{last['half']} {prev['half']}", 'overturns'),
                lh=1.1, marks=[f"{last['overturns']:,} bans on appeal."], mcol=C['acc_t'])
    y += 24
    r2 = cn['overturns 2026H1 / overturns 2025H2']['shown']
    sub2 = (f"{r2[0].upper() + r2[1:]} as many. Bans overturned on appeal (bars, to scale) and appeals filed, half-year by half-year, "
            f"as Anthropic’s reports print them.")
    y += c.para('sub', M, y, sub2, 'sans', 68, 450, C['ink2'], W - 2 * M, ('counts.tsv', 'overturns 2026H1 / overturns 2025H2', 'shown'), lh=1.3)
    y += 40
    c.rect('rule_count', M, y, W - M, y + 3, C['line'], FX, 'rule'); y += 60
    BX = M + 600; BW = 1300; omax = max(S[h]['overturns'] for h in order)
    for h in order:
        s = S[h]; acc = h == order[-1]
        p1, p2 = s['period_as_printed'][:-5], s['period_as_printed'][-4:]
        c.text(f'period_0_{h}', M, y, p1, 'sans', 66, 600, C['ink2'], ('series.tsv', h, 'period_as_printed'), maxw=560)
        c.text(f'period_1_{h}', M, y + 82, p2, 'sans', 66, 600, C['ink2'], ('series.tsv', h, 'period_as_printed'), maxw=560)
        bl = round(BW * s['overturns'] / omax)
        c.rect(f'bar_overturns_{h}', BX, y + 6, BX + bl, y + 100, C['acc'] if acc else C['bar'], ('series.tsv', h, 'overturns'), 'bar', str(s['overturns']))
        size = 120 if acc else 96
        ww = c.text(f'fig_overturns_{h}', BX + bl + 30, y + (100 - size * 1.05) / 2, s['overturns_as_printed'], 'serif', size, 700,
                    C['acc_t'] if acc else C['ink'], ('series.tsv', h, 'overturns_as_printed'))
        c.text(f'lab_overturns_{h}', BX + bl + 30 + ww + 24, y + 26, 'overturned', 'sans', 66, 600, C['acc_t'] if acc else C['ink2'], FX)
        c.text(f'appeals_{h}', BX, y + 122, f"of {s['appeals_as_printed']} appeals", 'sans', 66, 450, C['ink3'], ('series.tsv', h, 'appeals_as_printed'))
        y += 250
    y += 10
    c.text('crops_title', M, y, 'Appeal Overturns in each report, as Anthropic printed it (highlight added)', 'sans', 66, 600, C['ink3'], FX); y += 110
    ch_max = 0
    for i, h in enumerate(order):
        x = M + i * (colw + 40)
        cw, chh = c.image(f'crop_overturns_{h}', CROP_FOR[h] + '_overturns', x + 4, y, colw - 8, ('series.tsv', h, 'sha256'), maxh=260)
        ch_max = max(ch_max, chh)
    y += ch_max + 26; ly = 0
    for i, h in enumerate(order):
        x = M + i * (colw + 40)
        ly = max(ly, c.para(f'crop_label_{h}', x, y, f"Last updated {S[h]['last_updated']}", 'sans', 64, 450, C['ink3'], colw, ('series.tsv', h, 'last_updated'), lh=1.2))
    y += ly + 40
    LX = M; RX = M + 560; RW = W - M - RX
    c.rect('rule_next', M, y, W - M, y + 6, C['acc'], FX, 'rule'); y += 34
    c.text('next_date', LX, y + 4, 'Dec. 18, 2026', 'sans', 66, 700, C['acc_t'], ('quotes.tsv', 'q_d14', 'date'), maxw=520)
    ww = c.text('next_who', RX, y, 'What comes next', 'sans', 72, 700, C['ink'], FX)
    c.text('next_whose', RX + ww + 30, y + 4, '· Anthropic’s own page, on its next Opus model', 'sans', 66, 450, C['ink3'], ('quotes.tsv', 'q_d14', 'address'))
    y += 100
    cw, chh = c.image('crop_d18', 'd18_all_users', RX, y, RW, ('quotes.tsv', 'q_d14', 'source_sha256'), maxh=240)
    y += chh + 20
    c.text('next_label', RX, y, 'Expanding our safeguards on AI research, Dec. 18, 2026 (anthropic.com)', 'sans', 64, 450, C['ink3'], ('quotes.tsv', 'q_d14', 'address'), maxw=RW)
    y += 140
    c.text('lh_date', LX, y + 4, 'Dec. 16, 2026', 'sans', 66, 700, C['acc_t'], ('quotes.tsv', 'q_lh1', 'date'), maxw=520)
    y += c.para('lh_who', RX, y, LH_WHO, 'sans', 66, 700, C['ink'], RW, ('posts.tsv', '2133283399297298466', 'author posted_utc'), lh=1.2) + 14
    y += c.para('lh_reason', RX, y, LH_REASON, 'sans', 68, 500, C['ink2'], RW, ('quotes.tsv', 'q_lh_reason', 'quote'), lh=1.25) + 26
    y += c.para('lh_legit', RX, y, LH_LEGIT, 'sans', 68, 500, C['ink2'], RW, ('quotes.tsv', 'q_lh1', 'quote'), lh=1.25)
    y += 30
    c.rect('rule_foot', M, y, W - M, y + 3, C['line'], FX, 'rule'); y += 30
    y += c.para('foot', M, y, 'Figures as Anthropic prints them, rounded by Anthropic. An overturn counted in a half-year may concern a ban from an earlier one. '
                'Highlight added. Quotations word for word.', 'sans', 64, 450, C['ink3'], W - 2 * M, FX, lh=1.25)
    c.render(round(y + 60))


if __name__ == '__main__':
    main()
