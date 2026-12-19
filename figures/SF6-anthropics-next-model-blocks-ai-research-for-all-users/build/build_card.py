#!/usr/bin/env python3
"""Draw card SF6 (Anthropic's next model blocks LLM research for all users by default; the same page says its internal research
models do not have these limits) from tables/quotes.tsv, tables/areas.tsv, tables/counts.tsv and the crops in crops/.
Look: the Frontier Ledger analysis figures (paper, ink, one accent; Newsreader for headline and quotations, Inter for labels).
Writes cards/card_SF6.png, views/card_SF6_430.png, views/card_SF6_390.png and tables/elements.tsv.
Refuses a card taller than 1.25 times its width, a text under 64 px, a text past its column, a quotation not in quotes.tsv.
Run from the entry's folder:  python3 -I build/build_card.py"""
import csv, os, sys
from PIL import Image, ImageDraw, ImageFont

sys.dont_write_bytecode = True
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
FONTS = os.path.join(ROOT, 'build', 'fonts')
P = lambda *a: os.path.join(ROOT, *a)
C = dict(paper='#faf9f5', ink='#141413', ink2='#4a4843', ink3='#77736a', line='#e1dcd0', acc='#c96442', acc_t='#9a3e20',
         tint_l='#f4e7df', tint_r='#e9e7e0')
W, M, MIN_PX = 3000, 135, 64
NAME = 'SF6'
FX = 'build/build_card.py (fixed text)'
_fc = {}


def font(fam, size, wght):
    k = (fam, size, wght)
    if k not in _fc:
        f = ImageFont.truetype(os.path.join(FONTS, 'inter.woff2' if fam == 'sans' else 'newsreader.woff2'), size)
        f.set_variation_by_axes([min(32, max(14, size / 3)), wght] if fam == 'sans' else [wght, 72])
        _fc[k] = f
    return _fc[k]


def rows(name):
    with open(P('tables', name), encoding='utf-8') as f:
        return list(csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE))


