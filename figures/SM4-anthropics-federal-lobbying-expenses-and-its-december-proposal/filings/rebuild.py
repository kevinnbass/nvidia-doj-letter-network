#!/usr/bin/env python3
"""Rebuild Anthropic's first three 2026 LD-2 expense rows and line 13 crops offline."""
import argparse
import csv
from decimal import Decimal
import hashlib
import html
import io
import json
from pathlib import Path
import re
import subprocess
import xml.etree.ElementTree as ET

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent
QUARTERS = ('Q1', 'Q2', 'Q3')
# Page 1, upper-left origin. Poppler rasterizes just this rectangle.
DPI = 1440
LEFT, TOP, WIDTH, HEIGHT = 8200, 9230, 1200, 220
COMMON_ITEM = 'Matters related to Artificial Intelligence Legislation, Regulations and Standards'
SCOPE = 'Anthropic’s own federal lobbying expenses across all issues, LD-2 line 13, method A'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def one(values, field):
    require(len(values) == 1, f'Expected one {field}, found {len(values)}')
    return values[0]


def text(raw):
    """Read these forms' visible text, recording checked and unchecked inputs."""
    raw = re.sub(r'<input type="checkbox" disabled( checked)?>',
                 lambda m: ' [x] ' if m[1] else ' [] ', raw)
    return ' '.join(html.unescape(re.sub(r'<[^>]+>', ' ', raw)).replace('\u200b', '').split())


def cover(raw, quarter):
    form = text(raw.split('<body>', 1)[1].split('LOBBYING ACTIVITY.', 1)[0])
    for expected in (
        '1. Registrant Name [x] Organization/Lobbying Firm [] Self Employed Individual Anthropic 2. Address',
        '5. Senate ID# 401108320-59201 7. Client Name [x] Self [] Check if client is a state or local government or instrumentality Anthropic 6. House ID# 564300001',
        '8. Year 2026',
        '9. Check if this filing amends a previously filed version of this report []',
        '10. Check if this is a Termination Report []',
        '11. No Lobbying Issue Activity []',
        '12. Lobbying 13. Organizations',
        'EXPENSE relating to lobbying activities for this reporting period were:',
        '[x] Method A. Reporting amounts using LDA definitions only [] Method B.',
        '[] Method C.',
    ):
        require(expected in form, f'{quarter} cover field missing or changed: {expected}')
    selected = one(re.findall(r'(Q[1-4]) \(([^)]+)\) \[x\]', form), 'selected quarter')
    require(selected[0] == quarter, f'{quarter} checkbox mismatch')
    # Line 12 (income) must be empty. Only the second column (line 13) is checked.
    pattern = (r'Less than \$5,000 \[\] Less than \$5,000 \[\] '
               r'\$5,000 or more \[\] \$ \$5,000 or more \[x\] \$ '
               r'(\d{1,3}(?:,\d{3})+\.\d{2}) ')
    amount = one(re.findall(pattern, form), 'line 13 expense')
    signed = one(re.findall(r'Signature Digitally Signed By: .+? Date (.+)$', form), 'signature date')
    return selected[1], amount, signed


def defense(raw):
    parts = re.split(r'15\. General issue area code ([A-Z]{3})</p>', raw)
    codes, blocks = parts[1::2], parts[2::2]
    require(len(codes) == raw.count('15. General issue area code'), 'Unreadable line 15')
    block = one([b for code, b in zip(codes, blocks) if code == 'DEF'], 'DEF activity')
    desc = one(re.findall(r'16\. Specific lobbying issues</p>\s*<p class="lightbox">(.*?)</p>', block, re.S), 'DEF line 16')
    issues = [text(entry) for entry in desc.split('<br>') if text(entry)]
    require(COMMON_ITEM in issues, 'Shared defense issue wording absent')
    agencies = one(re.findall(r'17\. House\(s\) of Congress and Federal agencies\s*'
                              r'<input type="checkbox" disabled>\s*Check if None\s*</p>\s*'
                              r'<p class="lightbox">(.*?)</p>', block, re.S), 'DEF line 17')
    entities = text(agencies)
    require(entities, 'Empty line 17')
    table = block.split('18. Name of each individual', 1)[1].split('</table>', 1)[0]
    people = []
    for row in re.findall(r'<tr>(.*?)</tr>', table, re.S)[1:]:
        cells = re.findall(r'<td[^>]*>(.*?)</td>', row, re.S)
        require(len(cells) == 5, 'Malformed lobbyist row')
        first, last, suffix, position, new = map(text, cells)
        require(first and last and new in {'[x]', '[]'}, 'Missing name or checkbox')
        people.append(dict(first=first, last=last, suffix=suffix, covered_position=position,
                           new_checked=new == '[x]'))
    require(people, 'Empty DEF line 18')
    return codes, issues, entities, people


