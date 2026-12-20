#!/usr/bin/env python3
"""Extract short single-line passages directly from the saved PDF pages.
Run from the entry directory with --outside DIRECTORY. The default compares
against the included crops. --write saves those crops and their receipts.
"""
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import re
import subprocess
import unicodedata
import xml.etree.ElementTree as ET

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
DPI = 600
ACCENT = '#c96442'


def tsv(path):
    with (ROOT / path).open(encoding='utf-8') as f:
        return list(csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE))


def norm(s):
    return re.sub(r'\s+', ' ', unicodedata.normalize('NFKC', s).translate(
        str.maketrans('“”‘’', '""\'\''))).strip()


def word_span(words, phrase):
    wanted = norm(phrase).split()
    candidates = []
    for i in range(len(words) - len(wanted) + 1):
        chunk = words[i:i + len(wanted)]
        if [norm(w.text) for w in chunk] == wanted:
            candidates.append(chunk)
    if len(candidates) != 1:
        raise ValueError(f'{phrase!r} has {len(candidates)} matches on its page')
    return candidates[0]


def extract(spec, docs, claims, outside):
    c = claims[spec['claim']]
    d = docs[c['document_key']]
    path = outside / d['saved_file']
    if hashlib.sha256(path.read_bytes()).hexdigest() != d['sha256']:
        raise ValueError('Source hash differs for ' + spec['name'])
    if norm(spec['phrase']) not in norm(c['words_as_searched']):
        raise ValueError('Crop and claim differ for ' + spec['name'])
    page = ['-f', spec['page'], '-l', spec['page']]
    xml = subprocess.check_output(['pdftotext', '-q', *page, '-bbox-layout', path, '-'])
    root = ET.fromstring(xml)
    words = root.findall('.//{*}word')
    span = word_span(words, spec['phrase'])
    mark = [w for w in span if norm(w.text).strip('"')]
    # The printing may have opening or closing quotation marks attached.
    targets = spec['underline'].split()
    positions = [i for i in range(len(mark)) if [norm(w.text).strip('"') for w in mark[i:i + len(targets)]] == targets]
    if len(positions) != 1:
        raise ValueError('Check underline ' + spec['name'])
    underline = mark[positions[0]:positions[0] + len(targets)]
    scale = DPI / 72
    if max(float(w.get('yMin')) for w in span) - min(float(w.get('yMin')) for w in span) > 2:
        raise ValueError('The passage must fit one printed line')
    x = math.floor(min(float(w.get('xMin')) for w in span) * scale) - 5
    y = math.floor(min(float(w.get('yMin')) for w in span) * scale) - 2
    width = math.ceil(max(float(w.get('xMax')) for w in span) * scale) + 5 - x
    height = math.ceil(max(float(w.get('yMax')) for w in span) * scale) + 2 - y
    raw = subprocess.check_output(['pdftoppm', '-q', *page, '-singlefile',
                                   '-r', str(DPI), '-x', str(x), '-y', str(y),
                                   '-W', str(width), '-H', str(height), path])
    image = Image.open(io.BytesIO(raw)).convert('RGB')
    if image.size != (width, height):
        raise ValueError('Unexpected source dimensions')
    # Only touch the white margin below the original printing.
    out = Image.new('RGB', (width, height + 14), 'white')
    out.paste(image, (0, 0))
    start = round(float(underline[0].get('xMin')) * scale) - x
    end = round(float(underline[-1].get('xMax')) * scale) - x
    rule = (start, height + 1, end, height + 7)
    ImageDraw.Draw(out).rectangle(rule, fill=ACCENT)
    buf = io.BytesIO()
    out.save(buf, format='PNG', compress_level=9)
    png = buf.getvalue()
    info = {**spec, 'document_key': c['document_key'], 'address': d['address'],
            'document_sha256': d['sha256'], 'dpi': DPI,
            'crop_xywh_pixels': [x, y, width, height], 'underline_xyxy_pixels': list(rule),
            'original_rgb_sha256': hashlib.sha256(image.tobytes()).hexdigest(),
            'png_sha256': hashlib.sha256(png).hexdigest()}
    return png, (json.dumps(info, indent=2, ensure_ascii=False) + '\n').encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--outside', type=Path, required=True)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    docs = {r['document_key']: r for r in tsv('data/input/documents.tsv')}
    claims = {r['id']: r for r in tsv('claims.tsv')}
    specs = tsv('data/input/crop_specs.tsv')
    for spec in specs:
        png, data = extract(spec, docs, claims, args.outside)
        for ext, content in [('png', png), ('json', data)]:
            dest = ROOT / 'crops' / (spec['name'] + '.' + ext)
            if args.write:
                dest.parent.mkdir(exist_ok=True)
                dest.write_bytes(content)
            elif dest.read_bytes() != content:
                raise ValueError('Rebuilt crop differs from ' + dest.name)
        print(spec['name'], 'page', spec['page'], hashlib.sha256(png).hexdigest())
    print(len(specs), 'source crops', 'saved' if args.write else 'reproduced')


if __name__ == '__main__':
    main()
