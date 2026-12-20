#!/usr/bin/env python3
"""Cut the marked crops of the cards from the PDFs as printed (or as rendered from a saved web page).

Usage: python3 -I -B tools/make_crops.py SPEC.json OUT_CROPS_DIR SCRATCH_DIR
SPEC.json: list of {crop, card, label, pdf, source_file, source_sha256, how_rendered, page, first, last, marks, claims}
Each crop is ONE rectangle of whole printed lines (from the line holding `first` to the line holding `last`),
rendered by pdftoppm at 300 dpi, cut once, with a hairline border added on the card (not here). The words of
each phrase in `marks` get a translucent band multiplied over the pixels (every letter stays as dark as printed).
A JSON beside each PNG records the passage as the text layer gives it, the box and the sha256 of the rendering.
"""
import hashlib, json, os, re, subprocess, sys
from html import unescape
from PIL import Image, ImageChops, ImageDraw

DPI = 300
K = DPI / 72.0
BAND = (246, 205, 182)


def words(pdf, page):
    out = subprocess.run(['pdftotext', '-f', str(page), '-l', str(page), '-bbox', pdf, '-'],
                         capture_output=True, text=True, check=True).stdout
    w = []
    for m in re.finditer(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>', out):
        x0, y0, x1, y1 = map(float, m.groups()[:4])
        w.append([x0, y0, x1, y1, unescape(m.group(5))])
    return w


def lines_of(w, tol=3.0):
    w = sorted(w, key=lambda a: (round((a[1] + a[3]) / 2 / 3.0), a[0]))
    lines = []
    for a in w:
        mid = (a[1] + a[3]) / 2
        if lines and abs(lines[-1]['mid'] - mid) < tol:
            lines[-1]['w'].append(a)
        else:
            lines.append({'mid': mid, 'w': [a]})
    for L in lines:
        L['w'].sort(key=lambda a: a[0])
        L['text'] = ' '.join(a[4] for a in L['w'])
    lines.sort(key=lambda L: L['mid'])
    return lines


def find_line(lines, phrase, start=0):
    for i in range(start, len(lines)):
        if phrase in lines[i]['text']:
            return i
    raise SystemExit('not found: %r' % phrase)


def main(spec, outdir, scratch):
    os.makedirs(outdir, exist_ok=True)
    for c in json.load(open(spec, encoding='utf-8')):
        pdf, page = c['pdf'], c['page']
        png = os.path.join(scratch, 'render_%s_p%d' % (hashlib.sha256(pdf.encode()).hexdigest()[:8], page))
        if not os.path.exists(png + '.png'):
            subprocess.run(['nice', '-n', '19', 'pdftoppm', '-r', str(DPI), '-f', str(page), '-l', str(page), '-singlefile', '-png', pdf, png], check=True)
        im = Image.open(png + '.png').convert('RGB')
        lines = lines_of(words(pdf, page), c.get('line_tol_pt', 3.0))
        i0 = find_line(lines, c['first'])
        i1 = find_line(lines, c['last'], i0)
        sel = lines[i0:i1 + 1]
        allw = [a for L in sel for a in L['w']]
        x0 = min(a[0] for a in allw) - 4; x1 = max(a[2] for a in allw) + 4
        y0 = min(a[1] for a in allw) + c.get('trim_top_pt', 0); y1 = max(a[3] for a in allw) + c.get('pad_bottom_pt', 3)
        if 'x_min' in c:
            x0 = c['x_min']
        box = tuple(int(round(v * K)) for v in (x0, y0, x1, y1))
        crop = im.crop(box)
        band = Image.new('RGB', crop.size, (255, 255, 255))
        d = ImageDraw.Draw(band)
        seq = [(a, L_i) for L_i, L in enumerate(sel) for a in L['w']]
        toks = [a[4] for a, _ in seq]
        marked = []
        for ph in c.get('marks', []):
            pt = ph.split()
            hit = False
            for s in range(len(toks) - len(pt) + 1):
                got = [t.strip('.,;:"\u201c\u201d') for t in toks[s:s + len(pt)]]
                want = [p.strip('.,;:"') for p in pt]
                prefix = got[:-1] == want[:-1] and got[-1] != want[-1] and got[-1].startswith(want[-1]) and c.get('mark_prefix_last')
                if got == want or prefix:
                    for j, (a, _) in enumerate(seq[s:s + len(pt)]):
                        h = a[3] - a[1]
                        x1w = a[2]
                        if prefix and j == len(pt) - 1:
                            # the last word printed joined to the next by a dash: band over its first letters only
                            x1w = a[0] + (a[2] - a[0]) * (len(want[-1]) + 0.3) / len(got[-1])
                        d.rectangle([int(a[0] * K) - box[0] - 3, int((a[1] + 0.12 * h) * K) - box[1], int(x1w * K) - box[0] + 3, int((a[3] - 0.04 * h) * K) - box[1]], fill=BAND)
                    hit = True
                    if not c.get('mark_all'):
                        break
            if not hit:
                raise SystemExit('mark not found in %s: %r' % (c['crop'], ph))
            marked.append(ph)
        crop = ImageChops.multiply(crop, band)
        how = 'pdftoppm at 300 dpi; ONE rectangle of whole printed lines, cut once; marked words under a translucent band multiplied over the pixels'
        if c.get('sentence_trim'):
            # the first printed line begins at the word that opens the first sentence; the last ends at the word that
            # closes the last sentence; every other line whole. Each line cut ONCE (or in two, split_lines); words of
            # other sentences on those two lines are left out (not painted over: the part is simply not cut).
            st = c['first'].split()[0]
            en = c['last'].split()[-1]
            spans = []
            for li, L in enumerate(sel):
                ws = L['w']
                a0 = ws[0][0]; a1 = ws[-1][2]
                if li == 0:
                    k0 = next(i for i in range(len(ws)) if ws[i][4] == st and ' '.join(w[4] for w in ws[i:]).startswith(c['first']))
                    ws = ws[k0:]; a0 = ws[0][0]
                if li == len(sel) - 1:
                    k1 = max(i for i in range(len(ws)) if ws[i][4] == en)
                    ws = ws[:k1 + 1]; a1 = ws[-1][2]
                hh = sorted(w[3] - w[1] for w in ws)[len(ws) // 2]
                ty = min(w[1] + c.get('trim_top_frac', 0) * (w[3] - w[1]) for w in ws) - 1.0
                by = max(w[3] for w in ws) + 1.0 - c.get('trim_bottom_frac', 0) * hh
                if c.get('split_lines') and len(ws) > 3:
                    gaps = [((ws[i][2] + ws[i + 1][0]) / 2, i) for i in range(len(ws) - 1)]
                    gx, gi = min(gaps, key=lambda g: max(g[0] - a0, a1 - g[0]))
                    spans.append((a0 - 2, gx, ty, by)); spans.append((gx, a1 + 2, ty, by))
                else:
                    spans.append((a0 - 2, a1 + 2, ty, by))
            parts = [crop.crop((max(0, int(round(u0 * K)) - box[0]), max(0, int(round(v0 * K)) - box[1]), int(round(u1 * K)) - box[0], int(round(v1 * K)) - box[1])) for u0, u1, v0, v1 in spans]
            bg = crop.getpixel((1, 1))
            if c.get('split_lines'):
                wmax = max(p.width for p in parts)
                out = Image.new('RGB', (wmax, sum(p.height for p in parts) + 6 * len(parts)), bg)
                yy = 0
                for p in parts:
                    out.paste(p, (0, yy)); yy += p.height + 6
                how += '; then each printed line cut ONCE in two at the word gap that makes the wider part narrowest, the parts in the order printed'
            else:
                out = Image.new('RGB', crop.size, bg)
                for (u0, u1, v0, v1), p in zip(spans, parts):
                    out.paste(p, (max(0, int(round(u0 * K)) - box[0]), max(0, int(round(v0 * K)) - box[1])))
                # the second line's band reaches up into the first line's descent: left of the first sentence's first
                # word, the descenders of the words before it are covered in the page's own colour
                dd = ImageDraw.Draw(out)
                y_first_bottom = max(w[3] for w in sel[0]['w'])
                dd.rectangle([0, 0, int(round(spans[0][0] * K)) - box[0] - 1, int(round(y_first_bottom * K)) - box[1]], fill=bg)
                how += '; left of the first word, the descenders of the words before it (which the next line band reaches) are covered in the page colour'
                how += '; each printed line in its printed place'
            how += '; the first line begins at the first word of the first sentence and the last line ends at the last word of the last sentence (the words of other sentences on those two lines are not cut)'
            crop = out
        elif c.get('split_lines'):
            # each printed line cut ONCE in two at the word gap that makes the wider part narrowest; parts in printed order
            parts = []
            tops = [min(a[1] for a in L['w'] if a[3] - a[1] > 6) for L in sel]
            bots = [max(a[3] for a in L['w'] if a[3] - a[1] > 6) for L in sel]
            cuts = [y0] + [bots[i] for i in range(len(sel) - 1)] + [y1]
            for li, L in enumerate(sel):
                ly0 = int(round(cuts[li] * K)) - box[1]
                ly1 = int(round(cuts[li + 1] * K)) - box[1]
                if c.get('split_tight'):
                    ly0 = int(round((tops[li] - 1.0) * K)) - box[1]
                    ly1 = int(round((bots[li] + 1.0) * K)) - box[1]
                gaps = [(a[2] + b[0]) / 2 for a, b in zip(L['w'], L['w'][1:])]
                gx = min(gaps, key=lambda g: max(g - x0, x1 - g)) if gaps else x1
                g = int(round(gx * K)) - box[0]
                parts.append(crop.crop((0, max(0, ly0), g, ly1)))
                parts.append(crop.crop((g, max(0, ly0), crop.width, ly1)))
            wmax = max(p.width for p in parts)
            out = Image.new('RGB', (wmax, sum(p.height for p in parts) + 6 * len(parts)), (255, 255, 255))
            yy = 0
            for p in parts:
                out.paste(p, (0, yy)); yy += p.height + 6
            crop = out
            how += '; then each printed line cut ONCE in two at the word gap that makes the wider part narrowest, the parts in the order printed (long printed lines shown in two parts)'
        # x-height measured on the pixels: in each printed line (or part), the run of rows whose ink is at least half the
        # line's fullest row (the lower-case body); the median over lines
        g = crop.convert('L')
        px = g.load()
        rows = [sum(1 for x in range(g.width) if px[x, y] < 110) for y in range(g.height)]
        runs, cur, xs = [], [], []
        for y, v in enumerate(rows):
            if v > 0:
                cur.append(v)
            elif cur:
                runs.append(cur); cur = []
        if cur:
            runs.append(cur)
        for r in runs:
            if len(r) < 8:
                continue
            m = max(r)
            xs.append(sum(1 for v in r if v >= 0.5 * m))
        xs.sort()
        x_height = xs[len(xs) // 2] if xs else 0
        fn = os.path.join(outdir, c['crop'] + '.png')
        crop.save(fn, optimize=True)
        meta = dict(c)
        meta.pop('pdf')
        hts = sorted(a[3] - a[1] for L in sel for a in L['w'] if a[3] - a[1] > 6)
        meta['x_height_px_as_cut'] = x_height
        meta['median_word_box_height_px300'] = round(hts[len(hts) // 2] * K, 1)
        meta.update({'passage_text_layer': ' '.join(L['text'] for L in sel), 'printed_lines': len(sel),
                     'marked': marked, 'box_px_at_300dpi': list(box), 'file': c['crop'] + '.png',
                     'width_px': crop.size[0], 'height_px': crop.size[1],
                     'rendering_sha256': hashlib.sha256(open(png + '.png', 'rb').read()).hexdigest(),
                     'how_cut': how})
        json.dump(meta, open(os.path.join(outdir, c['crop'] + '.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
        print(c['crop'], crop.size, len(sel), 'lines')


if __name__ == '__main__':
    main(*sys.argv[1:4])
