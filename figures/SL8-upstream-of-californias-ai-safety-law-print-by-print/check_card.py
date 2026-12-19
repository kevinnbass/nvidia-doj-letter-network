#!/usr/bin/env python3
"""check_card.py: checks the cards against the tables and the documents. Exit 0 when all hold.
  python3 -I -B check_card.py [--sources <folder>]            (the check)
  python3 -I -B check_card.py --planted [--sources <folder>]  (planted faults: each must be caught; exit 0 when all are caught)
What it checks, by its own code (it does not import the build):
 1. counts.tsv against the tables: the framework counts recounted from tables/framework_point_by_point.tsv (the weaker verdict
    and the later print of the two readers, taken again here), the law's units by first print from tables/first_print.tsv;
 2. every square and bar drawn on card 1 (layout.tsv) against counts.tsv;
 3. every date of card 1's line of time against dates.tsv;
 4. every crop of a government document: its passage stands in the official file (an analysis's .docx, word/document.xml; a
    print's XML) and the rendering's sha256 in its JSON is the file's in this entry;
 5. every quotation of claims.tsv in its document (government documents here; company documents only with --sources, the copies
    kept outside this entry; without it each is listed "not checked here: fetch the address and compare the sha256").
 Round 2 adds:
 6. every quotation printed on a card stands word for word in a government document of this entry (an analysis or a print);
 7. the revenue line: "annual gross revenues" is absent from the print of July 8, 2025 and present in the print of July 17, 2025,
    as card 1's July 17 row and card 2's line under crop (a) say; card 1 has its July 16 row on the committee's analysis;
 8. card 1's June 17 row: the points first standing in the July 8 print that BOTH readers find in the report, recounted here from
    the point table, equal counts.tsv and the number drawn;
 9. card 3's foot: its first quotation stands in the July 8 print, its second does not and stands in the July 17 print."""
import copy, csv, hashlib, html, json, os, re, subprocess, sys, zipfile
H = os.path.dirname(os.path.abspath(__file__))
ORDER = {'IN THE LAW': 3, 'IN THE LAW IN PART': 2, 'THE LAW GOES ANOTHER WAY': 1, 'NOT IN THE LAW': 0}
HELD = ('IN THE LAW', 'IN THE LAW IN PART')
DATE_OF = {'P01': '2025-01-07', 'P02': '2025-02-27', 'P03': '2025-03-27', 'P04': '2025-05-23', 'P05': '2025-07-08', 'P06': '2025-07-17',
           'P07': '2025-09-02', 'P08': '2025-09-05', 'P09': '2025-09-17', 'P10': '2025-09-29'}
MONTHS = {'Jan.': '01', 'Feb.': '02', 'Mar.': '03', 'May': '05', 'June': '06', 'July': '07', 'Sept.': '09'}


def rd(p):
    with open(os.path.join(H, p), encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE))


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def norm(s):
    s = s.replace('\u2019', "'").replace('\u2018', "'").replace('\u201c', '"').replace('\u201d', '"').replace('\u00a0', ' ').replace('\u200b', '')
    return re.sub(r'\s+', ' ', s).strip()


def alnum(s):
    return re.sub(r'[^a-z0-9]', '', norm(s).lower())


def doc_text(path):
    if path.endswith('.docx'):
        x = zipfile.ZipFile(path).read('word/document.xml').decode('utf-8')
        x = re.sub(r'<w:(br|tab|cr)\b[^>]*/>', '<w:t> </w:t>', x)
        x = re.sub(r'</w:p>', '<w:t> </w:t>', x)
        return norm(html.unescape(''.join(re.findall(r'<w:t(?:\s[^>]*)?>(.*?)</w:t>', x, re.S))))
    if path.endswith('.xml'):
        s = open(path, encoding='utf-8').read()
        s = s[s.find('<caml:Bill '):] if '<caml:Bill ' in s else s
        s = re.sub(r'<\?xm-.*?\?>', '', s, flags=re.S)
        return norm(html.unescape(re.sub(r'<[^>]+>', ' ', s)))
    if path.endswith('.pdf'):
        return norm(subprocess.run(['pdftotext', path, '-'], capture_output=True, text=True, check=True).stdout)
    t = open(path, encoding='utf-8').read()
    t = re.sub(r'<script.*?</script>|<style.*?</style>', ' ', t, flags=re.S)
    return norm(html.unescape(re.sub(r'<[^>]+>', ' ', t)))


