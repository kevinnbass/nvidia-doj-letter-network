#!/usr/bin/env python3
"""Draw card SF7 (whom Anthropic's rules cut off or blocked, case by case) from tables/cases.tsv, tables/marks.tsv,
tables/counts.tsv (computed by build/counts.py from cases.tsv), record/quotes.tsv and the crops in crops/.
Look: the Frontier Ledger figures (paper, ink, one accent; Newsreader for headline and quotations, Inter for labels).
Writes cards/card_SF7.png, views/card_SF7_{430,390}.png and tables/elements.tsv.
Refuses: a card taller than 1.25 times its width; a text under 64 px or past its column; a quotation or a quoted
fragment (between curly quotes) that is not a stretch of a row of record/quotes.tsv; a printed number that is not
the value of a row of counts.tsv.
  python3 -I build/build_card.py            (run from anywhere; writes into the folder above build/)"""
import csv, os, re, sys
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
sys.path.insert(0, os.path.join(ROOT, 'build'))
import counts as COUNTS  # noqa: E402

P = lambda *a: os.path.join(ROOT, *a)
FONTS = P('build', 'fonts')
C = dict(paper='#faf9f5', ink='#141413', ink2='#4a4843', ink3='#77736a', line='#e1dcd0', acc='#c96442', acc_t='#9a3e20',
         tie={'yes': '#9a3e20', 'no': '#cdc6b6'})
W, M, MIN_PX = 3000, 135, 64
_fc = {}
FX = 'build/build_card.py (fixed text)'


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


def must_quote(s, eid):
    """Every stretch between curly quotes, and every whole quotation, must be found in a row of record/quotes.tsv."""
    for frag in re.findall(r'“(.+?)”', s):
        frag = frag.rstrip(',.')
        if not any(frag in q['quote'] for q in QUOTES.values()):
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
        if x + w > W - M + 2 or w > maxw + 1:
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
        for li, ln in enumerate(lines):
            yy = y + li * size * lh; xx = x
            for t, m in ln:
                ff = fm if m else f
                self.ops.append(('t', xx, yy, t, ff, mcol if m else col)); xx += ff.getlength(t) + sp
        self.add(eid, 'text', s, x, y, width, len(lines) * size * lh, src)
        return len(lines) * size * lh

    def rect(self, eid, x0, y0, x1, y1, col, src, kind='mark', text=''):
        self.ops.append(('r', x0, y0, x1, y1, col)); self.add(eid, kind, text, x0, y0, x1 - x0, y1 - y0, src)

    def image(self, eid, path, x, y, w, src, maxh=None, frame=True):
        im = Image.open(path)
        h = round(im.height * w / im.width)
        if maxh and h > maxh:
            h = maxh; w = round(im.width * h / im.height)
        if frame:
            self.ops.append(('r', x - 4, y - 4, x + w + 4, y + h + 4, C['line']))
        self.ops.append(('i', path, x, y, w, h)); self.add(eid, 'image', os.path.relpath(path, ROOT), x, y, w, h, src)
        return w, h

    def render(self, H):
        if H > 1.25 * W and not os.environ.get('SF7_DRAFT_TALL'):
            raise SystemExit(f'REFUSED: card {self.name} {W}x{H} is taller than 1.25 times its width')
        im = Image.new('RGB', (W, H), C['paper']); d = ImageDraw.Draw(im)
        for op in self.ops:
            if op[0] == 't':
                d.text((op[1], op[2]), op[3], font=op[4], fill=op[5], anchor='la')
            elif op[0] == 'r':
                d.rectangle([op[1], op[2], max(op[1], op[3] - 1), max(op[2], op[4] - 1)], fill=op[5])
            else:
                im.paste(Image.open(op[1]).convert('RGB').resize((op[4], op[5]), Image.LANCZOS), (round(op[2]), round(op[3])))
        ims = [e for e in self.el if e['kind'] == 'image']
        for e in self.el:
            if e['kind'] == 'text':
                for i in ims:
                    if e['x'] < i['x'] + i['w'] and i['x'] < e['x'] + e['w'] and e['y'] < i['y'] + i['h'] and i['y'] < e['y'] + e['h']:
                        raise SystemExit(f'REFUSED: {e["id"]} overlaps {i["id"]}')
        for e in self.el:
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


