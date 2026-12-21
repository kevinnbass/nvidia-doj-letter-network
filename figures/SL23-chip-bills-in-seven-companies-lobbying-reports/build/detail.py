"""Separate in-house reports and make the effect of denominator choices visible."""
import json, re
from collections import Counter
from datetime import datetime
from html import unescape
from evidence import DIRECT, read, tsv, unpack, require, index, sha
from compare import summarize

EXCEPTION = '61760c0d-5de8-43b5-bc49-a7feb75b0349'
FIELDS = ('any3','all3','house_any3','house_all3','alias','chip','overwatch','match','remote',
          'any4','all4','workforce','termination','amendment','no_activity','included')
HOUSE = re.compile(r'6\. House ID#<div[^>]*>\s*\u200b?(\d*)</div>')
SELF = re.compile(r'<input type="checkbox" disabled( checked)?><i>Self</i>')

def pull(form, page, source):
    uid=form['filing_uuid']
    require(source['filing_uuid']==uid and source['filing_document_url']==form['print_url'], 'API index '+uid)
    houses=HOUSE.findall(page)
    boxes=SELF.findall(page)
    require(len(houses)==len(boxes)==1, 'Printed fields '+uid)
    house=houses[0]
    prefix=source['registrant']['house_registrant_id']
    self_box=int(bool(boxes[0]))
    require(self_box==int(bool(source['client']['client_self_select'])), 'Printed Self '+uid)
    if prefix is None:
        finding='API prefix unavailable'
    elif len(house)>4 and int(house[:-4])==prefix:
        finding='same prefix'
    else:
        require((uid,house,prefix,form['registrant_id'],form['local_client_id'],form['termination_date'])==
                (EXCEPTION,'364460016',39431,'84217','202','2025-01-31'), 'House prefix '+uid)
        finding='different prefix'
    return self_box, house, prefix, finding

def forms_check(root, tables, forms):
    records=index(unpack(tables['tables/classifications.tsv']),'filing_uuid')
    require(len(records)==len(forms)==752, 'All printed versions')
    pages={}
    checks=[]
    for f in forms:
        uid=f['filing_uuid']
        r=records[uid]
        for key in FIELDS:r[key]=int(r[key])
        path=f['source_page']
        if path not in pages:
            pages[path]=json.loads((root/path).read_bytes())['results']
        d=pages[path][int(f['result_index'])]
        page=(root/f['print_path']).read_text(encoding='utf-8')
        self_box,house,prefix,finding=pull(f,page,d)
        r.update(self_box=self_box,prefix_check=finding)
        checks.append(dict(filing_uuid=uid,company=r['company'],status=r['status'],included=r['included'],
                           period=r['period'],registrant=f['print_registrant'],client=f['print_client'],
                           self_line_7=self_box,senate=f['registrant_id']+'-'+f['local_client_id'],
                           house_line_6=house,api_house_registrant_id=prefix,prefix_check=finding,
                           print_path=f['print_path'],api=path,result_index=f['result_index']))
    counts=Counter(r['prefix_check'] for r in checks)
    require(counts=={'same prefix':439,'API prefix unavailable':312,'different prefix':1}, 'House prefix counts')
    selected=[r for r in records.values() if r['included']]
    groups=[('self_marked',[r for r in selected if r['self_box']]),
            ('other_registrant',[r for r in selected if not r['self_box']]),
            ('without_house_difference',[r for r in selected if r['prefix_check']!='different prefix']),
            ('without_termination_or_inactive',[r for r in selected if not (r['termination'] or r['no_activity'])])]
    cuts=[dict(scope=scope,**summarize(group,c,p)) for scope,group in groups
            for c in (*DIRECT,'Total') for p in ('all','2025','2026')]
    ref={(r['scope'],r['company']):r for r in cuts if r['period']=='all'}
    require(all(ref['self_marked',c]['reports']==7 for c in DIRECT),'Self totals by client')
    for key,expected in [(('self_marked','Anthropic'),(7,3,2)),(('self_marked','Google'),(7,6,0)),
                         (('self_marked','Amazon'),(7,1,1)),(('self_marked','Total'),(49,10,3)),
                         (('without_house_difference','Amazon'),(175,1,1)),
                         (('without_termination_or_inactive','Total'),(680,23,6))]:
        require(tuple(ref[key][k] for k in ('reports','any3','all3'))==expected, 'Sensitivity '+str(key))
    return {'tables/filers.tsv':tsv(checks),'tables/other_denominators.tsv':tsv(cuts)}

