"""Link the dated schedule, the engrossed Senate print and the other bills to the source lines."""
from count import check,read,tsv,digest
from pathlib import Path
from xml.etree import ElementTree as ET
import html,json,re

PRINT='119s6088es.htm'
LINES=[
('version',PRINT,4,4,('Engrossed in Senate (ES)',)),
('name',PRINT,34,54,('Export Controls Modernization Act of 2026','S. 6088')),
('license',PRINT,56,76,('Beginning on the date of the enactment','Under Secretary of Commerce for Industry and Security','headquartered in')),
('notice',PRINT,77,85,('Not fewer than 15 days prior to approving','a copy of the license application and proposed license','covered integrated circuit')),
('conditions',PRINT,86,140,('ultimate consignee or end-user','certification','sufficient supply','national security')),
('denial',PRINT,165,176,('shall deny all licenses','restricted integrated circuit','located in a country of concern')),
('presumption',PRINT,177,190,('Presumption of Denial','outside of a country of concern')),
('access',PRINT,191,217,('license for access','ultimate parent','aggregate')),
('committees',PRINT,218,222,('Committee on Foreign Affairs','Committee on Banking, Housing, and Urban Affairs')),
('country',PRINT,226,231,('Country Group D:5','on the date of the enactment','comprehensive arms embargo')),
('covered',PRINT,232,296,('covered integrated circuit','3A090','data center','central processing units')),
('restricted',PRINT,310,336,('restricted integrated circuit','data center','central processing units')),
('equipment',PRINT,338,341,('MULTILATERAL ALIGNMENT OF CONTROLS ON SEMICONDUCTOR',)),
('security',PRINT,744,746,('CHIP SECURITY',)),
('date',PRINT,2207,2208,('Passed the Senate December 20 (legislative day, December 19), 2026.',)),
('senate_date','senate19.html',235,235,('Sunday, December 20',)),
('senate_vote','senate19.html',749,757,('S. 6088','passed without amendment by Unanimous Consent')),
('house_week','house_week.html',85,90,('Dec. 21, 2026','December 20, 2026')),
('house_heading','house_week.html',97,97,('Items that may be considered under suspension of the rules',)),
('house_item','house_week.html',265,275,('S. 6088','Export Controls Modernization Act','12/20/2026')),
]
def controls(root):
    return [p for p in sorted((root/'pages/congress').glob('*.xml')) if p.relative_to(root).as_posix() not in {t['file'] for t in read(root/'tables/bill_numbers.tsv')}]

def reproduce(root):
    src={Path(s['file']).name:s for s in read(root/'record/sources.tsv') if s['kind']=='congress'}
    out=[]
    cache={}
    for key,base,i,j,snips in LINES:
        ref=src[base]
        path=ref['file']
        if path not in cache:
            cache[path]=(root/path).read_text(encoding='utf8').splitlines()
        block=cache[path][i-1:j]
        passage=' '.join(html.unescape(re.sub('<[^>]+>',' ',' '.join(block))).split())
        for anchor in snips:
            check(anchor in passage,'Passage '+key+' '+anchor)
        out.append(dict(key=key,file=path,first_line=i,last_line=j,locators=' | '.join(snips),url=ref['url'],sha256=ref['sha256']))
    house=cache[src['house_week.html']['file']]
    check(sum('<h3' in r for r in house[96:265])==1 and not any('</table>' in r for r in house[97:265]),'House item outside its heading')
    non=[]
    for p in controls(root):
        s=src[p.name]
        b=ET.parse(p).find('bill')
        label=b.findtext('type')+b.findtext('number')
        check((b.findtext('congress')+label.lower())==p.stem,'Control number')
        titles=[t.findtext('title') for t in b.findall('titles/item') if 'Short Title' in t.findtext('titleType','')]
        non.append(dict(identifier=label,title=b.findtext('title'),introduced=b.findtext('introducedDate'),
                        short_titles=' | '.join(dict.fromkeys(titles)),file=s['file'],url=s['url']))
    keys={q['identifier']:q for q in non}
    check('Bunker Buster' in keys['HR4281']['title'] and 'MARKET' in keys['S4560']['title'],'Wrong-chamber checks')
    check(all('MATCH' in keys[k]['short_titles'] for k in ('HR5781','S1107','HR8183','S5971')),'Other MATCH names')
    essay=json.loads((root/'figure/essay.json').read_bytes())
    page,=read(root/'record/third_party_pages.tsv')
    for k,j in [('author','author'),('title','title'),('date','published'),('address','url'),('read_utc','retrieved_utc'),('html_sha256','sha256'),('pdf_sha256','print_sha256'),('sentence','sentence')]:
        check(essay[k]==page[j],'Essay record '+k)
    check(essay['sentence'].startswith(essay['excerpt']+','),'Essay quotation')
    official={r['proposal'].removesuffix(' Act'):r['number'] for r in read(root/'tables/bill_numbers.tsv') if r['chamber']=='HR'}
    check(essay['house_links']=={k:official[k] for k in ('MATCH','AI OVERWATCH','Chip Security')},'Essay link numbers')
    cited={r['key'] for r in read(root/'tables/bill_numbers.tsv') if r['chamber']=='HR' and r['number'] in essay['house_links'].values()}
    allrows=read(root/'tables/line16.tsv')
    sets=[]
    for x in read(root/'tables/anthropic.tsv'):
        if x['matched']!='1':
            continue
        u=x['filing_uuid']
        rows=[r for r in allrows if r['filing_uuid']==u]
        chamber=sorted(set(n for row in rows for n in row['numbers'].split()))
        related=set(y for row in rows for y in row['bills'].split())
        check(related==set(x['bills'].split()),'Essay crosswalk')
        same=int(cited<=related)
        houses=int(all('HR'+n in chamber for n in essay['house_links'].values()))
        sets.append(dict(filing_uuid=u,period=x['quarter'],posted=x['posted'],registrant=x['registrant'],
                         printed_numbers=' '.join(chamber),proposals=x['bills'],all_three_proposals=same,
                         all_three_house_numbers=houses,print_url=x['print_url']))
    return {'legislative_sources.tsv':tsv(out),'other_bills.tsv':tsv(non),'essay_comparison.tsv':tsv(sets)}
