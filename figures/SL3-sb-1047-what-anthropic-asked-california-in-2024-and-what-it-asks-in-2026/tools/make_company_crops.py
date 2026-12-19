#!/usr/bin/env python3
"""make_company_crops.py: makes crops/ (the crops of company documents drawn on cards 1 and 2) from saved copies that are
NOT in this entry. Company documents are not published here; their addresses, dates and sha256 are in
record/company_documents.tsv.
  python3 -I -B tools/make_company_crops.py --sources <folder>
<folder> holds the saved copies under the names of the column kept_outside_the_entry_as of record/company_documents.tsv.
Each copy's sha256 must match the record, or the tool stops. For every crop it writes crops/<name>_<k>.png (printed line k,
as cut: the page's pixels at 300 dpi, the key words of card.KEY_WORDS under a translucent highlight) and crops/<name>.json (document,
address, sha256, the sentences marked, the page, each line's file and word gaps, how it was cut).
The letters are PDFs, cut as they are. The two web pages were rendered from their saved copies in headless Chrome with the
network blocked and printed to PDF (the essay with one print rule giving a 5.6-inch page; see the record)."""
import argparse, csv, hashlib, json, os, sys
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(H, 'build'))
import card  # noqa: E402
import card_base  # noqa: E402


def tsv(p):
    with open(os.path.join(H, p), encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE, escapechar='\\'))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--sources', required=True, help='folder holding the saved company copies (not part of the entry)')
    a = ap.parse_args()
    docs = {d['document']: d for d in tsv('record/company_documents.tsv')}
    os.makedirs(os.path.join(H, 'crops'), exist_ok=True)
    words = {}
    for name, doc, ids in card.COMPANY_CROPS:
        d = docs[doc]
        src = os.path.join(a.sources, d['kept_outside_the_entry_as'])
        got = hashlib.sha256(open(src, 'rb').read()).hexdigest()
        if got != d['sha256']:
            raise SystemExit(f'sha256 of {src} is {got}, the record says {d["sha256"]}')
        orig = docs[doc.replace('.rendered', '')]
        if src not in words:
            words[src] = card_base.words_of(src)
        sentence = card.crop_sentence(ids)
        marks = card.KEY_WORDS.get(name)
        lines, page = card.line_crops_tight(src, sentence, words[src], marks)
        meta = {'crop': name, 'document': orig['title'], 'address': orig['address'], 'date_as_printed': orig['date_as_printed'],
                'saved_copy_sha256': orig['sha256'], 'cut_from_sha256': d['sha256'], 'page': page,
                'page_is': 'the PDF page' if doc == orig['document'] else 'the page of the rendering',
                'claims_in_the_crop': ids, 'sentences_in_the_crop': sentence,
                'words_marked': sentence if marks is None else marks,
                'how_cut': ('the PDF page rendered by pdftoppm at 300 dpi; each printed line holding the sentences cut at its word boxes '
                            '(pdftotext -bbox-layout), the first and the last line at the marked words, every line trimmed to its ink rows; '
                            'the key words (words_marked) under a translucent highlight multiplied over the pixels, nothing else shaded (build/card.py line_crops_tight and KEY_WORDS)') + ('' if doc == orig['document'] else '; the PDF is a rendering of the saved page: ' + d['signed_or_written_by']),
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
