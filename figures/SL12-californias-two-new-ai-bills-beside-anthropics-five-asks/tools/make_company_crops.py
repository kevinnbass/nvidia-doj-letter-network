#!/usr/bin/env python3
"""make_company_crops.py: makes crops/ (round 2: the one crop of a company web page, drawn on card 0) from saved copies that are NOT
in this entry (their addresses, dates and sha256 are in record/company_documents.tsv).
  python3 -I -B tools/make_company_crops.py --sources <folder> --scratch <folder>
Each saved HTML page is rendered by tools/render_narrow.py (headless Chrome, network blocked, a window 520 px wide, device
scale 3), so the page's own text wraps in short lines. ONE rectangle is cut once: from the left to the right edge of the
block (list item or paragraph) that holds the sentence, from the top of the sentence's first printed line to the bottom of
its last; whole printed lines, so words of the neighbouring sentences on those lines stay. The marked words lie under a
translucent highlight multiplied over the pixels (every letter as dark as rendered). A JSON beside each crop records it."""
import argparse, csv, hashlib, json, os, subprocess, sys
from PIL import Image
import numpy as np
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HIGHLIGHT = (244, 208, 188)
CROPS = [
    {'crop': 'card0_essay_already_begun', 'document': 'pace_part_2',
     'keys': {'s1': 'Anthropic has already begun the work of granting embedded evaluators employee-like access.',
              'm1': 'Anthropic has already begun the work of granting embedded evaluators employee-like access'},
     'from_block_top': True, 'end_at_sentence': True},  # the list item opens on its bold heading "Embedded Evaluators with Employee-Like Access."; the crop starts there
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--sources', required=True)
    ap.add_argument('--scratch', required=True)
    a = ap.parse_args()
    docs = {d['document']: d for d in csv.DictReader(open(os.path.join(H, 'record', 'company_documents.tsv'), encoding='utf-8', newline=''),
                                                     delimiter='\t', quoting=csv.QUOTE_NONE)}
    os.makedirs(os.path.join(H, 'crops'), exist_ok=True)
    for c in CROPS:
        d = docs[c['document']]
        src = os.path.join(a.sources, d['kept_outside_the_entry_as'])
        got = hashlib.sha256(open(src, 'rb').read()).hexdigest()
        if got != d['sha256']:
            raise SystemExit(f'sha256 of {src} is {got}, the record says {d["sha256"]}')
        scr = os.path.join(a.scratch, c['crop'])
        os.makedirs(scr, exist_ok=True)
        kf = os.path.join(scr, 'keys.json')
        json.dump(c['keys'], open(kf, 'w', encoding='utf-8'), ensure_ascii=False)
        subprocess.run(['python3', '-I', '-B', os.path.join(H, 'tools', 'render_narrow.py'), src, scr, kf], check=True)
        b = json.load(open(os.path.join(scr, 'boxes.json')))
        dsf = b['device_scale_factor']
        im = Image.open(os.path.join(scr, 'page.png')).convert('RGB')
        rects = b['s1'] + b.get('s2', [])
        L, R = b['block'][0], b['block'][2]
        T, B = min(r[1] for r in rects), max(r[3] for r in rects)
        if c.get('from_block_top'):
            T = min(T, b['block'][1])
        arr = np.asarray(im).astype(np.float32)
        for k in ('m1', 'm2'):
            for r in (b.get(k) or []):
                x0, y0, x1, y1 = [int(round(v * dsf)) for v in r]
                arr[y0 + 2:y1 - 1, x0 - 2:x1 + 2] *= np.array(HIGHLIGHT, dtype=np.float32) / 255.0
        hl = Image.fromarray(arr.clip(0, 255).astype(np.uint8))
        box = (int(L * dsf) - 6, int(T * dsf) + (3 if c.get('from_block_top') else -6), int(R * dsf) + 6, int(B * dsf) + 9)
        crop = hl.crop(box)
        pieces = []
        if c.get('end_at_sentence'):  # the last printed line ends at the sentence's end: the words after it on that line left out
            yk = int(round(rects[-1][1] * dsf))
            r2 = min(box[2], int(round(rects[-1][2] * dsf)) + 3)
            pa, pb = (box[0], box[1], box[2], yk), (box[0], yk, r2, box[3])
            bg = hl.getpixel((box[0] + 2, box[1] + 2))
            out = Image.new('RGB', (box[2] - box[0], box[3] - box[1]), bg)
            out.paste(hl.crop(pa), (0, 0)); out.paste(hl.crop(pb), (0, yk - box[1]))
            crop, pieces = out, [list(pa), list(pb)]
        f = c['crop'] + '.png'
        crop.save(os.path.join(H, 'crops', f))
        meta = {'crop': c['crop'], 'file': f, 'document': d['title'], 'address': d['address'], 'date_as_printed': d['date_as_printed'],
                'saved_copy_sha256': d['sha256'], 'sentences_in_the_crop': [c['keys'][k] for k in ('s1', 's2') if k in c['keys']],
                'marked': [c['keys'][k] for k in ('m1', 'm2') if k in c['keys']], 'window_css_px': b['window'][0],
                'device_scale_factor': dsf, 'rectangle_px': list(box), 'width_px': crop.width, 'height_px': crop.height,
                'printed_lines': len({round(r[1]) for r in rects}), 'how_rendered': b['how'],
                'how_cut': 'one rectangle, cut once: the block\'s full width, from the top of the sentence\'s first printed line (or of the list item, where it opens on its heading) to the bottom of its last; '
                           + ('the last printed line cut at the sentence\'s end (the words after it on that line left out, the paper there left blank); ' if c.get('end_at_sentence') else '')
                           + 'marked words under a translucent highlight multiplied over the pixels; the underline is the page\'s own link', 'pieces_px': pieces}
        json.dump(meta, open(os.path.join(H, 'crops', c['crop'] + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('crops written:', len(CROPS))


if __name__ == '__main__':
    main()
