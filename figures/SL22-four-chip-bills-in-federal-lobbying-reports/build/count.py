"""Read the government originals and count bill references in quarterly reports. Offline, Python 3.10+."""
import argparse
import collections
import csv
import hashlib
import io
import json
import re
import xml.etree.ElementTree as ET
from datetime import date, datetime
from pathlib import Path
from urllib.parse import urlsplit, parse_qs

ROOT = Path(__file__).resolve().parents[1]
QUARTERS = ('first_quarter', 'second_quarter', 'third_quarter', 'fourth_quarter')
# Allow the run-together "S. 1705H.R. 3447" spelling. Keep the chamber.
CITE = re.compile(r'(?<![A-Za-z])(?P<chamber>H\.?\s*R\.?|S\.?)\s*(?P<number>\d{1,6})(?!\d)', re.I)
OTHER = re.compile(r'secur\w*[\s-]+chips?|chips?[\s-]+security|overwatch|remote[\s-]+(?:access|security)|\bmatch\b|multilateral alignment|export control[s]? modernization|(?<!\d)(?:1705|3447|2683|3519|4281|8170|4456|6875|8152|4560|8183|1107|5781)(?!\d)', re.I)
GOV = {'www.govinfo.gov', 'www.senate.gov', 'docs.house.gov', 'lda.gov'}
def check(v, why):
    if not v:
        raise ValueError(why)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def read(path):
    with path.open('r', encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f, delimiter='\t'))

def tsv(rows):
    stream = io.StringIO()
    w = csv.DictWriter(stream, fieldnames=list(rows[0]), delimiter='\t', lineterminator='\n')
    w.writeheader()
    w.writerows(rows)
    return stream.getvalue().encode()

def jsonfile(data):
    return (json.dumps(data, ensure_ascii=False, indent=2) + '\n').encode()

def mentions(text, numbers):
    for m in CITE.finditer(text or ''):
        key = ('HR' if m['chamber'].upper().startswith('H') else 'S', m['number'])
        if key in numbers:
            yield numbers[key], key, m

