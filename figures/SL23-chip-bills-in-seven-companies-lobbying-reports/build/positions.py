"""Keep the direct statements, attributed accounts, dated lists and issue counts apart."""
from collections import defaultdict
from datetime import datetime, date
from urllib.parse import urlsplit
import re
from evidence import DIRECT, read, unpack, sha, require, index, tsv
import ld2_forms

DATES = ('2026-05-05','2026-10-02')
ROW_GROUPS = {'A':26,'P':21,'D':9,'R':4,'E':4}
QUARTERS = ('2025 Q2','2025 Q3','2025 Q4','2026 Q1','2026 Q2','2026 Q3')


def sources(root, government):
    evidence=read(root/'record/statements.tsv')
    nodes=index(evidence,'key')
    required={prefix+str(n).zfill(2) for prefix,size in ROW_GROUPS.items() for n in range(1,size+1)}
    require(set(nodes)==required, 'Statement rows differ')
    unique=defaultdict(list)
    for item in evidence:
        addr=urlsplit(item['url'])
        tag=item['key']
        require(addr.scheme=='https' and addr.hostname, 'Source address '+tag)
        require(item['locator'] and item['limit'] and item['party'] and item['finding'] and item['title'],
                'Incomplete qualification '+tag)
        require(item['kind'] in {'direct','reported','context','membership','association','listing','question'},
                'Source type '+tag)
        received=datetime.fromisoformat(item['retrieved_utc'].replace('Z','+00:00'))
        require(received.utcoffset().total_seconds()==0 and date.fromisoformat(item['date'])<=received.date(),
                'Source time '+tag)
        require(len(bytes.fromhex(item['sha256']))==32, 'Source digest '+tag)
        if addr.hostname.endswith('.gov'):
            src=government[item['copy']]
            require(all(item[k]==src[k] for k in ['sha256','url','retrieved_utc']), 'Saved federal record '+tag)
        else:
            require(not item['copy'], 'Unexpected source copy '+tag)
        unique[item['sha256']].append(item)
    out=[]
    for h,items in unique.items():
        r=items[0]
        require(len({x['url'] for x in items})==1, 'Inconsistent URL '+r['key'])
        out.append(dict(url=r['url'],publisher=r['publisher'],title=r['title'],retrieved_utc=r['retrieved_utc'],
                        sha256=h,official_copy=r['copy'],references=' '.join(i['key'] for i in items)))
    pages=read(root/'record/iti_pages.tsv')
    for a,b in zip(pages,('A14','A15','A16'),strict=True):
        require(all(a[k]==nodes[b][k] for k in ('date','url','sha256')), 'Dated member page '+b)
    for a,b in zip(read(root/'record/third_party_pages.tsv'),('E01','E03','E04','A01','A11'),strict=True):
        require(all(a[k]==nodes[b][k] for k in ('url','sha256','retrieved_utc'))
                and (nodes[b]['excerpt'] in a['sentence'] if b!='A11' else
                     a['sentence'].startswith('the broad consensus position of the ITI membership')), 'Card source '+b)
    for keys,kind in [
        (('A01','A02','A03','A04','A05','A06','A07'),'association'),
        (('P01','P02','P03','A11','A12','P08','P09','P15','P21'),'reported'),
        (('E01','E02','E03','D01','P11'),'direct'),
        (('P10','P12'),'question'),
        (('A15','A16','A20','A23'),'membership')]:
        require(all(nodes[k]['kind']==kind for k in keys), 'Attribution '+kind)
    require(nodes['P10']['sha256']==nodes['P11']['sha256']==nodes['P12']['sha256'] and
            '84' in nodes['P10']['locator'] and '85' in nodes['P11']['locator'], 'Hearing sequence')
    require(nodes['D01']['url']=='https://x.com/Fredhum/status/2002181177939988824'
            and nodes['D01']['date']=='2025-12-20', 'Post identity')
    data=(root/nodes['R04']['copy']).read_bytes()
    form=ld2_forms.parse_print(data)
    require(form['year']==2025 and form['quarter']=='Q4' and form['registrant']=='Microsoft Corporation' and
            re.search(r'>Fred </div>.*?\n.*?>Humphries</div>',data.decode()), 'Quarterly role check')
    return nodes,tsv(out)