def recount(points, firsts):
    out = {}
    drawn = []
    for r in points:
        va, vb = r['reader_a_verdict'], r['reader_b_verdict']
        v = va if vb in ('', 'NOT LANDED') else min((va, vb), key=lambda x: ORDER.get(x, -1))
        ds = [d for d, vv in ((r['reader_a_first_print_date'], va), (r['reader_b_first_print_date'], vb)) if vv in HELD and re.match(r'\d{4}-', d or '')]
        d = max(ds) if v in HELD and ds else ''
        drawn.append((v, d))
    out['fw_points'] = len(points)
    out['fw_whole'] = sum(v == 'IN THE LAW' for v, d in drawn)
    out['fw_part'] = sum(v == 'IN THE LAW IN PART' for v, d in drawn)
    out['fw_held'] = out['fw_whole'] + out['fw_part']
    out['fw_not'] = len(points) - out['fw_held']
    for k, dt in DATE_OF.items():
        out['fw_first_' + k] = sum(v in HELD and d == dt for v, d in drawn)
        out['law_first_' + k] = sum(r['first_print_the_same_words'] == k for r in firsts)
    out['law_units'] = len(firsts)
    out['law_before_20250617'] = sum(r['first_print_the_same_words'] in ('P01', 'P02', 'P03', 'P04') for r in firsts)
    return out


PRINT_FILE = {'P05': 'pages/california/sb53/PRINT__2025-07-08__Amended_Assembly__version_95.xml',
              'P06': 'pages/california/sb53/PRINT__2025-07-17__Amended_Assembly__version_94.xml'}


COMPANY_TITLES = {'Proposed Frontier Model Transparency Framework'}


def card_texts(layout):
    out = {}
    for l in layout:
        if l['kind'] == 'text':
            out.setdefault(l['card'], []).append(l['text'])
    return {k: ' '.join(v) for k, v in out.items()}


def round2(cardtext, claims, points, counts, revenue_prints, foot_prints):
    errs = []
    cv = {c['key']: c['value'] for c in counts}
    gov = sorted({q['document'] for q in claims if q['kind'] in ('analysis', 'print')})
    hay = {g: doc_text(os.path.join(H, g)) for g in gov}
    for cd, t in sorted(cardtext.items()):
        for qt in re.findall(r'"([^"]+)"', t):
            if qt in COMPANY_TITLES:  # a company document's title in a crop label (its words are checked as claims Q-F*)
                continue
            if not any(norm(qt) in h for h in hay.values()):
                errs.append(f'{cd}: card quotation in no government document: {qt[:50]}')
    absent_in, present_in = revenue_prints
    if 'annual gross revenues' in doc_text(os.path.join(H, PRINT_FILE[absent_in])) or 'annual gross revenues' not in doc_text(os.path.join(H, PRINT_FILE[present_in])):
        errs.append('the revenue line: not absent from the July 8 print and present in the July 17 print')
    c1, c2 = cardtext.get('card1', ''), cardtext.get('card2', '')
    if not re.search(r'July 16 .*revenue line', c1) or 'the revenue line first stands here' not in c1:
        errs.append('card 1: the July 16 row or the July 17 label is missing')
    if 'the print of July 8 does not hold it' not in c2:
        errs.append('card 2: the line under crop (a) is missing')
    both = sum(1 for r in points if r['report_20250617_holds'] == 'yes' and r['report_20250617_holds_reader_b'] == 'yes'
               and r['drawn_first_print_date'] == '2025-07-08' and r['drawn_verdict'] in HELD)
    p05 = sum(1 for r in points if r['drawn_first_print_date'] == '2025-07-08' and r['drawn_verdict'] in HELD)
    if str(both) != cv.get('fw_first_P05_in_report_both') or f'{both} of them among the {p05} that first stand on July 8' not in c1:
        errs.append(f'card 1 June 17 row: recounted {both} of {p05}, counts.tsv {cv.get("fw_first_P05_in_report_both")}')
    foot = re.search(r'The print of July 8 already holds a bar on a "([^"]+)".*?\("([^"]+)"\) first stand on July 17', cardtext.get('card3', ''))
    if not foot:
        errs.append('card 3: the foot on the July 8 bar is missing')
    else:
        a8, b17 = foot_prints
        t8, t17 = doc_text(os.path.join(H, PRINT_FILE[a8])), doc_text(os.path.join(H, PRINT_FILE[b17]))
        if norm(foot.group(1)) not in t8 or norm(foot.group(2)) in t8 or norm(foot.group(2)) not in t17:
            errs.append('card 3 foot: its quotations do not stand as it says')
    return errs


