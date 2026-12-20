#!/usr/bin/env python3
"""Trace the card to the saved records and compare its image regions."""
import argparse
import csv
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent
CARD = 'card_anthropic_lobbying.png'
REFERENCES = {
    'filing_location': 'Q1 Q2 Q3', 'period': 'TOTAL', 'headline': 'Q1 Q2 Q3 TOTAL',
    'total': 'TOTAL', 'scope': 'TOTAL BASIS', 'qualification': 'BASIS',
    'section': 'DEC PROPOSAL', 'date': 'DEC', 'defense': 'REASON',
    'proposal': 'PROPOSAL LINK', 'article_credit': 'DEC', 'article_locator': 'DEC PROPOSAL',
}
GEOMETRY = ('x', 'y', 'width', 'height')
COPIES = {'filing_location': 'kicker', 'article_credit': 'author', 'article_locator': 'section_source'}


def require(test, message):
    if not test:
        raise ValueError(message)


def read(path, plain=False):
    with path.open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE if plain else csv.QUOTE_MINIMAL))


def active_region(image, row):
    x, y, w, h = (int(row[key]) for key in GEOMETRY)
    require(min(x, y) >= 0 and min(w, h) > 0 and x+w <= image.width and y+h <= image.height,
            row['element'] + ' outside figure')
    return image.crop((x, y, x+w, y+h))


def locate(row):
    if row['kind'] == 'rule':
        return ''
    name = row['element']
    if name[:3] in ('Q1_', 'Q2_', 'Q3_'):
        return name[:2]
    return REFERENCES[name]


def trace(folder):
    rows = read(folder / 'layout.tsv', plain=True)
    index = {r['element']: r for r in rows}
    require(len(rows) == len(index) == 33, 'Element count')
    image = Image.open(folder / CARD).convert('RGB')
    require(image.size == (3000, 3710), 'Figure dimensions')
    claims = {r['id']: r['statement'] for r in read(ROOT / 'claims.tsv')}
    figures = read(ROOT / 'record.tsv')
    data = json.loads((ROOT / 'build/data.json').read_bytes())
    values = [Decimal(r['expenses_usd']) for r in figures]
    require(sum(values) == data['total_usd'] == 5640000, 'Expense total')
    require(index['total']['text'] == f"${sum(values):,.0f}", 'Displayed sum')
    for name in set(REFERENCES) - {'total', 'proposal'}:
        require(index[name]['text'] == data['copy'][COPIES.get(name, name)], name + ' text')
    require(index['proposal']['text'] == claims['PROPOSAL'], 'Proposal text')
    require(index['defense']['text'] == 'Anthropic wrote, "' + claims['REASON'] + '"', 'Defense')
    require(int(index['defense']['y']) < int(index['proposal']['y']), 'Statement order')
    require(int(index['qualification']['y']) < int(index['section']['y']), 'Separation of claims')
    for i, value in enumerate(values):
        q = figures[i]['quarter']
        bar = index[q + '_bar']
        require(index[q + '_period']['text'] == ('Jan–Mar', 'Apr–Jun', 'Jul–Sep')[i], q + ' period')
        require(int(bar['x']) == 684 and int(bar['width']) == round(1134 * value / max(values))
                and int(bar['text']) == value, q + ' bar')
        amount = index[q + '_amount']
        require(amount['text'] == f"${value:,.2f}", q + ' expense')
        require(amount['source'] == 'filings/line13_' + q.lower() + '.png', q + ' source')
        require(int(amount['y']) + int(amount['height']) == int(index[q + '_underline']['y']),
                q + ' underline')
    output = ['element\tkind\tclaim_ids\tcontent']
    for row in rows:
        name, kind = row['element'], row['kind']
        refs = locate(row)
        require(bool(refs) == bool(row['source']) and set(refs.split()) <= claims.keys(), name + ' references')
        output.append('\t'.join((name, kind, refs, row['text'])))
        region = active_region(image, row)
        if refs:
            source = ROOT / row['source']
            require(sha256(source.read_bytes()).hexdigest() == row['sha256'], name + ' source digest')
        if kind == 'crop':
            src = Image.open(source).convert('RGB')
            require(tuple(int(row['source_'+k]) for k in GEOMETRY) == (0, 0, *src.size), name + ' source extent')
            scaled = src.resize(region.size, Image.Resampling.LANCZOS)
            require(scaled.tobytes() == region.tobytes(), name + ' image')
        if kind in ('bar', 'underline'):
            color = (20, 20, 19) if kind == 'bar' else (201, 100, 66)
            require(region.getcolors(1) == [(region.width * region.height, color)], name + ' color')
    return ('\n'.join(output) + '\n').encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--render', type=Path, default=ROOT, help='directory containing the card and layout')
    parser.add_argument('--output', type=Path, help='write the element map to a new file')
    args = parser.parse_args()
    table = trace(args.render)
    if args.output:
        with args.output.open('xb') as f:
            f.write(table)
    else:
        require(table == (ROOT / 'elements.tsv').read_bytes(), 'Element map differs')
    for name in (CARD, 'layout.tsv'):
        require((args.render / name).read_bytes() == (ROOT / name).read_bytes(), name + ' differs')
    print('Matched 33 elements, 3 quarterly bars and 4 complete excerpts.')


if __name__ == '__main__':
    main()
