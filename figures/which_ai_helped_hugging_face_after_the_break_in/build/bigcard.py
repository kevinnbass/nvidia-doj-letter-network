"""bigcard.py card.json OUT.png : draws a card with ONE point: the paper's own passage with its key words marked yellow, or one comparison in bars, under a title that says it.
card.json:
 title    the point, at most 12 words; the part between *stars* is red
 sub      one line: who, when
 passage  [ {"label": "", "text": "the paper's words with ==the key words=="} or {"label": "", "crop": "crops/x.png", "yellow": [[left, top, right, bottom]]} ]   one, at most two
 bars     {"head": "", "rows": [{"name": "", "value": 1.0, "label": "$1 million", "red": true}]}   at most twelve rows, one scale from zero
 number   {"big": "56 cents", "line": "what it is"}   one, only together with a passage
 foot     [lines, small]   the limit without which the card would mislead, then the source
It refuses what doesn't fit; sizes and line breaks are its own work. The same file always gives the same picture."""
import json, re, sys
from functools import lru_cache
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFont
HERE = Path(__file__).resolve().parent
W, L, R = 3000, 110, 2890
PAPER, INK, SEC, RULE, RUST, YELLOW, GRAY = '#faf9f5', '#141413', '#4a4843', '#cfc9bb', '#9a3e20', '#ffe27a', '#c4beb0'


@lru_cache(None)
def font(n, w, serif=False):
    f = ImageFont.truetype(str(HERE/'fonts'/('newsreader.woff2' if serif else 'inter.woff2')), n)
    f.set_variation_by_axes([w, 48] if serif else [24, w])
    return f


def words(s, mark):
    """the words of a text, each with: does it stand between two marks"""
    out, on = [], False
    for i, part in enumerate(s.split(mark)):
        glue = bool(out) and part and not part[0].isspace() and not s.split(mark)[i-1][-1:].isspace()
        for k, w in enumerate(part.split()):
            out.append([w, i % 2 == 1, glue and k == 0])
    return out


def curl(o):
    """straight marks of the keyboard become the printer's, in everything that is typeset"""
    if isinstance(o, str):
        o = re.sub(r'(^|[\s(\[*=\u2014-])"', '\\1\u201c', o).replace('"', '\u201d')
        return re.sub(r"(^|[\s(\[*=\u201c])'(?=\w)(?!\d\ds?\b)", '\\1\u2018', o).replace("'", '\u2019')
    if isinstance(o, list):
        return [curl(x) for x in o]
    if isinstance(o, dict):
        return {k: v if k == 'crop' else curl(v) for k, v in o.items()}
    return o


def even(ws, f, width):
    """as many lines as needed, broken so that no line stays nearly empty"""
    rs = lines(ws, f, width)
    if not rs or len(rs) < 2:
        return rs
    lo, hi = width*0.5, width
    for _ in range(12):
        m = (lo+hi)/2
        q = lines(ws, f, m)
        if q and len(q) == len(rs):
            hi = m
        else:
            lo = m
    return lines(ws, f, hi)


def lines(ws, f, width):
    rows, row, x = [], [], 0
    sp = f.getlength(' ')
    k = 0
    while k < len(ws):
        group = [ws[k]]
        while k+1 < len(ws) and ws[k+1][2]:
            k += 1
            group.append(ws[k])
        k += 1
        n = sum(f.getlength(w[0]) for w in group)
        if n > width:
            return None
        if row and x+sp+n > width:
            rows.append(row)
            row, x = [], 0
        if row:
            x += sp
        for w in group:
            row.append((x, w[0], w[1], f.getlength(w[0])))
            x += f.getlength(w[0])
    return rows+[row]


