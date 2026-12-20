#!/usr/bin/env python3
"""Draw the quarterly lobbying card offline from the adjacent evidence files.

Run python3 -I build/render.py --out NEW_DIRECTORY. Pillow 12.1.1 with
FreeType, WOFF2 and libraqm support was used for the reference image.
"""
import argparse
import csv
import hashlib
import io
import json
import re
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
CARD = 'card_anthropic_lobbying.png'
# After intentional changes to data.json, review its rows and update this digest.
DATA_SHA256 = '86bf8f7262f5d1a970ffdddfd4311e85c28e890a0b4620347296bb30738a6103'
COLUMNS = ('element', 'kind', 'x', 'y', 'width', 'height', 'text', 'source',
           'sha256', 'source_x', 'source_y', 'source_width', 'source_height')
W, H, LEFT = 3000, 3710, 135
RIGHT = W - LEFT
PALETTE = {
    'paper': '#faf9f5', 'ink': '#141413', 'secondary': '#4a4843',
    'muted': '#77736a', 'hairline': '#e1dcd0',
    'accent': '#c96442', 'emphasis': '#9a3e20',
}
# family, size in pixels, variable weight, optical size, tracking in pixels
TYPE = {
    'kicker':   ('inter', 74, 650, 14, 7),
    'headline': ('newsreader', 198, 650, 32, 0),
    'total':    ('newsreader', 432, 650, 32, 0),
    'scope':    ('inter', 118, 610, 14, 0),
    'period':   ('inter', 102, 580, 14, 0),
    'limit':    ('inter', 96, 620, 14, 0),
    'section':  ('newsreader', 162, 650, 32, 0),
    'body':     ('inter', 101, 460, 14, 0),
    'source':   ('inter', 79, 500, 14, 0),
}


def require(test, message):
    if not test:
        raise ValueError(message)


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def table(blob):
    return list(csv.DictReader(io.StringIO(blob.decode('utf-8')), delimiter='\t'))


def read_inputs(root):
    """Check evidence and geometry before drawing or creating anything."""
    raw_config = (root / 'build/data.json').read_bytes()
    cfg = json.loads(raw_config)
    data = {key: (root / key).read_bytes() for key in cfg['sha256']}
    filings = table(data['filings/filings.tsv'])
    refs = table(data['filings/sources.tsv'])
    summary = json.loads(data['filings/total.json'])
    quarters = ['Q1', 'Q2', 'Q3']
    for rows in [filings, refs, cfg['quarters']]:
        require([r['quarter'] for r in rows] == quarters, 'expected Q1, Q2, Q3 once in order')
    for key, blob in data.items():
        require(digest(blob) == cfg['sha256'][key], f'changed input {key}')
    require(summary['year'] == 2026 and summary['quarters'] == quarters
            and summary['period'] == '2026-01-01/2026-09-30'
            and summary['issue_specific_amounts_disclosed'] is False, 'scope mismatch')
    for filing, ref, entry in zip(filings, refs, cfg['quarters']):
        q = filing['quarter']
        require(filing['registrant'] == filing['client'] == 'Anthropic'
                and filing['expense_scope'] == 'All issues' and filing['expense_line'] == '13'
                and filing['expense_method'] == 'A' and filing['year'] == '2026'
                and filing['crop_page'] == '1', f'{q} reporting basis mismatch')
        require(filing['filing_uuid'] == ref['filing_uuid'] == entry['filing_uuid'],
                f'{q} filing identifier mismatch')
        require(filing['print_url'] == ref['print_url'], f'{q} print address mismatch')
        value = Decimal(filing['expenses_usd'])
        require(value == entry['expense_usd'] and value > 0, f'{q} expense mismatch')
        key = 'filings/' + ref['source_file']
        require(cfg['sha256'][key] == ref['source_sha256'], f'{q} source mismatch')
        page = data[key].decode('utf-8').replace('\u200b', '')
        require('>Anthropic</div>' in page and '>2026</div>' in page, f'{q} registrant or year')
        selected = re.findall(r'<td>(Q[1-4]) \([^)]*\) <input [^>]*?checked>', page)
        require(selected == [q], f'{q} period mismatch')
        expenses = page.split('>EXPENSE</span>', 1)[-1].split('Provide a good faith estimate', 1)[0]
        require(re.findall(r'>([\d,]+\.\d{2})</div>', expenses) == [f'{value:,.2f}'],
                f'{q} line 13 amount mismatch')
        require(filing['crop_file'] == f'line13_{q.lower()}.png', f'{q} crop name mismatch')
        for kind in ('pdf', 'crop'):
            name = 'filings/' + filing[kind + '_file']
            require(filing[kind + '_sha256'] == cfg['sha256'][name], f'{q} {kind} file mismatch')
        image = Image.open(io.BytesIO(data['filings/' + filing['crop_file']]))
        require(image.size == (int(filing['width']), int(filing['height'])), f'{q} crop dimensions')
        x1, y1, x2, y2 = map(int, filing['amount_box_px'].split(','))
        require(0 <= x1 < x2 <= image.width and 0 <= y1 < y2 <= image.height,
                f'{q} amount outside crop')
        filing['box'] = x1, y1, x2, y2
        filing['period'] = entry['period']
        filing['amount'] = int(value)
    require(sum(r['amount'] for r in filings) == cfg['total_usd'] == Decimal(summary['total_usd']),
            'expense sum mismatch')

    record = json.loads(data['article/record.json'])
    article = record['sources']['article']
    require(article['datetime'] == '2026-12-18' and 'Sam McCandlish' in article['byline'],
            'article date or author mismatch')
    for name in ('proposal', 'defense'):
        view = record['views'][name]
        require(' '.join(view['lines']) == record['quotes'][name], f'{name} text mismatch')
        require(re.sub('<[^>]+>', '', record['fragments'][name]) == record['quotes'][name],
                f'{name} fragment mismatch')
        require(view['sha256'] == cfg['sha256']['article/' + view['image']], f'{name} image mismatch')
    original = record['print']
    require(original['sha256'] == cfg['sha256']['article/' + original['image']]
            and all(original['matches'][k]['text_match_after_whitespace_normalization']
                    for k in ('proposal', 'defense')), 'original print evidence mismatch')
    require('every frontier developer, including us' in record['quotes']['proposal']
            and 'perhaps 60–90 days and government power to block training runs or model releases.'
            in record['quotes']['proposal'], 'incomplete proposal')
    require(cfg['copy']['defense'] == 'Anthropic wrote, "' + record['quotes']['defense'] + '"',
            'attribution or quotation mismatch')
    require(article['title'] in cfg['copy']['author'] and article['heading'] in cfg['copy']['section_source'],
            'article locator mismatch')
    require(digest(raw_config) == DATA_SHA256, 'changed input build/data.json')
    return cfg, data, filings, record


