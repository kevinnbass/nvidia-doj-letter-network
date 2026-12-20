#!/usr/bin/env python3
"""Draw the three figures from the published tables and short source crops.
Run in the entry directory with python3 -I -B build/card.py .
"""
import argparse
import csv
from functools import lru_cache
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

PAPER, INK, SECOND, MUTED, HAIR = '#faf9f5', '#141413', '#4a4843', '#77736a', '#e1dcd0'
ADD, CUT, ACCENT = '#31736b', '#b04130', '#c96442'
FACES = {'r': ('inter', 400), 'm': ('inter', 550), 'b': ('inter', 660),
         'h': ('newsreader', 620), 'n': ('newsreader', 660)}
W, H, M, MIN = 3000, 3750, 135, 72
R, COL = W-M, W-2*M
FILES = ['card_1_what_anthropic_asked_of_ai_rules_year_by_year.png',
         'card_2_after_2024_what_it_opposed_and_what_it_asked_for.png',
         'card_3_2024_the_letter_and_the_rest_of_the_year.png']
LAYOUT = []
ROOT = Path(__file__).resolve().parents[1]


def read(file):
    with (ROOT / file).open(encoding='utf-8') as f:
        return list(csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE))


def num(key):
    return COUNTS[key]


@lru_cache(None)
def face(name, size):
    family, weight = FACES[name]
    f = ImageFont.truetype(str(ROOT / f'build/fonts/{family}.woff2'), size)
    f.set_variation_by_axes([weight if a['name'] == b'Weight' else min(a['maximum'], 32)
                             for a in f.get_variation_axes()])
    return f


def width(s, k, size):
    return round(face(k, size).getlength(s))


def box_overlaps(a, b):
    x, y, w, h = a
    xx, yy, ww, hh = b
    return x < xx+ww and xx < x+w and y < yy+hh and yy < y+h


class Card:
    def __init__(self, number):
        self.name = FILES[number-1]
        self.im = Image.new('RGB', (W, H), PAPER)
        self.draw = ImageDraw.Draw(self.im)
        self.placed = []
        self.line(M, 84, 'ANTHROPIC   /   SELECTED AI POLICY POSITIONS   /   2023–26', 'm', 72, MUTED)
        self.right(R, 84, f'{number}  /  {len(FILES)}', 'b', 72, SECOND)
        self.rule(188)

    def place(self, kind, x, y, w, h, size, text, link=''):
        xywh = (int(x), int(y), int(w), int(h))
        if x < M-7 or x+w > R+7 or y < 0 or y+h > H-45:
            raise ValueError(f'{self.name} outside margin at {xywh}, {text}')
        for box, label in self.placed:
            if box_overlaps(xywh, box):
                raise ValueError(f'{self.name} overlap at {xywh}, {text} with {box}, {label}')
        self.placed.append((xywh, text))
        LAYOUT.append([self.name, kind, int(x), int(y), size, text, int(w), int(h), link])

    def line(self, x, y, s, k='r', size=82, color=INK, *, maxw=None, ref=''):
        if not s or '\t' in s or '\n' in s:
            raise ValueError(s)
        while size >= MIN:
            f = face(k, size)
            left, top, right, bottom = f.getbbox(s, anchor='lt')
            if maxw is None or right-left <= maxw:
                break
            size -= 1
        if size < MIN:
            raise ValueError(f'{s!r} too wide at {MIN}, needs {right-left} vs {maxw}')
        # Put the visible top of each row at y, with a common top for adjacent columns.
        self.place('text', x+left, y+top, right-left, bottom-top, size, s, ref)
        self.draw.text((x, y), s, font=f, fill=color, anchor='lt')
        return right

    def right(self, x, y, s, k, size, color=INK):
        self.line(x-width(s, k, size), y, s, k, size, color)

    def para(self, y, s, k='r', size=80, color=SECOND, *, x=M, w=COL, leading=1.20, ref=''):
        lines = []
        for word in s.split():
            if not lines or width(lines[-1]+' '+word, k, size) > w-6:
                lines.append(word)
            else:
                lines[-1] += ' '+word
        for line in lines:
            self.line(x, y, line, k, size, color, ref=ref)
            y += round(size*leading)
        return y

    def rule(self, y):
        self.place('rule', M, y, COL, 4, 4, HAIR)
        self.draw.rectangle([M, y, R-1, y+3], fill=HAIR)

    def mark(self, x, y, size, color, ref='', outlined=False, kind='mark'):
        pad = 9 if outlined else 0
        self.place(kind, x-pad, y-pad, size+2*pad, size+2*pad, size, color+(' outlined' if outlined else ''), ref)
        self.draw.rectangle([x, y, x+size-1, y+size-1], fill=color)
        if outlined:
            self.draw.rectangle([x-pad, y-pad, x+size-1+pad, y+size-1+pad], outline=INK, width=5)

    def crop(self, name, x, y, w):
        p = ROOT / 'crops' / name
        meta = json.loads(p.with_suffix('.json').read_text())
        data = p.with_suffix('.png')
        assert hashlib.sha256(data.read_bytes()).hexdigest() == meta['png_sha256']
        assert self.name == FILES[int(meta['card'])-1]
        assert meta['phrase'].replace('“','"').replace('”','"') in CLAIMS[meta['claim']].replace('“','"').replace('”','"')
        im = Image.open(data)
        h = round(im.height*w/im.width)
        self.place('crop', x, y, w, h, w, meta['phrase'], name)
        self.im.paste(im.resize((w, h), Image.Resampling.LANCZOS), (x, y))
        return y+h

    def hero(self, y, number, lines, split=1070):
        self.place('accent', M, y, 18, 208, 18, ACCENT)
        self.draw.rectangle([M, y, M+17, y+207], fill=ACCENT)
        self.line(M+65, y+4, number, 'n', 246, maxw=split-110)
        for n, txt in enumerate(lines):
            self.line(M+split, y+8+96*n, txt, 'm', 86, SECOND, maxw=COL-split)
        return y+278

    def finish(self):
        bottom = max(box[1]+box[3] for box, _ in self.placed)
        h = min(H, max(W, bottom+100))
        print(self.name, W, h, 'bottom gap', h-bottom)
        self.im.crop((0, 0, W, h)).save(ROOT/self.name, compress_level=9)


