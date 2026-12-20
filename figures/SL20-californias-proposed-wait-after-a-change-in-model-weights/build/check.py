"""Check the linked passages, labels, layout, claims and reconstructed image."""
import argparse
from collections import defaultdict
from copy import deepcopy
from itertools import combinations
from pathlib import Path
import re
import sys

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build import CARD, SIZE, PAD
from record import BASE, read_table, require, sha


def keyed(path):
    rows = read_table(path)
    by_id = {r['id']: r for r in rows}
    require(len(rows) == len(by_id), 'Duplicate ID')
    return by_id


def check_record(records):
    expected = {f'B{i}' for i in range(17)} | {f'E{i}' for i in range(8)}
    require(set(records) == expected, 'Record coverage')
    for key, row in records.items():
        require(row['source'] == key[0] and row['where'] and row['source_text'], 'Source labels')
    bill = records['B13']['source_text']
    require('during the first ____ days after its model weights were last changed:' in bill,
            'Introduced language')
    require('perhaps 60 to 90 days initially' in records['E2']['source_text'], 'Essay language')


def check_elements(elements, records):
    def words(key):
        return elements[key]['text']

    for row in elements.values():
        ids = row['record_ids'].split()
        require(ids and all(i in records for i in ids), 'Element source')
    require('TWO PROPOSALS' in words('tag') and words('right') == 'SB 27 AS INTRODUCED'
            and 'would' in words('headline'), 'Proposal status')
    require(words('billvalue') == '____ days', 'Bill blank')
    require(words('essayvalue') == '60 to 90 days', 'Suggested range')
    for side, ref in [('bill', 'B13'), ('essay', 'E2')]:
        require(words(side+'crop') in records[ref]['source_text'], 'Cropped words')
        require(elements[side+'crop']['record_ids'] == ref, 'Crop source')
    require('last change to a frontier model' in words('billrule') and
            'even if performance falls' in words('billrule'), 'Weight change')
    require('initial wait' in words('essayrule') and 'significantly more capable' in words('essayrule')
            and 'future frontier models' in words('essayrule'), 'Capability condition')
    require('very large frontier developer' in words('who') and 'with its affiliates' in words('who').lower()
            and 'over $1 billion' in words('who') and 'preceding 12 months' in words('who'),
            'Spending threshold')
    require('April 1, 2027' in words('when') and 'first day of the second calendar month' in words('when')
            and 'whichever is later' in words('when'), 'Later start')
    require(all(s in words('allowed') for s in
                ['only to train or test it', 'serve certain customers', 'specified safety and security work']),
            'Permitted activities')
    require('information the model generates in those activities' in words('paused') and
            'materially improve frontier model architectures or training processes' in words('paused'),
            'Restricted use')
    require('narrow exceptions' in words('caveat') and 'qualified agency extend' in words('caveat'),
            'Essay qualification')
    for row in elements.values():
        for phrase in row['emphasis'].split(' | '):
            require(phrase in row['text'], 'Emphasized words')
    require(elements['billcrop']['emphasis'] == '____ days' and
            elements['essaycrop']['emphasis'] == 'perhaps 60 to 90 days initially,', 'Passage emphasis')


def check_claims(claims, records, elements):
    used = set()
    for c in claims.values():
        references = c['record_ids'].split()
        labels = [] if c['element_ids'] == '-' else c['element_ids'].split()
        require(references and all(i in records for i in references)
                and all(i in elements for i in labels), 'Claim link')
        used.update(references)
        support = ' '.join([records[i]['source_text'] for i in references] +
                           [elements[i]['text'] for i in labels])
        claim = c['claim'].replace('December ', 'Dec. ')
        numbers = re.findall(r'\d+(?:\^\d+)?', claim)
        require(set(numbers) <= set(re.findall(r'\d+(?:\^\d+)?', support)), 'Claim number')
        names = re.findall(r'\b[A-Z][A-Za-z]*\b', claim)
        if names and names[0] in {'A', 'During', 'In', 'The', 'This'}:
            names = names[1:]
        require(set(names) <= set(re.findall(r'\b[A-Z][A-Za-z]*\b', support)), 'Claim name')
    require(used == set(records), 'Claim coverage')


