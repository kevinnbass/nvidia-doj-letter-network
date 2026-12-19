#!/usr/bin/env python3
"""make_crops.py: makes crops/ (every crop drawn on the cards): one PNG per crop, a JSON beside it.
  python3 -I -B tools/make_crops.py
Every crop of this entry is cut from an official print held whole in pages/bills/ (pdftoppm at 300 dpi of the file itself).
(The text below is the published entry's description of the same tool, kept for its method; this entry has no company page and
no rendering of SB 53.)
  python3 -I -B tools/make_crops.py --sources <folder> --scratch <folder> [--render]
--sources: the saved company copies, NOT in this entry (names in record/company_documents.tsv, column kept_outside_the_entry_as).
--render: make the renderings again (headless Chrome, every network name blocked: --host-resolver-rules "MAP * ~NOTFOUND" and a
  dead proxy; print to PDF, no header or footer). Without it, the renderings already made are used:
  pages/california/CA-SB53-2025-CHP.plain.pdf (in this entry) and <sources>/renderings/*.pdf (outside it; their sha256 in the JSONs).
How each source becomes pixels:
  California SB 53: the official XML (caml:Bill) written as plain HTML by tools/sb53_plain_html.py (each caml:Num as a heading
    line, each <p> as a paragraph, the words as in the XML, Courier 10 pt in a 6.5-inch column), printed to PDF by Chrome,
    then pdftoppm at 300 dpi. The XML holds no page or line: a crop of it is labelled by its section only.
  New York S6953-B and S8828, Illinois Public Act 104-0538, Anthropic's Risk Report (PDF): pdftoppm at 300 dpi of the file itself.
  Anthropic's web pages and the essay: the saved HTML printed to PDF by Chrome with the network blocked, then pdftoppm at 300 dpi.
Each crop is ONE rectangle of the rendered page holding the passage's printed lines (found by pdftotext -bbox-layout), as
printed; a printed line too long to read at 390 px is cut once in two, the parts in the order printed (JSON: long_lines_in_two_parts).
Only the key words are marked: a translucent band multiplied over the pixels (every letter stays as dark as printed).
Company web pages and SB 53's plain rendering are printed on a narrow page, so their own text wraps as on a phone."""
import argparse, hashlib, json, os, re, subprocess, sys, tempfile
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(H, 'build'))
import card  # noqa: E402
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402


OPEN_DRAWERS = {'policy_page'}  # its sentence stands in the closed drawer "Model safety & oversight" under "Our policy priorities"
OPEN_RULE = '[hidden]{display:block !important}'
NARROW = '@page{size:3.4in 30in;margin:0.2in}'  # a 3.4-inch page (326 CSS px): the page's own text wraps as on a phone


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def chrome(html_path, pdf_path, scratch):
    prof = tempfile.mkdtemp(dir=scratch)
    env = dict(os.environ, HOME=prof)
    subprocess.run(['google-chrome', '--headless=new', '--no-sandbox', '--disable-gpu', '--no-first-run', '--user-data-dir=' + prof,
                    '--host-resolver-rules=MAP * ~NOTFOUND', '--proxy-server=http://127.0.0.1:9', '--no-pdf-header-footer',
                    '--print-to-pdf=' + pdf_path, 'file://' + os.path.abspath(html_path)], check=True, env=env,
                   capture_output=True, timeout=180)


def _runs(ws, keep):
    """Runs of consecutive kept words on one printed row (for the marks)."""
    out, cur = [], []
    for w in sorted(ws):
        if keep(w):
            cur.append(w)
        elif cur:
            out.append(cur); cur = []
    if cur:
        out.append(cur)
    return out


def rows_of(allw, ws):
    """The printed rows that hold the passage's words: every word of the page whose vertical centre lies within 3 pt of a
    passage word's (so the margin line number and the whole printed line come with it), in print order."""
    cs = sorted({round((w[1] + w[3]) / 2, 1) for w in ws})
    groups = []
    for c in cs:
        if not groups or c - groups[-1][-1] > 3:
            groups.append([c])
        else:
            groups[-1].append(c)
    rows = []
    for g in groups:
        c0 = sum(g) / len(g)
        rows.append(sorted([w for w in allw if abs((w[1] + w[3]) / 2 - c0) <= 3], key=lambda w: w[0]))
    return rows


def line_number(row):
    """The number printed at the left of a row (the print's own line number), else ''."""
    w = row[0]
    return w[4] if w[4].isdigit() and len(w[4]) <= 3 else ''


