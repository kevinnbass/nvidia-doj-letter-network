"""Shared offline data readers. Python 3.10 or later, standard library."""
import csv
from datetime import date, datetime
import hashlib
import io
import json
from pathlib import Path
import re
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET

DIRECT = ('Anthropic','Google','Amazon','Microsoft','Meta','OpenAI','Scale AI')
ORD = ('chip','overwatch','match','remote')
THREE = frozenset(ORD[:3])
QUARTERS = tuple(str(y)+' Q'+str(q) for y in (2025,2026) for q in range(1,5)
                 if (y,q) <= (2026,3))
GOV = {'lda.gov','www.govinfo.gov','www.congress.gov','chinaselectcommittee.house.gov',
       'foreignaffairs.house.gov','democrats-energycommerce.house.gov',
       'www.banking.senate.gov','www.senate.gov','www.majorityleader.gov','docs.house.gov'}
INDEX = 'record/sources.tsv'


def require(test, message):
    if not test:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def tsv(items, fields=None):
    rows = list(items)
    require(rows or fields, 'Table has no rows or schema')
    out = io.StringIO(newline='')
    w = csv.DictWriter(out, fieldnames=fields or list(rows[0]), delimiter='\t', lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
    return out.getvalue().encode('utf-8')


def read(path):
    with path.open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f, delimiter='\t'))


def unpack(data):
    return list(csv.DictReader(io.StringIO(data.decode('utf-8'), newline=''), delimiter='\t'))


def index(rows, by):
    obj = {r[by]:r for r in rows}
    require(len(obj) == len(rows), 'Repeated '+by)
    return obj


def government_files(root):
    src = index(read(root/INDEX),'file')
    actual = {p.relative_to(root).as_posix() for p in (root/'pages').rglob('*') if p.is_file()}
    require(set(src) == actual, 'Missing or extra saved record '+str(sorted(set(src)^actual)[:3]))
    for p,r in src.items():
        u = urlsplit(r['url'])
        require(u.scheme == 'https' and u.hostname == r['host'] in GOV, 'Government address '+p)
        require(r['http']=='200' and datetime.fromisoformat(r['retrieved_utc'].replace('Z','+00:00')).tzinfo is not None, 'Unusable source date or status '+p)
        data = (root/p).read_bytes()
        require((len(data), sha(data)) == (int(r['bytes']), r['sha256']), 'Original differs '+p)
    return src


def bill_map(root):
    """Use official 119th Congress records to verify the eight numbers and dates."""
    bills, target, seen = [], {}, set()
    search = read(root/'record/search.tsv')
    require(tuple(s['key'] for s in search) == ORD, 'Search order')
    for s in search:
        for chamber, key in [('HR','house'),('S','senate')]:
            tag = chamber + s[key]
            p = 'pages/congress/119'+tag.lower()+'.xml'
            doc = ET.parse(root/p).find('bill')
            require([doc.findtext(z) for z in ['congress','type','number']]==['119',chamber,s[key]], 'Bill identity '+tag)
            titles = [doc.findtext('title')] + [x.text or '' for x in doc.findall('titles/item/title')]
            require(any(s['bill'] in a.replace('(MATCH)','MATCH') for a in titles), 'Bill title '+tag)
            official=[x.findtext('title') for x in doc.findall('titles/item')
                      if x.findtext('titleType')=='Official Title as Introduced']
            require(len(official)==1 and official[0],'Official title as introduced '+tag)
            intro = date.fromisoformat(doc.findtext('introducedDate'))
            require(tag not in seen, 'Used twice '+tag)
            seen.add(tag)
            rec = dict(proposal=s['key'],title=s['bill'],number=tag,
                       in_essay=int(s['key'] in THREE),house_link=int(s['key'] in THREE and chamber=='HR'),
                       introduced=intro.isoformat(),display_title=doc.findtext('title'),
                       official_title=official[0],source=p)
            bills.append(rec)
            target[tag] = rec
    links = read(root/'record/essay_links.tsv')
    linked = {r['number'] for r in links}
    require(len(links)==3 and linked=={b['number'] for b in bills if b['house_link']},'Essay links')
    for l in links:
        require(l['href']=='https://www.congress.gov/bill/119th-congress/house-bill/'+l['number'][2:], 'House link')
        require(l['label'].lower() in target[l['number']]['title'].lower(), 'Link label')
    subjects = []
    for tag, short, words in [('HR8170','MATCH Act','export restrictions on certain semiconductor manufacturing equipment'),
                              ('HR8183','MATCH Act of 2026','establishment of talent marketplaces')]:
        path='pages/congress/119'+tag.lower()+'.xml'
        m=ET.parse(root/path).find('bill')
        names=[t.text or '' for t in m.findall('titles/item/title')]
        subject=next(t for t in names if t.startswith('To ') and words in t)
        require(m.findtext('type')+m.findtext('number')==tag and m.findtext('congress')=='119'
                and m.findtext('title')==short and m.findtext('introducedDate')=='2026-04-02', 'MATCH names and dates')
        subjects.append(dict(number=tag,short_title=short,introduced=m.findtext('introducedDate'),
                             official_title=subject,source=path))
    text=' '.join((root/'pages/congress/119hr8183ih.htm').read_text(encoding='utf-8').split())
    require(all(x in text for x in ['the establishment of talent marketplaces','Workforce Innovation and Opportunity Act','MATCH Act of 2026']), 'Workforce measure')
    return target, {'tables/bills.tsv':tsv(bills),'tables/match_titles.tsv':tsv(subjects)}
