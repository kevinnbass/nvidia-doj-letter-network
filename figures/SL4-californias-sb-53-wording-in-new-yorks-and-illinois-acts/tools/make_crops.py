#!/usr/bin/env python3
"""make_crops.py: makes crops/ (every crop drawn on the three cards): one PNG per crop, a JSON beside it.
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
    for ln in lines:
        for run in _runs(ln, lambda w: id(w) in mkids):
            x0, x1 = int(s * run[0][0]) - 4, int(s * run[-1][2]) + 4
            y0, y1 = int(s * min(w[1] for w in run)) - 2, int(s * max(w[3] for w in run)) + 2
            a[y0:y1, x0:x1] *= band
    page = Image.fromarray(a.clip(0, 255).astype(np.uint8))
    rect = page.crop((L, T, R, B))
    xh = card.measure(rect)[0]
    split = bool(avail) and rect.width * (card.XH_TARGET / xh) > avail
    if not split:
        return rect, pi, pages, (tops[0], bots[0]), len(lines), False, xh
    # each printed line cut once in two, at the word gap nearest the middle of the rectangle; parts in the order printed
    mids = [T / s] + [(b + t) / 2 for b, t in zip(bots, tops[1:])] + [B / s]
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
    a = ap.parse_args()
    os.makedirs(a.scratch, exist_ok=True)
    docs = {d['document']: d for d in card.tsv(os.path.join(H, 'record', 'company_documents.tsv'))}
    ca_html = os.path.join(H, 'pages', 'california', 'CA-SB53-2025-CHP.plain.html')
    ca_pdf = os.path.join(H, 'pages', 'california', 'CA-SB53-2025-CHP.plain.pdf')
    rend = os.path.join(a.sources, 'renderings')
    os.makedirs(rend, exist_ok=True)
    if a.render:
        subprocess.run([sys.executable, '-I', '-B', os.path.join(H, 'tools', 'sb53_plain_html.py')], check=True)
        chrome(ca_html, ca_pdf, a.scratch)
        for d in docs.values():
            if d['kept_outside_the_entry_as'].endswith('.html'):
                src = os.path.join(a.sources, d['kept_outside_the_entry_as'])
                rule = NARROW + (OPEN_RULE if d['document'] in OPEN_DRAWERS else '')  # the page printed at a phone's width
                t = open(src, encoding='utf-8').read().replace('</head>', '<style>' + rule + '</style></head>', 1)
                src = os.path.join(a.scratch, d['document'] + '.narrow.html')
                open(src, 'w', encoding='utf-8').write(t)
                chrome(src, os.path.join(rend, d['document'] + '.pdf'), a.scratch)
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
            pdf = saved if saved.endswith('.pdf') else os.path.join(rend, d['document'] + '.pdf')
            how = ('the saved PDF rendered by pdftoppm at 300 dpi' if saved.endswith('.pdf') else
                   'the saved HTML printed to PDF by headless Chrome with every network name blocked, on a page 3.4 inches wide (one CSS rule '
                   'added to a copy: ' + NARROW + '), so the page\'s own text wraps in short lines as on a phone; that PDF rendered by pdftoppm at 300 dpi')
            if not saved.endswith('.pdf'):
                c['window'] = '3.4 inches (326 CSS px), margins 0.2 inch'
            if c['file'] in OPEN_DRAWERS:
                how += ('; the sentence stands in the page\'s closed drawer "Model safety & oversight" (under "Our policy priorities"), so the '
                        'same copy also carries ' + OPEN_RULE + ' to open the drawers')
        if pdf not in cache:
            cache[pdf] = card.words_of(pdf)
        im, pi, pages, first, nlines, split, xh = cut(pdf, c['passage'], c.get('mark'), c.get('unmark', ()), cache[pdf], card.CROP_AVAIL)
        line_no = margin_line(pages, pi, *first) if c.get('lines') == 'margin' else (body_line(pages, pi, first[0]) if c.get('lines') == 'body' else '')
        meta = {'crop': c['name'], 'card': c['card'], 'label': c['label'], 'source_file': c['file'] if c['source'] == 'gov' else docs[c['file']]['address'],
                'source_sha256': src_sha, 'rendering_sha256': sha(pdf), 'page_of_rendering': pi + 1,
                'printed_line_of_first_line': line_no, 'line_kind': {'margin': 'the number printed in the margin', 'body': 'counted from the top of the page body, headers left out'}.get(c.get('lines'), 'none (no lines in this source)'),
                'printed_lines': nlines, 'passage': c['passage'], 'marked': c.get('mark') or c['passage'], 'not_marked': list(c.get('unmark', ())),
                'page_width_of_rendering': c.get('window', ''),
                'long_lines_in_two_parts': split, 'x_height_px_as_cut': xh,
                'how_cut': how + ('; ONE rectangle of the rendered page holding the passage\'s printed lines, as printed, on the page\'s own ground'
                                  if not split else '; the passage\'s printed lines, each cut ONCE in two at the word gap that makes the wider part narrowest (a line too long to read at 390 px), the parts in the order printed')
                + '; the marked words under a translucent band multiplied over the pixels (every letter as dark as printed)',
                'file': c['name'] + '.png', 'width_px': im.width, 'height_px': im.height}
        im.save(os.path.join(H, 'crops', c['name'] + '.png'))
        with open(os.path.join(H, 'crops', c['name'] + '.json'), 'w', encoding='utf-8') as fh:
            json.dump(meta, fh, ensure_ascii=False, indent=1)
            fh.write('\n')
        print(c['name'], 'page', pi + 1, 'line', line_no, nlines, 'lines', 'split' if split else '', im.size)


if __name__ == '__main__':
    main()
