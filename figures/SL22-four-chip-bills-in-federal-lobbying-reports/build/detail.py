"""Make the full activity, scope, timing and overlap tables. Compare to independent readings."""
from collections import Counter,defaultdict
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit
import csv,hashlib,io,json,re
import xml.etree.ElementTree as ET
from count import read,tsv,check,digest,mentions

def keymap(rows, fields=('filing_uuid',)):
    out={tuple(r[k] for k in fields):r for r in rows}
    check(len(out)==len(rows),'Duplicate key in input')
    return out

def version_index(root):
    mapped={}
    cache={}
    for item in read(root/'tables/versions.tsv'):
        uid=item['filing_uuid']
        path=item['source_page']
        if path not in cache:
            cache[path]=json.loads((root/path).read_bytes())['results']
        f=cache[path][int(item['result_index'])]
        check(f['filing_uuid']==uid and uid not in mapped,'Filing locator')
        mapped[uid]=item,f
    return mapped

def compare_reviews(root, filings, numbers):
    rv=keymap(read(root/'record/reviewed_filings.tsv'))
    ra=keymap(read(root/'record/reviewed_issues.tsv'),('filing_uuid','issue_index'))
    refs=read(root/'record/reviewed_references.tsv')
    check(set(rv)=={(u,) for u in filings},'Reader coverage')
    raw={}
    detail=[]
    located=[]
    for uid,(r,f) in filings.items():
        o=rv[(uid,)]
        fields=[('client_id','client_pk'),('registrant_id','registrant_pk'),('form','filing_type'),
                ('posted','dt_posted'),('activities','activity_rows'),('current_uuid','latest_uuid'),
                ('matched','direct_latest_hit'),('print_url','evidence_url'),('response_sha256','page_sha256')]
        for a,b in fields:
            check(r[a]==o[b],'Independent disagreement on '+a+' '+uid)
        check(r['quarter']==o['filing_year']+' '+o['quarter'],'Quarter '+uid)
        check((r['status']=='current')==bool(int(o['direct_latest_report'])),'Current direct '+uid)
        check((r['status']!='registration')==bool(int(o['quarterly_version'])),'Form '+uid)
        check((r['status'] in ('current','other client'))==bool(int(o['latest_report'])),'Latest '+uid)
        check(bool(r['client'])==bool(int(o['direct_scope'])),'Direct '+uid)
        check(set(r['bills'].split())==set(filter(None,o['bills_by_number'].split('|'))),'Bill set '+uid)
        for j,a in enumerate(f['lobbying_activities']):
            k=uid,str(j)
            txt=a['description'] or ''
            raw[k]=txt
            q=ra[k]
            check(q['description_sha256']==digest(txt.encode()) and q['issue_code']==a['general_issue_code'],'Description '+uid)
            matches=list(mentions(txt,numbers))
            hits={b for b,k2,m in matches}
            check(hits==set(filter(None,q['bills_by_number'].split('|'))),'Issue bill set '+uid)
            for bill,pair,m in matches:
                located.append((uid,str(j),m.start(),m.end(),m[0],bill))
            detail.append(dict(filing_uuid=uid,status=r['status'],client_field=r['client_field'],quarter=r['quarter'],
                               activity_index=j,issue=a['general_issue_code'],bills=' '.join(sorted(hits)),
                               description=txt,source_page=r['source_page'],result_index=r['result_index']))
    check(set(ra)==set(raw),'Missing activity')
    reviewed=[]
    for t in refs:
        k=t['filing_uuid'],t['issue_index']
        i,j=int(t['start']),int(t['stop'])
        span=raw[k][i:j]
        check(t['exact_span']==span and ra[k]['issue_code']==t['issue_code'],'Reviewed span')
        if t['decision']=='accepted':
            reviewed.append((*k,i,j,span,t['target']))
        else:
            check(t['decision']=='excluded' and not t['target'] and not list(mentions(span,numbers)),'Exclusion '+span)
    check(Counter(located)==Counter(reviewed),'Different bill reference or offset')
    return detail

def measures(rows, proposals):
    return dict(reports=len(rows),any_bill=sum(bool(r['bills']) for r in rows),
                multiple=sum(int(r['distinct_bills'])>1 for r in rows),
                **{k:sum(k in r['bills'].split() for r in rows) for k in proposals})

