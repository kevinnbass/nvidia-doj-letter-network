"""Check the 41 additional source rows and index them beside the position table.

Pure: results(root, sources, outputs) reads root/record/additional.tsv and the saved
government copies, and returns {'tables/<name>.tsv': bytes}. Nothing is written.
`sources` is the checked government index (evidence.government_files) keyed by file.
`outputs` holds tables built earlier; 'tables/positions.tsv' gives the company keys.
"""
from datetime import date, datetime
import hashlib
import html
import re
from urllib.parse import urlsplit
from evidence import read, unpack, index, require, tsv

FIELDS = ['key','party','measures','kind','date','finding','excerpt','limit','publisher','title',
          'url','retrieved_utc','sha256','locator','copy']
GROUPS = {'F':(6,'company statement or account'),'J':(10,'press and advocacy context'),
          'L':(22,'government record'),'X':(3,'association letter or testimony')}
KINDS = {'direct','reported','context','association'}
MAX_WORDS = 25
# Government prints saved beside the rows for comparison (src/additions02.py), cited by no row.
COMPARISON = {'pages/legislation/ROS26J83.pdf','pages/legislation/119s6088es.pdf'}
# Rows whose party is one company of the position table. The basis is what the row itself prints.
COMPANY = {'F01':('Nvidia','party'),'F02':('Nvidia','party'),'F03':('Nvidia','party'),
           'F05':('Oracle','party'),'J08':('Anthropic','party'),
           'X03':('Anthropic','party names the witness as of Anthropic')}
# Rows about a company outside the position table, kept visible so they are not lost.
OUTSIDE = {'F04':'ASML','F06':'ASML','J02':'ASML'}
# Amendment numbers per the checked crosswalk in src/assembly/positions.py (A04, A05, A07).
PROPOSALS = [('chip',r'chip security|h\.r\. ?3447|s\.amdt\. ?6105'),('overwatch',r'overwatch|h\.r\. ?6875|s\.amdt\. ?6575'),
             ('match',r'\bmatch\b|h\.r\. ?8170|s\.amdt\. ?6585'),('remote',r'remote access|s\. ?3519'),
             ('s6088',r's\. ?6088'),('s4784',r's\. ?4784|s\.amdt'),('hr8800',r'h\.r\. ?8800')]


def _text(data):
    t = data.decode('utf-8', 'replace')
    t = re.sub(r'<[^>]+>', ' ', t)
    return ' '.join(html.unescape(t).split())


def _utc(value, tag):
    t = datetime.fromisoformat(value.replace('Z', '+00:00'))
    require(t.utcoffset() is not None and t.utcoffset().total_seconds() == 0, 'Retrieval time not UTC '+tag)
    return t