def check(counts, layout, dates, crops, claims, points, firsts, sources, timeline, cardtext=None, revenue_prints=('P05', 'P06'), foot_prints=('P05', 'P06')):
    errs, notes = [], []
    errs += round2(cardtext if cardtext is not None else card_texts(layout), claims, points, counts, revenue_prints, foot_prints)
    cv = {c['key']: c['value'] for c in counts}
    for k, v in recount(points, firsts).items():
        if str(v) != cv.get(k):
            errs.append(f'count differs: {k} recounted {v}, counts.tsv {cv.get(k)}')
    for l in layout:
        if l['kind'] in ('squares', 'bar'):
            key, val = l['text'].split('=')
            k = key.split(':')[0]
            want = cv.get('fw_not') if key.startswith('not in the law') else cv.get(('fw_first_' if l['kind'] == 'squares' else 'law_first_') + k)
            if want != val:
                errs.append(f'drawn {l["kind"]} differs: {l["text"]} (counts.tsv {want})')
    iso = {d['date'] for d in dates}
    for short in timeline:
        mo, dy = short.split()
        if f'2025-{MONTHS[mo]}-{int(dy):02d}' not in iso:
            errs.append('a date of the line of time is not in dates.tsv: ' + short)
    for c in crops:
        if c['source_file'].startswith('pages/'):
            if alnum(c['passage']) not in alnum(doc_text(os.path.join(H, c['source_file']))):
                errs.append('crop passage not in its official file: ' + c['crop'])
            rp = None
            for root, ds, fs in os.walk(os.path.join(H, 'pages')):
                for f in fs:
                    if sha(os.path.join(root, f)) == c['rendering_sha256']:
                        rp = f
            if not rp:
                errs.append('crop rendering not in this entry: ' + c['crop'])
    for q in claims:
        if q['kind'] == 'company':
            if not sources:
                notes.append(f"not checked here: {q['id']} (fetch the address and compare the sha256)")
                continue
            docs = {d['address']: d for d in rd('record/company_documents.tsv')}
            d = docs[q['document'].split(' (sha256')[0]]
            p = os.path.join(sources, d['kept_outside_the_entry_as'])
            ok = sha(p) == d['sha256'] and norm(q['sentence']) in doc_text(p)
        else:
            found = norm(q['sentence']) in doc_text(os.path.join(H, q['document']))
            ok = found == (q['expected'] == 'found')
        if not ok:
            errs.append(f"quotation not as claimed: {q['id']} {q['sentence'][:50]}")
    return errs, notes