def material(root):
    sources = read(root / 'record/sources.tsv')
    index = {r['file']:r for r in sources}
    check(len(index)==len(sources), 'Repeated source path')
    check(set(index)=={p.relative_to(root).as_posix() for p in (root/'pages').rglob('*') if p.is_file()}, 'Unexpected or missing government file')
    for f,s in index.items():
        check(urlsplit(s['url']).hostname==s['host'] and s['host'] in GOV and s['http']=='200', 'Government origin: '+f)
        bs = (root/f).read_bytes()
        check(digest(bs)==s['sha256'] and len(bs)==int(s['bytes']), 'Source bytes: '+f)
    search = read(root/'record/search.tsv')
    numbers, bills, dates = {}, [], {}
    for r in search:
        for ch,key in [('HR','house'),('S','senate')]:
            tag = ch.lower()+r[key]
            file = 'pages/congress/119'+tag+'.xml'
            x = ET.parse(root/file).find('bill')
            check([x.findtext(v) for v in ('type','number','congress')]==[ch,r[key],'119'], 'Bill identity: '+file)
            titles = [x.findtext('title')]+[q.text or '' for q in x.findall('titles/item/title')]
            check(any(r['bill'] in t.replace('(MATCH)','MATCH') for t in titles), 'Bill title: '+file)
            k = ch,r[key]
            check(k not in numbers, 'Repeated legislative identifier')
            numbers[k]=r['key']
            dates[k]=date.fromisoformat(x.findtext('introducedDate'))
            bills.append(dict(key=r['key'],proposal=r['bill'],chamber=ch,number=r[key],introduced=dates[k].isoformat(),official_title=x.findtext('title'),file=file,url=index[file]['url']))
    check(len(numbers)==8 and {v for v in numbers.values()}=={'chip','overwatch','match','remote'}, 'Search set')
    statuses = {x['value']:x['name'] for x in json.loads((root/'pages/lda/filingtypes.json').read_bytes())}
    clients = {int(v['client_id']):v for v in read(root/'record/client_fields.tsv')}
    checked = set()
    pages, versions = collections.defaultdict(dict), {}
    for name,s in sorted(index.items()):
        if s['kind']!='lda' or name.endswith('filingtypes.json'):
            continue
        parameters = parse_qs(urlsplit(s['url']).query)
        check(set(parameters)=={'page','page_size','filing_year','client_name'}, 'Unexpected issue filter: '+name)
        group,year = parameters['client_name'][0],int(parameters['filing_year'][0])
        page = int(parameters['page'][0])
        data = json.loads((root/name).read_bytes())
        check(page not in pages[group,year], 'Repeated response')
        pages[group,year][page] = (data['count'],len(data['results']),bool(data.get('next')))
        for n,r in enumerate(data['results']):
            uid = r['filing_uuid']
            c,g = r['client'],r['registrant']
            match = clients[c['id']]
            check((c['name'],str(g['id']),g['name'])==(match['client_as_listed'],match['registrant_id'],match['registrant_as_listed']), 'Client or registrant mismatch: '+uid)
            check(statuses[r['filing_type']]==r['filing_type_display'], 'Form label: '+uid)
            check(r['filing_year']==year and (year==2025 or year==2026 and r['filing_period']!='fourth_quarter'), 'Outside work period')
            checked.add(c['id'])
            if uid in versions:
                check(versions[uid][0]==r, 'Different results with a single filing ID: '+uid)
                continue
            versions[uid]=(r,name,n,s,match)
    check(set(clients)==checked,'Missing client')
    check(len(pages)==16 and len(set(g for g,t in pages))==8,'Search coverage')
    for k,batch in pages.items():
        order = sorted(batch)
        check(order==list(range(1,len(order)+1)), 'Page gap')
        check(all(v[0]==sum(t[1] for t in batch.values()) and v[2]==(i<len(order)) for i,v in batch.items()), 'Partial result list: '+str(k))
    return numbers, dates, search, bills, versions

def report_key(r):
    return r['client']['id'],r['registrant']['id'],r['filing_year'],r['filing_period']

def classify(versions):
    prior, states = collections.defaultdict(list), {}
    for uid,(r,source,n,s,client) in versions.items():
        if r['filing_type'] in ('RR','RA'):
            states[uid]=('registration','')
        else:
            check('Quarter' in r['filing_type_display'], 'Unexpected report type: '+uid)
            prior[report_key(r)].append(uid)
    for k,chain in prior.items():
        chain.sort(key=lambda u:datetime.fromisoformat(versions[u][0]['dt_posted']))
        check(len({versions[u][0]['dt_posted'] for u in chain})==len(chain),'Posting tie')
        check('Amendment' not in versions[chain[0]][0]['filing_type_display'] and all('Amendment' in versions[u][0]['filing_type_display'] for u in chain[1:]),'Inspect amendment sequence for '+str(k))
        for u in chain[:-1]:
            states[u]=('superseded',chain[-1])
        states[chain[-1]]=('current' if versions[chain[-1]][-1]['selection'] else 'other client',chain[-1])
    return states