class Card:
    def __init__(self, d):
        self.d, self.ops, self.y, self.small = d, [], 0, []

    def rows(self, rs, f, x, lead, c=INK, red=None, mark=False, top=None):
        a, b = f.getmetrics()
        y = self.y if top is None else top
        for r in rs:
            y += lead
            if mark:
                run = None
                for px, w, on, n in r+[(0, '', False, 0)]:
                    if on:
                        run = [px if run is None else run[0], px+n]
                    elif run:
                        self.ops.append(('box', (x+run[0]-10, y-a*0.80, x+run[1]+10, y+b*0.80), YELLOW))
                        run = None
            for px, w, on, n in r:
                self.ops.append(('text', (x+px, y), w, f, red if (on and red) else c))
        if top is None:
            self.y = y
        return y

    def fit(self, s, mark, sizes, w, serif, width, most):
        if most == 2 and not serif:                                # a small line stands on ONE line where it can
            for n in sizes:
                rs = lines(words(s, mark), font(n, w, serif), width)
                if rs and len(rs) == 1:
                    return font(n, w, serif), rs, n
        for n in sizes:
            f = font(n, w, serif)
            rs = lines(words(s, mark), f, width)
            if rs and len(rs) <= most:
                return f, rs, n
        raise SystemExit(f'DOES NOT FIT, make it shorter: {s[:90]}')

    def build(self, room):
        d = self.d
        self.ops, self.y = [], 60
        f, rs, n = self.fit(d['title'], '*', range(200, 139, -4), 650, True, R-L, 3)
        for m in range(n-4, 155, -4):                              # one line less at a letter that is only a little smaller
            q = lines(words(d['title'], '*'), font(m, 650, True), R-L)
            if q and len(q) < len(rs):
                f, rs, n = font(m, 650, True), q, m
                break
        rs = even(words(d['title'], '*'), f, R-L)
        self.rows(rs, f, L, round(n*1.04), red=RUST)
        if d.get('sub'):
            f, rs, n = self.fit(d['sub'], '\0', range(68, 53, -2), 520, False, R-L, 2)
            self.y += 34
            self.rows(rs, f, L, round(n*1.3), SEC)
        self.y += 70
        if d.get('number'):
            f, rs, n = self.fit(d['number']['big'], '\0', range(420, 219, -10), 650, True, R-L, 1)
            self.rows(rs, f, L, round(n*0.86), RUST)
            f, rs, n = self.fit(d['number']['line'], '\0', range(76, 55, -2), 560, False, R-L, 2)
            self.y += 26
            self.rows(rs, f, L, round(n*1.28))
            self.y += 66
        P = d.get('passage', [])
        for p in P:
            if p.get('label'):
                f, rs, n = self.fit(p['label'], '\0', range(66, 53, -2), 620, False, R-L, 2)
                self.rows(rs, f, L, round(n*1.28))
                self.y += 30
            if 'text' in p:
                f = font(p['_n'], 480, True)
                rs = lines(words(p['text'], '=='), f, R-L-140)
                t = self.y
                y = self.rows(rs, f, L+70, round(p['_n']*1.30), mark=True, top=t+26)
                self.ops.insert(0, ('frame', (L, t, R, y+72)))
                self.y = y+72
            else:
                im = Image.open(self.base/p['crop']).convert('RGB')
                for b in p.get('yellow', []):
                    part = im.crop(tuple(b))
                    im.paste(ImageChops.multiply(part, Image.new('RGB', part.size, YELLOW)), tuple(b))
                k = (R-L-100)/im.width
                im = im.resize((round(im.width*k), round(im.height*k)), Image.Resampling.LANCZOS)
                self.ops.insert(0, ('frame', (L, self.y, R, self.y+im.height+100)))
                self.ops.append(('paste', (L+50, round(self.y+50)), im))
                self.y += im.height+100
            self.y += 56
        B = d.get('bars')
        if B:
            if B.get('head'):
                f, rs, n = self.fit(B['head'], '\0', range(66, 53, -2), 620, False, R-L, 2)
                self.rows(rs, f, L, round(n*1.28))
                self.y += 40
            h = room or 150
            nf = next((font(n, 600) for n in range(min(84, round(h*0.52)), 45, -2) if max(font(n, 600).getlength(r['name']) for r in B['rows']) <= 1050), None)
            if not nf:
                raise SystemExit('A NAME OF A BAR IS TOO LONG, make it shorter')
            vf = font(min(110, round(h*0.62)), 650, True)
            nw = max(nf.getlength(r['name']) for r in B['rows'])
            vw = max(vf.getlength(r['label']) for r in B['rows'])
            x0 = L+nw+36
            big = max(r['value'] for r in B['rows'])
            for r in B['rows']:
                c = RUST if r.get('red') else GRAY
                x1 = x0+max(6, (R-vw-30-x0)*r['value']/big)
                self.ops.append(('box', (x0, self.y+h*0.12, x1, self.y+h*0.88), c))
                self.ops.append(('mid', (x0-36, self.y+h/2), r['name'], nf, RUST if r.get('red') else INK, 'rm'))
                self.ops.append(('mid', (x1+30, self.y+h/2), r['label'], vf, RUST if r.get('red') else INK, 'lm'))
                self.y += h
            self.y += 40
        for i, s in enumerate(d.get('foot', [])):
            f = font(48, 500)
            rs = lines(words(s, '\0'), f, R-L)
            if i == 0:
                self.y += 6
            self.rows(rs, f, L, 63, SEC)
        self.y += 74
        return self.y

    def draw(self, base):
        self.base = base
        d = self.d
        T = [p for p in d.get('passage', []) if 'text' in p]
        best = None
        if T:                                                    # the largest letters with which the card stays squarish
            for n in range(150, 65, -3):
                for p in T:
                    p['_n'] = n
                if all(lines(words(p['text'], '=='), font(n, 480, True), R-L-140) for p in T) and self.build(None) <= 3300:
                    best = n
                    break
            if not best:
                raise SystemExit('THE PASSAGE IS TOO LONG: at 66 pixels it still makes the card too tall; take the sentence that carries the point')
        elif d.get('bars'):
            k = len(d['bars']['rows'])
            for h in range(300, 95, -5):
                if self.build(h) <= 3000:
                    best = h
                    break
            if not best:
                raise SystemExit('TOO MANY BARS')
        y = self.build(None if T or not d.get('bars') else best)
        if y > 3600:
            raise SystemExit(f'TOO TALL, {round(y)} pixels: cut the crop to the lines that carry the point')
        im = Image.new('RGB', (W, round(y)), PAPER)
        g = ImageDraw.Draw(im)
        for o in [o for o in self.ops if o[0] == 'frame']+[o for o in self.ops if o[0] == 'box']+[o for o in self.ops if o[0] not in ('frame', 'box')]:
            if o[0] == 'frame':
                g.rectangle(o[1], fill='white', outline=RULE, width=4)
            elif o[0] == 'box':
                g.rectangle(o[1], fill=o[2])
            elif o[0] == 'text':
                g.text(o[1], o[2], font=o[3], fill=o[4], anchor='ls')
            elif o[0] == 'mid':
                g.text(o[1], o[2], font=o[3], fill=o[4], anchor=o[5])
            else:
                im.paste(o[2], o[1])
        return im, best


