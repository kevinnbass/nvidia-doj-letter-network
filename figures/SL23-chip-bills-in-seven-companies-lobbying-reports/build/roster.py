"""Reproduce the dated name comparison without treating a logo as a vote."""
from collections import Counter
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path
from evidence import index, require, sha, tsv, read

DATES = ('2026-04-23','2026-05-05','2026-10-02')
SITE = 'https://www.itic.org/about/membership/iti-members'
ARCHIVE = 'https://web.archive.org/web/'


class Roster(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.link = None
        self.rows = []
        self.logos = 0

    def handle_starttag(self, tag, pairs):
        attrs = dict(pairs)
        if tag == 'a':
            require(self.link is None, 'Two overlapping links')
            self.link = (attrs,self.getpos()[0])
        if 'member-company__logo' in attrs.get('class','').split():
            self.logos += 1
            require(self.link is not None, 'Member tile outside a link')
            a, line = self.link
            require(a.get('title') and a['title'].strip() == a['title'] and 'href' in a,
                    'Missing or padded printed name')
            self.rows.append(dict(ordinal=len(self.rows)+1,name=a['title'],href=a['href'],html_line=line))

    def handle_endtag(self, tag):
        if tag == 'a':
            self.link = None


def extract(raw, date):
    p = Roster()
    p.feed(raw.decode('utf-8'))
    p.close()
    require(p.logos == len(p.rows) and len(p.rows)>0, 'Logo count')
    require(len(set(r['name'] for r in p.rows))==p.logos, 'Repeated company name')
    return [dict(date=date,**r) for r in p.rows]


def sources(root):
    rows=read(root/'record/iti_pages.tsv')
    require(tuple(r['date'] for r in rows)==DATES, 'Three dated rosters required')
    for r in rows:
        stamp=datetime.fromisoformat(r['capture_utc'].replace('Z','+00:00'))
        require(stamp.date().isoformat()==r['date'] and stamp.utcoffset().total_seconds()==0, 'Capture time')
        require(r['url']==ARCHIVE+stamp.strftime('%Y%m%d%H%M%S')+'id_/'+SITE, 'Capture address')
        require(len(bytes.fromhex(r['sha256']))==32 and r['url']!=r['origin']==SITE, 'Page evidence')
        require(r['selector']=='a[title]:has(.member-company__logo)', 'Tile selector')
    return rows


def compare_originals(root, directory):
    """Optional. Supply the three unmodified pages named YYYY-MM-DD.html."""
    rows=[]
    for r in sources(root):
        raw=(Path(directory)/(r['date']+'.html')).read_bytes()
        require(sha(raw)==r['sha256'], 'Dated page differs '+r['date'])
        rows.extend(extract(raw,r['date']))
    require(tsv(rows)==(root/'record/iti_tiles.tsv').read_bytes(), 'Tile rows differ from dated pages')


def reproduce(root):
    pages=sources(root)
    rows=read(root/'record/iti_tiles.tsv')
    require(set(r['date'] for r in rows)==set(DATES), 'Unexpected roster date')
    maps={}
    for p in pages:
        part=[r for r in rows if r['date']==p['date']]
        require([int(r['ordinal']) for r in part]==list(range(1,len(part)+1)), 'Tile order')
        require(len(part)==int(p['tiles']) and all(r['name'] and r['name']==r['name'].strip() for r in part),
                'Tile coverage')
        require(all(int(a['html_line'])<int(b['html_line']) for a,b in zip(part,part[1:])), 'Source order')
        maps[p['date']]=index(part,'name')
    a,b,c=[set(maps[d]) for d in DATES]
    names=[]
    for n in sorted(a|b|c,key=str.casefold):
        state='both' if n in b&c else 'May only' if n in b else 'October only' if n in c else 'April only'
        names.append(dict(name=n,april_23=int(n in a),may_5=int(n in b),october_2=int(n in c),may_to_october=state,
                          **{k+'_tile':maps[d].get(n,{}).get('ordinal','') for d,k in zip(DATES,('april','may','october'))}))
    counts=Counter(r['may_to_october'] for r in names)
    require(a==b and len(b)==80 and len(c)==81 and b-c=={'Anthropic'} and c-b=={'IonQ','Reflection AI'},
            'Membership comparison changed')
    require(counts==Counter({'both':79,'May only':1,'October only':2}), 'Counted units')
    results=[]
    for d1,d2 in [(DATES[0],DATES[1]),(DATES[1],DATES[2])]:
        old,new=set(maps[d1]),set(maps[d2])
        results.append(dict(start=d1,end=d2,earlier_names=len(old),later_names=len(new),in_both=len(old&new),
                            missing_count=len(old-new),missing=' | '.join(sorted(old-new)),added_count=len(new-old),
                            added=' | '.join(sorted(new-old))))
    return {'tables/iti_names.tsv':tsv(names),'tables/iti_changes.tsv':tsv(results)}