def join_versions(root, tables):
    versions=index(unpack(tables['tables/versions.tsv']),'filing_uuid')
    selections=index(read(root/'record/selection.tsv'),'client_id')
    prints=index(unpack(tables['tables/classifications.tsv']),'filing_uuid')
    seen=set()
    got=set()
    for uid,v in versions.items():
        sel=selections[v['client_id']]
        seen.add(v['client_id'])
        category={'variant':'direct','direct':'direct','intermediary':'indirect','other':'unrelated'}[sel['basis']]
        for k in ('client_id','local_client_id','registrant_id','company'):
            require(sel[k]==v[k],k+' differs '+uid)
        require(category==v['category'] and sel['client_label']==v['client_as_listed'] and
                sel['registrant']==v['registrant_as_listed'], 'Search category '+uid)
        if v['form']=='LD-2' and v['in_period']=='1':
            p=prints[uid]
            got.add(uid)
            for k in ('client_id','local_client_id','registrant_id','current_uuid','status','company'):
                require(p[k]==v[k],k+' print '+uid)
            require(p['period']==v['filing_year']+' Q'+v['quarter'] and p['type']==v['filing_type']
                   and p['included']==v['count_direct'] and p['posted']==v['dt_posted'], 'Period or count '+uid)
        else: require(uid not in prints, 'Registration or out-of-window LD-2 '+uid)
    require(seen==set(selections) and got==set(prints), 'Coverage by name and ID')

def context(root, tables):
    source=index(read(root/'record/context.tsv'),'filing_uuid')
    versions=index(unpack(tables['tables/versions.tsv']),'filing_uuid')
    found=index(read(root/'record/earlier_registrations.tsv'),'filing_uuid')
    selected=index(read(root/'record/selection.tsv'),'client_id')
    require(set(source)-set(versions)==set(found) and len(found)==9,'Older registration IDs')
    rows=[]
    for uid,r in source.items():
        path='pages/context/'+uid+'.html'
        raw=(root/path).read_bytes()
        text=' '.join(unescape(re.sub(r'<[^>]+>',' ',raw.decode('utf-8'))).replace('\u200b','').split())
        reg=selected[r['client_id']]
        require(r['url']=='https://lda.gov/filings/public/filing/'+uid+'/print/' and
                r['label']==reg['client_label'], 'Context URL or directory label '+uid)
        earlier=uid in found
        if earlier:
            v=found[uid]
            require((v['cid'],v['rid'],v['label'],v['filing_type'])==
                     (r['client_id'],reg['registrant_id'],r['label'],r['form']) and
                     r['form']=='RR' and int(v['filing_year'])<2025,'Earlier LD-1 '+uid)
        else:
            v=versions[uid]
            require(v['client_id']==r['client_id'] and v['filing_type']==r['form']
                    and v['client_as_listed']==r['label'] and (r['form']=='RR' or v['in_period']=='0'),
                    'Registration or Q4 control '+uid)
        times=re.findall(r'\d+/\d+/\d{4} \d+:\d+:\d+ [AP]M',text)
        require(len(times)==1 and datetime.strptime(times[0],'%m/%d/%Y %I:%M:%S %p')==
                datetime.fromisoformat(v['dt_posted']).replace(tzinfo=None), 'Printed time '+uid)
        effective=''
        if r['form']=='RR':
            start,end='7. Client name','10. Name of each individual'
            dt=re.search(r'1\. Effective Date of Registration (\d+/\d+/\d+) ',text).group(1)
            effective=datetime.strptime(dt,'%m/%d/%y' if len(dt.split('/')[-1])==2 else '%m/%d/%Y').date().isoformat()
            require('Senate Identification '+reg['registrant_id']+' ' in text,'Registrant '+uid)
            if earlier:require(effective==v['start'],'Effective date '+uid)
        else:
            start,end='1. Registrant Name','15. General issue'
        section=text[text.index(start):text.index(end)].strip()
        require(section and (r['form']!='RR' or '9. General description' in section), 'Section '+uid)
        rows.append(dict(**r,file=path,sha256=sha(raw),effective=effective,posted=v['dt_posted'],
                         before_period=int(earlier),section=section))
    return {'tables/identity_context.tsv':tsv(rows)}
