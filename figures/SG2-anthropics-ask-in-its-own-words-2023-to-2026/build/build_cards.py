#!/usr/bin/env python3
"""Draw card SG2 (Anthropic's ask in its own words) and card SG3 (Warner's bill, Anthropic's report, the money)
from the tables in tables/ and the crops in crops/. Look: LOOK.md of the Frontier Ledger figures (paper, ink, one
accent; Newsreader for headlines and quotations, Inter for labels). Writes cards/card_SG2.png, cards/card_SG3.png,
tables/elements_SG2.tsv, tables/elements_SG3.tsv and views/card_SG*_{430,390}.png.
Refuses a card taller than 1.25 times its width, a text under 64 px, a text past the margin. A crop listed with
crop_present=no is left off (the step's label says which page it quotes).
Run from the entry's folder:  python3 -I build/build_cards.py SG2 --entry   (or SG3; without --entry: the builder's folder, both cards)"""
import csv, os, sys
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
FONTS = os.path.join(ROOT, 'build', 'fonts')
P = lambda *a: os.path.join(ROOT, *a)
C = dict(paper='#faf9f5', ink='#141413', ink2='#4a4843', ink3='#77736a', line='#e1dcd0', acc='#c96442', acc_t='#9a3e20',
         kinds=['#c96442', '#dc9a80', '#ecc9b9'])
W, M, MIN_PX = 3000, 135, 64
_fc = {}
HEAD_SG2 = ("In 2023 Anthropic's CEO told the Senate that law could require every AI model to pass tests before deployment. "
            "On Dec. 18, 2026 Anthropic said it supports government power to block model releases.")
HEAD_SG2_ACCENT = 'On Dec. 18, 2026 Anthropic said it supports government power to block model releases.'
HEAD_SG3 = "Anthropic's own lobbying report names Sen. Mark Warner's bill to give the NSA access to a frontier AI model 21 days before its release."
HS2, G_DATE, G_STEP = 98, 112, 100
MAXH_SG2 = {1: 300, 2: 330, 3: 330}
MAXH_REPORT = 186
MAXH_BILL = 320
SUPERLATIVES = ('strongest', 'most ', 'furthest')


def font(fam, size, wght):
    k = (fam, size, wght)
    if k not in _fc:
        f = ImageFont.truetype(os.path.join(FONTS, 'inter.woff2' if fam == 'sans' else 'newsreader.woff2'), size)
        f.set_variation_by_axes([min(32, max(14, size / 3)), wght] if fam == 'sans' else [wght, 72])
        _fc[k] = f
    return _fc[k]


ENTRY = '--entry' in sys.argv          # inside a repository entry: one card, the entry's table names
TN = {'sg2_counts.tsv': 'counts.tsv', 'sg2_steps.tsv': 'steps.tsv', 'sg3_bill.tsv': 'bill.tsv', 'sg3_filing.tsv': 'filing.tsv',
      'sg3_money.tsv': 'money.tsv', 'sg3_counts.tsv': 'counts.tsv'} if ENTRY else {}


def tn(text):
    for a, b in TN.items():
        text = text.replace(a, b)
    return text


def rows(name):
    name = TN.get(name, name)
    with open(P('tables', name), encoding='utf-8') as f:
        return list(csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE))


