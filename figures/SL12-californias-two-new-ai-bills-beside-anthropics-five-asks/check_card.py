#!/usr/bin/env python3
"""check_card.py: checks this entry against its own files, with planted faults that must fail.
  python3 -I -B check_card.py [--sources <folder of the company copies kept outside the entry>]
Checks: (1) every bill passage of claims.tsv stands in its official file here; (2) the term counts recount the same from the
official XML by both methods; (3) counts.tsv agrees with the tables; (4) each card's drawn numbers agree with counts.tsv
(layout.tsv); (5) SHA256SUMS.txt; (6) with --sources, each company passage stands in its saved copy, otherwise "not checked here".
Then the planted faults: a changed word in a passage, a changed count, a planted term, a planted clause in a passage of the
Legislature's analyses (.docx); each must be caught."""
import argparse, csv, hashlib, json, os, re, sys
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H, 'tools'))
import textlib as T  # noqa: E402


def rd(p):
    return list(csv.DictReader(open(os.path.join(H, p), encoding='utf-8', newline=''), delimiter='\t', quoting=csv.QUOTE_NONE))


def check_passage(r, sources):
    if r['claim'].startswith('G') or (r['claim'].startswith('B') and r['document'].endswith('.dat') and 'ANALYSIS_ROWS' in r['document']):
        f = os.path.join(H, r['document'])
        if f.endswith('.dat'):
            return r['passage'].replace('\\t', '\t') in open(f, encoding='utf-8').read()
        return T.found(r['passage'], T.straight(T.flat_docx(f)))
    if r['claim'].startswith('B'):
        f = os.path.join(H, r['document'])
        if 'BILL_ROW' in f or r['passage'].startswith('<caml:'):
            return r['passage'] in open(f, encoding='utf-8').read()
        for part in ('bill', 'digest', 'whole'):
            if T.found(r['passage'], T.flat_xml(f, part)):
                return True
        return False
    if not sources:
        return None
    docs = {d['sha256']: d for d in rd('record/company_documents.tsv')}
    p = os.path.join(sources, docs[r['sha256']]['kept_outside_the_entry_as'])
    t = T.flat_pdf(p) if p.endswith('.pdf') else T.flat_html(p)
    return T.found(r['passage'], t)


def recount():
    out = {}
    for k, f in (('term_ab1', 'pages/ca_202720280AB1_from_bulk_2027/PRINT__2026-12-07__Introduced__version_99.xml'),
                 ('term_sb27', 'pages/ca_202720280SB27_from_bulk_2027/PRINT__2026-12-07__Introduced__version_99.xml'),
                 ('term_sb53', 'pages/CA-SB53-2025-CHP.xml')):
        t = T.flat_xml(os.path.join(H, f))
        a, b = T.count_a(t), T.count_b(t)
        out[k] = a if a == b else -1
    return out


CROPS3 = ('card0_letter_20240723_p6_testing', 'card0_committee_20260630_shifted', 'card0_essay_already_begun')


