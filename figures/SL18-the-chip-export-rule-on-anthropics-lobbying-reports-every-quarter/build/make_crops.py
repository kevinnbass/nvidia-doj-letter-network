#!/usr/bin/env python3
"""make_crops.py ENTRY SCRATCH : cuts the crops from the government files held whole in ENTRY/pages/ (govinfo PDFs; the BIS press release as printed offline).
Each page drawn at 300 dpi by pdftoppm; ONE rectangle of whole printed lines (found by their words in the PDF's text layer,
pdftotext -bbox-layout) cut once, in one column; marked words under a translucent band multiplied over the pixels
(every letter as dark as printed). A JSON beside each crop."""
import hashlib, html, json, os, re, subprocess, sys, tempfile
from PIL import Image, ImageChops, ImageDraw
E, SCR = sys.argv[1], sys.argv[2]
OUT = os.path.join(E, 'crops'); os.makedirs(OUT, exist_ok=True)
DPI = 300; BAND = (244, 208, 188)
SPEC = [  # name, pdf, first words, last words, marks, label
 ('c2_chip_security_3a1', 'BILLS-119hr3447ih.pdf', 'the Secretary shall require any covered integrated', 'location verification', ['the Secretary shall require any covered integrated circuit product', 'location verification'],
  'H.R. 3447, Chip Security Act, as introduced, section 4(a)(1), page {pp}'),
 ('c2_overwatch_b1', 'BILLS-119hr6875ih.pdf', "shall require a license for the export", 'country of concern', ['shall require a license for the export', 'country of concern'],
  'H.R. 6875, AI OVERWATCH Act, as introduced, the new section\'s subsection (b)(1), page {pp}'),
 ('c2_match_c1', 'BILLS-119hr8170ih.pdf', 'annually thereafter, the covered agency heads shall', 'U.S. restrictions.', ['covered semiconductor manufacturing equipment', 'covered facilities in countries of concern'],
  'H.R. 8170, MATCH Act, as introduced, section 3(c)(1), page {pp}'),
 ('c2_diffusion_license', 'FR-2025-01-15_2025-00636.pdf', 'This rule requires a license to', 'destination.', ['advanced computing ICs', 'model weights of the most advanced AI models'],
  'Federal Register, Jan. 15, 2025, PDF p. {pp} · Regulations.gov ID BIS-2025-0001'),
 ('c1_bis_dateline', 'bis/bis_press_release_2025-05-13__printed_offline.pdf', 'FOR IMMEDIATE RELEASE', 'Media Contact:', ['May 13, 2025'],
  'Bureau of Industry and Security, press release, May 13, 2025: its dateline'),
 ('c1_bis_rescission_replacement', 'bis/bis_press_release_2025-05-13__printed_offline.pdf', 'BIS plans to publish a regulation', 'replacement rule in the future.', ['formalizing the rescission', 'will issue a replacement rule in the future'],
  'Bureau of Industry and Security, press release, May 13, 2025'),
]
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
def alnum(s): return re.sub(r'[^a-z0-9]', '', s.replace('\u2019', "'").lower())
def lines_of(pdf, tmp):
    h = os.path.join(tmp, 'b.html'); subprocess.run(['pdftotext', '-bbox-layout', pdf, h], check=True)
    s = open(h, encoding='utf-8').read(); out = []
    for pi, pm in enumerate(re.finditer(r'<page width="[\d.]+" height="[\d.]+">(.*?)</page>', s, re.S)):
        for blk in re.finditer(r'<block[^>]*>(.*?)</block>', pm.group(1), re.S):
            for lm in re.finditer(r'<line xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</line>', blk.group(1), re.S):
                ws = [(float(a), float(b), float(c), float(d), html.unescape(t)) for a, b, c, d, t in re.findall(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>', lm.group(5))]
                if ws: out.append({'page': pi, 'box': tuple(float(lm.group(i)) for i in range(1, 5)), 'words': ws, 'text': ' '.join(w[4] for w in ws)})
    return out
def find(L, passage, start=0, numbers_out=True):
    stream, where = '', []
    for li in range(start, len(L)):
        for wi, w in enumerate(L[li]['words']):
            t = w[4]
            if numbers_out and re.fullmatch(r'\d{1,2}', t) and wi == 0: continue   # a bill's printed line number
            a = alnum(t); stream += a; where += [(li, wi)] * len(a)
    t = alnum(passage); j = stream.find(t)
    if j < 0 or not t: return None
    k = sorted(set(where[j:j + len(t)])); return k[0][0], k[-1][0], k
for name, pdf_name, first, last, marks, label in SPEC:
    pdf = os.path.join(E, 'pages', pdf_name if '/' in pdf_name else os.path.join('govinfo', pdf_name)); tmp = tempfile.mkdtemp(dir=SCR)
    L = lines_of(pdf, tmp)
    f = find(L, first); assert f, (name, first); a = f[0]
    g = find(L, last, a); assert g, (name, last); b = g[1]
    pg = L[a]['page']; assert L[b]['page'] == pg, (name, 'two pages')
    col = [i for i in range(a, b + 1)]
    subprocess.run(['pdftoppm', '-r', str(DPI), '-f', str(pg + 1), '-l', str(pg + 1), '-png', pdf, os.path.join(tmp, 'p')], check=True)
    page = Image.open(os.path.join(tmp, sorted(x for x in os.listdir(tmp) if x.endswith('.png'))[0])).convert('RGB'); s = DPI / 72
    x0 = min(L[i]['box'][0] for i in col); x1 = max(L[i]['box'][2] for i in col); y0 = L[a]['box'][1]; y1 = L[b]['box'][3]
    pad = 12; py = 1 if pdf_name.startswith('FR-') else (6 if '/' in pdf_name else 12)   # the Register's lines sit close: no sliver of a neighbouring line
    rect = [round(x0 * s) - pad, round(y0 * s) - py, round(x1 * s) + pad, round(y1 * s) + py]
    im = page.crop(rect); band = Image.new('RGB', im.size, (255, 255, 255)); d = ImageDraw.Draw(band)
    for m in marks:
        r = find(L[:b + 1], m, a); assert r, (name, m)
        byline = {}
        for li, wi in r[2]: byline.setdefault(li, []).append(L[li]['words'][wi])
        for li, ws in byline.items():
            lb = L[li]['box']
            d.rectangle([round(ws[0][0] * s) - rect[0] - 3, round(lb[1] * s) - rect[1] + 1, round(ws[-1][2] * s) - rect[0] + 3, round(lb[3] * s) - rect[1] - 1], fill=BAND)
    im = ImageChops.multiply(im, band); out = os.path.join(OUT, name + '.png'); im.save(out, optimize=True)
    import numpy as np
    gimg = np.asarray(im.convert('L')) < 110; prof = gimg.sum(axis=1); runs = []; st = None
    for yy, v in enumerate(prof):
        if v > 0 and st is None: st = yy
        if v == 0 and st is not None: runs.append((st, yy)); st = None
    xs = []
    for a0, b0 in runs:
        if b0 - a0 < 8: continue
        mx = prof[a0:b0].max(); core = [yy for yy in range(a0, b0) if prof[yy] >= 0.4 * mx]; xs.append(core[-1] - core[0] + 1)
    xs.sort(); xh = xs[len(xs) // 2] if xs else 0
    meta = {'crop': name, 'x_height_px_as_cut': int(xh), 'file': name + '.png', 'document_in_pages': 'pages/' + (pdf_name if '/' in pdf_name else 'govinfo/' + pdf_name), 'document_sha256': sha(pdf), 'rendered_page': pg + 1, 'dpi': DPI,
            'rectangle_px': rect, 'how_rendered': ('the saved press release pages/bis/bis_press_release_2025-05-13.html printed to PDF offline by headless Chrome with every host name blocked (--host-resolver-rules MAP * ~NOTFOUND), one CSS rule added to a copy: @page{size:5.5in 30in;margin:0.25in}; that PDF ' if '/' in pdf_name else 'the PDF held whole in pages/govinfo/ ') + 'drawn at 300 dpi by pdftoppm; one rectangle of whole printed lines cut once in one column; marked words under a translucent band multiplied over the pixels',
            'printed_lines': [L[i]['text'] for i in col], 'passage': ' '.join(L[i]['text'] for i in col), 'marked': marks, 'label': label.format(pp=pg + 1),
            'width_px': im.width, 'height_px': im.height}
    json.dump(meta, open(os.path.join(OUT, name + '.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print(name, 'page', pg + 1, 'lines', len(col), im.size)