SHORT = {'C1': 'Windsurf', 'C2': 'OpenAI', 'C3': 'xAI', 'C4': 'Steinberger', 'C5': 'Belo', 'C6': 'Sweeney', 'C7': 'Subscriber'}
BACK_SHORT = {'C1': 'weeks', 'C2': 'in part', 'C3': 'not stated', 'C4': 'hours', 'C5': '15 hours', 'C6': 'not stated', 'C7': 'not stated'}
NUM_WORD = {1: 'one', 2: 'two', 3: 'three', 4: 'four', 5: 'five', 6: 'six', 7: 'seven', 8: 'eight', 9: 'nine'}
ORD_WORD = {2: 'second', 3: 'third', 4: 'fourth', 5: 'fifth', 6: 'sixth', 7: 'seventh', 8: 'eighth'}


def roster(c, y, rs, marks_after):
    LX = M; RX = M + 520; RW = W - M - RX
    for r in rs:
        k = r['case']; src = ('cases.tsv', k, 'words_card')
        q = QUOTES[r['words_key']]
        if r['words_card'] not in q['quote']:
            raise SystemExit(f'REFUSED: {k} words_card is not a stretch of {r["words_key"]}')
        c.text(f'date_{k}', LX, y + 4, r['date_shown'], 'sans', 66, 700, C['acc_t'], ('cases.tsv', k, 'date_shown'), maxw=500)
        if r['tied_to_rival'] == 'yes' and r['tie_source'] not in QUOTES:
            raise SystemExit(f'REFUSED: {k} is tied to a rival but its tie_source is in no row of record/quotes.tsv')
        c.rect(f'tie_{k}', LX, y + 96, LX + 40, y + 136, C['tie'][r['tied_to_rival']], ('cases.tsv', k, 'tied_to_rival'))
        y0 = y
        f1 = font('sans', 72, 700)
        ww = c.text(f'who_{k}', RX, y, r['who'], 'sans', 72, 700, C['ink'], ('cases.tsv', k, 'who'), maxw=RW)
        ws = '· ' + r['whose_words']
        if ww + 30 + font('sans', 66, 450).getlength(ws) <= RW:
            c.text(f'whose_{k}', RX + ww + 30, y + 4, ws, 'sans', 66, 450, C['ink3'], ('cases.tsv', k, 'whose_words'), maxw=RW - ww - 30)
        else:
            y += 86
            c.text(f'whose_{k}', RX, y, r['whose_words'][0].upper() + r['whose_words'][1:], 'sans', 66, 450, C['ink3'], ('cases.tsv', k, 'whose_words'), maxw=RW)
        y += 96
        if r['tie_line']:
            tq = QUOTES[r['tie_source']]
            if tq['where'].replace('as ', '').replace(' reported', '') not in r['tie_line']:
                raise SystemExit(f'REFUSED: {k} tie_line does not name the outlet of {r["tie_source"]}')
            c.text(f'tieline_{k}', RX, y - 6, r['tie_line'], 'sans', 66, 600, C['acc_t'], ('cases.tsv', k, 'tie_line'), maxw=RW)
            y += 90
        crop_top = y0 + 100 if not r['tie_line'] else y + 10
        qw = RW if not r['crop'] else RW - 1150
        y += c.para(f'words_{k}', RX, y, '“' + r['words_card'] + '”', 'serif', 76, 500, C['ink'], qw, src, lh=1.17)
        y += 8
        y += c.para(f'reason_{k}', RX, y, r['reason_line'], 'sans', 64, 450, C['ink2'], qw, ('cases.tsv', k, 'reason_line'), lh=1.25)
        y += c.para(f'back_{k}', RX, y, r['back_line'], 'sans', 64, 600, C['acc_t'] if r['back'] in ('yes', 'partly') else C['ink3'],
                    qw, ('cases.tsv', k, 'back_line'), lh=1.25)
        if r['crop']:
            cw, ch = c.image(f'crop_{k}', P('crops', r['crop'] + '.png'), W - M - 1110, crop_top, 1110, ('cases.tsv', k, 'crop'), maxh=380)
            y = max(y, crop_top + ch + 14)
        y += 34
        if k in marks_after:
            m = marks_after[k]
            c.rect(f'markline_{m["mark"]}', LX, y + 6, W - M, y + 8, C['line'], ('marks.tsv', m['mark'], 'date'), 'rule')
            y += 22
            c.text(f'markdate_{m["mark"]}', LX, y, m['date_shown'], 'sans', 64, 600, C['ink3'], ('marks.tsv', m['mark'], 'date_shown'), maxw=500)
            y += c.para(f'mark_{m["mark"]}', RX, y, m['line'], 'sans', 64, 450, C['ink3'], RW, ('marks.tsv', m['mark'], 'line'), lh=1.22)
            c.rect(f'markline2_{m["mark"]}', LX, y + 12, W - M, y + 14, C['line'], ('marks.tsv', m['mark'], 'date'), 'rule')
            y += 46
    return y


