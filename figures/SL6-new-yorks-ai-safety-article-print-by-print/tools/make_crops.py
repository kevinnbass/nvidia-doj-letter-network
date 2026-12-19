#!/usr/bin/env python3
"""make_crops.py: makes crops/ (every crop drawn on the four cards, and the two memo crops kept but not drawn since round 2): one PNG per crop, a JSON beside it.
  python3 -I -B tools/make_crops.py --scratch <folder> [--render]
--render: print the saved Assembly page of A9449 to PDF again (headless Chrome, every network name blocked:
  --host-resolver-rules "MAP * ~NOTFOUND" and a dead proxy; no header or footer; Letter page, so the memo's fixed lines (a pre
  block) stay as printed) into pages/new_york_assembly/a9449_memo.rendered.pdf. Without it, that rendering is used.
How each source becomes pixels: the Senate's PDFs of S6953-B and S8828 and that rendering, by pdftoppm at 300 dpi.
Each crop is ONE rectangle of the rendered page holding the passage's printed lines (found by pdftotext -bbox-layout), as
printed, the margin line numbers with them; a printed line too long to read at 390 px is cut once in two, the parts in the order
printed (JSON: long_lines_in_two_parts). Only the key words are marked: a translucent band multiplied over the pixels (every
letter stays as dark as printed). The cutting functions below (cut, margin_line, _runs) are the model entry SL4's, unchanged."""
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
    env.pop('TMPDIR', None)  # this entry: Chrome aborts when TMPDIR is set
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
    # this entry's change: find() passes over number-only words, so a passage ending in a number ("of 2025.") takes it in here
    tail = []
    for t in reversed(passage.split()):
        if not t.strip('().,').isdigit():
            break
        tail.insert(0, t.strip('().,'))
    k = allw.index(ws[-1])
    ws = list(ws)
    while tail and k + 1 < len(allw) and allw[k + 1][4].strip('().,') == tail[0]:
        ws.append(allw[k + 1]); tail.pop(0); k += 1
    assert not tail, ('closing number not found after the passage', passage[-40:])
    mk = []
    for m in ([mark] if isinstance(mark, str) else (mark or [passage])):
        h2 = card.find([(pw, ph, ws)], m)
        if h2 is None:
            raise SystemExit('mark not inside its passage: ' + m)
        mk += h2[3]
        k = ws.index(h2[3][-1]) + 1  # find() passes over number-only words: take in the mark's closing number ("SB 53")
        tail = [t.strip('().,') for t in m.split() if t.strip('().,').isdigit()]  # this entry: compared stripped ("76)" was missed)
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
    # this entry's one change to the model's cut: pdftotext can give one printed line as two line objects (a wide gap in the
    # line, as in S6953-B page 5 line 4); objects whose vertical centres lie within 3 points are one printed line
    merged = []
    for ln in sorted(lines, key=lambda l: min(w[1] for w in l)):
        c = (min(w[1] for w in ln) + max(w[3] for w in ln)) / 2
        if merged and abs(c - merged[-1][0]) < 3:
            merged[-1][1].extend(ln)
        else:
            merged.append([c, list(ln)])
    lines = [m[1] for m in merged]
    lids = [l[0][5] for l in lines]
    for l in lines:
        for w in list(l):
            if w[5] not in lids:
                lids.append(w[5])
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
            y0, y1 = int(s * min(w[1] for w in run)), int(s * max(w[3] for w in run))  # this entry: no 2 px spill into a neighbouring part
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




def foot_page(pages, pi):
    """Round 2: the page number printed at the foot of a transcript page: the one word of digits alone on the page's lowest
    printed line, read from the rendered page's text layer (pdftotext -bbox-layout); the ladder checks it against the PDF page."""
    ws = pages[pi][2]
    low = max(w[1] for w in ws)
    foot = [w for w in ws if abs(w[1] - low) < 2]
    assert len(foot) == 1 and foot[0][4].isdigit() and foot[0][1] > 0.85 * pages[pi][1], ('no page number at the foot', pi + 1)
    return int(foot[0][4])


def report_page(pages, pi):
    """Round 3: the page number Anthropic's report prints at the foot of a page: the one word of digits alone on the page's lowest
    printed line, at its left edge (the section name follows it on that line)."""
    ws = pages[pi][2]
    low = max(w[1] for w in ws)
    foot = [w for w in ws if abs(w[1] - low) < 2 and w[4].isdigit()]
    assert len(foot) == 1 and foot[0][1] > 0.9 * pages[pi][1], ('no page number at the foot', pi + 1)
    return int(foot[0][4])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--scratch', required=True)
    ap.add_argument('--render', action='store_true')
    ap.add_argument('--sources', help='round 3: the folder sources_kept_outside_the_entry (a company crop is cut only when it is given)')
    a = ap.parse_args()
    os.makedirs(a.scratch, exist_ok=True)
    memo_pdf = os.path.join(H, 'pages', 'new_york_assembly', 'a9449_memo.rendered.pdf')
    if a.render:
        chrome(os.path.join(H, 'pages', 'new_york_assembly', 'a9449_summary_actions_memo.html'), memo_pdf, a.scratch)
    os.makedirs(os.path.join(H, 'crops'), exist_ok=True)
    cache = {}
    for c in card.CROPS:
        if c.get('source') == 'company':  # round 3: a company PDF kept outside the entry; without --sources its crop is kept as cut
            if not a.sources:
                print(c['name'], 'kept as cut (no --sources)')
                continue
            pdf = os.path.join(a.sources, 'pages', c['file'])
            src_sha = sha(pdf)
        else:
            pdf = os.path.join(H, c['file'])
            src_sha = sha(os.path.join(H, c['source_file']))
        if pdf not in cache:
            cache[pdf] = card.words_of(pdf)
        im, pi, pages, first, nlines, split, xh = cut(pdf, c['passage'], c.get('mark'), c.get('unmark', ()), cache[pdf], card.CROP_AVAIL)
        line_no = margin_line(pages, pi, *first) if c.get('lines') == 'margin' else ''
        last_no = ''
        if c.get('lines') == 'margin':  # the margin number beside the passage's last word (pdftotext may split one printed line in two)
            lw = card.find(pages, c['passage'])[3][-1]
            last_no = margin_line(pages, pi, lw[1], lw[3])
        meta = {'crop': c['name'], 'card': c['card'], 'label': c['label'], 'source_file': c['source_file'],
                'source_sha256': src_sha, 'rendering_sha256': sha(pdf), 'page_of_rendering': pi + 1,
                'printed_line_of_first_line': line_no,
                'printed_line_of_last_line': last_no,
                'line_kind': ('none (the report prints no line numbers; its page number is printed at the foot, left, before the section name)' if c.get('lines') == 'report' else 'the number printed in the margin' if c.get('lines') == 'margin' else
                              'none (the transcript prints no line numbers; its page number is printed at the foot)' if c.get('lines') == 'foot'
                              else 'none (the memo prints no line numbers)'),
                'printed_page_at_foot': (foot_page(pages, pi) if c.get('lines') == 'foot' else report_page(pages, pi) if c.get('lines') == 'report' else ''),
                'printed_lines': nlines, 'passage': c['passage'], 'marked': c.get('mark') or c['passage'],
                'long_lines_in_two_parts': split, 'x_height_px_as_cut': xh,
                'how_cut': c['how'] + ('; ONE rectangle of the rendered page holding the passage\'s printed lines, as printed, on the page\'s own ground'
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
