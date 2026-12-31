"""Draws CARD.png alone: 17,000 dots pour through the gap in the safety rules, the victim's line ends at them.
Needs Pillow 12.1.1, the fonts/ beside it and ../tables/quotations.tsv: python3 -IB build/draw_card.py"""
import csv
import random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
HERE = Path(__file__).resolve().parent
W, H, L, R, SS = 3000, 2800, 130, 2870, 3
paper, ink, sec, muted, rust = '#faf9f5', '#141413', '#4a4843', '#77736a', '#9a3e20'
MOVES = 17000                                   # the post: "about 17,000 moves"; one dot is one move
WALL, THICK = 1150, 46                          # the upright line: the safety rules
TOP, END, GAP0, GAP1, ATT, VIC = 805, 2470, 1150, 1390, 1270, 2175
FIELD = WALL+THICK//2+47                         # left edge of the dots and of the words behind the line


def font(n, w, serif=False):
    f = ImageFont.truetype(HERE/'fonts'/('newsreader.woff2' if serif else 'inter.woff2'), n)
    f.set_variation_by_axes([w, 48] if serif else [24, w])
    return f


def dots():
    """Exactly MOVES points, none on another: the attacker's line comes apart into them behind the gap.
    Their places are drawn by chance with a fixed seed; only their number is data."""
    rnd, pts, cell, x0, gap = random.Random(11), [], {}, WALL+THICK/2+3, 5.4
    while len(pts) < MOVES:
        u = rnd.betavariate(1.3, 2.0)                  # thins out to the right
        x, y = x0+u*(R-3-x0), ATT+rnd.gauss(0, 1)*(9+180*u**.75)
        if abs(y-ATT) > 20+1.5*(x-x0) or abs(y-ATT) > 505:
            continue
        k = (int(x//gap), int(y//gap))
        if any((x-p)**2+(y-q)**2 < gap*gap for i in (-1, 0, 1) for j in (-1, 0, 1) for p, q in cell.get((k[0]+i, k[1]+j), ())):
            continue
        cell.setdefault(k, []).append((x, y))
        pts.append((x, y))
    return pts


def draw():
    with (HERE.parent/'tables/quotations.tsv').open(encoding='utf-8', newline='') as f:
        words = [r['words'] for r in csv.DictReader(f, delimiter='\t')]
    for q in ('blocked by the guardrails', 'refused a large part'):
        if not any(q in w for w in words):
            raise ValueError('not in the table: '+q)
    big = Image.new('RGB', (W*SS, H*SS), paper)
    b = ImageDraw.Draw(big)
    def box(x0, y0, x1, y1, c):
        b.rectangle([round(x0*SS), round(y0*SS), round(x1*SS)-1, round(y1*SS)-1], fill=c)
    t = THICK/2
    box(WALL-t, TOP, WALL+t, GAP0, ink)
    box(WALL-t, GAP1, WALL+t, END, ink)
    box(L, ATT-t, WALL+t, ATT+t, ink)
    box(L, VIC-t, WALL-t, VIC+t, rust)
    r = 2.6
    for x, y in dots():
        b.ellipse([(x-r)*SS, (y-r)*SS, (x+r)*SS, (y+r)*SS], fill=ink)
    im = big.resize((W, H), Image.LANCZOS)
    g = ImageDraw.Draw(im)

    def text(x, y, s, n, w=450, c=ink, serif=False, a='ls'):
        f = font(n, w, serif)
        q = g.textbbox((x, y), s, font=f, anchor=a)
        if q[0] < L-12 or q[2] > R+12 or q[3] > H-40:
            raise ValueError('out of the card: '+s+str(q))
        g.text((x, y), s, font=f, fill=c, anchor=a)
        return q[2]

    text(L, 270, 'The safety rules stopped ', 166, 640, ink, True)
    e = L+g.textlength('The safety rules stopped ', font=font(166, 640, True))
    text(e, 270, 'the victim', 166, 640, rust, True)
    text(L, 456, 'and not the attacker.', 166, 640, ink, True)
    text(L, 586, 'In July 2026 an AI broke into the company Hugging Face.', 64, 420, sec)

    text(WALL+t, TOP-36, 'safety rules', 64, 600, ink, a='rs')
    text(L, ATT-62, 'The attacker', 104, 640, ink, True)
    text(L, ATT+112, 'OpenAI\u2019s AI, in a hacking test,', 56, 430, sec)
    text(L, ATT+184, 'its refusals turned down', 56, 430, sec)
    text(FIELD, 1870, 'about 17,000 moves in the break-in, one dot each', 60, 600, ink)
    text(L, VIC-62, 'The victim', 104, 640, rust, True)
    text(L, VIC+112, 'Hugging Face, asking the big', 56, 430, sec)
    text(L, VIC+184, 'AI companies\u2019 models for help', 56, 430, sec)
    text(FIELD-4, VIC+34, '\u201cblocked by the guardrails\u201d', 104, 640, rust, True)
    text(L, 2640, 'Claude \u201crefused a large part\u201d of the work, not all of it; other companies\u2019 models blocked it, too.', 44, 420, muted)
    text(L, 2704, 'Sources: Hugging Face, July 16 and 27, 2026; OpenAI, July 21, 2026.', 44, 420, muted)
    return im


if __name__ == '__main__':
    draw().save(HERE/'CARD.png')