class Card:
    def __init__(self, name):
        self.name, self.ops, self.el = name, [], []

    def add(self, eid, kind, text, x, y, w, h, src):
        self.el.append(dict(id=eid, kind=kind, text=text, x=round(x), y=round(y), w=round(w), h=round(h), source=src))

    def text(self, eid, x, y, s, fam, size, wght, col, src, maxw=W - 2 * M):
        if size < MIN_PX:
            raise SystemExit(f'REFUSED: {eid} {size}px')
        f = font(fam, size, wght); w = f.getlength(s)
        if x + w > W - M + 2 or w > maxw + 1:
            raise SystemExit(f'REFUSED: {eid} runs past its column: {s}')
        self.ops.append(('t', x, y, s, f, col)); self.add(eid, 'text', s, x, y, w, size, src)
        return w

    def para(self, eid, x, y, s, fam, size, wght, col, width, src, lh=1.22, marks=(), mcol=None, mw=None, under=False):
        """Wrap s into width; words inside any of marks are drawn in mcol (weight mw) and underlined."""
        f = font(fam, size, wght); fm = font(fam, size, mw or wght)
        spans = []                      # character flags: marked or not
        flag = [False] * len(s)
        for m in marks:
            i = s.find(m)
            if i < 0:
                raise SystemExit(f'REFUSED: mark "{m}" not in {eid}')
            for k in range(i, i + len(m)):
                flag[k] = True
        words, pos = [], 0
        for wd in s.split(' '):
            words.append((wd, flag[pos:pos + len(wd)])); pos += len(wd) + 1
        lines, cur = [], []
        def lw(ws):
            return sum((fm if any(fl) else f).getlength(t) for t, fl in ws) + f.getlength(' ') * (len(ws) - 1)
        for wd in words:
            if cur and lw(cur + [wd]) > width:
                lines.append(cur); cur = [wd]
            else:
                cur.append(wd)
        lines.append(cur)
        sp = f.getlength(' ')
        for li, ln in enumerate(lines):
            yy = y + li * size * lh; xx = x
            for t, fl in ln:
                mk = any(fl)
                ff = fm if mk else f
                self.ops.append(('t', xx, yy, t, ff, (mcol if mk else col)))
                tw = ff.getlength(t)
                if mk and under:
                    self.ops.append(('r', xx, yy + size * 1.05, xx + tw + (sp if (t, fl) != ln[-1] and any(ln[ln.index((t, fl)) + 1][1]) else 0), yy + size * 1.05 + max(4, size // 16), mcol))
                xx += tw + sp
        self.add(eid, 'text', s, x, y, width, len(lines) * size * lh, src)
        return len(lines) * size * lh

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
            raise SystemExit(f'REFUSED: card {self.name} {W}x{H} is taller than 1.25 times its width')
        im = Image.new('RGB', (W, H), C['paper']); d = ImageDraw.Draw(im)
        for op in self.ops:
            if op[0] == 't':
                d.text((op[1], op[2]), op[3], font=op[4], fill=op[5], anchor='la')
            elif op[0] == 'r':
                d.rectangle([op[1], op[2], max(op[1], op[3] - 1), max(op[2], op[4] - 1)], fill=op[5])
            else:
                im.paste(Image.open(op[1]).convert('RGB').resize((op[4], op[5]), Image.LANCZOS), (round(op[2]), round(op[3])))
        for e in self.el:
            if e['y'] + e['h'] > H + 2:
                raise SystemExit(f'REFUSED: {e["id"]} runs past the foot')
        os.makedirs(P('cards'), exist_ok=True); os.makedirs(P('views'), exist_ok=True)
        out = P('cards', f'card_{self.name}.png'); im.save(out, optimize=True)
        for vw in (430, 390):
            im.resize((vw, round(H * vw / W)), Image.LANCZOS).save(P('views', f'card_{self.name}_{vw}.png'))
        with open(P('tables', 'elements.tsv' if ENTRY else f'elements_{self.name}.tsv'), 'w', encoding='utf-8') as f:
            cols = ['id', 'kind', 'text', 'x', 'y', 'w', 'h', 'source']
            f.write('\t'.join(cols) + '\n')
            for e in self.el:
                f.write('\t'.join(tn(str(e[c])).replace('\t', ' ') for c in cols) + '\n')
        print(self.name, W, H, os.path.relpath(out, ROOT))


def header(c, kicker, right, src):
    c.text('kicker', M, 110, kicker, 'sans', 76, 560, C['ink3'], src)
    f = font('sans', 76, 560); c.text('kicker_right', W - M - f.getlength(right), 110, right, 'sans', 76, 560, C['ink3'], src)
    c.rect('rule_top', M, 220, W - M, 224, C['line'], src, 'rule')


def sg2():
    st = rows('sg2_steps.tsv'); cn = {r['measure']: r['value'] for r in rows('sg2_counts.tsv')}
    c = Card('SG2'); FX = 'build/build_cards.py (fixed text)'
    header(c, "ANTHROPIC'S ASK, IN ITS OWN WORDS", '2023 TO DEC. 18, 2026', FX)
    y = 270
    y += c.para('headline', M, y, HEAD_SG2, 'serif', HS2, 700, C['ink'], W - 2 * M, FX, lh=1.12,
                marks=[HEAD_SG2_ACCENT], mcol=C['acc_t'])
    y += 30
    span = cn['whole years and months from the first sentence to the last']
    c.text('count', M, y, f'{span} from the first sentence to the last', 'sans', 80, 600, C['ink2'], ('sg2_counts.tsv', 'whole years and months', 'value'))
    y += 125
    X = M + 120; CW = W - M - X
    dots = []
    maxh = MAXH_SG2
    for s in st:
        k = int(s['step']); src = ('sg2_steps.tsv', f"step {k}", 'quote_on_card')
        dots.append(y + 40)
        c.rect(f'dot{k}', M + 18, y + 22, M + 68, y + 72, C['acc'], ('sg2_steps.tsv', f'step {k}', 'date'))
        c.text(f'date{k}', X, y, s['date_shown'].upper(), 'sans', 84, 700, C['acc_t'], ('sg2_steps.tsv', f'step {k}', 'date_shown'))
        who = 'Dario Amodei, CEO, to a Senate subcommittee' if k == 1 else 'Anthropic, on its website'
        fw = font('sans', 84, 700).getlength(s['date_shown'].upper())
        c.text(f'who{k}', X + fw + 40, y + 6, who, 'sans', 74, 450, C['ink2'], ('sg2_steps.tsv', f'step {k}', 'speaker'))
        y += G_DATE
        q = '“' + s['quote_on_card'] + '”'
        y += c.para(f'quote{k}', X, y, q, 'serif', 84, 500, C['ink'], CW, src, lh=1.2, marks=s['marked'].split('|'), mcol=C['acc_t'], mw=700, under=True)
        y += 34
        lab = {1: 'Written testimony of Dario Amodei, July 25, 2023, page 5 (judiciary.senate.gov)',
               2: 'Anthropic, “The need for transparency in Frontier AI,” July 7, 2025 (anthropic.com)',
               3: 'Anthropic, “Expanding our safeguards on AI research,” Dec. 18, 2026 (anthropic.com)'}[k]
        if s['crop_present'] == 'yes':
            w, h = c.image(f'crop{k}', P(s['crop']), X, y, CW, ('sg2_steps.tsv', f'step {k}', 'crop'), maxh=maxh[k])
            y += h + 18
        c.text(f'croplabel{k}', X, y, lab, 'sans', 66, 450, C['ink3'], ('sg2_steps.tsv', f'step {k}', 'document'))
        y += G_STEP
    c.rect('spine', M + 40, dots[0] + 40, M + 46, dots[-1], C['line'], FX, 'rule')
    c.ops.insert(0, c.ops.pop())   # the spine is drawn first, under the dots
    y -= 10
    c.text('foot', M, y, 'Sentences word for word; marks show the words the card stresses.', 'sans', 66, 450, C['ink3'], FX)
    c.render(round(y + 120))


def usd(x):
    return '$' + f'{round(float(x)):,}'


def sg3():
    b = rows('sg3_bill.tsv')[0]; fl = rows('sg3_filing.tsv')[0]; mo = rows('sg3_money.tsv')[0]
    c = Card('SG3'); FX = 'build/build_cards.py (fixed text)'
    header(c, 'A BILL, A LOBBYING REPORT, AND THE MONEY', 'S. 5061', FX)
    y = 270
    y += c.para('headline', M, y, HEAD_SG3,
                'serif', HS2, 700, C['ink'], W - 2 * M, FX, lh=1.12, marks=['21 days before its release.'], mcol=C['acc_t'])
    y += 50
    # 1. the bill
    c.text('n1', M, y, '1', 'serif', 110, 700, C['acc'], FX)
    X = M + 120; CW = W - M - X
    c.text('bill', X, y + 18, f"S. 5061, {b['short_title']}", 'sans', 84, 700, C['ink'], ('sg3_bill.tsv', 'S. 5061', 'short_title'))
    y += 120
    c.text('bill_who', X, y, 'Sponsor: Sen. Mark R. Warner (D-VA). Introduced July 21, 2026.', 'sans', 74, 450, C['ink2'], ('sg3_bill.tsv', 'S. 5061', 'sponsor; introduced'))
    y += 120
    y += c.para('duty', X, y, '“' + b['duty_on_card'] + '”', 'serif', 84, 500, C['ink'], CW, ('sg3_bill.tsv', 'S. 5061', 'duty_on_card'), lh=1.16,
                marks=b['marked'].split('|'), mcol=C['acc_t'], mw=700, under=True)
    y += 34
    w, h = c.image('crop_bill', P('crops', 'sg3_bill_s5061.png'), X, y, CW, ('sg3_bill.tsv', 'S. 5061', 'pdf_address'), maxh=MAXH_BILL)
    y += h + 18
    c.text('bill_label', X, y, 'S. 5061 as introduced, sec. 3(c), printed bill page 15 (govinfo.gov)', 'sans', 66, 450, C['ink3'], ('sg3_bill.tsv', 'S. 5061', 'pdf_page'))
    y += 95
    # 2. the report
    c.text('n2', M, y, '2', 'serif', 110, 700, C['acc'], FX)
    c.text('report', X, y + 18, "Anthropic's lobbying report, third quarter of 2026", 'sans', 84, 700, C['ink'], ('sg3_filing.tsv', fl['filing_uuid'], 'period'))
    y += 120
    c.text('report_who', X, y, 'Filed by Anthropic itself; posted Oct. 20, 2026 (lda.gov). It lists:', 'sans', 74, 450, C['ink2'], ('sg3_filing.tsv', fl['filing_uuid'], 'posted'))
    y += 120
    crop = P('crops', 'sg3_lda_report.png')
    if os.path.exists(crop):
        pass
    y += c.para('report_line', X, y, fl['line_on_card'], 'serif', 84, 500, C['ink'], CW, ('sg3_filing.tsv', fl['filing_uuid'], 'line_on_card'),
                lh=1.2, marks=[fl['marked']], mcol=C['acc_t'], mw=700, under=True)
    y += 34
    if os.path.exists(crop):
        w, h = c.image('crop_report', crop, X, y, CW, ('sg3_filing.tsv', fl['filing_uuid'], 'print_address'), maxh=MAXH_REPORT); y += h + 18
        c.text('report_label', X, y, "Anthropic's report, third quarter of 2026, its own page at lda.gov", 'sans', 66, 450, C['ink3'], ('sg3_filing.tsv', fl['filing_uuid'], 'print_address'))
        y += 66
    y += 75
    # 3. the money
    c.text('n3', M, y, '3', 'serif', 110, 700, C['acc'], FX)
    f = font('serif', 300, 700)
    c.text('total', X, y - 30, usd(mo['total']), 'serif', 260, 700, C['ink'], ('sg3_money.tsv', 'warner', 'total'))
    y += 255
    c.text('total_label', X, y, "from Anthropic's side to Mark Warner since Jan. 1, 2025", 'sans', 84, 600, C['ink'], ('sg3_money.tsv', 'warner', 'since'))
    y += 125
    names = [('Anthropic employees', 'employees'), ("Anthropic's PAC", 'anthropic_pac'), ("Lobbyists on Anthropic's reports", 'lobbyists')]
    for i, (nm, col) in enumerate(names):
        c.rect(f'sq{i}', X, y + 14, X + 56, y + 70, C['kinds'][i], ('sg3_money.tsv', 'warner', col))
        wn = c.text(f'kind{i}', X + 85, y, nm, 'sans', 78, 450, C['ink2'], FX)
        c.text(f'val{i}', X + 85 + wn + 30, y, usd(mo[col]), 'sans', 78, 700, C['ink'], ('sg3_money.tsv', 'warner', col))
        y += 98
    y += 30
    c.rect('rule_foot', M, y, W - M, y + 4, C['line'], FX, 'rule'); y += 40
    foot = ("Gifts since Jan. 1, 2025: employees, reports received through Dec. 9, 2026; Anthropic's PAC, its gifts through Sept. 30, 2026; "
            "lobbyists, their reports through June 30, 2026. A person's gift is that person's own money.")
    y += c.para('foot', M, y, foot, 'sans', 66, 450, C['ink3'], W - 2 * M, ('sg3_money.tsv', 'warner', 'employees_reports_through; pac_gifts_through; lobbyists_reports_through'), lh=1.3)
    c.render(round(y + 70))


if __name__ == '__main__':
    want = [a for a in sys.argv[1:] if a in ('SG2', 'SG3')] or ['SG2', 'SG3']
    if 'SG2' in want:
        sg2()
    if 'SG3' in want:
        sg3()