def check_rows(root, sources):
    path = root/'record/additional.tsv'
    head = path.read_text(encoding='utf-8').split('\n', 1)[0].split('\t')
    require(head == FIELDS, 'Additional columns')
    rows = read(path)
    keys = index(rows, 'key')
    expected = {g+str(n).zfill(2) for g,(size,_) in GROUPS.items() for n in range(1, size+1)}
    require(set(keys) == expected and len(rows) == 41, 'Additional keys '+str(sorted(set(keys) ^ expected)))
    require([r['key'] for r in rows] == sorted(keys), 'Additional row order')
    cache, seen_hash, seen_url = {}, {}, {}
    for r in rows:
        tag = r['key']
        require(all(r[k].strip() == r[k] and '\t' not in r[k] and '\n' not in r[k] for k in FIELDS), 'Field spacing '+tag)
        require(all(r[k] for k in ('party','measures','finding','limit','publisher','title','locator')), 'Empty field '+tag)
        require(r['kind'] in KINDS, 'Kind '+tag)
        u = urlsplit(r['url'])
        require(u.scheme == 'https' and u.hostname and not u.fragment, 'Address '+tag)
        got = _utc(r['retrieved_utc'], tag)
        require(date.fromisoformat(r['date']) <= got.date(), 'Date after retrieval '+tag)
        require(re.fullmatch(r'[0-9a-f]{64}', r['sha256']), 'Digest '+tag)
        words = len(r['excerpt'].split())
        require(words <= MAX_WORDS, 'Excerpt over %d words %s' % (MAX_WORDS, tag))
        require(not re.search(r'[\u201c\u201d"]', r['excerpt']), 'Quotation marks inside excerpt '+tag)
        government = u.hostname.endswith('.gov') and u.hostname != 'www.sec.gov'
        if government:
            require(r['copy'] in sources and r['copy'].startswith('pages/legislation/'), 'Government copy listed '+tag)
            s = sources[r['copy']]
            require(all(s[k] == r[k] for k in ('url','sha256','retrieved_utc')) and s['host'] == u.hostname
                    and s['kind'] == 'legislation' and s['http'] == '200', 'Government copy key and hash '+tag)
            if r['copy'] not in cache:
                data = (root/r['copy']).read_bytes()
                require(len(data) == int(s['bytes']) and hashlib.sha256(data).hexdigest() == s['sha256'], 'Saved copy differs '+tag)
                cache[r['copy']] = None if r['copy'].endswith('.pdf') else _text(data)
            text = cache[r['copy']]
            if r['excerpt'] and text is not None:
                require(' '.join(html.unescape(r['excerpt']).split()) in text, 'Excerpt not in saved copy '+tag)
        else:
            require(r['copy'] == '' and r['excerpt'] and words >= 3, 'Outside source row '+tag)
        # One body per digest; one address may hold several bodies only at different times (L21, L22).
        prior = seen_hash.setdefault(r['sha256'], r)
        require((prior['url'], prior['retrieved_utc'], prior['copy']) == (r['url'], r['retrieved_utc'], r['copy']),
                'Digest shared by different captures '+tag)
        for other in seen_url.setdefault(r['url'], []):
            require(other['sha256'] == r['sha256'] or other['retrieved_utc'] != r['retrieved_utc'],
                    'Same address and time, different body '+tag)
        seen_url[r['url']].append(r)
    cited = {r['copy'] for r in rows if r['copy']}
    listed = {f for f,s in sources.items() if s['kind'] == 'legislation'}
    require(COMPARISON <= listed and cited | COMPARISON == listed and not cited & COMPARISON,
            'Government file coverage '+str(sorted(listed ^ (cited | COMPARISON))))
    for f in COMPARISON:
        data = (root/f).read_bytes()
        require(hashlib.sha256(data).hexdigest() == sources[f]['sha256'] and len(data) == int(sources[f]['bytes']),
                'Comparison print differs '+f)
    return rows


def source_table(rows, sources):
    groups = {}
    for r in rows:
        groups.setdefault(r['sha256'], []).append(r)
    out = []
    for h, items in groups.items():
        a = items[0]
        out.append(dict(source=a['key'][0]+'-'+h[:12], group=GROUPS[a['key'][0]][1], publisher=a['publisher'],
                        title=a['title'], url=a['url'], retrieved_utc=a['retrieved_utc'], sha256=h,
                        official_copy=a['copy'], first_date=min(x['date'] for x in items),
                        last_date=max(x['date'] for x in items), kinds=' '.join(sorted({x['kind'] for x in items})),
                        references=' '.join(x['key'] for x in items)))
    for f in sorted(COMPARISON):
        s = sources[f]
        out.append(dict(source='L-'+s['sha256'][:12], group='government comparison print, cited by no row',
                        publisher=urlsplit(s['url']).hostname, title=f.rsplit('/',1)[1], url=s['url'],
                        retrieved_utc=s['retrieved_utc'], sha256=s['sha256'], official_copy=f,
                        first_date='', last_date='', kinds='', references=''))
    order = {g:i for i,g in enumerate('FJLX')}
    out.sort(key=lambda x: (order[x['source'][0]], x['references'] == '', x['references'].split(' ')[0], x['url']))
    return tsv(out)


def subject_table(rows, positions):
    companies = index(unpack(positions), 'company')
    require(all(c in companies for c,_ in COMPANY.values()), 'Crosswalk company missing from positions')
    require(not set(OUTSIDE.values()) & set(companies), 'Outside company is in positions')
    out = []
    for r in rows:
        low = r['measures'].lower()
        props = [name for name,pat in PROPOSALS if re.search(pat, low)]
        company, basis = COMPANY.get(r['key'], ('',''))
        if company:
            require(company.lower() in (r['party']+' '+r['finding']).lower(), 'Company not printed in row '+r['key'])
        outside = OUTSIDE.get(r['key'], '')
        if outside:
            require(outside in r['party'], 'Outside company not printed '+r['key'])
        out.append(dict(key=r['key'], date=r['date'], kind=r['kind'], party=r['party'],
                        position_company=company, basis=basis, outside_positions=outside,
                        proposals=' '.join(props) or 'other', measures=r['measures'],
                        source=r['key'][0]+'-'+r['sha256'][:12]))
    return tsv(out)


def results(root, sources, outputs):
    rows = check_rows(root, sources)
    return {'tables/additional_sources.tsv': source_table(rows, sources),
            'tables/additional_subjects.tsv': subject_table(rows, outputs['tables/positions.tsv'])}