def main():
    sources = sys.argv[sys.argv.index('--sources') + 1] if '--sources' in sys.argv else ''
    data = dict(counts=rd('counts.tsv'), layout=rd('layout.tsv'), dates=rd('dates.tsv'),
                crops=[json.load(open(os.path.join(H, 'crops', f), encoding='utf-8')) for f in sorted(os.listdir(os.path.join(H, 'crops'))) if f.endswith('.json')],
                claims=rd('claims.tsv'), points=rd('tables/framework_point_by_point.tsv'), firsts=rd('tables/first_print.tsv'),
                timeline=sorted({l['text'] for l in rd('layout.tsv') if l['kind'] == 'text' and l['card'] == 'card1' and int(l['x']) < 300
                                 and re.match(r'^(Jan\.|Feb\.|Mar\.|May|June|July|Sept\.) \d{1,2}$', l['text'])}))
    data['cardtext'] = card_texts(data['layout'])
    if '--planted' not in sys.argv:
        errs, notes = check(sources=sources, **data)
        for n in notes:
            print('NOTE', n)
        for e in errs:
            print('FAIL', e)
        print('check_card:', 'PASS' if not errs else f'{len(errs)} FAIL', f'({len(data["timeline"])} dates, {len(data["crops"])} crops, {len(data["claims"])} claims)')
        sys.exit(1 if errs else 0)
    plants = []

    def plant(name, f):
        d = copy.deepcopy(data)
        f(d)
        e, _ = check(sources=sources, **d)
        plants.append((name, bool(e)))
    plant('a count changed', lambda d: d['counts'][[c['key'] for c in d['counts']].index('fw_first_P05')].update(value='8'))
    plant('a square row drawn longer', lambda d: next(l for l in d['layout'] if l['kind'] == 'squares').update(text='P05:framework points first here=9'))
    plant('a bar drawn for the wrong print', lambda d: next(l for l in d['layout'] if l['kind'] == 'bar' and l['text'].startswith('P08')).update(text='P08:law units first here=36'))
    plant("a reader's verdict made stronger", lambda d: next(r for r in d['points'] if r['point'] == 'II.C.6').update(reader_b_verdict='IN THE LAW IN PART', reader_b_first_print_date='2025-09-05'))
    plant('a date not in dates.tsv', lambda d: d['timeline'].append('July 9'))
    plant('a crop passage changed', lambda d: d['crops'][0].update(passage=d['crops'][0]['passage'].replace('Anthropic', 'OpenAI').replace('Encode', 'Encoded').replace('implement', 'reject')))
    plant('a quotation changed', lambda d: next(q for q in d['claims'] if q['id'] == 'Q-A1').update(sentence='a threshold recently referenced by OpenAI in its description'))
    plant('an absent phrase said found', lambda d: next(q for q in d['claims'] if q['id'] == 'Q-N1').update(expected='found'))
    plant('the June 17 row says 5 of 7', lambda d: d.update(cardtext=dict(d['cardtext'], card1=d['cardtext']['card1'].replace('4 of them among', '5 of them among'))))
    plant('a card quotation changed', lambda d: d.update(cardtext=dict(d['cardtext'], card2=d['cardtext']['card2'].replace('recently referenced by Anthropic', 'recently proposed by Anthropic'))))
    plant('the July 16 row removed', lambda d: d.update(cardtext=dict(d['cardtext'], card1=d['cardtext']['card1'].replace('July 16', 'July 15'))))
    plant('the revenue line put in the July 8 print', lambda d: d.update(revenue_prints=('P06', 'P05')))
    plant('the line under crop (a) dropped', lambda d: d.update(cardtext=dict(d['cardtext'], card2=d['cardtext']['card2'].replace('the print of July 8 does not hold it', ''))))
    plant('the card 3 foot dated the protocol words July 8', lambda d: d.update(foot_prints=('P06', 'P05')))
    plant('the June 17 count changed in counts.tsv', lambda d: d['counts'][[c['key'] for c in d['counts']].index('fw_first_P05_in_report_both')].update(value='5'))
    for n, caught in plants:
        print('planted:', n, '->', 'caught' if caught else 'MISSED')
    sys.exit(0 if all(c for n, c in plants) else 1)


if __name__ == '__main__':
    main()
