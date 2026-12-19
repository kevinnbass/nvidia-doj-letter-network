#!/usr/bin/env python3
"""make_company_crops.py: makes crops/company/ (the crops of Anthropic's documents drawn on cards 1 and 3) from saved copies
that are NOT in this entry (their addresses, dates and sha256 are in record/company_documents.tsv).
  python3 -I -B tools/make_company_crops.py --sources <folder> [--render]
--render (once, needs Google Chrome): renders the saved copy of Anthropic's page of Oct. 31, 2024 AT A NARROW WINDOW and writes
<sources>/pages/anthropic/targeted_regulation_20241031.narrow360.pdf : a scratch page holds one iframe 360 CSS pixels wide
showing the saved HTML (so the page's own text wraps in short lines, as on a phone), printed by headless Chrome with every network
name blocked, as one PDF page. Its sha256 then goes into tools/make_claims.py (COMPANY) and record/company_documents.tsv.
Each crop is ONE rectangle cut once (build/card.py rect_crop): the whole printed lines that hold the passage, on the page's own
ground, rendered by pdftoppm (the narrow rendering at 600 dpi; the report's pages at 300 dpi); only the key words lie under a
translucent band. Writes crops/company/<name>.png and <name>.json (document, address, sha256 of the saved copy and of the
rendering, window width, the passage, the words marked, the page, the rectangle in pt, how it was cut)."""
import argparse, csv, hashlib, json, os, subprocess, sys, tempfile
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(H, 'build'))
import card  # noqa: E402
WINDOW = 360
DPI = {card.TR: 600, card.PBR: 300}


def tsv(p):
    with open(os.path.join(H, p), encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE, escapechar='\\'))


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def render_narrow(sources):
    src = os.path.join(sources, 'pages', 'anthropic', 'targeted_regulation_20241031.html')
    out = os.path.join(sources, 'pages', 'anthropic', 'targeted_regulation_20241031.narrow360.pdf')
    tmp = tempfile.mkdtemp(dir=os.environ.get('CARD_TMP'))
    wrap = os.path.join(tmp, 'wrap.html')
    with open(wrap, 'w', encoding='utf-8') as f:
        f.write('<!doctype html><html><head><style>@page{size:%dpx 27000px;margin:0}html,body{margin:0;padding:0}'
                'iframe{border:0;width:%dpx;height:26500px;display:block}</style></head><body><iframe src="file://%s"></iframe>'
                '</body></html>' % (WINDOW, WINDOW, src))
    env = dict(os.environ, HOME=tmp, XDG_CONFIG_HOME=tmp, XDG_CACHE_HOME=tmp)
    subprocess.run(['google-chrome', '--headless=new', '--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu', '--no-first-run',
                    '--disable-crash-reporter', '--disable-breakpad', '--user-data-dir=' + os.path.join(tmp, 'p'),
                    '--allow-file-access-from-files', '--host-resolver-rules=MAP * ~NOTFOUND , EXCLUDE localhost',
                    '--no-pdf-header-footer', '--print-to-pdf=' + out, 'file://' + wrap], check=True, env=env,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=180)
    print('rendered', out, sha(out))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--sources', required=True, help='folder holding the saved company copies (not part of the entry)')
    ap.add_argument('--render', action='store_true')
    a = ap.parse_args()
    if a.render:
        render_narrow(a.sources)
    docs = {d['document']: d for d in tsv('record/company_documents.tsv')}
    out = os.path.join(H, 'crops', 'company')
    os.makedirs(out, exist_ok=True)
    words = {}
    for name, doc, claim, passage, marks, page in card.COMPANY_CROPS:
        d = docs[doc]
        src = os.path.join(a.sources, d['kept_outside_the_entry_as'])
        if sha(src) != d['sha256']:
            raise SystemExit(f'sha256 of {src} differs from the record {d["sha256"]}')
        base = docs[doc.split('.')[0]]
        if src not in words:
            words[src] = card.words_of(src)
        hit = card.find(words[src], passage, (page - 1) if page else 0)
        if hit is None or (page and hit[0] != page - 1):
            raise SystemExit(f'{name}: the passage is not found on its page')
        im, rect = card.rect_crop(src, hit[0], hit[3], marks, DPI[doc], words[src])
        im.save(os.path.join(out, name))
        narrow = doc.endswith('.narrow360')
        meta = {'crop': name, 'claim': claim, 'document': base['title'], 'address': base['address'],
                'date_as_printed': base['date_as_printed'], 'saved_copy_sha256': base['sha256'],
                'rendering_sha256': d['sha256'] if narrow else '', 'window_width_css_px': WINDOW if narrow else None,
                'pdf_page': hit[0] + 1, 'rectangle_pt': rect, 'dpi': DPI[doc], 'passage': passage, 'words_marked': marks,
                'how_cut': (f'the saved HTML shown in headless Chrome (network blocked) in a window {WINDOW} CSS pixels wide, printed to one '
                            'PDF page; ' if narrow else 'the PDF as saved; ')
                + f'the page rendered by pdftoppm at {DPI[doc]} dpi; ONE rectangle cut once: the whole printed lines holding the passage '
                  '(word boxes by pdftotext -bbox-layout), on the page\'s own ground; the marked words under a translucent band '
                  'multiplied over the pixels (build/card.py rect_crop)',
                'lines': [{'file': name, 'width_px': im.width, 'height_px': im.height, 'sha256': sha(os.path.join(out, name))}]}
        with open(os.path.join(out, name[:-4] + '.json'), 'w', encoding='utf-8') as fh:
            json.dump(meta, fh, ensure_ascii=False, indent=1)
            fh.write('\n')
    print('company crops written:', len(card.COMPANY_CROPS))


if __name__ == '__main__':
    main()