def round3(crops, lays):
    """Round 3 (check K2): crop (a) runs through the reason's second sentence; crops (b) and (c) end at their sentences' ends;
    the labels give the dates as printed; the headlines of cards 0 and 3 as worded."""
    bad = []
    if not crops['card0_letter_20240723_p6_testing']['lines_as_printed'][-1].rstrip().endswith('training run.'):
        bad.append('crop (a) does not end on "... months-long training run."')
    if not crops['card0_committee_20260630_shifted']['lines_as_printed'][-1].rstrip().endswith('frontier models.'):
        bad.append('crop (b) does not end at "frontier models."')
    e = crops['card0_essay_already_begun']
    if len(e.get('pieces_px') or []) != 2 or e['pieces_px'][1][2] >= e['rectangle_px'][2]:
        bad.append('crop (c) last line not cut at its sentence end')
    need = {'card0': ['expect less exact testing procedures', 'Date of Hearing: July 1, 2026', 'table date', '(as chaptered)', 'underline is its link'],
            'card1': ['Undated', 'date of that call'],
            'card3': ['would draw its embedded evaluators from registered AI auditors from Dec. 1, 2027', 'prints no date', 'table date',
                      'an embedded evaluator, assigned by the State, is an AI auditor registered with']}
    for k, ws in need.items():
        for w in ws:
            if w not in lays[k]:
                bad.append(f'{k} lacks: {w}')
    if 'Sept. 2026' in lays['card1']:
        bad.append('card 1 dates the report "Sept. 2026"')
    return bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--sources')
    a = ap.parse_args()
    bad = []
    claims = rd('claims.tsv')
    nc = 0
    for r in claims:
        ok = check_passage(r, a.sources)
        if ok is None:
            nc += 1
        elif not ok:
            bad.append('passage not found: ' + r['claim'])
    c = {r['count']: int(r['value']) for r in rd('counts.tsv')}
    for k, v in recount().items():
        if c[k] != v:
            bad.append(f'recount differs: {k} {c[k]} {v}')
    five = rd('five_elements_against_the_two_bills.tsv')
    for b, k in (('AB 1', 'ab1'), ('SB 27', 'sb27')):
        for m, kk in (('as asked', '_as_asked'), ('in part', '_in_part'), ('not', '_not')):
            if sum(x['bill'] == b and x['mark_on_card'] == m for x in five) != c[k + kk]:
                bad.append(f'grid count differs: {b} {m}')
    undo = rd('asks_of_2024_the_bill_would_undo.tsv')
    if sum(u['in_the_floor (both NOT AS ASKED and at least one reader sure)'] == 'yes' for u in undo) != c['would_undo_at_least']:
        bad.append('would-undo floor differs')
    if sum(u['would_undo (met in 2025, NOT AS ASKED in AB 1 by both readers)'] == 'yes' for u in undo) != c['would_undo_by_both_readers']:
        bad.append('would-undo (both readers) count differs')
    aare = re.compile(r'(?i)\bAI\s+auditors?\b')
    t1405 = T.flat_xml(os.path.join(H, 'pages/ca_20252026_from_bulk_2025/AB1405_PRINT__2026-09-09__Chaptered__version_94.xml'))
    if T.count_a(t1405, aare) != c['term_ai_auditor_ab1405'] or T.count_a(t1405) != c['term_ee_ab1405']:
        bad.append('AB 1405 recount differs')
    lay = ' '.join(r['text'] for r in rd('layout.tsv'))
    nw = ['none', 'one', 'two', 'three', 'four', 'five']
    for need in (f'{c["term_ab1"]}', f'uses them {c["term_sb53"]} times', f'at least {nw[c["would_undo_at_least"]]} changes', 'No Anthropic document found names AB 1.'):
        if need not in lay:
            bad.append('card text lacks: ' + need)
    # the State's lobbying data (card 3): the table's rows against the rows copied from the State's export, and the card's line
    lob = rd('lobbying_rows_california_2026.tsv')
    raw = ''.join(open(os.path.join(H, 'pages/calaccess_bulk_20261209_rows', f), encoding='utf-8').read()
                  for f in ('CVR_LOBBY_DISCLOSURE_CD__ROWS.dat', 'TEXT_MEMO_CD__ROWS.dat'))
    if sorted(r['filing_id'] for r in lob) != ['3177089', '3224307'] or any(r['names_AB_1405'] != 'yes' for r in lob):
        bad.append('lobbying table: filings or AB 1405 differ')
    for r in lob:
        if r['description_as_printed'] not in raw.replace('\t', ' ') and r['description_as_printed'] not in raw:
            bad.append('lobbying description not found in the copied rows: ' + r['filing_id'])
    lay3 = ' '.join(r['text'] for r in rd('layout.tsv') if r['card'] == 'card3')
    for need in ('name AB 1405', 'Independent Evaluations/ Audits', 'A report prints no position.'):
        if need not in lay3:
            bad.append('card 3 lacks: ' + need)
    if '$' in lay3 or re.search(r'\bdollars?\b', lay3):
        bad.append('card 3 shows a dollar figure')
    for line in open(os.path.join(H, 'SHA256SUMS.txt'), encoding='utf-8'):
        h, p = line.rstrip('\n').split('  ', 1)
        if hashlib.sha256(open(os.path.join(H, p), 'rb').read()).hexdigest() != h:
            bad.append('sha256 differs: ' + p)
    # round 3: the three changed crops end at their sentences' ends, and the changed labels and headlines stand
    crops3 = {n: json.load(open(os.path.join(H, 'crops', n + '.json'), encoding='utf-8')) for n in CROPS3}
    lays = {k: ' '.join(r['text'] for r in rd('layout.tsv') if r['card'] == k) for k in ('card0', 'card1', 'card3')}
    bad += round3(crops3, lays)
    # planted faults
    planted = 0
    pc = json.loads(json.dumps(crops3)); pc['card0_committee_20260630_shifted']['lines_as_printed'][-1] += ' In an'
    planted += bool(round3(pc, lays))
    pl = dict(lays); pl['card1'] = pl['card1'].replace('Undated', 'Sept. 2026')
    planted += bool(round3(crops3, pl))
    r = dict(claims[0]); r['passage'] = r['passage'].replace('timely', 'prompt')
    planted += check_passage(r, a.sources) is False
    t = T.flat_xml(os.path.join(H, 'pages/CA-SB53-2025-CHP.xml'))
    planted += T.count_a(t + ' embedded evaluator ') != c['term_sb53']
    planted += T.count_a(t, re.compile(r'embedded\s+inspectorate', re.I)) == 0
    g = [x for x in claims if x['claim'].startswith('G') and x['document'].endswith('.docx')][0]
    g = dict(g); g['passage'] = g['passage'] + ' and a planted clause'
    planted += check_passage(g, a.sources) is False
    lc = dict([x for x in claims if x['claim'] == 'G20'][0]); lc['passage'] = lc['passage'].replace('6/30/2026', '6/29/2026')
    planted += check_passage(lc, a.sources) is False
    if planted != 7:
        bad.append(f'planted faults caught: {planted} of 7')
    print(f'claims {len(claims)}; company passages not checked here: {nc}; planted faults caught {planted} of 7')
    if bad:
        print('FAIL'); [print(' ', b) for b in bad]; sys.exit(1)
    print('PASS')


if __name__ == '__main__':
    main()
