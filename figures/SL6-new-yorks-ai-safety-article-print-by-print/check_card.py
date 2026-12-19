#!/usr/bin/env python3
"""check_card.py: checks this entry's cards against its own files, from the pack alone.
  python3 -I -B check_card.py [--sources <folder>] [--plant]
1. every claim of claims.tsv: the file's sha256 as listed, the passage found again by script (PDF: pdftotext words, margin
   numbers left out; HTML and XML: tags removed). The company line (Q-A1) is checked only with --sources (the saved copy kept
   outside the entry); otherwise it says "not checked here".
2. counts.tsv recomputed from the unit tables (tables/units_2025_against_2026.tsv, three_way.tsv, overlap_ny2026_against_sb53.tsv).
3. every number drawn on a card (layout.tsv) stands in counts.tsv, dates.tsv or a held claim; every bar's values equal counts.tsv.
4. every crop: its JSON's source and rendering sha256 equal the files of pages/, its passage found in the claims or the print.
5. searches.tsv: each absence found again, with its control.
--plant: plants one fault in each check (a changed claim word, a count off by one, a number on a card, a crop of another file, a
search term made present, round 2: a planted client and bill on card 0 (round 3), another filer on a card (round 3), a wrong printed page on a transcript crop, a changed word in card 2's headline quotation);
every planted fault must be reported. With --sources the company claims Q-A1, Q-A2, Q-D1 and the report crop are checked on the saved copies (round 3). 4b (round 2) checks card 2: each transcript crop's printed page against its page foot. Prints "check_card: all hold" or the failures."""
import argparse, csv, hashlib, html, json, os, re, sys
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H, 'build'))
import card_tools as ct  # noqa: E402


def tsv(p):
    with open(os.path.join(H, p), encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE))


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def lo(s):
    return re.sub(r'[^a-z0-9]', '', s.lower().replace('\u2019', "'"))


_w = {}


def words(pdf):
    if pdf not in _w:
        _w[pdf] = ct.words_of(pdf)
    return _w[pdf]


def stream(pdf):
    return ''.join(lo(w[4]) for pw, ph, ws in words(pdf) for w in ws if not (w[4].isdigit() and w[2] < 80) and w[1] > 45)


OUTSIDE = [('N01', 'r373_floor/bores_legislative_updates.pdf', False), ('N02', 'r373_floor/senate_transcript_2026-01-28T1600.pdf', True),
           ('N03', 'r373_floor/asm_s08828_votes_transcript.html', False)]
TRANSCRIPT = 'pages/new_york_assembly/asm_transcript_2026-03-11.pdf'


def found(path, q):
    if path == TRANSCRIPT:  # round 2: the floor transcript, read line by line with its page breaks joined
        return ct.find_joined(path, q, True)[0]
    if path.endswith('.pdf'):
        return ct.find(words(path), q) is not None or lo(q) in stream(path)
    raw = open(path, encoding='utf-8', errors='replace').read()
    return lo(q) in lo(html.unescape(re.sub(r'<[^>]+>', ' ', raw))) or lo(q) in lo(raw)