def arm_examples(root, government):
    arm=read(root/'record/arm_context.tsv')
    require(tuple(x['period'] for x in arm)==QUARTERS, 'Separate Arm examples')
    result=[]
    for a in arm:
        u=a['filing_uuid']
        info=government[a['file']]
        require(info['kind']=='context_arm' and info['url']=='https://lda.gov/filings/public/filing/'+u+'/print/',
                'Context locator')
        f=ld2_forms.parse_print((root/a['file']).read_bytes())
        require(f['registrant']==f['client']==a['printed_label']=='ARM INC.' and
                str(f['registrant_id'])=='401105646' and str(f['local_client_id'])=='12', 'Arm client')
        require(a['period']==str(f['year'])+' '+f['quarter'] and a['api_label']=='ARM INC', 'Arm period')
        raw=f['line16'][int(a['print_index'])]
        require(raw['code']==a['issue'] and str(raw['html_line'])==a['locator'] and
                raw['text']==a['words'] and 'Chip Security Act' in raw['text'], 'Arm printed issue')
        named='remove technical mandates' in raw['text']
        require(named==(a['period'] in {'2025 Q3','2025 Q4'}), 'Technical mandate language')
        result.append(dict(period=a['period'],printed_client=f['client'],filing_uuid=u,issue=raw['code'],
                           removal_words=int(named),text=raw['text'],source=a['file'],html_line=a['locator'],
                           url=info['url']))
    return tsv(result)


def decisions(root, evidence, totals, tiles):
    """Separate the records for each company. A blank association field makes no finding."""
    roster=index(unpack(tiles),'name')
    reports=index([r for r in unpack(totals) if r['period']=='all' and r['company']!='Total'],'company')
    scope=index(read(root/'record/companies.tsv'),'company')
    require(set(reports)==set(DIRECT) and set(DIRECT)<=set(scope), 'Company keys')
    out=[]
    for company,r in scope.items():
        refs=r['source_keys'].split()
        require(all(k in evidence for k in refs), 'Company statement links '+company)
        for field,tag in [('ccia_listing','A20'),('sia_listing','A23')]:
            v=r[field]
            require(not v or (v==tag and v in refs and re.search(r'\b'+re.escape(company)+r'\b',evidence[v]['finding'],flags=re.IGNORECASE)), 'Association listing '+company)
        label=r['iti_label']
        item=roster.get(label,{})
        report=reports.get(company,{})
        out.append(dict(company=company,iti_title_checked=label,
                      may_5_tile=item.get('may_tile',''),oct_2_tile=item.get('october_tile',''),
                      ccia_nov_14=r['ccia_listing'],sia_sept_18=r['sia_listing'],
                      statement=r['what_the_record_says'],read_with=r['boundary'],sources=r['source_keys'],
                      reports=report.get('reports',''),at_least_one=report.get('any3',''),all_three=report.get('all3',''),
                      without_workforce=report.get('without_labor_any3','')))
    by=index(out,'company')
    require(all(by[n]['may_5_tile'] and by[n]['oct_2_tile'] for n in ('Amazon','Google','Microsoft','Meta','OpenAI','Nvidia','AMD','Intel')),
            'Company names on dated rosters')
    require(by['Anthropic']['may_5_tile'] and not by['Anthropic']['oct_2_tile'], 'Anthropic dates')
    require(not by['Scale AI']['may_5_tile'] and not by['Scale AI']['oct_2_tile'], 'Scale AI name')
    require(by['Microsoft']['at_least_one']=='2' and by['Microsoft']['all_three']=='0' and by['Microsoft']['without_workforce']=='0', 'Workforce treatment')
    return tsv(out)


def results(root, government, tables):
    evidence,records=sources(root,government)
    bills=index(unpack(tables['tables/bills.tsv']),'number')
    side=[]
    for ident,amendment,house in [('A04','6105','HR3447'),('A05','6575','HR6875'),('A07','6585','HR8170')]:
        orig=evidence[ident]
        require('S.Amdt. '+amendment in orig['measures'] and bills[house]['title'] in orig['measures']
                and bills[house]['house_link']=='1','Proposal crosswalk '+ident)
        side.append(dict(proposal=bills[house]['title'],letter_date=evidence['A01']['date'],
                         senate_amendment='S.Amdt. '+amendment,associations='Keep out of defense bill',
                         essay_shared=evidence['E04']['date'],essay_house_link='H.R. '+house[2:],
                         amodei='Include in defense bill',reference='A01 A02 '+ident+' E01 E04'))
    return {'tables/positions.tsv':decisions(root,evidence,tables['tables/time_series.tsv'],tables['tables/iti_names.tsv']),
            'tables/statement_sources.tsv':records,'tables/requests.tsv':tsv(side),
            'tables/arm_examples.tsv':arm_examples(root,government)}