def check_layout(layout, elements):
    lines = defaultdict(list)
    boxes = []
    for row in layout:
        x, y, w, h, size = [int(row[k]) for k in ('x', 'y', 'width', 'height', 'font_px')]
        require(PAD <= x < x+w <= SIZE-PAD and 0 <= y < y+h <= SIZE-45, 'Out of bounds')
        require(size >= 70 or (size == 0 and row['id'].endswith('crop')), 'Type size')
        lines[row['id']].append(row['text'])
        boxes.append((x, y, x+w, y+h))
    for a, b in combinations(boxes, 2):
        require(a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1], 'Overlap')
    require(set(lines) == set(elements), 'Label coverage')
    for key, text in lines.items():
        require(' '.join(text).split() == elements[key]['text'].split(), 'Label wording')


# Each control must reach the named check, without failing for some other reason.
CONTROLS = [
    ('Record', 'B13', 'source_text', '____ days', '90 days', 'Introduced language'),
    ('Label', 'right', 'text', 'AS INTRODUCED', 'IN FORCE', 'Proposal status'),
    ('Label', 'billvalue', 'text', '____', '60', 'Bill blank'),
    ('Label', 'essayvalue', 'text', '90', '91', 'Suggested range'),
    ('Label', 'essaycrop', 'record_ids', 'E2', 'B13', 'Crop source'),
    ('Label', 'essaycrop', 'emphasis', 'perhaps 60', '60', 'Passage emphasis'),
    ('Label', 'billrule', 'text', 'last change', 'first change', 'Weight change'),
    ('Label', 'essayrule', 'text', 'significantly more capable', 'new', 'Capability condition'),
    ('Label', 'who', 'text', 'over $1 billion', 'at least $1 billion', 'Spending threshold'),
    ('Label', 'who', 'text', 'With its affiliates', 'On its own', 'Spending threshold'),
    ('Label', 'when', 'text', 'later', 'earlier', 'Later start'),
    ('Label', 'allowed', 'text', 'certain customers', 'all customers', 'Permitted activities'),
    ('Label', 'paused', 'text', 'materially improve', 'improve', 'Restricted use'),
    ('Label', 'caveat', 'text', 'qualified agency', 'developer', 'Essay qualification'),
    ('Claim', 'C08', 'claim', '12 months', '17 months', 'Claim number'),
    ('Claim', 'C16', 'claim', 'Dario', 'David', 'Claim name'),
    ('Claim', 'C16', 'record_ids', 'E2', 'E22', 'Claim link'),
    ('Line', 0, 'x', '135', '-1', 'Out of bounds'),
]


def self_test(records, elements, claims, layout):
    cases = {
        'Record': (records, check_record),
        'Label': (elements, lambda e: check_elements(e, records)),
        'Claim': (claims, lambda c: check_claims(c, records, elements)),
        'Line': (layout, lambda l: check_layout(l, elements)),
    }
    for kind, key, field, old, new, problem in CONTROLS:
        baseline, check = cases[kind]
        altered = deepcopy(baseline)
        require(old in altered[key][field], 'Missing test input')
        altered[key][field] = altered[key][field].replace(old, new, 1)
        try:
            check(altered)
        except ValueError as error:
            require(str(error) == problem, f'Wrong result for {problem}: {error}')
        else:
            raise ValueError(f'Missed {problem}')
    print(f'{len(CONTROLS)} altered examples rejected for the expected reasons')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rebuilt', required=True, type=Path)
    parser.add_argument('--self-test', action='store_true')
    args = parser.parse_args()
    require(args.rebuilt.resolve() != BASE, 'Select the rebuilt copy')
    records = keyed(args.rebuilt/'record.tsv')
    elements = keyed(args.rebuilt/'elements.tsv')
    claims = keyed(BASE/'claims.tsv')
    layout = read_table(args.rebuilt/'layout.tsv')
    check_record(records)
    check_elements(elements, records)
    check_claims(claims, records, elements)
    check_layout(layout, elements)
    print(f'{len(records)} records, {len(elements)} elements, {len(claims)} claims, {len(layout)} layout rows')
    for name in ('record.tsv', 'elements.tsv', 'layout.tsv', CARD):
        require(sha(BASE/name) == sha(args.rebuilt/name), 'Rebuild differs for '+name)
    with Image.open(args.rebuilt/CARD) as image:
        require(image.size == (SIZE, SIZE), 'Image dimensions')
        image.verify()
    print('Rebuilt tables and image match byte for byte')
    if args.self_test:
        self_test(records, elements, claims, layout)


if __name__ == '__main__':
    try:
        main()
    except ValueError as error:
        raise SystemExit(f'Check failed: {error}') from None