def report_stream(pdf):
    """Round 3: Anthropic's report, page after page, each page's foot line (page number, section name) left out."""
    out = []
    for pw, ph, ws in words(pdf):
        if ws:
            low = max(w[1] for w in ws)
            out += [lo(w[4]) for w in ws if not (abs(w[1] - low) < 2 and low > 0.9 * ph)]
    return ''.join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--sources')
    ap.add_argument('--plant', action='store_true')
    a = ap.parse_args()
    os.chdir(H)
    fails, notes = [], []
    P = a.plant
    # 1 claims
    claims = tsv('claims.tsv')
    if P:
        claims[0] = dict(claims[0], quoted_passage=claims[0]['quoted_passage'].replace('unreasonable', 'reasonable'))
    docs = {r['document']: r for r in tsv('record/company_documents.tsv')}
    outside = {r[0]: r for r in OUTSIDE}
    for c in claims:
        if c['claim'] in outside:  # round 2: government pages cited in NOTES only, kept outside the entry
            if not a.sources:
                notes.append(c['claim'] + ': not checked here (government page kept outside the entry, for NOTES)')
                continue
            f, by_lines = outside[c['claim']][1], outside[c['claim']][2]
            p = os.path.join(a.sources, 'pages', f)
            ok = ct.find_joined(p, c['quoted_passage'], by_lines)[0] if p.endswith('.pdf') else found(p, c['quoted_passage'])
            if sha(p) != c['sha256'] or not ok:
                fails.append('NOTES claim not on its saved page: ' + c['claim'])
            continue
        if c['claim'].startswith('Q-'):
            if not a.sources:
                notes.append(c['claim'] + ': not checked here (company copy kept outside the entry)')
                continue
            doc = [d for d in docs.values() if c['claim'] in d['claims'].split()][0]  # round 3: three company documents
            p = os.path.join(a.sources, doc['kept_outside_the_entry_as'])
            ok = lo(c['quoted_passage']) in report_stream(p) if p.endswith('.pdf') else found(p, c['quoted_passage'])
            if sha(p) != c['sha256'] or not ok:
                fails.append('company claim not on its saved copy: ' + c['claim'])
            continue
        if sha(c['page']) != c['sha256']:
            fails.append('sha256 differs: ' + c['page'])
        if not found(c['page'], c['quoted_passage']):
            fails.append('claim not found on its page: ' + c['claim'])
    # 2 counts
    cnt = {r['key']: int(r['value']) for r in tsv('counts.tsv')}
    u25, tw = tsv('tables/units_2025_against_2026.tsv'), tsv('tables/three_way.tsv')
    u26 = tsv('tables/units_2026_against_2025.tsv')
    sb = [r for r in tsv('tables/overlap_ny2026_against_sb53.tsv') if r['part'] == 'ARTICLE']
    again = {'a2025_total': len(u25), 'a2026_total': len(u26), 'a2025_kept': sum(float(r['share_pct']) >= 50 for r in u25),
             'a2025_same': sum(float(r['share_pct']) >= 90 for r in u25), 'a2025_own': sum(float(r['share_pct']) < 20 for r in u25),
             'a2025_partly': sum(20 <= float(r['share_pct']) < 50 for r in u25),
             'tw_ca': sum(float(r['share_vs_sb53_pct_published']) >= 50 and float(r['share_vs_2025_pct']) < 50 for r in tw),
             'tw_both': sum(float(r['share_vs_sb53_pct_published']) >= 50 and float(r['share_vs_2025_pct']) >= 50 for r in tw),
             'tw_a2025': sum(float(r['share_vs_sb53_pct_published']) < 50 and float(r['share_vs_2025_pct']) >= 50 for r in tw),
             'tw_neither': sum(float(r['share_vs_sb53_pct_published']) < 50 and float(r['share_vs_2025_pct']) < 50 for r in tw),
             'sb53_same': sum(float(r['share_pct']) >= 90 for r in sb), 'tw_ca_any': sum(float(r['share_pct']) >= 50 for r in sb)}
    if P:
        again['a2025_kept'] += 1
    for k, v in again.items():
        if cnt[k] != v:
            fails.append(f'count {k}: counts.tsv {cnt[k]}, recomputed {v}')
    # 3 card numbers and bars
    lay = tsv('layout.tsv')
    if P:
        lay.append({'card': 'card1', 'kind': 'text', 'x': '0', 'y': '0', 'size': '70', 'text': 'and 64 more'})
    rest = cnt['a2026_total'] - cnt['tw_ca_any']  # round 2, card 2's small bar: the 2026 items not in California's words (126 - 84)
    allowed = {str(v) for v in cnt.values()} | {'53', '90', '20', '50', str(rest), '300'}  # SB 53; the rule's 90%, 20%, half; 300 dpi
    # round 3, card 0: the search hits of "shall not deploy", the 2025 text's published count against SB 53 (1 of 63), and the top
    # penalties as the prints give them in words (only where a held claim prints those words)
    allowed |= {r['hits_S6953-B'] for r in tsv('searches.tsv')} | {r['hits_S8828'] for r in tsv('searches.tsv')}
    o25 = [r for r in tsv('tables/overlap_ny2025_against_sb53.tsv') if r['part'] == 'ARTICLE']
    allowed |= {str(sum(r['class'] == 'the same words' for r in o25)), str(len(o25))}
    dollars = {'thirty million dollars': '30000000', 'three million dollars': '3000000'}
    allowed |= {v for k, v in dollars.items() if any(k in c['quoted_passage'] for c in claims)}
    for r in tsv('dates.tsv'):
        allowed |= {str(int(x)) for x in re.findall(r'\d+', r['date_iso'])}
    for c in claims:
        allowed |= set(re.findall(r'\d+', c['quoted_passage'] + ' ' + c['what']))
    for f in os.listdir('crops'):
        if f.endswith('.json'):
            m = json.load(open(os.path.join('crops', f), encoding='utf-8'))
            allowed |= {str(m['page_of_rendering']), str(m['printed_line_of_first_line']), str(m['printed_line_of_last_line'])}
    srch = {r['term']: r for r in tsv('searches.tsv')}['shall not deploy']
    pen = [r for r in tsv('tables/numbers_side_by_side.tsv') if r['topic'] == 'civil penalties (attorney general)'][0]
    o26 = [r for r in tsv('tables/overlap_ny2026_against_sb53.tsv') if r['part'] == 'ARTICLE']
    top = lambda t: max(int(v) for k, v in dollars.items() if k in t)
    before_after = {'bar_on_deploying': {'2025': int(srch['hits_S6953-B']), '2026': int(srch['hits_S8828'])},
                    'top_civil_penalty': {'2025': top(pen['S6953-B_as_printed']), '2026': top(pen['S8828_as_printed'])},
                    'same_words_as_california': {'2025': sum(r['class'] == 'the same words' for r in o25),
                                                 '2026': sum(float(r['share_pct']) >= 90 for r in o26)}}
    if P:
        before_after['top_civil_penalty']['2026'] = 30000000
    for l in lay:
        if l['kind'] == 'text':
            t = re.sub(r'\$(\d+) million', lambda m: str(int(m.group(1)) * 1000000), l['text'])  # card 0's "$30 million"
            for n in re.findall(r'(?<![\w.$])\$?(\d[\d,]*)(?![\w])', t.replace('§', ' ')):
                if n.replace(',', '') not in allowed:
                    fails.append(f'number {n} on {l["card"]} not in counts, dates or claims: {l["text"][:60]}')
        if l['kind'] == 'bar' and l['card'] == 'card0':  # round 3: card 0's before-and-after bars against the entry's own tables
            key, rest0 = l['text'].split(':', 1)
            side = rest0.split('=', 1)[0]
            v = rest0.split('=', 1)[1].split(':')[0]
            if v != str(before_after[key][side]):
                fails.append(f'card 0 bar {key} {side} = {v}, the tables give {before_after[key][side]}')
            continue
        if l['kind'] == 'bar':
            for k, v in re.findall(r'([^:=]+)=(\d+)', l['text']):
                if int(v) not in cnt.values() and not (k.endswith('not') and int(v) == rest):
                    fails.append(f'bar value {v} ({k}) not in counts.tsv')
    # 4 crops
    for f in sorted(os.listdir('crops')):
        if not f.endswith('.json'):
            continue
        m = json.load(open(os.path.join('crops', f), encoding='utf-8'))
        if P and f.startswith('c1_'):
            m['source_file'] = 'pages/new_york/S8828.pdf'
        if m['source_file'].startswith('sources_kept_outside_the_entry/'):  # round 3: the report crop (a company PDF kept outside)
            if not a.sources:
                notes.append(f + ': not checked here (company PDF kept outside the entry)')
                continue
            p = os.path.join(a.sources, m['source_file'].split('/', 1)[1])
            if sha(p) != m['source_sha256'] or sha(p) != m['rendering_sha256']:
                fails.append('crop source sha256 differs: ' + f)
            if lo(m['passage']) not in report_stream(p) or ct.find([words(p)[m['page_of_rendering'] - 1]], m['passage']) is None:
                fails.append('crop passage not on its page: ' + f)
            continue
        if sha(m['source_file']) != m['source_sha256']:
            fails.append('crop source sha256 differs: ' + f)
        rend = 'pages/new_york_assembly/a9449_memo.rendered.pdf' if m['source_file'].endswith('.html') else m['source_file']
        if sha(rend) != m['rendering_sha256']:
            fails.append('crop rendering sha256 differs: ' + f)
        if not found(rend, m['passage']):
            fails.append('crop passage not in its rendering: ' + f)
    # 4b round 2: card 2. Each transcript crop's printed page is the number printed alone at the foot of its PDF page, and its
    # passage is found on that page; the card's floor sentences (headline, crop marks) are held claims found in the transcript
    for f in sorted(os.listdir('crops')):
        if not f.startswith('f2_') or not f.endswith('.json'):
            continue
        m = json.load(open(os.path.join('crops', f), encoding='utf-8'))
        ws = words(TRANSCRIPT)[m['page_of_rendering'] - 1][2]
        low = max(w[1] for w in ws)
        ft = [w[4] for w in ws if abs(w[1] - low) < 2]
        pp = m['printed_page_at_foot'] + (1 if P and f.startswith('f2_floor_p13') else 0)
        if ft != [str(pp)]:
            fails.append(f'crop {f}: printed page {pp}, the page foot prints {ft}')
        hit = ct.find_joined(TRANSCRIPT, m['passage'], True)
        if not hit[0] or hit[1] != m['page_of_rendering']:
            fails.append(f'crop {f}: passage not on its page')
    held = ' '.join(lo(c['quoted_passage']) for c in claims)
    card2 = [l['text'] for l in lay if l['card'] == 'card2' and l['kind'] == 'text']
    head = ' '.join(card2[1:3])
    if P:
        head = head.replace('dangerous models', 'unsafe models')
    for q in re.findall(r'"([^"]{12,})"', head):
        if lo(q) not in held or not ct.find_joined(TRANSCRIPT, q, True)[0]:
            fails.append('card 2 headline quotation not held and found in the transcript: ' + q[:50])
    # 4c round 2 (READ_THIS_2): card 2's lobbying rows. Every client name and bill number typeset on card 2 stands in
    # tables/lobbying_rows_jan_feb_2026.tsv, and every row of that table is a row of the State's saved answer
    lob = tsv('tables/lobbying_rows_jan_feb_2026.tsv')
    raw = json.load(open('pages/new_york_state_lobbying/state_t9kf_2026_bills.json', encoding='utf-8'))
    keyed = {tuple(r.get(k, '') for k in lob[0].keys()) for r in raw} if lob else set()
    for r in lob:
        if tuple(r.values()) not in keyed:
            fails.append('lobbying row not in the saved answer: ' + r['form_submission_id'])
    rowtext = ' '.join(l['text'] for l in lay if l['card'] == 'card0' and l['kind'] == 'text')  # round 3: the row is on card 0
    if P:
        rowtext += ' Planted Client Holdings LLC: bill A9999'
    alltext = ' '.join(l['text'] for l in lay if l['kind'] == 'text')
    if P:
        alltext += ' Google'
    for nm in ('Google', 'a16z', 'American Innovators', 'JENKINS', 'Jenkins'):  # round 3: no other filer on any card
        if nm in alltext:
            fails.append('another filer named on a card: ' + nm)
    names = {r['contractual_client_name'] for r in lob} | {'Anthropic PBC'}
    for nm in ['Anthropic PBC', 'Google Client Services LLC', 'a16z Capital Management, L.L.C.', 'American Innovators Network', 'Planted Client Holdings LLC']:
        if nm in rowtext and nm not in names:
            fails.append('client on card 0 not in the lobbying rows: ' + nm)
    bills = {r['focus_identifying_number'] for r in lob}
    for b in re.findall(r'\b[AS]\d{4}\b', rowtext):
        if b not in bills:
            fails.append('bill on card 0 not in the lobbying rows: ' + b)
    # 5 searches
    s25, s26 = stream('pages/new_york/S6953B.pdf'), stream('pages/new_york/S8828.pdf')
    for r in tsv('searches.tsv'):
        t = r['term'] if not (P and r['term'] == 'shall not deploy') else 'shall not'
        h25, h26 = s25.count(lo(t)), s26.count(lo(t))
        if r['absent_from'] == 'S8828':
            ok = h26 == 0 and h25 > 0
        elif r['absent_from'] == 'S6953-B':
            ok = h25 == 0 and h26 > 0
        else:
            ok = h25 == 0 and h26 == 0
        if not ok:
            fails.append(f'search does not hold: {t} ({h25}, {h26})')
    for n in notes:
        print('note:', n)
    if fails:
        for f in fails:
            print('FAIL:', f)
        print(f'check_card: {len(fails)} failure(s)')
        return 1
    print('check_card: all hold')
    return 0


sys.exit(main())
