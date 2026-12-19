#!/usr/bin/env python3
"""Cut a marked crop of each figure (number, label, period) from Anthropic's three saved report PDFs.
  python3 -I build/crop_pdfs.py <pdf 2024H2> <pdf 2025H1> <pdf 2025H2> <out folder>
Needs poppler (pdftotext -bbox, pdftoppm) and Pillow. Each PDF's sha256 is checked against record/originals.tsv
first. The words are found by pdftotext's own word boxes; the number gets a translucent highlight and an
underline in the accent colour (every letter stays clear), the rest is the page as rendered."""
import csv, hashlib, json, os, re, subprocess, sys, tempfile
from PIL import Image, ImageChops, ImageDraw

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
# name, report key, page, number words, label words, period words
JOBS = [
    ('h2_2024_banned', 'r2024H2', 1, ['1.1M'], ['Banned', 'Accounts'], ['July', '-', 'December', '2024']),
    ('h1_2025_banned', 'r2025H1', 1, ['690k'], ['Banned', 'Accounts'], ['January', '-', 'June', '2025']),
    ('h2_2025_banned', 'r2025H2', 1, ['1.45', 'million'], ['Banned', 'Accounts'], ['July', '-', 'December', '2025']),
    ('h2_2024_overturns', 'r2024H2', 1, ['1.5k'], ['Appeal', 'Overturns'], ['July', '-', 'December', '2024']),
    ('h1_2025_overturns', 'r2025H1', 2, ['1.0k'], ['Appeal', 'Overturns'], ['January', '-', 'June', '2025']),
    ('h2_2025_overturns', 'r2025H2', 2, ['1.7k'], ['Appeal', 'Overturns'], ['July', '-', 'December', '2025']),
]
FILL, LINE, FRAME = (245, 221, 214), (201, 100, 66), (225, 220, 208)
OUT_W = 1400


def words(pdf, page):
    t = subprocess.run(['pdftotext', '-bbox', '-f', str(page), '-l', str(page), pdf, '-'], capture_output=True, text=True, check=True).stdout
    pw = float(re.search(r'<page width="([\d.]+)"', t).group(1))
    out = [(m.group(5), *map(float, m.group(1, 2, 3, 4))) for m in
           re.finditer(r'xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">([^<]*)<', t)]
    return pw, out


def seq(ws, want, after_y=-1.0):
    """First run of consecutive words equal to want (on one line), below after_y."""
    for i in range(len(ws) - len(want) + 1):
        run = ws[i:i + len(want)]
        if [w[0] for w in run] == want and run[0][2] > after_y and max(abs(w[2] - run[0][2]) for w in run) < 6:
            return (min(w[1] for w in run), min(w[2] for w in run), max(w[3] for w in run), max(w[4] for w in run))
    return None


def main():
    pdfs = dict(zip(['r2024H2', 'r2025H1', 'r2025H2'], sys.argv[1:4])); out = sys.argv[4]
    orig = {r['key']: r for r in csv.DictReader(open(os.path.join(ROOT, 'record', 'originals.tsv'), encoding='utf-8'), delimiter='\t', quoting=csv.QUOTE_NONE)}
    for k, p in pdfs.items():
        h = hashlib.sha256(open(p, 'rb').read()).hexdigest()
        if h != orig[k]['sha256']:
            raise SystemExit(f'REFUSED: {p} sha256 {h} is not {k} of record/originals.tsv')
    os.makedirs(out, exist_ok=True)
    for name, key, page, num, lab, per in JOBS:
        pw, ws = words(pdfs[key], page)
        n = seq(ws, num)
        lb = seq(ws, lab, after_y=n[1] - 5); pr = seq(ws, per, after_y=lb[1])
        if not (n and lb and pr):
            raise SystemExit(f'REFUSED: {name}: words not found')
        scale = 2400 / pw * 2 if pw < 1000 else 2400 / pw * 0.85
        with tempfile.TemporaryDirectory() as td:
            subprocess.run(['pdftoppm', '-f', str(page), '-l', str(page), '-r', str(round(72 * scale)), '-png', pdfs[key], os.path.join(td, 'p')], check=True)
            im = Image.open(os.path.join(td, sorted(os.listdir(td))[0])).convert('RGB')
        s = im.width / pw
        ny1 = min(n[3], lb[1])                  # a number's box can reach into its label: stop at the label
        x0 = min(n[0], lb[0], pr[0]); x1 = max(n[2], lb[2], pr[2]); y0 = n[1]; y1 = pr[3]
        # ink box of the number, so the highlight sits on the glyphs
        reg = im.crop((round(n[0] * s), round(n[1] * s), round(n[2] * s), round(ny1 * s))).convert('L')
        bb = reg.point(lambda v: 255 if v < 160 else 0).getbbox()
        if not bb:
            raise SystemExit(f'REFUSED: {name}: no ink in the number box')
        gx0, gy0 = round(n[0] * s) + bb[0], round(n[1] * s) + bb[1]
        gx1, gy1 = round(n[0] * s) + bb[2], round(n[1] * s) + bb[3]
        e = max(6, (gy1 - gy0) // 8)
        pad = round(0.35 * (gy1 - gy0))         # the crop starts at the number's ink, not its (taller) font box
        bx0, bx1 = round(x0 * s) - pad, round(x1 * s) + pad
        by0, by1 = gy0 - e - pad, round(y1 * s) + pad
        need = round(2.2 * (by1 - by0))         # a wide crop, centred on the figure, so four sit side by side
        if bx1 - bx0 < need:
            cx = (bx0 + bx1) // 2; bx0, bx1 = cx - need // 2, cx + need // 2
        box = [max(0, bx0), max(0, by0), min(im.width, bx1), min(im.height, by1)]
        hb = (gx0 - e, gy0 - e, gx1 + e + 1, gy1 + e + 1)       # multiply: the glyphs stay dark on the tinted ground
        im.paste(ImageChops.multiply(im.crop(hb), Image.new('RGB', (hb[2] - hb[0], hb[3] - hb[1]), FILL)), hb[:2])
        d = ImageDraw.Draw(im)
        d.rectangle([gx0 - e, gy1 + e, gx1 + e, gy1 + e + max(6, e // 1)], fill=LINE)
        cr = im.crop(box)
        cr = cr.resize((OUT_W, round(cr.height * OUT_W / cr.width)), Image.LANCZOS)
        fr = Image.new('RGB', (cr.width + 8, cr.height + 8), FRAME); fr.paste(cr, (4, 4))
        fr.save(os.path.join(out, name + '.png'), optimize=True)
        meta = dict(source=orig[key]['name'], source_sha256=orig[key]['sha256'], address=orig[key]['address'], page=page,
                    mark=' '.join(num), context=' '.join(num + lab + per), clip_pdf_pt=[round(v / s, 2) for v in box],
                    crop_size=list(fr.size), highlight='translucent fill behind the number and an underline, added')
        json.dump(meta, open(os.path.join(out, name + '.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
        print(name, fr.size)


if __name__ == '__main__':
    main()