def crop(pdf, amount, signed, issues, entities):
    """Cross-check the PDF text layer before cropping. No image analysis for text recognition."""
    data = subprocess.check_output(['pdftotext', '-layout', str(pdf), '-'], timeout=30)
    pages = [' '.join(p.replace('\u200b', '').split()) for p in data.decode().split('\f')]
    require(all(item in pages[0] for item in ['401108320-59201', 'Anthropic', '13. Organizations',
                                              'EXPENSE', *signed.split(' ', 1), '$ ' + amount]), 'Cover PDF mismatch')
    defpage = one([i for i, p in enumerate(pages) if '15. General issue area code DEF' in p], 'DEF page')
    section = pages[defpage].split('16. Specific lobbying issues', 1)[1].split('18. Name of', 1)[0]
    require(all(v in section for v in issues + [entities]), 'DEF issues or entities differ in PDF')
    xml = subprocess.check_output(['pdftotext', '-bbox', '-f', '1', '-l', '1', str(pdf), '-'], timeout=30)
    words = list(ET.fromstring(xml).iterfind('.//{*}word'))
    i = one([i for i, w in enumerate(words) if (w.text or '').strip('\u200b') == amount], 'PDF amount')
    require(i > 0 and words[i-1].text == '$', 'Currency missing from expense field')
    for w in words[i-1:i+1]:
        x1, y1, x2, y2 = [float(w.attrib[k]) * DPI / 72 for k in ['xMin', 'yMin', 'xMax', 'yMax']]
        require(LEFT <= x1 < x2 <= LEFT + WIDTH and TOP <= y1 < y2 <= TOP + HEIGHT,
                'PDF field outside the crop')
    png = subprocess.check_output(['pdftoppm', '-r', str(DPI), '-f', '1', '-l', '1', '-singlefile',
                                   '-x', str(LEFT), '-y', str(TOP), '-W', str(WIDTH), '-H', str(HEIGHT),
                                   '-png', str(pdf)], timeout=30)
    with Image.open(io.BytesIO(png)) as image:
        require(image.size == (WIDTH, HEIGHT), 'Unexpected crop size')
        box = ImageOps.invert(image.convert('L')).getbbox()
        require(box and box[0] > 0 and box[1] > 0 and box[2] < WIDTH and box[3] < HEIGHT,
                'Empty or clipped crop')
    return defpage + 1, png, ','.join(map(str, box))


def table(rows):
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=list(rows[0]), delimiter='\t', lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue().encode('utf-8')


def pretty(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=2) + '\n').encode('utf-8')


def build(root=ROOT):
    with (root / 'sources.tsv').open(encoding='utf-8', newline='') as f:
        sources = list(csv.DictReader(f, delimiter='\t'))
    require(tuple(s['quarter'] for s in sources) == QUARTERS, 'Expected Q1, Q2 and Q3 once in order')
    require(len({s['filing_uuid'] for s in sources}) == len(QUARTERS), 'Repeated filing UUID')
    rows, activities, out = [], [], {}
    for s in sources:
        q, uid = s['quarter'], s['filing_uuid']
        require(s['print_url'] == f'https://lda.gov/filings/public/filing/{uid}/print/', 'URL mismatch')
        source = root / s['source_file']
        data = source.read_bytes()
        require(sha(data) == s['source_sha256'], f'{source.name} source hash mismatch')
        raw = data.decode('utf-8')
        period, amount, signed = cover(raw, q)
        codes, issues, entities, people = defense(raw)
        pdf = source.with_suffix('.pdf')
        page, png, box = crop(pdf, amount, signed, issues, entities)
        name = f'line13_{q.lower()}.png'
        out[name] = png
        rows.append(dict(**s, year=2026, period=period, signed_as_printed=signed,
                         registrant='Anthropic', client='Anthropic', self_checked=True,
                         senate_id='401108320-59201', house_id='564300001', amendment_checked=False,
                         expense_line=13, expense_method='A', expenses_usd=amount.replace(',', ''),
                         expense_scope='All issues', issue_codes=','.join(codes),
                         def_description=' | '.join(issues), def_entities=entities,
                         def_pdf_page=page, pdf_file=pdf.name, pdf_sha256=sha(pdf.read_bytes()),
                         crop_file=name, crop_sha256=sha(png), crop_page=1, dpi=DPI,
                         crop_left_px=LEFT, crop_top_px=TOP, width=WIDTH, height=HEIGHT,
                         amount_box_px=box))
        activities.append(dict(quarter=q, filing_uuid=uid, pdf_file=pdf.name, pdf_page=page,
                               line_15='DEF', line_16=issues, line_17=entities, line_18=people))
    total = sum(Decimal(row['expenses_usd']) for row in rows)
    out['filings.tsv'] = table(rows)
    out['def_activity.json'] = pretty(activities)
    out['total.json'] = pretty(dict(year=2026, quarters=list(QUARTERS), period='2026-01-01/2026-09-30',
                                    scope=SCOPE, total_usd=format(total, '.2f'),
                                    issue_specific_amounts_disclosed=False,
                                    calculation='Sum of one line 13 amount per filing.'))
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check', action='store_true', help='compare all derived files without writing')
    mode.add_argument('--output', type=Path, help='write derived files into a new directory')
    args = parser.parse_args()
    outputs = build()
    if args.check:
        for name, data in outputs.items():
            require((ROOT / name).read_bytes() == data, f'Derived file mismatch: {name}')
    else:
        args.output.mkdir(parents=True, exist_ok=False)
        for name, data in outputs.items():
            with (args.output / name).open('xb') as f:
                f.write(data)
    print('Checked' if args.check else 'Rebuilt', len(outputs), 'files.',
          SCOPE, json.loads(outputs['total.json'])['total_usd'], 'USD')


if __name__ == '__main__':
    main()
