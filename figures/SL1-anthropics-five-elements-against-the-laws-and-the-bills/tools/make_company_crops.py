#!/usr/bin/env python3
"""make_company_crops.py: makes crops/ (the crops of company documents drawn on cards 2, 4, 5 and 6) from saved copies
that are NOT in this entry. Company pages are not published here; their addresses, dates and sha256 are in
record/company_documents.tsv.
  python3 -I -B tools/make_company_crops.py --sources <folder>
<folder> holds the saved copies under the names of the column kept_outside_the_entry_as of record/company_documents.tsv
(for example <folder>/pages/essays/pace_part_2.rendered.pdf). Each copy's sha256 must match the record, or the tool stops.
For every crop it writes crops/<name>_<k>.png (printed line k, as cut: the rendered page's pixels at 300 dpi, the marked
words under a translucent highlight) and crops/<name>.json (document, address, sha256 of the saved copy and of the
rendering, the sentence marked, the rendered page, each line's file and word gaps, how it was cut).
How the renderings were made: each saved HTML page opened in headless Chrome with the network blocked and printed to PDF
(plain styling: the page's own words, not the site's look)."""
import argparse, csv, hashlib, json, os, sys
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(H, 'build'))
import card  # noqa: E402


def tsv(p):
    with open(os.path.join(H, p), encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE, escapechar='\\'))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--sources', required=True, help='folder holding the saved company copies (not part of the entry)')
    a = ap.parse_args()
    docs = {d['document']: d for d in tsv('record/company_documents.tsv')}
    el = tsv('data/input/elements.tsv')
    os.makedirs(os.path.join(H, 'crops'), exist_ok=True)
    words = {}
    for name, doc, key in card.COMPANY_CROPS:
        d = docs[doc]
        src = os.path.join(a.sources, d['kept_outside_the_entry_as'])
        got = hashlib.sha256(open(src, 'rb').read()).hexdigest()
        if got != d['sha256']:
            raise SystemExit(f'sha256 of {src} is {got}, the record says {d["sha256"]}')
        html_doc = docs[doc.replace('.rendered', '')]
        if src not in words:
            words[src] = card.words_of(src)
        sentence = card.crop_sentence(key, el)
        lines, page = card.line_crops(src, sentence, words[src])
        meta = {'crop': name, 'document': html_doc['title'], 'address': html_doc['address'],
                'date_as_printed': html_doc['date_as_printed'], 'saved_copy_sha256': html_doc['sha256'],
                'rendering_sha256': d['sha256'], 'rendered_page': page, 'sentence_marked': sentence,
                'how_cut': ('the saved HTML rendered in headless Chrome (network blocked) to PDF; that PDF page rendered by '
                            'pdftoppm at 300 dpi; each printed line holding the sentence cut at its word boxes (pdftotext -bbox-layout); '
                            'the marked words under a translucent highlight multiplied over the pixels (build/card.py line_crops)'),
                'lines': []}
        for k, (im, gaps) in enumerate(lines, 1):
            f = f'{name}_{k}.png'
            im.save(os.path.join(H, 'crops', f))
            meta['lines'].append({'file': f, 'width_px': im.width, 'height_px': im.height, 'word_gaps_px': gaps})
        with open(os.path.join(H, 'crops', name + '.json'), 'w', encoding='utf-8') as fh:
            json.dump(meta, fh, ensure_ascii=False, indent=1)
            fh.write('\n')
    print('crops written:', len(card.COMPANY_CROPS))


if __name__ == '__main__':
    main()
