#!/usr/bin/env python3
"""make_lobbying.py: the State of California's lobbying data (Cal-Access bulk export dbwebexport.zip of 2026-12-09) for the two
2026 quarterly reports of filer "Anthropic PBC" (Form 635) that card 3 names: filing 3177089 (April 1 to June 30, 2026) and
filing 3224307 (July 1 to Sept. 30, 2026; its cover prints "See attachment." and the description stands in TEXT_MEMO_CD).
  python3 -I -B tools/make_lobbying.py [--extract-src <folder holding the two saved extracts>]
With --extract-src it copies, from the saved Anthropic extracts of CVR_LOBBY_DISCLOSURE_CD and TEXT_MEMO_CD (sha256 checked
against SOURCE below), the header and the rows of those two filings, byte for byte, into pages/calaccess_bulk_20261209_rows/.
Always: builds lobbying_rows_california_2026.tsv from those copied rows. No dollar figure is read or written."""
import argparse, csv, hashlib, os, sys
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(H, 'pages', 'calaccess_bulk_20261209_rows')
FILINGS = ('3177089', '3224307')
SOURCE = {  # file name in the saved extract folder -> sha256 of the saved extract
    'CVR_LOBBY_DISCLOSURE_CD__anthropic_own.tsv': '79ce14ced429d08693bed1a6305962e15bed03e56ea8cbd555154d527db0ac34',
    'TEXT_MEMO_CD__anthropic.tsv': '85f0371b32bdebf7604385d4c7543f28aac0025800101899bae6cdfa4a58aea8',
}
SAVED_AT = ('the project folder, stories/ai_bills__round3__the_gaps_left__the_archives_raw_copies__californias_2026_reports__'
            'committee_records_20261210/pages/calaccess_bulk/')


def copy_rows(src):
    os.makedirs(OUT, exist_ok=True)
    lines_out = []
    for name, want in SOURCE.items():
        b = open(os.path.join(src, name), 'rb').read()
        got = hashlib.sha256(b).hexdigest()
        if got != want:
            sys.exit('sha256 differs: ' + name)
        ls = b.decode('utf-8').split('\n')
        keep = [ls[0]] + [x for x in ls[1:] if x.split('\t')[0] in FILINGS]
        nums = [1] + [i + 1 for i, x in enumerate(ls) if i and x.split('\t')[0] in FILINGS]
        dat = name.replace('__anthropic_own.tsv', '').replace('__anthropic.tsv', '') + '__ROWS.dat'
        open(os.path.join(OUT, dat), 'w', encoding='utf-8', newline='').write('\n'.join(keep) + '\n')
        lines_out.append([dat, SAVED_AT + name, want, ' '.join(map(str, nums))])
    with open(os.path.join(OUT, 'SOURCE.tsv'), 'w', encoding='utf-8', newline='') as f:
        f.write('file\tcopied_from\tsha256_of_that_file\tits_lines_copied (1 = the header)\n')
        for r in lines_out:
            f.write('\t'.join(r) + '\n')


def rows(name):
    return list(csv.DictReader(open(os.path.join(OUT, name), encoding='utf-8', newline=''), delimiter='\t', quoting=csv.QUOTE_NONE))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--extract-src')
    a = ap.parse_args()
    if a.extract_src:
        copy_rows(a.extract_src)
    src = {r['file']: r for r in rows('SOURCE.tsv')}
    cvr = rows('CVR_LOBBY_DISCLOSURE_CD__ROWS.dat')
    memo = rows('TEXT_MEMO_CD__ROWS.dat')
    out = []
    for fid in FILINGS:
        cs = [r for r in cvr if r['FILING_ID'] == fid]
        if not cs:
            sys.exit('filing not found: ' + fid)
        c = max(cs, key=lambda r: int(r['AMEND_ID']))
        desc, where = c['LBY_ACTVTY'], 'cover, column LBY_ACTVTY'
        ms = [r for r in memo if r['FILING_ID'] == fid and r['AMEND_ID'] == c['AMEND_ID']]
        if ms:
            m = sorted(ms, key=lambda r: int(r['LINE_ITEM']))
            desc = ' '.join(r['TEXT4000'] for r in m)
            where = 'TEXT_MEMO_CD, REF_NO %s (the cover prints %s)' % (m[0]['REF_NO'], c['LBY_ACTVTY'].strip() or '(nothing)')
        out.append([fid, c['AMEND_ID'], c['FORM_TYPE'], c['FILER_NAML'], c['FROM_DATE'].split()[0], c['THRU_DATE'].split()[0],
                    c['RPT_DATE'].split()[0], 'yes' if 'AB 1405' in desc else 'no',
                    'yes' if 'Independent Evaluations/ Audits' in desc else 'no', desc, where,
                    'CVR_LOBBY_DISCLOSURE_CD__ROWS.dat; ' + ('TEXT_MEMO_CD__ROWS.dat' if ms else ''),
                    src['CVR_LOBBY_DISCLOSURE_CD__ROWS.dat']['sha256_of_that_file'] + ('; ' + src['TEXT_MEMO_CD__ROWS.dat']['sha256_of_that_file'] if ms else '')])
    with open(os.path.join(H, 'lobbying_rows_california_2026.tsv'), 'w', encoding='utf-8', newline='') as f:
        f.write('\t'.join(['filing_id', 'amend_id', 'form', 'filer', 'period_from', 'period_thru', 'report_date', 'names_AB_1405',
                           'names_Independent_Evaluations/_Audits', 'description_as_printed', 'where_the_description_stands',
                           'rows_in_pages/calaccess_bulk_20261209_rows', 'sha256_of_the_saved_extracts_they_were_copied_from']) + '\n')
        for r in out:
            f.write('\t'.join(x.replace('\t', ' ') for x in r) + '\n')
    print('lobbying rows', len(out), [(r[0], r[7], r[8]) for r in out])


if __name__ == '__main__':
    main()
