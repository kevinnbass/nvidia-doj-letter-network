#!/usr/bin/env python3
"""make_pdf_crops.py: makes the crops of PRINTED pages drawn on cards 0 and 3 (round 2):
  - Anthropic's letter on SB 1047 of July 23, 2024, p. 6 (a PDF kept outside the entry; record/company_documents.tsv);
  - the Assembly Committee on Privacy and Consumer Protection's analysis of SB 813 (2026-06-30, id 401958) and the Assembly
    floor analysis of AB 1405 (2026-08-30, id 405897): the Legislature's own .docx files held in pages/, rendered to PDF by
    LibreOffice (soffice --headless --convert-to pdf, its own profile folder in scratch).
  python3 -I -B tools/make_pdf_crops.py --sources <folder that holds pages/ of the company copies> --scratch <folder>
Each PDF page is drawn at 300 dpi (pdftoppm); the word boxes come from the PDF's text layer (pdftotext -bbox-layout). ONE
rectangle is cut once: whole printed lines, from the first line of the first passage to the last line of the last, across the
widest of those lines; the key words lie under a translucent highlight multiplied over the pixels (every letter as dark as
printed). Where a crop is marked 'split', each printed line too long to read at 390 px is cut ONCE in two, at the space between
words nearest its middle, and the two parts are set one under the other in the order printed (the card's foot says "Long printed
lines shown in two parts."). A JSON beside each crop records it, with every part's rectangle on the page."""
import argparse, csv, hashlib, html, json, os, re, subprocess
from PIL import Image
import numpy as np
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HIGHLIGHT = (244, 208, 188)
DPI = 300
GOVDIR = 'pages/ca_20252026_from_bulk_2025/'
CROPS = [
    {'crop': 'card0_letter_20240723_p6_testing', 'kind': 'company', 'document': 'sb1047_letter_20240723__documentcloud_copy', 'page': 6,
     'label': 'Anthropic, letter on SB 1047 ("SUPPORT IF AMENDED"), July 23, 2024, page 6',
     'from': 'We also call for a number of minor changes, such as:',
     'to': 'before initiating a months-long training run.', 'split': True, 'end_at_sentence': True, 'gap': 4,  # round 3: less paper between lines, to keep the card at 1.25
     'marks': ['Lowering the expectations for completely precise and independently reproducible testing procedures.']},
    {'crop': 'card0_committee_20260630_shifted', 'kind': 'gov', 'file': GOVDIR + 'SB813_analysis_401958_2026-06-30_assembly_privacy_and_consumer_protection.docx',
     'label': 'Assembly Committee on Privacy and Consumer Protection, analysis of SB 813 (as amended June 16, 2026); it prints "Date of Hearing: July 1, 2026", the Legislature\'s table dates it June 30, 2026: the committee\'s comment "AI auditing"',
     'document_name': 'Assembly Committee on Privacy and Consumer Protection, analysis of SB 813 (as amended June 16, 2026), for its hearing of July 1, 2026 (June 30, 2026 in the Legislature\'s table)',
     'from': 'Anthropic\u2019s position has since shifted toward calling for mandatory',
     'to': 'testing and auditing for frontier models.', 'split': True, 'end_at_sentence': True,
     'marks': ['Anthropic\u2019s position has since shifted toward calling for mandatory, binding pre-deployment testing and auditing for frontier models.']},
    {'crop': 'card3_floor_analysis_20260830_anthropic', 'kind': 'gov', 'file': GOVDIR + 'AB1405_analysis_405897_2026-08-30_assembly_floor.docx',
     'label': 'Assembly floor analysis of AB 1405 (concurrence in Senate amendments; as amended Aug. 25, 2026); it prints no date, Aug. 30, 2026 is the date of the Legislature\'s table: Arguments in Support',
     'document_name': 'Assembly floor analysis of AB 1405 (concurrence in Senate amendments; as amended Aug. 25, 2026), undated as printed (Aug. 30, 2026 in the Legislature\'s table)',
     'from': 'Arguments in Support According to Anthropic:',
     'to': 'that assess compliance with state law.', 'split': True,
     'marks': ['There is more work to be done to ensure AI developers are required to put safe guardrails in place that are evaluated by independent third party experts.',
               'We stand ready to collaborate with policymakers to get this right.']},
]


