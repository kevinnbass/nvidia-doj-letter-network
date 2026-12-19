#!/usr/bin/env python3
"""make_crops.py: makes crops/ (every crop drawn on cards 2 and 3): one PNG per crop, a JSON beside it. Government documents only.
  python3 -I -B tools/make_crops.py --scratch <folder>
The cutting is the posted entry SL4's tools/make_crops.py (its function cut(), unchanged in what it does): ONE rectangle of the rendered
page holding the passage's whole printed lines, as printed, on the page's own ground; a printed line too long to read at 390 px is cut
once in two, in the order printed (the card's foot then says so). How each source becomes pixels:
  Illinois SB 3312: the General Assembly's PDF, pdftoppm at 300 dpi; the page and line numbers are those printed on it.
  California SB 53 as chaptered: pages/california/plain/CA-SB53-2025-CHP.plain.pdf (the posted entry SL4's rendering of the official
    XML, copied with its sha256); its print of Sept. 5, 2025: the official XML set by build/plain_print.py, printed to PDF by
    headless Chrome with every network name blocked. The XML holds no page or line: such a crop is labelled by its section only.
The marks: the words of the passage that stand in the paired passage (the other document of the card) in runs of six or more words,
in the same order, word for word (case and punctuation aside; nothing swapped); the words named in `unmark` (the two names) are
never shaded. A translucent band is multiplied over the pixels: every letter stays as dark as printed."""
import argparse, hashlib, json, os, re, subprocess, sys
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(H, 'build'))
import card  # noqa: E402
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def tok(s):
    return [t for t in s.split() if card.alnum(t)]


def shared_phrases(a, b):
    """Phrases of a (its own words, in order) covered by runs of six or more words that also stand in b in the same order."""
    ta, tb = tok(a), tok(b)
    na, nb = [card.alnum(t) for t in ta], [card.alnum(t) for t in tb]
    gb = {tuple(nb[i:i + 6]) for i in range(len(nb) - 5)}
    cov = [False] * len(na)
    for i in range(len(na) - 5):
        if tuple(na[i:i + 6]) in gb:
            for k in range(i, i + 6):
                cov[k] = True
    out, cur = [], []
    for t, c in zip(ta, cov):
        if c:
            cur.append(t)
        elif cur:
            out.append(' '.join(cur)); cur = []
    if cur:
        out.append(' '.join(cur))
    return out


def margin_line(pages, pi, y0, y1):
    for w in pages[pi][2]:
        if w[4].isdigit() and len(w[4]) <= 2 and w[2] < 80 and abs((w[1] + w[3]) / 2 - (y0 + y1) / 2) < 3:
            return w[4]
    return ''


def printed_page(pdf, pi):
    """The page number the print carries in its header ("SB3312 - 7 - LRB..."); the first page of the bill text carries none (1)."""
    t = subprocess.run(['pdftotext', '-layout', '-f', str(pi + 1), '-l', str(pi + 1), pdf, '-'], capture_output=True, text=True, check=True).stdout
    m = re.search(r'SB3312\s+- (\d+) -', t)
    if m:
        return m.group(1)
    return '1' if 'A BILL FOR' in t else ''


def _runs(ws, keep):
    out, cur = [], []
    for w in sorted(ws):
        if keep(w):
            cur.append(w)
        elif cur:
            out.append(cur); cur = []
    if cur:
        out.append(cur)
    return out


