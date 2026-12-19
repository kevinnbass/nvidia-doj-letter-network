#!/usr/bin/env python3
"""make_crops.py: makes crops/ (every crop drawn on cards 2 and 3): one PNG per crop, a JSON beside it.
  python3 -I -B tools/make_crops.py --sources <folder> --scratch <folder> [--render | --render-print]
--sources: the saved company copies, NOT in this entry (names in record/company_documents.tsv, column kept_outside_the_entry_as).
--render: make the renderings again: each analysis .docx used (pages/california/sb53/) rendered unchanged to PDF by LibreOffice
  headless (soffice --convert-to pdf) into pages/california/analyses_rendered/; the print of July 17, 2025 set as plain HTML by
  build/plain_print.py and printed to PDF by headless Chrome with every network name blocked into pages/california/plain/.
  Without it, the renderings already in the entry are used (their sha256 in pages/INDEX.tsv and in each crop's JSON).
How each source becomes pixels: a rendering (or the framework's own PDF) by pdftoppm at 300 dpi. Each crop is ONE rectangle
of the rendered page holding the passage's printed lines (found by pdftotext -bbox-layout), as printed; a printed line too long
to read at 390 px is cut once in two, the parts in the order printed (JSON: long_lines_in_two_parts). Only the key words are
marked: a translucent band multiplied over the pixels (every letter stays as dark as printed). The cutting functions are the
posted entry SL4's, unchanged."""
import argparse, hashlib, json, os, re, subprocess, sys, tempfile
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(H, 'build'))
import card  # noqa: E402
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402




def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def chrome(html_path, pdf_path, scratch):
    prof = tempfile.mkdtemp(dir=scratch)
    env = dict(os.environ, HOME=prof)
    subprocess.run(['google-chrome', '--headless=new', '--no-sandbox', '--disable-gpu', '--no-first-run', '--user-data-dir=' + prof,
                    '--host-resolver-rules=MAP * ~NOTFOUND', '--proxy-server=http://127.0.0.1:9', '--no-pdf-header-footer',
                    '--print-to-pdf=' + pdf_path, 'file://' + os.path.abspath(html_path)], check=True, env=env,
                   capture_output=True, timeout=180)


def margin_line(pages, pi, y0, y1):
    """The printed line number in the margin beside a line (New York's prints), else ''."""
    for w in pages[pi][2]:
        if w[4].isdigit() and len(w[4]) <= 2 and w[2] < 80 and abs((w[1] + w[3]) / 2 - (y0 + y1) / 2) < 3:
            return w[4]
    return ''


HEADER_WORD = re.compile(r'^(Public|Act|104-0538|SB0315|Enrolled|LRB\d*|\d{5}|SPS|b)$')


def body_line(pages, pi, y0):
    """Line k of the page's body, counted from the top, BOTH page header lines left out ("Public Act 104-0538" and
    "SB0315 Enrolled LRB104 06438 SPS 16474 b"; round 2: the second header line had been counted as line 1).
    Illinois' print has no line numbers: the count is for the JSON only and is on no label."""
    rows = {}
    for w in pages[pi][2]:
        rows.setdefault(round(w[1]), []).append(w[4])
    ys = sorted(y for y, ws in rows.items() if not all(HEADER_WORD.match(t) for t in ws))
    merged = []
    for y in ys:
        if not merged or y - merged[-1] > 4:
            merged.append(y)
    return str(1 + sum(1 for y in merged if y < round(y0) - 2))


def _runs(ws, keep):
    """Runs of consecutive kept words on one printed line (for the marks)."""
    out, cur = [], []
    for w in sorted(ws):
        if keep(w):
            cur.append(w)
        elif cur:
            out.append(cur); cur = []
    if cur:
        out.append(cur)
    return out