def norm(w):
    return re.sub(r'[^a-z0-9]', '', w.replace('\u2019', "'").lower())


def words_of(pdf, page, scr):
    out = os.path.join(scr, 'bbox.html')
    subprocess.run(['pdftotext', '-f', str(page), '-l', str(page), '-bbox-layout', pdf, out], check=True)
    s = open(out, encoding='utf-8').read()
    lines = []
    for lm in re.finditer(r'<line xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</line>', s, re.S):
        ws = [(float(a), float(b), float(c), float(d), html.unescape(t)) for a, b, c, d, t in
              re.findall(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>', lm.group(5))]
        lines.append({'box': [float(lm.group(i)) for i in range(1, 5)], 'words': ws})
    pw = float(re.search(r'<page width="([\d.]+)"', s).group(1))
    return lines, pw


def find_seq(flat, phrase, start=0):
    pw = [norm(x) for x in phrase.split() if norm(x)]
    toks = [norm(w[4]) for w in flat]
    for i in range(start, len(toks)):
        if not toks[i]:
            continue
        j, k = i, 0
        while j < len(toks) and k < len(pw):
            if not toks[j]:
                j += 1; continue
            if toks[j] != pw[k]:
                break
            j += 1; k += 1
        if k == len(pw):
            return i, j - 1
    return None


def locate(pdf, page_hint, scr, c):
    pages = [page_hint] if page_hint else range(1, 200)
    for p in pages:
        try:
            lines, pw = words_of(pdf, p, scr)
        except subprocess.CalledProcessError:
            break
        if not lines:
            break
        flat, owner = [], []
        for li, ln in enumerate(lines):
            for w in ln['words']:
                flat.append(w); owner.append(li)
        a = find_seq(flat, c['from'])
        if not a:
            continue
        b = find_seq(flat, c['to'], a[0])
        if not b:
            raise SystemExit(c['crop'] + ': end passage not found on page %d' % p)
        return p, lines, flat, owner, a[0], b[1], pw
    raise SystemExit(c['crop'] + ': start passage not found')


SPLIT_OVER, INDENT, GAP = 0.70, 48, 14  # GAP: at most this much paper (px) kept above and below a printed line between rows


def rows_of(inside, s, box, above=None, below=None, gap=GAP):
    """The printed lines of the rectangle as rows (lines at one height, such as a bullet and its text, are one row), each with
    its band on the page in pixels: from the middle of the gap above it to the middle of the gap below it, at most GAP px
    beyond the line's own box (a wide gap between paragraphs is shown narrower)."""
    rows = []
    for ln in inside:
        if rows and abs(ln['box'][1] - rows[-1]['y0']) < 3:
            rows[-1]['words'] += ln['words']; rows[-1]['y1'] = max(rows[-1]['y1'], ln['box'][3]); rows[-1]['y0'] = min(rows[-1]['y0'], ln['box'][1])
        else:
            rows.append({'y0': ln['box'][1], 'y1': ln['box'][3], 'words': list(ln['words'])})
    for i, r in enumerate(rows):
        r['words'].sort(key=lambda w: w[0])
        prev = rows[i - 1]['y1'] if i else above   # the printed line above (outside the crop for the first row), if any
        nxt = rows[i + 1]['y0'] if i < len(rows) - 1 else below
        r['top'] = int(r['y0'] * s) - gap if prev is None else max(int(round((prev + r['y0']) / 2 * s)), int(r['y0'] * s) - gap)
        r['bot'] = int(r['y1'] * s) + gap if nxt is None else min(int(round((r['y1'] + nxt) / 2 * s)), int(r['y1'] * s) + gap)
    return rows


def split_rows(hl, rows, s, box):
    """Each row wider than SPLIT_OVER of the rectangle is cut ONCE in two at the space between words nearest its middle; the
    second part is set under the first, indented INDENT px from the row's first word. Returns the stacked image and the pieces'
    rectangles on the page (pixels), in the order printed."""
    bx0, by0, bx1, by1 = box
    parts, pieces = [], []
    for i, r in enumerate(rows):
        top, bot = r['top'], r['bot']
        ws = r['words']
        x0, x1 = ws[0][0], ws[-1][2]
        rx1 = min(bx1, int(r['right'] * s)) if r.get('right') else bx1  # a last line cut at its sentence's end
        if (x1 - x0) * s > SPLIT_OVER * (bx1 - bx0) and len(ws) > 1:
            mid = (x0 + x1) / 2
            k = min(range(1, len(ws)), key=lambda j: abs((ws[j - 1][2] + ws[j][0]) / 2 - mid))
            cut = int(round((ws[k - 1][2] + ws[k][0]) / 2 * s))
            a = (bx0, top, cut, bot); b = (cut, top, rx1, bot)
            lead = next((w[0] for w in ws if re.search(r'[A-Za-z0-9]', w[4])), ws[0][0])
            parts += [(hl.crop(a), 0), (hl.crop(b), max(0, int(lead * s) - bx0 - 6) + INDENT)]
            pieces += [list(a), list(b)]
        else:
            a = (bx0, top, rx1, bot)
            parts.append((hl.crop(a), 0)); pieces.append(list(a))
    wmax = max(im.width + ind for im, ind in parts)
    # trim the empty right side: the widest piece's own ink sets the width
    out = Image.new('RGB', (wmax, sum(im.height for im, _ in parts)), hl.getpixel((bx0, by0)))
    y = 0
    for im, ind in parts:
        out.paste(im, (ind, y)); y += im.height
    arr = np.asarray(out.convert('L'))
    cols = np.where((arr < 200).any(axis=0))[0]
    if len(cols):
        out = out.crop((0, 0, min(out.width, int(cols[-1]) + 25), out.height))
    return out, pieces


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--sources', required=True)
    ap.add_argument('--scratch', required=True)
    a = ap.parse_args()
    docs = {d['document']: d for d in csv.DictReader(open(os.path.join(H, 'record', 'company_documents.tsv'), encoding='utf-8', newline=''),
                                                     delimiter='\t', quoting=csv.QUOTE_NONE)}
    os.makedirs(os.path.join(H, 'crops'), exist_ok=True)
    for c in CROPS:
        scr = os.path.join(a.scratch, c['crop']); os.makedirs(scr, exist_ok=True)
        if c['kind'] == 'company':
            d = docs[c['document']]
            pdf = os.path.join(a.sources, d['kept_outside_the_entry_as'])
            sha = hashlib.sha256(open(pdf, 'rb').read()).hexdigest()
            if sha != d['sha256']:
                raise SystemExit('sha256 differs: ' + pdf)
            meta_doc = {'document': d['title'], 'address': d['address'], 'date_as_printed': d['date_as_printed'], 'saved_copy_sha256': sha,
                        'how_rendered': 'the saved PDF as printed, page drawn at 300 dpi by pdftoppm'}
            hint = c['page']
        else:
            src = os.path.join(H, c['file'])
            sha = hashlib.sha256(open(src, 'rb').read()).hexdigest()
            prof = os.path.join(scr, 'soffice_profile')
            subprocess.run(['nice', '-n', '19', 'soffice', '--headless', '-env:UserInstallation=file://' + prof, '--convert-to', 'pdf', '--outdir', scr, src],
                           check=True, capture_output=True)
            pdf = os.path.join(scr, os.path.basename(src)[:-5] + '.pdf')
            meta_doc = {'document': c.get('document_name', c['label'].split(':')[0]), 'file_in_this_entry': c['file'], 'file_sha256': sha,
                        'how_rendered': 'the Legislature\'s .docx (held whole in pages/) converted to PDF by LibreOffice (soffice --headless --convert-to pdf); page drawn at 300 dpi by pdftoppm'}
            hint = None
        p, lines, flat, owner, i0, i1, pw = locate(pdf, hint, scr, c)
        l0, l1 = owner[i0], owner[i1]
        sel = lines[l0:l1 + 1]
        subprocess.run(['pdftoppm', '-f', str(p), '-l', str(p), '-r', str(DPI), '-png', '-singlefile', pdf, os.path.join(scr, 'page')], check=True)
        im = Image.open(os.path.join(scr, 'page.png')).convert('RGB')
        s = im.width / pw
        L = min(ln['box'][0] for ln in sel); R = max(ln['box'][2] for ln in sel)
        T = sel[0]['box'][1]; B = sel[-1]['box'][3]
        below = [ln['box'][1] for ln in lines if ln['box'][1] > B - 0.5]
        above = [ln['box'][3] for ln in lines if ln['box'][3] < T + 0.5]
        pb = min(24, int((min(below) - B) * s) - 8) if below else 24
        pt = min(20, int((T - max(above)) * s) - 8) if above else 20
        box = (int(L * s) - 24, int(T * s) - pt, int(R * s) + 24, int(B * s) + pb)
        inside = sorted([ln for ln in lines if ln['box'][1] >= T - 0.5 and ln['box'][3] <= B + 0.5], key=lambda ln: (round(ln['box'][1]), ln['box'][0]))
        printed = [' '.join(w[4] for w in ln['words']) for ln in inside]
        rows = rows_of(inside, s, box, max(above) if above else None, min(below) if below else None, c.get('gap', GAP))
        if c.get('end_at_sentence'):  # the crop's last printed line ends at the passage's last word (the next sentence's words left out)
            ew = flat[i1]
            last = rows[-1]
            if not any(w is ew or w[:4] == ew[:4] for w in last['words']):
                raise SystemExit(c['crop'] + ': the passage does not end on the last printed line')
            nxt = [w[0] for w in last['words'] if w[0] > ew[0] + 0.01]
            last['words'] = [w for w in last['words'] if w[0] <= ew[0] + 0.01]
            last['right'] = (ew[2] + min(nxt)) / 2 if nxt else ew[2] + 5  # the middle of the space after the last word
        arr = np.asarray(im).astype(np.float32)
        marked_n = 0
        for m in c['marks']:
            r = find_seq(flat, m, i0)
            if not r or r[1] > i1:
                raise SystemExit(c['crop'] + ': marked words not inside the crop: ' + m[:40])
            for w in flat[r[0]:r[1] + 1]:
                x0, y0, x1, y1 = [int(round(v * s)) for v in w[:4]]
                ya, yb = y0 + 2, y1 + 3
                if c.get('split'):  # the shading stays inside its own printed line's band, so no sliver shows in the next part
                    band = next(r for r in rows if r['top'] <= (y0 + y1) / 2 < r['bot'])
                    ya, yb = max(ya, band['top']), min(yb, band['bot'])
                arr[ya:yb, x0 - 3:x1 + 4] *= np.array(HIGHLIGHT, dtype=np.float32) / 255.0
                marked_n += 1
        hl = Image.fromarray(arr.clip(0, 255).astype(np.uint8))
        pieces = []
        if c.get('split'):
            crop, pieces = split_rows(hl, rows, s, box)
        else:
            crop = hl.crop(box)
        f = c['crop'] + '.png'
        crop.save(os.path.join(H, 'crops', f))
        if c.get('end_at_sentence'):
            printed[-1] = ' '.join(w[4] for w in rows[-1]['words'])
        meta = dict(crop=c['crop'], file=f, label_on_card=c['label'], **meta_doc, page=p, dpi=DPI, rectangle_px=list(box),
                    width_px=crop.width, height_px=crop.height, printed_lines=len(inside), lines_as_printed=printed,
                    passage_from=c['from'], passage_to=c['to'], marked=c['marks'], marked_words=marked_n,
                    how_cut=(('the paper kept above and below each printed line at most %d px; ' % c.get('gap', GAP)) + 'one rectangle: whole printed lines from the first line of the passage to its last, across the widest of them; '
                             + ('then each printed line wider than %d%% of the rectangle cut ONCE in two at the space between words nearest its middle, '
                                'the two parts set one under the other in the order printed (the second indented %d px from the first word of its line); ' % (int(SPLIT_OVER * 100), INDENT)
                                if c.get('split') else '')
                             + ('the last printed line cut at the end of the passage\'s last sentence (the words after it on that line left out); ' if c.get('end_at_sentence') else '')
                             + 'marked words under a translucent highlight multiplied over the pixels'),
                    pieces_px=pieces)
        json.dump(meta, open(os.path.join(H, 'crops', c['crop'] + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print(c['crop'], 'page', p, 'lines', len(sel), crop.size)


if __name__ == '__main__':
    main()