class Card:
    def __init__(self):
        self.ops, self.el = [], []

    def add(self, eid, kind, text, x, y, w, h, src):
        self.el.append(dict(id=eid, kind=kind, text=text, x=round(x), y=round(y), w=round(w), h=round(h), source=src))

    def text(self, eid, x, y, s, fam, size, wght, col, src, right=W - M):
        if size < MIN_PX:
            raise SystemExit(f'REFUSED: {eid} {size}px')
        f = font(fam, size, wght); w = f.getlength(s)
        if x + w > right + 2:
            raise SystemExit(f'REFUSED: {eid} runs past its column: {s}')
        self.ops.append(('t', x, y, s, f, col)); self.add(eid, 'text', s, x, y, w, size, src)
        return w

    def para(self, eid, x, y, s, fam, size, wght, col, width, src, lh=1.22, marks=(), mcol=None, mw=None, under=False):
        if size < MIN_PX:
            raise SystemExit(f'REFUSED: {eid} {size}px')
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
        lines, cur = [], []
        lw = lambda ws: sum((fm if m else f).getlength(t) for t, m in ws) + sp * (len(ws) - 1)
        for wd in words:
            if cur and lw(cur + [wd]) > width:
                lines.append(cur); cur = [wd]
            else:
                cur.append(wd)
        lines.append(cur)
        for li, ln in enumerate(lines):
            if lw(ln) > width + 2:
                raise SystemExit(f'REFUSED: {eid} a word wider than its column')
            yy = y + li * size * lh; xx = x
            for k, (t, m) in enumerate(ln):
                ff = fm if m else f
                self.ops.append(('t', xx, yy, t, ff, mcol if m else col))
                tw = ff.getlength(t)
                if m and under:
                    nxt = k + 1 < len(ln) and ln[k + 1][1]
                    self.ops.append(('r', xx, yy + size * 1.05, xx + tw + (sp if nxt else 0), yy + size * 1.05 + max(4, size // 16), mcol))
                xx += tw + sp
        h = len(lines) * size * lh
        self.add(eid, 'text', s, x, y, width, h, src)
        return h

    def rect(self, eid, x0, y0, x1, y1, col, src, kind='mark', text=''):
        self.ops.append(('r', x0, y0, x1, y1, col)); self.add(eid, kind, text, x0, y0, x1 - x0, y1 - y0, src)

    def image(self, eid, path, x, y, w, src, maxh=None):
        im = Image.open(path)
        h = round(im.height * w / im.width)
        if maxh and h > maxh:
            h = maxh; w = round(im.width * h / im.height)
        self.ops.append(('i', path, x, y, w, h)); self.add(eid, 'image', os.path.relpath(path, ROOT), x, y, w, h, src)
        return w, h

    def render(self, H):
        if H > 1.25 * W:
            raise SystemExit(f'REFUSED: card {W}x{H} is taller than 1.25 times its width')
        for e in self.el:
            if e['y'] + e['h'] > H + 2:
                raise SystemExit(f'REFUSED: {e["id"]} runs past the foot')
        im = Image.new('RGB', (W, H), C['paper']); d = ImageDraw.Draw(im)
        for op in self.ops:
            if op[0] == 't':
                d.text((op[1], op[2]), op[3], font=op[4], fill=op[5], anchor='la')
            elif op[0] == 'r':
                d.rectangle([op[1], op[2], max(op[1], op[3] - 1), max(op[2], op[4] - 1)], fill=op[5])
            elif op[0] == 'a':   # arrow: shaft and head
                x0, yc, x1, col, t = op[1:]
                d.rectangle([x0, yc - t // 2, x1 - 3 * t, yc + t // 2], fill=col)
                d.polygon([(x1 - 4 * t, yc - 2 * t), (x1, yc), (x1 - 4 * t, yc + 2 * t)], fill=col)
            else:
                im.paste(Image.open(op[1]).convert('RGB').resize((op[4], op[5]), Image.LANCZOS), (round(op[2]), round(op[3])))
        os.makedirs(P('cards'), exist_ok=True); os.makedirs(P('views'), exist_ok=True)
        out = P('cards', f'card_{NAME}.png'); im.save(out, optimize=True)
        for vw in (430, 390):
            im.resize((vw, round(H * vw / W)), Image.LANCZOS).save(P('views', f'card_{NAME}_{vw}.png'))
        cols = ['id', 'kind', 'text', 'x', 'y', 'w', 'h', 'source']
        with open(P('tables', 'elements.tsv'), 'w', encoding='utf-8') as f:
            f.write('\t'.join(cols) + '\n')
            for e in self.el:
                f.write('\t'.join(str(e[c]).replace('\t', ' ') for c in cols) + '\n')
        print(NAME, W, H, os.path.relpath(out, ROOT))


HEAD = ("Anthropic's next Opus model will block research on LLM pretraining for all users by default. "
        "The same page: “Our internal research models do not have these limits.”")
HEAD_ACCENT = 'The same page: “Our internal research models do not have these limits.”'
LABEL = {'Q1': 'Anthropic, “Expanding our safeguards on AI research,” Dec. 18, 2026, “What we’re doing”',
         'Q2': 'The same page, section “What we’re doing,” the next paragraph',
         'Q4': 'The same page, section “Overview,” its last sentence'}


MAXH = {'Q1': 205, 'Q2': 205, 'Q4': 240}


def build():
    q = {r['qid']: r for r in rows('quotes.tsv')}
    areas = [r['area_as_the_page_lists_it'] for r in rows('areas.tsv')]
    cn = {r['measure']: r['value'] for r in rows('counts.tsv')}
    oc = lambda k: q[k]['on_card']
    qs = lambda k: ('quotes.tsv', k, 'on_card')
    c = Card()
    c.text('kicker', M, 110, 'ANTHROPIC, ON ITS OWN PAGE', 'sans', 76, 560, C['ink3'], FX)
    rt = 'DEC. 18, 2026'
    c.text('kicker_right', W - M - font('sans', 76, 560).getlength(rt), 110, rt, 'sans', 76, 560, C['ink3'], ('quotes.tsv', 'Q1', 'address'))
    c.rect('rule_top', M, 220, W - M, 224, C['line'], FX, 'rule')
    y = 270
    y += c.para('headline', M, y, HEAD, 'serif', 96, 700, C['ink'], W - 2 * M, FX, lh=1.12, marks=[HEAD_ACCENT], mcol=C['acc_t'])
    y += 50
    # ---- the flow panel: two columns
    top = y; PAD = 62; GAP = 60
    LX0, LX1 = M, M + 1600
    RX0, RX1 = LX1 + GAP, W - M
    lx, lw = LX0 + PAD, LX1 - LX0 - 2 * PAD
    rx, rw = RX0 + PAD, RX1 - RX0 - 2 * PAD
    bg_at = len(c.ops)
    # left
    ly = top + PAD
    c.text('left_head', lx, ly, 'THE MODELS YOU CAN USE', 'sans', 76, 760, C['acc_t'], FX, right=LX1 - PAD)
    ly += 142
    n = cn['areas of LLM work the next Opus model blocks']
    nw = c.text('count', lx - 6, ly - 40, n, 'serif', 250, 700, C['acc_t'], ('counts.tsv', 'areas of LLM work the next Opus model blocks', 'value'), right=LX1 - PAD)
    tx = lx + nw + 40
    c.para('count_label', tx, ly - 4, 'areas of LLM work blocked on the next Opus model, “at all model sizes,” for “all users by default”', 'sans', 66, 650, C['ink'], LX1 - PAD - tx,
           ('quotes.tsv', 'Q1; Q2', 'on_card'), lh=1.17)
    ly += 260
    ax, ay = lx, ly                     # the five areas, flowed as the page lists them
    for i, a in enumerate(areas):
        aw = font('serif', 72, 600).getlength(a)
        if ax > lx and ax + 50 + aw > LX1 - PAD:
            ax = lx; ay += 92
        c.rect(f'area_dot{i + 1}', ax, ay + 26, ax + 28, ay + 54, C['acc'], ('areas.tsv', str(i + 1), 'area_as_the_page_lists_it'))
        c.text(f'area{i + 1}', ax + 46, ay, a, 'serif', 72, 600, C['ink'], ('areas.tsv', str(i + 1), 'area_as_the_page_lists_it'), right=LX1 - PAD)
        ax += 46 + aw + 56
    ly = ay + 92 + 40
    c.text('flow_from', lx, ly, 'Blocked work', 'sans', 66, 650, C['ink'], ('quotes.tsv', 'Q7', 'on_card'), right=LX1 - PAD)
    fw = font('sans', 66, 650).getlength('Blocked work')
    ax0, ax1 = lx + fw + 30, lx + fw + 190
    c.ops.append(('a', ax0, ly + 40, ax1, C['ink2'], 10)); c.add('flow_arrow', 'mark', '', ax0, ly + 20, ax1 - ax0, 40, ('quotes.tsv', 'Q7', 'on_card'))
    c.text('flow_to', ax1 + 30, ly, 'an earlier Claude model', 'sans', 66, 650, C['ink'], ('quotes.tsv', 'Q7', 'on_card'), right=LX1 - PAD)
    ly += 112
    c.text('train_head', lx, ly, 'And training changes:', 'sans', 66, 650, C['ink'], ('quotes.tsv', 'Q17', 'on_card'), right=LX1 - PAD)
    ly += 86
    ly += c.para('train', lx, ly, '“' + oc('Q17') + '”', 'serif', 64, 500, C['ink'], lw, qs('Q17'), lh=1.2)
    ly += 36
    c.text('legit_head', lx, ly, 'The page says:', 'sans', 66, 650, C['ink'], FX, right=LX1 - PAD)
    ly += 86
    ly += c.para('legit', lx, ly, '“' + oc('Q3') + '”', 'serif', 64, 500, C['ink'], lw, qs('Q3'), lh=1.2)
    ly += PAD
    # right
    ry = top + PAD
    ry += c.para('right_head', rx, ry, "ANTHROPIC'S INTERNAL RESEARCH MODELS", 'sans', 76, 760, C['ink'], rw, FX, lh=1.25)
    ry += 50
    ry += c.para('right_big', rx, ry, '“do not have these limits”', 'serif', 140, 700, C['ink'], rw, ('quotes.tsv', 'Q4', 'on_card'), lh=1.08)
    ry += 50
    c.rect('right_rule', rx, ry, rx + 160, ry + 8, C['ink'], FX, 'rule')
    ry += 60
    c.text('right_later', rx, ry, 'Later on the page:', 'sans', 66, 650, C['ink'], FX, right=RX1 - PAD)
    ry += 86
    ry += c.para('right_q', rx, ry, '“' + oc('Q5') + '”', 'serif', 64, 500, C['ink'], rw, qs('Q5'), lh=1.2)
    ry += PAD
    bot = max(ly, ry)
    c.ops.insert(bg_at, ('r', LX0, top, LX1, bot, C['tint_l'])); c.add('panel_left', 'panel', 'THE MODELS YOU CAN USE', LX0, top, LX1 - LX0, bot - top, FX)
    c.ops.insert(bg_at + 1, ('r', RX0, top, RX1, bot, C['tint_r'])); c.add('panel_right', 'panel', "ANTHROPIC'S INTERNAL RESEARCH MODELS", RX0, top, RX1 - RX0, bot - top, FX)
    y = bot + 48
    # ---- the three sentences on the page: the marked words typed, then the crop, then the label
    for k, qid in enumerate(('Q1', 'Q2', 'Q4'), 1):
        r = q[qid]
        y += c.para(f'quote{k}', M, y, '“' + r['marked'] + '”', 'serif', 72, 700, C['acc_t'], W - 2 * M, ('quotes.tsv', qid, 'marked'), lh=1.18)
        y += 18
        w, h = c.image(f'crop{k}', P(r['crop']), M, y, W - 2 * M, ('quotes.tsv', qid, 'crop'), maxh=MAXH[qid])
        y += h + 12
        c.text(f'croplabel{k}', M, y, LABEL[qid], 'sans', 64, 450, C['ink3'], ('quotes.tsv', qid, 'address'))
        y += 112
    y -= 18
    c.text('foot', M, y, 'Word for word from the page. What Anthropic says it will do, from a model not yet released.', 'sans', 64, 450, C['ink3'], FX)
    c.render(round(y + 110))


if __name__ == '__main__':
    build()