def cut(pdf, passage, mark=None, unmark=(), words=None, avail=None):
    """ONE rectangle of the rendered page holding the passage's printed lines (whole lines, as printed, the margin numbers
    with them), on the page's own ground. The marked words (each phrase of `mark`, default the passage; less the words of
    `unmark`) lie under a translucent band multiplied over the pixels. If a printed line set at the card's x-height would not fit
    `avail` card pixels, each printed line is cut ONCE in two at the word gap that makes the wider part narrowest, the two parts in the order
    printed (returned split=True). Returns (image, page index, pages, first line box, printed line count, split, x-height px)."""
    pages = words or card.words_of(pdf)
    hit = card.find(pages, passage)
    if hit is None:
        raise SystemExit('passage not found on its page: ' + passage[:70])
    pi, pw, ph, ws = hit
    allw = pages[pi][2]
    mk = []
    for m in ([mark] if isinstance(mark, str) else (mark or [passage])):
        h2 = card.find([(pw, ph, ws)], m)
        if h2 is None:
            raise SystemExit('mark not inside its passage: ' + m)
        mk += h2[3]
        k = ws.index(h2[3][-1]) + 1  # find() passes over number-only words: take in the mark's closing number ("SB 53")
        tail = [t for t in m.split() if t.strip('().,').isdigit()]
        while tail and m.split()[-1].strip('().,').isdigit() and k < len(ws) and ws[k][4].strip('().,') in tail:
            mk.append(ws[k]); tail.remove(ws[k][4].strip('().,')); k += 1
    un = {card.alnum(u) for u in unmark}
    mkids = {id(w) for w in mk if card.alnum(w[4]) not in un}
    hs = sorted(w[3] - w[1] for w in ws)
    hmed = hs[len(hs) // 2]
    lids = []
    for w in ws:
        if w[5] not in lids and (w[3] - w[1]) >= 0.75 * hmed:
            lids.append(w[5])
    lines = [[w for w in allw if w[5] == lid] for lid in lids]  # whole printed lines
    # the margin number of a New York line is a line of its own in the word list: take it in by its height
    for ln in lines:
        y0, y1 = min(w[1] for w in ln), max(w[3] for w in ln)
        ln += [w for w in allw if w[4].isdigit() and len(w[4]) <= 2 and w[2] < 80 and abs((w[1] + w[3]) / 2 - (y0 + y1) / 2) < 3 and w not in ln]
    img = card.render(pdf, pi)
    s = img.width / pw
    tops = [min(w[1] for w in ln) for ln in lines]
    bots = [max(w[3] for w in ln) for ln in lines]
    others = sorted({(w[1], w[3]) for w in allw if w[5] not in lids and not any(w in ln for ln in lines)})
    above = max([b for t, b in others if b <= tops[0] + 0.5] or [tops[0] - 6])
    below = min([t for t, b in others if t >= bots[-1] - 0.5] or [bots[-1] + 6])
    T = int(s * (tops[0] - min(4, (tops[0] - above) / 2)))
    B = int(s * (bots[-1] + min(4, (below - bots[-1]) / 2)))
    L = int(s * min(w[0] for ln in lines for w in ln)) - 14
    R = int(s * max(w[2] for ln in lines for w in ln)) + 14
    a = np.asarray(img).astype(np.float32)
    band = np.array(card.HIGHLIGHT, dtype=np.float32) / 255.0
    # round 2: each band stays inside its own printed line's share of the page (between the midpoints to the lines above and
    # below), so no band reaches across a seam into a neighbouring line's part (the check saw hairline slivers there)
    mids = [T / s] + [(b + t) / 2 for b, t in zip(bots, tops[1:])] + [B / s]
    for k, ln in enumerate(lines):
        for run in _runs(ln, lambda w: id(w) in mkids):
            x0, x1 = int(s * run[0][0]) - 4, int(s * run[-1][2]) + 4
            y0, y1 = int(s * min(w[1] for w in run)) - 2, int(s * max(w[3] for w in run)) + 2
            y0, y1 = max(y0, int(s * mids[k]) + 1), min(y1, int(s * mids[k + 1]) - 1)
            a[y0:y1, x0:x1] *= band
    page = Image.fromarray(a.clip(0, 255).astype(np.uint8))
    rect = page.crop((L, T, R, B))
    xh = card.measure(rect)[0]
    split = bool(avail) and rect.width * (card.XH_TARGET / xh) > avail
    if not split:
        return rect, pi, pages, (tops[0], bots[0]), len(lines), False, xh
    # each printed line cut once in two, at the word gap nearest the middle of the rectangle; parts in the order printed
    parts = []
    for k, ln in enumerate(lines):
        ws2 = sorted(ln)
        gaps = [((p[2] + q[0]) / 2) for p, q in zip(ws2, ws2[1:])]
        r = int(s * ws2[-1][2]) + 14  # this printed line's own right end
        g = min(gaps, key=lambda x: max(x * s - L, r - x * s)) if gaps else r / s  # the cut that makes the wider part narrowest
        y0, y1 = int(s * mids[k]), int(s * mids[k + 1])
        parts.append(page.crop((L, y0, int(s * g), y1)))
        if gaps:
            parts.append(page.crop((int(s * g), y0, r, y1)))
    wmax = max(p.width for p in parts)
    out = Image.new('RGB', (wmax + 14, sum(p.height for p in parts)), (255, 255, 255))
    yy = 0
    for k, p in enumerate(parts):
        out.paste(p, (0 if k % 2 == 0 else 14, yy)); yy += p.height
    return out, pi, pages, (tops[0], bots[0]), len(lines), True, card.measure(out)[0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--sources', required=True)
    ap.add_argument('--scratch', required=True)
    ap.add_argument('--render', action='store_true')
    ap.add_argument('--render-print', action='store_true', help='make only the rendering of the print of July 17, 2025 again')
    a = ap.parse_args()
    os.makedirs(a.scratch, exist_ok=True)
    docs = {d['document']: d for d in card.tsv(os.path.join(H, 'record', 'company_documents.tsv'))}
    if a.render_print and not a.render:
        pl = os.path.join(H, 'pages', 'california', 'plain')
        x = os.path.join(H, 'pages', 'california', 'sb53', 'PRINT__2025-07-17__Amended_Assembly__version_94.xml')
        h = os.path.join(pl, 'PRINT__2025-07-17__Amended_Assembly__version_94.plain.html')
        subprocess.run([sys.executable, '-I', '-B', os.path.join(H, 'build', 'plain_print.py'), x, h,
                        'California Senate Bill 53, as amended in the Assembly July 17, 2025'], check=True)
        chrome(h, h.replace('.html', '.pdf'), a.scratch)
    if a.render:
        ar = os.path.join(H, 'pages', 'california', 'analyses_rendered')
        os.makedirs(ar, exist_ok=True)
        for c in card.CROPS:
            if c['file'].startswith('pages/california/analyses_rendered/'):
                prof = tempfile.mkdtemp(dir=a.scratch)
                subprocess.run(['soffice', '-env:UserInstallation=file://' + prof, '--headless', '--convert-to', 'pdf', '--outdir', ar,
                                os.path.join(H, c['source_file'])], check=True, capture_output=True, timeout=300)
        pl = os.path.join(H, 'pages', 'california', 'plain')
        os.makedirs(pl, exist_ok=True)
        x = os.path.join(H, 'pages', 'california', 'sb53', 'PRINT__2025-07-17__Amended_Assembly__version_94.xml')
        h = os.path.join(pl, 'PRINT__2025-07-17__Amended_Assembly__version_94.plain.html')
        subprocess.run([sys.executable, '-I', '-B', os.path.join(H, 'build', 'plain_print.py'), x, h,
                        'California Senate Bill 53, as amended in the Assembly July 17, 2025'], check=True)
        chrome(h, h.replace('.html', '.pdf'), a.scratch)
    os.makedirs(os.path.join(H, 'crops'), exist_ok=True)
    cache = {}
    for c in card.CROPS:
        if c['source'] == 'gov':
            pdf = os.path.join(H, c['file'])
            src_sha = sha(os.path.join(H, c['source_file']))
            how = c['how']
        else:
            d = docs[c['file']]
            saved = os.path.join(a.sources, d['kept_outside_the_entry_as'])
            if sha(saved) != d['sha256']:
                raise SystemExit('saved copy differs from the record: ' + saved)
            src_sha = d['sha256']
            pdf = saved
            how = 'the saved PDF as printed, rendered by pdftoppm at 300 dpi'
        if pdf not in cache:
            cache[pdf] = card.words_of(pdf)
        im, pi, pages, first, nlines, split, xh = cut(pdf, c['passage'], c.get('mark'), c.get('unmark', ()), cache[pdf], card.CROP_AVAIL)
        meta = {'crop': c['name'], 'card': c['card'], 'label': c['label'],
                'source_file': c['source_file'] if c['source'] == 'gov' else docs[c['file']]['address'],
                'source_sha256': src_sha, 'rendering_sha256': sha(pdf), 'page_of_rendering': pi + 1,
                'printed_lines': nlines, 'passage': c['passage'], 'marked': c.get('mark') or c['passage'],
                'long_lines_in_two_parts': split, 'x_height_px_as_cut': xh,
                'how_cut': how + ('; ONE rectangle of the rendered page holding the passage\'s printed lines, as printed, on the page\'s own ground'
                                  if not split else '; the passage\'s printed lines, each cut ONCE in two at the word gap that makes the wider part narrowest (a line too long to read at 390 px), the parts in the order printed')
                + '; the marked words under a translucent band multiplied over the pixels (every letter as dark as printed)',
                'file': c['name'] + '.png', 'width_px': im.width, 'height_px': im.height}
        im.save(os.path.join(H, 'crops', c['name'] + '.png'))
        with open(os.path.join(H, 'crops', c['name'] + '.json'), 'w', encoding='utf-8') as fh:
            json.dump(meta, fh, ensure_ascii=False, indent=1)
            fh.write('\n')
        print(c['name'], 'page', pi + 1, nlines, 'lines', 'split' if split else '', im.size)


if __name__ == '__main__':
    main()