def reproduce(root):
    data=version_index(root)
    proposals=read(root/'record/search.tsv')
    order=[q['key'] for q in proposals]
    nums={(ch,x[field]):x['key'] for x in proposals for ch,field in [('HR','house'),('S','senate')]}
    history=compare_reviews(root,data,nums)
    selected=[r for r,f in data.values() if r['status']=='current']
    base=[r for r,f in data.values() if r['status'] in ('current','other client')]
    def issues(uid):
        return [(x['general_issue_code'],x['description']) for x in data[uid][1]['lobbying_activities']]
    amendments=[]
    for uid,(r,f) in data.items():
        if r['status']!='superseded':
            continue
        newer=r['current_uuid']
        final=data[newer][0]
        check('Amendment' in final['description'] and final['status'] in ('current','other client'),'LD-2 sequence')
        amendments.append(dict(client=r['client_field'],registrant=r['registrant'],quarter=r['quarter'],
                               original_uuid=uid,amendment_uuid=newer,posted=r['posted'],amended=final['posted'],
                               issues_before=len(issues(uid)),issues_after=len(issues(newer)),
                               issue_text_or_code_changed=int(Counter(issues(uid))!=Counter(issues(newer))),
                               original_bills=r['bills'],amended_bills=final['bills'],bill_set_changed=int(r['bills']!=final['bills'])))
    def screen(label,rows):
        return dict(group=label,**measures(rows,order),
                    terminations=sum('Termination' in v['description'] for v in rows),
                    marked_no_activity=sum('No Activity' in v['description'] for v in rows))
    scope=[screen('Selected client labels',selected)]
    for label,extra in [('Include Aquia via Tower 19',{'54583'}),('Include Nevada former-name client',{'59691'}),
                        ('Include both related labels',{'54583','59691'})]:
        scope.append(screen(label,[r for r in base if r['client'] or r['client_id'] in extra]))
    scope.append(screen('All names returned',base))
    per_year=[]
    for year in sorted({v['quarter'][:4] for v in selected}):
        yr=[v for v in selected if v['quarter'][:4]==year]
        for label,rows in [('Selection',yr),('Anthropic',[x for x in yr if x['client']=='Anthropic']),
                            ('Selected policy groups',[x for x in yr if x['client']!='Anthropic'])]:
            per_year.append(dict(year=year,**screen(label,rows)))
    overlaps=[]
    for bills in sorted({r['bills'] for r in selected},key=lambda x:(len(x.split()),x)):
        subset=[r for r in selected if r['bills']==bills]
        company=sum(v['client']=='Anthropic' for v in subset)
        overlaps.append(dict(proposals=bills or '(none)',distinct_bills=len(bills.split()),reports=len(subset),
                             anthropic=company,other_selected=len(subset)-company,
                             report_ids=' '.join(sorted(v['filing_uuid'] for v in subset))))
    check(sum(r['reports'] for r in overlaps)==len(selected),'Denominator')
    check(sum(r['reports'] for r in overlaps if r['distinct_bills'])==scope[0]['any_bill'],'Distinct count')
    check(sum(r['reports']*r['distinct_bills'] for r in overlaps)==sum(scope[0][k] for k in order),'Overlaps')
    early=[]
    for t in read(root/'tables/references.tsv'):
        if t['quarter_ended_before_introduction']=='1' and t['status']=='current':
            uid=t['filing_uuid']
            r=data[uid][0]
            early.append(dict(filing_uuid=uid,client=r['client'],quarter=r['quarter'],
                              bill=t['printed'],introduced=t['introduced'],posted=r['posted'],
                              other_proposals=' '.join(k for k in r['bills'].split() if k!=t['bill']),
                              print_url=r['print_url']))
            check(r['posted'][:10]>=t['introduced'],'Unexpected filing before introduction')
    anth=[]
    for r in selected:
        if r['client']=='Anthropic':
            anth.append({k:r[k] for k in ['filing_uuid','quarter','registrant','form','posted','bills','matched','print_url']})
    return {k+'.tsv':tsv(v) for k,v in [('all_api_issues',history),('amendments',amendments),
        ('sensitivity',scope),('years',per_year),('overlap',overlaps),('timing',early),('anthropic',anth)]}