def card1():
    c = Card(1)
    units = read('tables/annual_positions.tsv')
    years = read('tables/by_year.tsv')
    totals = [num('total asked to add or endorsed'), num('total asked to cut or opposed')]
    letter = num('July 23 letter sentences cut')
    assert sum(u['outlined']=='yes' for u in units) == letter
    assert sum(totals) == len(units) == num('total with a direction')
    c.line(M, 246, 'Only 2024 had more cuts than additions', 'h', 154, maxw=COL)
    y = c.hero(442, f'{letter} of {totals[1]}',
               ['requests for cuts or objections came in',
                'one letter on California’s AI bill, SB 1047.'], 1060)
    for x, color, label in [(M, ADD, f'{totals[0]} additions or endorsements'),
                            (M+1450, CUT, f'{totals[1]} cuts or objections')]:
        c.mark(x, y+1, 64, color, kind='key')
        c.line(x+94, y, label, 'b', 86, color)
    y += 128
    c.rule(y)
    for i, row in enumerate(years):
        yr = row['year']
        group = [r for r in units if r['year']==yr]
        plus, minus = [int(row[key]) for key in ('asked_to_add_or_endorsed','asked_to_cut_or_opposed')]
        assert len(group)==plus+minus and sum(t['side']=='add' for t in group)==plus
        x = M+i*696
        c.line(x, y+52, yr, 'b', 94)
        c.line(x, y+172, str(plus), 'n', 167, ADD)
        c.line(x+224, y+194, '/', 'r', 104, MUTED)
        c.line(x+311, y+172, str(minus), 'n', 167, CUT)
        for j, r in enumerate(group):
            c.mark(x+10+(j%5)*111, y+354+(j//5)*111, 83, ADD if r['side']=='add' else CUT,
                   r['count_id'], r['outlined']=='yes')
    y += 948
    c.line(M, y, f'Each square is one position. The {letter} outlined cuts are from July 23, 2024.', 'm', 78, SECOND, maxw=COL)
    c.rule(y+112)
    y += 162
    c.line(M, y, 'Anthropic’s revenue', 'b', 80)
    c.right(R, y+3, '2026 covers nine months to Sept. 30', 'm', 74, SECOND)
    revenue = read('tables/revenue_by_year_as_its_prospectus_prints_it.tsv')
    assert [r['year'] for r in revenue]==[r['year'] for r in years]
    for i, r in enumerate(revenue):
        c.line(M+i*696, y+116, '$'+r['revenue_in_millions_as_printed']+' million', 'm', 77, SECOND, ref='C22 C23')
    y += 243
    c.rule(y)
    y += 48
    gov = num('2023 additions or endorsements concerning government alone')
    c.line(M, y, f'2023   Of 17 positions, {gov} concerned government alone, including funding.', 'm', 78, maxw=COL)
    y += 111
    c.line(M, y, 'Amodei’s July 25 testimony, p. 5', 'm', 72, SECOND, maxw=1280)
    c.line(M, y+89, 'For more powerful models', 'b', 78, maxw=1280)
    c.crop('testing', M+1335, y+3, COL-1335)
    y += 220
    c.line(M, y, f'2024   The Oct. 31 essay supplied {num("targeted_regulation_20241031 add")} of the {num("2024 asked to add or endorsed")} additions.', 'm', 78, maxw=COL)
    y += 108
    c.line(M, y, f'2025   The July 7 framework supplied {num("2025 rows that are points of the framework of July 7, 2025")} positions, including 3 cuts.', 'm', 78, maxw=COL)
    y += 108
    c.line(M, y, '2026   It opposed federal preemption 3 times and a liability shield once.', 'm', 78, maxw=COL)
    y += 125
    c.rule(y)
    y += 43
    nd = num('2023-2024 rows with no direction printed (both readers, or one alone)')
    nl = num('ledger rows of 2025 and 2026 and with no year: no direction printed')
    oa = num('ledger rows of 2025 and 2026: its own acts')
    y = c.para(y, f'{len(units)} selected positions in {num("distinct documents counted")} documents. For 2023–24, two readers had to agree on a sentence from a set of five documents. For 2025–26 two others classified ledger entries, including four from California bill analyses.', 'm', 72, SECOND)
    y = c.para(y+6, f'Excluded were {nd} early and {nl} ledger entries without an agreed direction, {oa} internal or customer rules, one contribution and five unmatched or disputed sentences.', 'r', 72, SECOND)
    c.line(M, y+3, 'Revenue from Anthropic’s prospectus, Form 424B4, Nov. 18, 2026, p. 153.', 'r', 72, MUTED, maxw=COL)
    c.finish()


def card2():
    c = Card(2)
    negatives = {r['row_id']:r for r in read('tables/after_2024_asked_to_cut_or_opposed.tsv')}
    groups = [
        ('Opposed federal preemption of state AI laws', ['R014','R015','R016','R017','R013']),
        ('Other objection, from the August 2026 Risk Report, p. 170', ['R011']),
        ('Requested cuts in the July 7, 2025 transparency framework', ['R202','R215','R218'])]
    assert set(negatives)=={rid for _, ids in groups for rid in ids}
    pre = num('after 2024: opposed federal preemption of State AI laws')
    assert {k for k,v in negatives.items() if v['kind_of_rule'].startswith('PREEMPTION')}==set(groups[0][1])
    c.line(M, 244, 'What Anthropic opposed after 2024', 'h', 160, maxw=COL)
    y = c.hero(452, f'{pre} of {len(negatives)}',
               ['cuts or objections concerned federal',
                'limits on states’ power to regulate AI.'], 920)
    for idx, (heading, ids) in enumerate(groups):
        c.rule(y)
        y += 34
        c.line(M, y, f'{len(ids)}   {heading}', 'b', 89, CUT, maxw=COL)
        y += 108
        for rid in ids:
            r, label = negatives[rid], LABELS[rid]
            assert r['class_drawn']==('ASKED TO CUT' if idx==2 else 'OPPOSED')
            assert label['source_ref']==r['supporting_claim'] and label['source_ref'] in CLAIMS
            assert not label['quote'] or label['quote'] in r['quoted_words_25_at_most']
            c.mark(M+2, y+6, 53, CUT, rid)
            col = 635 if idx!=2 else 103
            if idx!=2:
                c.line(M+95, y, label['date_label'], 'm', 77, SECOND, maxw=col-115, ref=rid)
            y = c.para(y, label['label'], 'm', 79, INK, x=M+col, w=COL-col, ref=rid)+9
        if idx==0:
            y += 17
            c.line(M, y+8, 'Risk Report', 'b', 78)
            c.line(M, y+103, 'Aug. 2026, PDF p. 170', 'm', 72, SECOND)
            y = c.crop('preemption', M+877, y+2, COL-877)+49
        else:
            y += 15
    c.rule(y)
    y += 45
    vals = read('tables/adds_of_2026_by_group.tsv')
    assert len(vals)==num('2026 asked to add or endorsed')
    c.line(M, y, f'{len(vals)}   Additions or endorsements in 2026', 'b', 92, ADD)
    y += 110
    labels = [('State bills and laws it endorsed','State bills and laws, three in legislative analyses'),
              ('a government power to block training runs or releases, or a waiting period','Power to block training or release, or waiting periods'),
              ('that liability under existing law stay','Preserve liability under existing law'),
              ('chips','Endorse export controls on AI chips')]
    assert {r['group'] for r in vals}=={g for g,_ in labels}
    for key, caption in labels:
        group = [r for r in vals if r['group']==key]
        for j,r in enumerate(group):
            c.mark(M+2+j*79, y+6, 55, ADD, r['row_id'])
        c.line(M+533, y, str(len(group)), 'b', 86, ADD)
        y = c.para(y, caption, 'm', 80, INK, x=M+635, w=COL-635)+15
    y += 24
    c.rule(y)
    y += 45
    c.line(M, y, 'Anthropic on its voluntary safeguards, Dec. 18, 2026', 'b', 80, SECOND)
    y = c.para(y+100, '“'+CLAIMS['C21']+' '+CLAIMS['C11']+'”', 'r', 72, INK, ref='C21 C11')
    c.para(y+20, 'From Anthropic’s statements, reports and filings, Amodei’s essays and California legislative analyses. Repeated positions count on each date.', 'r', 72, MUTED)
    c.finish()


def card3():
    c = Card(3)
    records = [r for r in read('tables/asks_2023_2024_both_readers.tsv') if r['document_key']=='sia_letter_20240723']
    c.line(M, 245, f'{num("July 23 letter sentences cut")} sentences in one letter sought cuts', 'h', 159, maxw=COL)
    c.line(M, 425, 'July 23, 2024   /   California SB 1047   /   “'+CLAIMS['C01'].split(' - ')[1]+'”', 'm', 84, SECOND, ref='C01')
    y = 535
    for unit in ('changes', 'sentences'):
        key = 'July 23 letter '+unit
        c.line(M, y, f'{num(key)} {unit}', 'n', 119, maxw=925)
        c.line(M+949, y+11, str(num(key+' cut'))+' cuts', 'b', 90, CUT)
        c.line(M+1360, y+11, f'·   {num(key+" add")} addition   ·   {num(key+" disputed")} disputed', 'm', 88, SECOND, maxw=COL-1360)
        y += 129
    for part, caption in [('detailed list of changes','Detailed list, p. 5'), ('minor changes','“Minor changes,” pp. 6–7')]:
        cuts = [r for r in records if r['direction']=='cut' and r['letter_lists_it_under']==part]
        c.rule(y)
        y += 31
        c.line(M, y, f'{caption}    /    {len(cuts)} sentences asking for cuts', 'b', 80, CUT)
        y += 99
        for r in cuts:
            rid = r['reader_2_rows'].split()[0]
            info = LABELS[rid]
            assert info['quote'] in READER[rid]['sentence'] and len(info['quote'].split())<=25
            c.mark(M+1, y+6, 44, CUT, r['count_id'])
            c.line(M+75, y, info['label'], 'b', 74, maxw=746, ref=rid)
            quote = info['quote'].replace('“','‘').replace('”','’')
            c.line(M+871, y, '“'+quote+'”', 'r', 75, SECOND, maxw=COL-871, ref=rid)
            y += 88
        y += 9
    c.line(M, y, 'Two cuts in one sentence, p. 6. Exempt certain military or intelligence uses …', 'm', 74, maxw=COL, ref='C37')
    y = c.crop('critical_harms', M, y+90, COL)+38
    c.rule(y)
    y += 38
    c.mark(M+1, y+7, 48, ADD, next(r['count_id'] for r in records if r['direction']=='add'))
    y = c.para(y, 'The proposal on p. 4 called for shared liability if a developer’s safety plan fell short of best practices or relevant standards and that shortfall “materially contributed to the catastrophe”.', 'm', 74, INK, x=M+79, w=COL-79, ref='C30 C32 C40')
    y = c.para(y+5, 'Excluded as disputed   /   Publish a redacted plan in place of filing it.', 'r', 73, SECOND, ref='C41')+19
    c.rule(y)
    y += 37
    c.line(M, y, 'Aug. 21 letter, pp. 1, 4–5   /   1 addition, 1 cut for narrow implementation', 'b', 79, maxw=COL)
    y += 99
    c.line(M, y, '“benefits likely outweigh its costs” but “we are not certain of this”', 'r', 73, maxw=COL, ref='C13 C14 C33')
    y = c.crop('implementation', M, y+86, 1770)+27
    c.line(M, y, 'Oct. 31 essay    /    4 additions', 'b', 79)
    c.para(y+91, '“'+CLAIMS['C24']+'” and “'+CLAIMS['C25']+'”', 'r', 74, SECOND, ref='C24 C25')
    c.finish()


def main():
    global ROOT, COUNTS, LABELS, CLAIMS, READER
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path, nargs='?', default=ROOT)
    args = parser.parse_args()
    ROOT = args.directory.resolve()
    COUNTS = {r['count']:int(r['value'].replace(',','')) for r in read('counts.tsv')}
    LABELS = {r['row_id']:r for r in read('data/input/card_labels.tsv')}
    CLAIMS = {r['id']:r['words_as_searched'] for r in read('claims.tsv') if r['id'].startswith('C')}
    READER = {r['row_id']:r for r in read('data/input/reader_2_asks.tsv')}
    for draw in (card1,card2,card3):
        draw()
    with (ROOT/'layout.tsv').open('w', encoding='utf-8', newline='') as f:
        f.write('card\tkind\tx\ty\tsize_or_width\ttext\twidth\theight\tref\n')
        for r in LAYOUT:
            f.write('\t'.join(map(str,r))+'\n')


if __name__=='__main__':
    main()