def cut(pdf, passage, mark=None, unmark=(), words=None, avail=None):
    """Whole printed rows of the rendered page (300 dpi), on the page's own ground, the key words under a translucent band
    multiplied over the pixels. ONE rectangle when it reads at the card's x-height within `avail`; else each printed row is cut
    ONCE in two at the word gap that makes the wider part narrowest, the parts in the order printed (split=True).
    Returns (image, page index, pages, first row's line number, number of printed rows, split, x-height px)."""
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
    un = {card.alnum(u) for u in unmark}
    rows = rows_of(allw, ws)
    lnums = {(r[0][0], r[0][1]) for r in rows if line_number(r)}  # the print's own line numbers are never marked
    mkids = {(w[0], w[1]) for w in mk if card.alnum(w[4]) not in un and (w[0], w[1]) not in lnums}
    img = card.render(pdf, pi)
    s = img.width / pw
    a = np.asarray(img).astype(np.float32)
    band = np.array(card.HIGHLIGHT, dtype=np.float32) / 255.0
    for row in rows:
        for run in _runs(row, lambda w: (w[0], w[1]) in mkids):
            x0, x1 = int(s * run[0][0]) - 4, int(s * run[-1][2]) + 4
            y0, y1 = int(s * min(w[1] for w in run)) - 2, int(s * max(w[3] for w in run)) + 2
            a[y0:y1, x0:x1] *= band
    page = Image.fromarray(a.clip(0, 255).astype(np.uint8))
    L = int(s * min(w[0] for r in rows for w in r)) - 14
    R = int(s * max(w[2] for r in rows for w in r)) + 14
    tops = [min(w[1] for w in r) for r in rows]
    bots = [max(w[3] for w in r) for r in rows]
    others = sorted({(w[1], w[3]) for w in allw if not any(w in r for r in rows)})
    above = max([b for t, b in others if b <= tops[0] + 0.5] or [tops[0] - 6])
    below = min([t for t, b in others if t >= bots[-1] - 0.5] or [bots[-1] + 6])
    T = int(s * (tops[0] - min(4, (tops[0] - above) / 2)))
    B = int(s * (bots[-1] + min(4, (below - bots[-1]) / 2)))
    rect = page.crop((L, T, R, B))
    xh = card.measure(rect)[0]
    first = line_number(rows[0])
    split = bool(avail) and rect.width * (card.XH_TARGET / xh) > avail
    if not split:
        return rect, pi, pages, first, len(rows), False, xh
    parts = []  # (picture, indent)
    sc = card.XH_TARGET / xh
    for k, row in enumerate(rows):
        gaps = [((p[2] + q[0]) / 2) for p, q in zip(row, row[1:])]
        r = int(s * row[-1][2]) + 14
        y0 = int(s * (tops[k] - 0.8)); y1 = int(s * (bots[k] + 0.8))  # each part: its printed row and 0.8 pt above and below
        if (r - L) * sc + 20 <= avail or not gaps:  # round 2 (check 2c): a printed line short enough to read at 390 stays whole
            parts.append((page.crop((L, y0, r, y1)), 0)); continue
        g = min(gaps, key=lambda x: max(x * s - L, r - x * s))
        parts.append((page.crop((L, y0, int(s * g), y1)), 0))
        parts.append((page.crop((int(s * g), y0, r, y1)), 14))
    wmax = max(p.width + ind for p, ind in parts)
    out = Image.new('RGB', (wmax, sum(p.height for p, ind in parts) + 4 * len(parts)), (255, 255, 255))
    yy = 0
    for p, ind in parts:
        out.paste(p, (ind, yy)); yy += p.height + 4
    return out, pi, pages, first, len(rows), True, card.measure(out)[0]


def main():
    os.makedirs(os.path.join(H, 'crops'), exist_ok=True)
    cache = {}
    for c in card.CROPS:
        pdf = os.path.join(H, c['file'])
        if pdf not in cache:
            cache[pdf] = card.words_of(pdf)
        im, pi, pages, first, nlines, split, xh = cut(pdf, c['passage'], c.get('mark'), c.get('unmark', ()), cache[pdf], card.CROP_AVAIL)
        line_no = first
        meta = {'crop': c['name'], 'card': c['card'], 'label': c['label'], 'source_file': c['file'], 'source_sha256': sha(pdf),
                'page_of_pdf': pi + 1, 'printed_page': c['printed_page'], 'printed_line_of_first_line': line_no,
                'line_kind': 'the number printed in the margin', 'printed_lines': nlines, 'passage': c['passage'],
                'marked': c.get('mark') or c['passage'], 'not_marked': list(c.get('unmark', ())),
                'long_lines_in_two_parts': split, 'x_height_px_as_cut': xh,
                'how_cut': c['how'] + ('; ONE rectangle of the rendered page holding the passage\'s printed lines, as printed, on the page\'s own ground'
                                       if not split else '; the passage\'s printed lines, each cut ONCE in two at the word gap that makes the wider part narrowest (a line too long to read at 390 px), the parts in the order printed')
                + '; the marked words under a translucent band multiplied over the pixels (every letter as dark as printed)',
                'file': c['name'] + '.png', 'width_px': im.width, 'height_px': im.height}
        im.save(os.path.join(H, 'crops', c['name'] + '.png'))
        with open(os.path.join(H, 'crops', c['name'] + '.json'), 'w', encoding='utf-8') as fh:
            json.dump(meta, fh, ensure_ascii=False, indent=1)
            fh.write('\n')
        print(c['name'], 'pdf page', pi + 1, 'line', line_no, nlines, 'lines', 'split' if split else '', im.size)


if __name__ == '__main__':
    main()
