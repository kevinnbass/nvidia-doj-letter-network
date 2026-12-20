"""Re-cut one or both short continuous passages from the saved PDF renderings, with Poppler."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET

ORDER = {
    'bill': (7, 'during the first ____ days after', 'its model weights were last changed:',
             '____', 'days', 'B', 'SB 27 as introduced, §22757.22(b)'),
    'essay': (3, 'impose a “waiting period” — set at', 'perhaps 60 to 90 days initially,',
              'perhaps', 'initially,', 'P', 'We Must Pace the Frontier, Part 2, proposed principle 4'),
}
DPI = 1152
SCALE = DPI / 72


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def capture(pdf, name):
    page, first, second, mark_start, mark_end, source, location = ORDER[name]
    expectation = (first + ' ' + second).split()
    words = []
    pages = ['-f', str(page), '-l', str(page)]
    data = subprocess.check_output(['pdftotext', *pages, '-bbox-layout', pdf, '-'])
    for line in ET.fromstring(data).findall('.//{*}line'):
        items = line.findall('.//{*}word')
        for start in range(len(items) - len(expectation) + 1):
            if [w.text for w in items[start:start + len(expectation)]] == expectation:
                words.append(items[start:start + len(expectation)])
    if len(words) != 1:
        raise ValueError('Expected one match on the designated PDF page')
    row = words[0]
    left = lambda n: float(row[n].attrib['xMin']) * SCALE
    right = lambda n: float(row[n].attrib['xMax']) * SCALE
    x = math.floor(left(0)) - 18
    x1 = math.ceil(right(-1)) + 18
    y = math.floor(min(float(w.attrib['yMin']) for w in row) * SCALE)
    y1 = math.ceil(max(float(w.attrib['yMax']) for w in row) * SCALE)
    end = len(first.split()) - 1
    cut = round((right(end) + left(end + 1)) / 2) - x
    lo = math.floor(left(expectation.index(mark_start))) - x - 10
    hi = math.ceil(right(expectation.index(mark_end))) - x + 10
    blob = subprocess.check_output(['pdftoppm', *pages, '-singlefile', '-png', '-r', str(DPI),
                                    '-x', str(x), '-y', str(y), '-W', str(x1-x), '-H', str(y1-y), pdf])
    info = dict(source=source, location=location, rendered_page=page, text=' '.join(expectation),
                first_line=first, second_line=second, split_px=cut, mark_px=[lo, hi],
                marked=' '.join(expectation[expectation.index(mark_start):expectation.index(mark_end)+1]),
                dpi=DPI, xywh_px=[x,y,x1-x,y1-y], png_sha256=digest(blob),
                pdf_sha256=digest(pdf.read_bytes()))
    return blob, info


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--bill-pdf', type=Path, required=True)
    ap.add_argument('--essay-pdf', type=Path)
    ap.add_argument('--out', type=Path, required=True)
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    for name, pdf in [('bill', args.bill_pdf), ('essay', args.essay_pdf)]:
        if pdf is None:
            continue
        image, meta = capture(pdf, name)
        (args.out/(name + '.png')).write_bytes(image)
        (args.out/(name + '.json')).write_text(json.dumps(meta, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')
        print(name, meta['png_sha256'], meta['xywh_px'])


if __name__ == '__main__':
    main()