def recount(root=ROOT):
    numbers, dates, search, bills, versions = material(root)
    state=classify(versions)
    records, references, contexts, tracked = [], [], [], []
    by_id = {}
    for uid,(r,name,n,s,client) in sorted(versions.items(), key=lambda x:(x[1][-1]['selection'],x[1][0]['filing_year'],QUARTERS.index(x[1][0]['filing_period']),x[1][0]['registrant']['name'],x[1][0]['dt_posted'])):
        status,latest = state[uid]
        year = r['filing_year']
        q = QUARTERS.index(r['filing_period'])+1
        end = date(year,3*q,(31,30,30,31)[q-1])
        match = set()
        fields = dict(filing_uuid=uid,client=client['selection'],client_field=r['client']['name'],client_id=r['client']['id'],registrant=r['registrant']['name'],registrant_id=r['registrant']['id'],quarter=f'{year} Q{q}',form=r['filing_type'],description=r['filing_type_display'],posted=r['dt_posted'],status=status)
        for j,a in enumerate(r['lobbying_activities']):
            text = a['description'] or ''
            codes = list(mentions(text,numbers))
            # Save one row for each printed reference. Repetitions count only once.
            if OTHER.search(text) or codes:
                contexts.append(dict(filing_uuid=uid,status=status,activity_index=j,issue=a['general_issue_code'],number_match=' '.join(sorted({m[0] for m in codes})),description=text))
            for bill,k,m in codes:
                match.add(bill)
                references.append(dict(filing_uuid=uid,status=status,activity_index=j,issue=a['general_issue_code'],bill=bill,chamber=k[0],number=k[1],printed=m[0],start=m.start(),introduced=dates[k].isoformat(),quarter_ended_before_introduction=int(end<dates[k]),text_near_reference=text[max(m.start()-35,0):m.end()+68]))
        row=dict(**fields,current_uuid=latest,activities=len(r['lobbying_activities']),bills=' '.join(sorted(match)),distinct_bills=len(match),matched=int(bool(match) and status=='current'),print_url=r['filing_document_url'],source_page=name,result_index=n,retrieved_utc=s['retrieved_utc'],response_sha256=s['sha256'])
        tracked.append(row)
        by_id[uid]=match
        if status=='current':
            records.append(row)
    order=[b['key'] for b in search]
    members=sorted({x['client'] for x in records})
    check('Anthropic' in members and len(members)==8,'Client selection')
    sets={}
    for key in order+['total']:
        sets[key]={who:sorted(z['filing_uuid'] for z in records if (z['client']=='Anthropic')==(who=='anthropic') and (z['matched'] if key=='total' else key in by_id[z['filing_uuid']])) for who in ('anthropic','groups')}
    tallies={k:{v:len(l) for v,l in team.items()} for k,team in sets.items()}
    def line(label,subset):
        return dict(group=label,screened=len(subset),matches=sum(r['matched'] for r in subset),**{key:sum(key in by_id[r['filing_uuid']] for r in subset) for key in order})
    byclient=[line(g,[r for r in records if r['client']==g]) for g in members]
    qrows=[line(period,[r for r in records if r['quarter']==period]) for period in sorted(set(r['quarter'] for r in records))]
    summary=[line('Selection',records),line('Anthropic',[r for r in records if r['client']=='Anthropic']),line('Seven selected groups',[r for r in records if r['client']!='Anthropic'])]
    for team in ('anthropic','groups'):
        check(set(sets['total'][team])==set().union(*(sets[b][team] for b in order)),'Bad union')
    check(sum(x['matches'] for x in byclient)==sum(x['matches'] for x in qrows)==summary[0]['matches']==sum(tallies['total'].values()),'Count mismatch')
    check(len({r['filing_uuid'] for r in records})==len(records),'Repeated report')
    check(all(not q['matched'] for q in tracked if q['status']!='current'),'Invalid status')
    styles=json.loads((root/'record/labels.json').read_bytes())
    art=dict(**styles,rows={k:tallies[k] for k in order},total=tallies['total'],report_ids=sets)
    out={'illustration.json':jsonfile(art)}
    for name,rows in [('versions',tracked),('reports',records),('matching_reports',[z for z in records if z['matched']]),('references',references),('activity_text',contexts),('bill_numbers',bills),('clients',byclient),('quarters',qrows),('totals',summary)]:
        out[name+'.tsv']=tsv(rows)
    return out

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,help='Create a new directory for the reproduced tables. By default compare with tables/.')
    args=parser.parse_args()
    content=recount()
    if args.out:
        args.out.mkdir(parents=True,exist_ok=False)
        for f,bs in content.items():
            with (args.out/f).open('xb') as stream:
                stream.write(bs)
    else:
        for f,bs in content.items():
            check((ROOT/'tables'/f).read_bytes()==bs, 'Difference: '+f)
    print(content['totals.tsv'].decode().rstrip())