class Card:
    def __init__(self, data):
        self.data = data
        self.image = Image.new('RGB', (W, H), PALETTE['paper'])
        self.draw = ImageDraw.Draw(self.image)
        self.rows = []
        self.fonts = {}
        for key, (family, size, weight, optical, tracking) in TYPE.items():
            font = ImageFont.truetype(io.BytesIO(data[f'build/fonts/{family}.woff2']), size)
            axes = [weight, optical] if family == 'newsreader' else [optical, weight]
            font.set_variation_by_axes(axes)
            self.fonts[key] = font, tracking

    def note(self, name, kind, rect, text='', source='', original=None):
        x, y, w, h = rect
        require(w > 0 and h > 0 and LEFT <= x and x+w <= RIGHT and y >= 0 and y+h <= H,
                f'{name} outside margins {rect}')
        for prior in self.rows:
            other, _, a, b, u, v = prior[:6]
            require(name != other, f'duplicate element {name}')
            require(x+w <= a or a+u <= x or y+h <= b or b+v <= y, f'overlap {name} and {other}')
        require(not any(ch in str(text) for ch in '\t\n\r'), f'{name} non-inline text')
        sha = digest(self.data[source]) if source else ''
        self.rows.append((name, kind, x, y, w, h, text, source, sha, *(original or ('',)*4)))

    def block(self, name, x, y, w, h, color, kind='rule', text='', source=''):
        self.note(name, kind, (x, y, w, h), text, source)
        self.draw.rectangle((x, y, x+w-1, y+h-1), fill=PALETTE[color])

    def rule(self, name, y):
        self.block(name, LEFT, y, RIGHT-LEFT, 4, 'hairline')

    def label(self, name, text, x, top, style, color='ink', *, right=False, source='',
              split='', gap=0, highlight=''):
        """Position text by its measured ink box and record each block once."""
        font, tracking = self.fonts[style]
        lines = [text]
        if split:
            before, marker, after = text.partition(split)
            require(marker and after, f'missing wrap point in {name}')
            lines = [(before + marker).strip(), after.strip()]
        pieces = []
        for n, line in enumerate(lines):
            pen = 0
            if tracking:
                runs = [(ch, color) for ch in line]
            elif highlight:
                prefix, mark, suffix = line.partition(highlight)
                require(mark and not suffix, f'missing emphasis in {name}')
                runs = [(prefix, color), (mark, 'emphasis')]
            else:
                runs = [(line, color)]
            for run, tone in runs:
                box = self.draw.textbbox((round(pen), gap*n), run, font=font, anchor='ls')
                pieces.append((round(pen), gap*n, run, tone, box))
                pen += font.getlength(run) + tracking
        left = min(p[-1][0] for p in pieces)
        upper = min(p[-1][1] for p in pieces)
        r = max(p[-1][2] for p in pieces)
        b = max(p[-1][3] for p in pieces)
        if right:
            x -= r-left
        self.note(name, 'text', (x, top, r-left, b-upper), text, source)
        for dx, dy, run, tone, _ in pieces:
            self.draw.text((x-left+dx, top-upper+dy), run, fill=PALETTE[tone], font=font, anchor='ls')

    def crop(self, name, source, text, x, y, width):
        """Place the entire source bitmap at its original aspect ratio."""
        original = Image.open(io.BytesIO(self.data[source])).convert('RGB')
        height = round(original.height * width / original.width)
        self.note(name, 'crop', (x, y, width, height), text, source, (0, 0, *original.size))
        if width != original.width:
            original = original.resize((width, height), Image.Resampling.LANCZOS)
        self.image.paste(original, (x, y))
        return height