def cut(pdf, passage, mark, unmark, pages, avail):
    hit = card.find(pages, passage)
    if hit is None:
        raise SystemExit('passage not found on its page: ' + passage[:70])
    pi, pw, ph, ws = hit
    allw = pages[pi][2]
    mk = []
    for m in mark:
        h2 = card.find([(pw, ph, ws)], m)
        if h2 is None:
            raise SystemExit('mark not inside its passage: ' + m)
        mk += h2[3]
    un = {card.alnum(u) for u in unmark}
    mkids = {id(w) for w in mk if card.alnum(w[4]) not in un}
    hs = sorted(w[3] - w[1] for w in ws)
    hmed = hs[len(hs) // 2]
    lids = []
    for w in ws:
        if w[5] not in lids and (w[3] - w[1]) >= 0.75 * hmed:
            lids.append(w[5])
    lines = [[w for w in allw if w[5] == lid] for lid in lids]
    for ln in lines:
        y0, y1 = min(w[1] for w in ln), max(w[3] for w in ln)
        ln += [w for w in allw if w[4].isdigit() and len(w[4]) <= 2 and w[2] < 80 and abs((w[1] + w[3]) / 2 - (y0 + y1) / 2) < 3 and w not in ln]
    # pdftotext gives a widely spaced printed line as several <line> pieces: merge the pieces that share one height into ONE printed line
    lines.sort(key=lambda ln: min(w[1] for w in ln))
    merged = []
    for ln in lines:
        c = (min(w[1] for w in ln) + max(w[3] for w in ln)) / 2
        if merged and abs(c - (min(w[1] for w in merged[-1]) + max(w[3] for w in merged[-1])) / 2) < 3:
            merged[-1] += [w for w in ln if w not in merged[-1]]
        else:
            merged.append(list(ln))
    lines = merged
    lids = {w[5] for ln in lines for w in ln}
    mkids = {i for i in mkids if not any(id(w) == i and w[4].isdigit() and w[2] < 80 for ln in lines for w in ln)}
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
        return rect, pi, (tops[0], bots[0]), (tops[-1], bots[-1]), len(lines), xh, False
    # each printed line cut ONCE in two, at the word gap that makes the wider part narrowest; the parts in the order printed (SL4's)
    mids = [T / s] + [(b + t) / 2 for b, t in zip(bots, tops[1:])] + [B / s]
    parts = []
    for k, ln in enumerate(lines):
        ws2 = sorted(ln)
        gaps = [((p[2] + q[0]) / 2) for p, q in zip(ws2, ws2[1:])]
        r = int(s * ws2[-1][2]) + 14
        g = min(gaps, key=lambda x: max(x * s - L, r - x * s)) if gaps else r / s
        y0, y1 = int(s * mids[k]), int(s * mids[k + 1])
        if gaps and (r - L) * (card.XH_TARGET / xh) > avail:  # only a printed line too long to read at 390 px is cut in two (round 2)
            parts.append((page.crop((L, y0, int(s * g), y1)), 0))
            parts.append((page.crop((int(s * g), y0, r, y1)), 14))
        else:  # a short printed line ("per year.") stands whole
            parts.append((page.crop((L, y0, r, y1)), 0))
    wmax = max(p.width + o for p, o in parts)
    out = Image.new('RGB', (wmax, sum(p.height for p, o in parts)), (255, 255, 255))
    yy = 0
    for p, o in parts:
        out.paste(p, (o, yy)); yy += p.height
    return out, pi, (tops[0], bots[0]), (tops[-1], bots[-1]), len(lines), card.measure(out)[0], True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--scratch', required=True)
    a = ap.parse_args()
    os.makedirs(a.scratch, exist_ok=True)
    os.makedirs(os.path.join(H, 'crops'), exist_ok=True)
    cache = {}
    for c in card.CROPS:
        pdf = os.path.join(H, c['file'])
        if pdf not in cache:
            cache[pdf] = card.words_of(pdf)
        mark = shared_phrases(c['passage'], c['pair'])
        im, pi, first, last, nlines, xh, split = cut(pdf, c['passage'], mark, c.get('unmark', ()), cache[pdf], card.CROP_AVAIL)
        margin = c.get('lines') == 'margin'
        meta = {'crop': c['name'], 'card': c['card'], 'label': c['label'], 'source_file': c['source_file'],
                'source_sha256': sha(os.path.join(H, c['source_file'])), 'rendering_sha256': sha(pdf), 'page_of_rendering': pi + 1,
                'printed_page': printed_page(pdf, pi) if margin else '',
                'printed_line_of_first_line': margin_line(cache[pdf], pi, *first) if margin else '',
                'printed_line_of_last_line': margin_line(cache[pdf], pi, *last) if margin else '',
                'line_kind': 'the number printed in the margin' if margin else 'none (no lines in this source)',
                'printed_lines': nlines, 'passage': c['passage'], 'marked': mark, 'not_marked': list(c.get('unmark', ())),
                'long_lines_in_two_parts': split, 'x_height_px_as_cut': xh,
                'how_cut': c['how'] + "; ONE rectangle of the rendered page holding the passage's printed lines, as printed, on the page's own ground"
                + ('; each printed line too long to read at 390 px cut ONCE in two at the word gap that makes the wider part narrowest, the parts in the order printed; a printed line short enough stands whole' if split else '')
                + '; the marked words under a translucent band multiplied over the pixels (every letter as dark as printed)',
                'file': c['name'] + '.png', 'width_px': im.width, 'height_px': im.height}
        im.save(os.path.join(H, 'crops', c['name'] + '.png'))
        with open(os.path.join(H, 'crops', c['name'] + '.json'), 'w', encoding='utf-8') as fh:
            json.dump(meta, fh, ensure_ascii=False, indent=1)
            fh.write('\n')
        print(c['name'], 'page', pi + 1, meta['printed_page'], meta['printed_line_of_first_line'], meta['printed_line_of_last_line'], nlines, im.size, mark)


if __name__ == '__main__':
    main()