def rules(d):
    bad = []
    t = d['title'].replace('*', '')
    if len(t.split()) > 12:
        bad.append(f'the title has {len(t.split())} words, at most 12')
    if not (d.get('passage') or d.get('bars')):
        bad.append('neither a passage nor bars: a card shows something real')
    if len(d.get('passage', [])) > 2 or d.get('bars') and len(d.get('passage', [])) > 1:
        bad.append('too many parts: one passage, or two that answer each other, or bars with one passage')
    if d.get('number') and (d.get('bars') or len(d.get('passage', [])) != 1):
        bad.append('a big number stands only over ONE passage')
    if d.get('bars') and len(d['bars']['rows']) > 12:
        bad.append('more than twelve bars')
    for p in d.get('passage', []):
        if 'crop' in p and not p.get('says'):
            bad.append('a crop needs "says": its words, typed, with ==marks==')
        if 'text' in p and '==' not in p['text'] or 'crop' in p and not p.get('yellow'):
            bad.append('a passage without its key words marked')
        if 'text' in p and sum(len(w[0])+1 for w in words(p['text'], '==') if w[1]) > 0.7*len(p['text']):
            bad.append('almost the whole passage is marked, mark the words that carry the point')
    if sum(len(s) for s in d.get('foot', [])) > 420:
        bad.append('the foot is longer than 420 characters')
    if any(c in json.dumps(d, ensure_ascii=False) for c in '\u2192\u2713\u2717'):
        bad.append('arrows and ticks are out')
    return bad


def alt(d):
    """the card in words, made from the same file"""
    o = [d['title'].replace('*', '').rstrip('.')+'.', d.get('sub', '')]
    if d.get('number'):
        o.append(d['number']['big']+' '+d['number']['line'].rstrip('.')+'.')
    for p in d.get('passage', []):
        s = p.get('text') or p.get('says', '')
        k = [x.strip() for x in s.split('==')[1::2]]
        o.append((p['label'].rstrip('.:')+': ' if p.get('label') else 'The passage: ')+'"'+s.replace('==', '')+'"'+(' Marked yellow: "'+'", "'.join(k)+'".' if k else ''))
    if d.get('bars'):
        o.append((d['bars'].get('head', 'Bars').rstrip('.:'))+': '+'; '.join(r['name']+' '+r['label'] for r in d['bars']['rows'])+'.')
    return '\n'.join(x for x in o+d.get('foot', []) if x)+'\n'


if __name__ == '__main__':
    src = Path(sys.argv[1]).resolve()
    d = json.loads(src.read_text(encoding='utf-8'))
    bad = rules(d)
    if bad:
        raise SystemExit('REFUSED: '+'; '.join(bad))
    im, n = Card(curl(d)).draw(src.parent)
    out = Path(sys.argv[2])
    im.save(out)
    for w in (390, 1000):
        im.resize((w, round(im.height*w/W)), Image.Resampling.LANCZOS).save(out.with_name(f'{out.stem}_{w}.png'))
    out.with_name('ALT.txt').write_text(alt(d), encoding='utf-8')
    print('ok', im.size, 'letters or bars', n)