def render(cfg, data, rows, record):
    c = Card(data)
    words = cfg['copy']
    reports = 'filings/filings.tsv'
    article = 'article/record.json'
    c.label('filing_location', words['kicker'], LEFT, 88, 'kicker', 'muted', source=reports)
    c.label('period', words['period'], RIGHT, 88, 'kicker', 'muted', right=True, source=reports)
    c.rule('header_rule', 194)
    c.label('headline', words['headline'], LEFT, 264, 'headline', source=reports)
    c.block('total_accent', LEFT, 504, 22, 591, 'accent')
    c.label('total', f"${sum(r['amount'] for r in rows):,}", LEFT+90, 522, 'total', source=reports)
    c.label('scope', words['scope'], LEFT+90, 973, 'scope', highlight='All issues', source=reports)

    # A common zero and common maximum convert each dollar into the same length.
    max_amount = max(r['amount'] for r in rows)
    crop_w = 945
    bar_x, bar_w = 684, 1134
    for index, row in enumerate(rows):
        q, y = row['quarter'], 1168 + index*221
        c.rule(q+'_rule', y)
        c.label(q+'_period', row['period'], LEFT, y+67, 'period', source=reports)
        used = round(bar_w * row['amount'] / max_amount)
        c.block(q+'_bar', bar_x, y+88, used, 48, 'ink', 'bar', str(row['amount']), reports)
        if used < bar_w:
            c.block(q+'_track', bar_x+used, y+108, bar_w-used, 8, 'hairline')
        source = 'filings/' + row['crop_file']
        height = c.crop(q+'_amount', source, f"${row['amount']:,.2f}", RIGHT-crop_w, y+18, crop_w)
        x1, _, x2, _ = row['box']
        ratio = crop_w / int(row['width'])
        c.block(q+'_underline', RIGHT-crop_w+round(x1*ratio), y+18+height,
                round((x2-x1)*ratio), 8, 'accent', 'underline', source=source)
    c.label('qualification', words['qualification'], LEFT, 1868, 'limit', 'emphasis', source=reports)
    c.rule('section_rule', 2026)
    c.label('section', words['section'], LEFT, 2094, 'section', source=article)
    c.label('date', words['date'], RIGHT, 2154, 'kicker', 'muted', right=True, source=article)
    c.label('defense', words['defense'], LEFT, 2318, 'body', 'secondary',
            split='build AI,', gap=132, source=article)
    c.crop('proposal', 'article/proposal.png', record['quotes']['proposal'], 150, 2590, 2700)
    c.rule('credit_rule', 3415)
    c.label('article_credit', words['author'], LEFT, 3470, 'source', 'secondary', source=article)
    c.label('article_locator', words['section_source'], LEFT, 3575, 'source', 'muted', source=article)
    require(H <= W * 1.25, 'card exceeds height limit')
    return c


def write_outputs(card, out):
    # Prepare both files in memory first. Never replace an existing directory.
    report = '\n'.join('\t'.join(map(str, row)) for row in [COLUMNS, *card.rows]) + '\n'
    buf = io.BytesIO()
    card.image.save(buf, format='PNG', compress_level=8)
    out.mkdir(exist_ok=False)
    with (out/CARD).open('xb') as f:
        f.write(buf.getbuffer())
    with (out/'layout.tsv').open('x', encoding='utf-8', newline='') as f:
        f.write(report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True, help='new output directory')
    args = parser.parse_args()
    try:
        dest = args.out.resolve()
        require(not dest.exists(), 'output already exists')
        require(not any(dest.is_relative_to((ROOT / p).resolve()) for p in ('article', 'filings', 'build')),
                'output inside input directory')
        require(dest.parent.is_dir(), 'output parent does not exist')
        card = render(*read_inputs(ROOT))
        write_outputs(card, dest)
    except (OSError, ValueError, KeyError, TypeError, InvalidOperation, csv.Error) as exc:
        print(f'Cannot render: {exc}', file=sys.stderr)
        return 1
    print(f'{CARD} {W}x{H} | layout.tsv {len(card.rows)} elements')
    return 0


if __name__ == '__main__':
    sys.exit(main())