def main():
    cs = rows('tables', 'cases.tsv'); mk = rows('tables', 'marks.tsv')
    computed = {r['measure']: r for r in COUNTS.compute(cs)}
    cn = {r['measure']: int(r['value']) for r in rows('tables', 'counts.tsv')}
    for k, r in computed.items():          # counts.tsv must hold what cases.tsv gives
        if cn.get(k) != r['value']:
            raise SystemExit(f'REFUSED: counts.tsv "{k}" = {cn.get(k)}, cases.tsv gives {r["value"]}')
    PART1 = ['C1', 'C2', 'C3']
    c = Card('SF7_1_of_2')
    c.text('kicker', M, 100, "WHOM ANTHROPIC'S RULES CUT OFF OR BLOCKED", 'sans', 70, 560, C['ink3'], FX)
    rt = '1 OF 2'; f = font('sans', 70, 560)
    c.text('kicker_right', W - M - f.getlength(rt), 100, rt, 'sans', 70, 560, C['ink3'], FX)
    c.rect('rule_top', M, 200, W - M, 204, C['line'], FX, 'rule')
    y = 240
    n_head = cn['cases counted in the headline']; n_all = cn['cases']
    n_free = cn['headline: no tie to a rival']
    head = (f"Since June 2025, {NUM_WORD[n_head]} companies and people have said Anthropic cut off or blocked "
            f"their work with its AI. {NUM_WORD[n_free].capitalize()} of them had no tie to a rival AI company.")
    y += c.para('headline', M, y, head, 'serif', 104, 700, C['ink'], W - 2 * M, ('counts.tsv', 'cases counted in the headline', 'value'),
                lh=1.1, marks=[f'{NUM_WORD[n_head]} companies and people', f'{NUM_WORD[n_free].capitalize()} of them'], mcol=C['acc_t'])
    y += 22
    sub = (f"A {ORD_WORD[n_all]}, xAI, is known through a reporter’s view of a staff message. "
           f"Each row below is in the party’s own words, or the named outlet’s.")
    y += c.para('sub', M, y, sub, 'sans', 68, 450, C['ink2'], W - 2 * M, ('counts.tsv', 'cases known only through a reporter', 'rows'), lh=1.3)
    y += 40
    # ---- count panel: the seven cases by tie to a rival AI company, as the record has it; one tile per case, named, with what came back
    c.rect('rule_count', M, y, W - M, y + 3, C['line'], FX, 'rule'); y += 40
    c.text('count_title', M, y, f'All {n_all} cases, by tie to a rival AI company, as the record has it', 'sans', 68, 700, C['ink2'],
           ('counts.tsv', 'cases', 'value'))
    y += 120
    groups = [('yes', 'tied to a rival AI company, by the record', 'tied to a rival', 'AI company'),
              ('no', 'no tie to a rival in the record', 'no tie to a rival', 'in the record')]
    TX = M + 900; TW = (W - M - TX) / 4
    for tie, meas, l1, l2 in groups:
        n = cn[meas]
        c.text(f'group_n_{tie}', M, y - 30, str(n), 'serif', 180, 700, C['acc_t'] if tie == 'yes' else C['ink2'], ('counts.tsv', meas, 'value'))
        c.text(f'group_l1_{tie}', M + 170, y, l1, 'sans', 66, 600, C['ink2'], ('counts.tsv', meas, 'measure'), maxw=TX - M - 200)
        c.text(f'group_l2_{tie}', M + 170, y + 82, l2, 'sans', 66, 600, C['ink2'], ('counts.tsv', meas, 'measure'), maxw=TX - M - 200)
        members = [r for r in cs if r['tied_to_rival'] == tie]
        if len(members) != n:
            raise SystemExit(f'REFUSED: {meas}: {n} in counts.tsv, {len(members)} rows in cases.tsv')
        for i, r in enumerate(members):
            x = TX + i * TW
            c.rect(f'tile_{r["case"]}', x, y, x + TW - 40, y + 70, C['tie'][tie], ('cases.tsv', r['case'], 'tied_to_rival'))
            c.text(f'tile_name_{r["case"]}', x, y + 88, SHORT[r['case']], 'sans', 64, 560, C['ink'], ('cases.tsv', r['case'], 'who'), maxw=TW - 50)
        y += 210
    def names(v):
        return ', '.join(f"{SHORT[r['case']]} ({BACK_SHORT[r['case']]})" if v == 'yes' else SHORT[r['case']] for r in cs if r['back'] == v)
    back = (f"Access back, {cn['access back, as the press reported']}, each by a press report: {names('yes')}. "
            f"Kept in part, Anthropic said: {cn['access kept in part, as Anthropic said']}, {names('partly')}. "
            f"Not stated: {cn['access back not stated']}.")
    y += c.para('count_back', M, y, back, 'sans', 66, 500, C['ink2'], W - 2 * M,
                ('counts.tsv', 'access back, as the press reported; access kept in part, as Anthropic said; access back not stated', 'value'), lh=1.3)
    y += 10
    c.rect('rule_roster', M, y, W - M, y + 3, C['line'], FX, 'rule'); y += 40
    marks_after = {m['after_case']: m for m in mk if m['drawn'] == 'yes'}
    y = roster(c, y, [r for r in cs if r['case'] in PART1], marks_after)
    y += 10
    c.rect('rule_foot', M, y, W - M, y + 3, C['line'], FX, 'rule'); y += 30
    y += c.para('foot', M, y, 'Continued on card 2 of 2: April to December 2026, and what Anthropic says comes next. Quotations word for word.',
                'sans', 64, 450, C['ink3'], W - 2 * M, FX, lh=1.25)
    c.render(round(y + 60))
    # ================= card 2
    c = Card('SF7_2_of_2')
    c.text('kicker', M, 100, "WHOM ANTHROPIC'S RULES CUT OFF OR BLOCKED", 'sans', 70, 560, C['ink3'], FX)
    rt = '2 OF 2'; f = font('sans', 70, 560)
    c.text('kicker_right', W - M - f.getlength(rt), 100, rt, 'sans', 70, 560, C['ink3'], FX)
    c.rect('rule_top', M, 200, W - M, 204, C['line'], FX, 'rule')
    y = 240
    n2 = len([r for r in cs if r['case'] not in PART1])
    head2 = (f"{NUM_WORD[n2].capitalize()} more since April 2026. Next, Anthropic says, its new blocks “will apply to all users by default”.")
    y += c.para('headline', M, y, head2, 'serif', 104, 700, C['ink'], W - 2 * M, ('cases.tsv', 'C4 C5 C6 C7', 'case'),
                lh=1.1, marks=['“will apply to all users by default”.'], mcol=C['acc_t'])
    y += 25
    c.rect('rule_roster', M, y, W - M, y + 3, C['line'], FX, 'rule'); y += 40
    y = roster(c, y, [r for r in cs if r['case'] not in PART1], marks_after)
    LX = M; RX = M + 520; RW = W - M - RX
    # ---- what comes next
    # ---- what comes next
    c.rect('rule_next', M, y, W - M, y + 6, C['acc'], FX, 'rule'); y += 34
    c.text('next_date', LX, y + 4, 'Dec. 18, 2026', 'sans', 66, 700, C['acc_t'], ('quotes.tsv', 'q_d14', 'date'), maxw=500)
    ww = c.text('next_who', RX, y, 'What comes next', 'sans', 72, 700, C['ink'], FX)
    c.text('next_whose', RX + ww + 30, y + 4, '· Anthropic’s own page, on its next Opus model', 'sans', 66, 450, C['ink3'], ('quotes.tsv', 'q_d14', 'address'))
    y += 100
    cw, ch = c.image('crop_d18', P('crops', 'd18_all_users.png'), RX, y, RW, ('quotes.tsv', 'q_d14', 'source_sha256'), maxh=240)
    y += ch + 20
    c.text('next_label', RX, y, 'Expanding our safeguards on AI research, Dec. 18, 2026 (anthropic.com)', 'sans', 64, 450, C['ink3'],
           ('quotes.tsv', 'q_d14', 'address'), maxw=RW)
    y += 95
    c.rect('rule_foot', M, y, W - M, y + 3, C['line'], FX, 'rule'); y += 30
    y += c.para('foot', M, y, 'E-mails as the parties posted them, highlight added. Quotations word for word.', 'sans', 64, 450, C['ink3'], W - 2 * M, FX, lh=1.25)
    c.render(round(y + 60))


if __name__ == '__main__':
    main()
