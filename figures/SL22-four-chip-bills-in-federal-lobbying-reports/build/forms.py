"""Read every LD-2 print, including later amendments, and one excluded LD-1 example."""
from collections import Counter
from datetime import datetime
from pathlib import Path
import csv
import json
import re
from count import check,read,tsv,mentions
from detail import version_index
from extract_print import parse_print

# Two printed labels differ from the API beyond case and punctuation.
# Always check the actual Senate ID and local client number as well.
NAMES={('401104982','AQUIAGROUPINC','AQUIAGROUPLLC'):'Suffix on print differs from directory',
       ('401106911','KATHERINEOH','MSKATHERINEOH'):'Honorific on print'}
MISSING='b97359ae-cedb-4c1b-8aae-1c04059b2aa8'
REGISTRATION='11156344-0c6e-4ca3-90a0-bb311af8cb68'

def norm(text):
    return re.sub('[^A-Z0-9]','',text.upper())

def local(n):
    return str(n).lstrip('0')

def compare(f,p,r):
    uid=r['filing_uuid']
    check(p['form']==r['form'],'Different filing type '+uid)
    check(p['signed_local']==datetime.fromisoformat(r['posted']).replace(tzinfo=None).isoformat(),'Check filing date '+uid)
    check(local(r['registrant_id'])==local(p['registrant_id']),'Check registrant '+uid)
    check(norm(r['client_field'])==norm(p['client']),'Different client '+uid)
    a,b=norm(r['registrant']),norm(p['registrant'])
    name='' if a==b else NAMES[(r['registrant_id'],a,b)]
    if p['document']=='LD-1':
        check(uid==REGISTRATION and r['status']=='registration' and 'MATCH Act' in p['line12'],'Expected registration')
        return name,'Separate registration on Line 12'
    check(r['quarter']==str(p['year'])+' '+p['quarter'],'Reporting period '+uid)
    check(local(p['local_client_id'])==local(f['client']['client_id']),'Different client number '+uid)
    api=Counter((x['general_issue_code'],' '.join((x['description'] or '').replace('\u200b','').split())) for x in f['lobbying_activities'])
    form=Counter((x['code'],x['text']) for x in p['line16'] if x['code'] or x['text'])
    check(bool(p['no_activity'])==('No Activity' in r['description']),'No-activity field '+uid)
    check(bool(p['termination'])==('Termination' in r['description']),'Termination field '+uid)
    if uid==MISSING:
        check(not api and not p['no_activity'] and sorted(code for (code,txt),n in form.items() if txt and n==1)==['AGR','BAN','ECN','LBR','SCI'],'Printed Cuneo issue fields')
        return name,'Use print. API activity array is empty and Line 11 is unchecked.'
    check(api==form,'Print/API activity discrepancy '+uid)
    return name,'Same issue codes and text'

def reproduce(root):
    numbers={(q['chamber'],q['number']):q['key'] for q in read(root/'tables/bill_numbers.tsv')}
    forms={Path(t['file']).stem:t for t in read(root/'record/sources.tsv') if t['kind']=='form'}
    versions=version_index(root)
    expected={k for k,(r,f) in versions.items() if r['status']!='registration'}|{REGISTRATION}
    check(set(forms)==expected,'Missing or extra form')
    summary=[]
    activities=[]
    idx=set()
    for uid,s in sorted(forms.items()):
        r,f=versions[uid]
        p=parse_print((root/s['file']).read_bytes())
        check(p['sha256']==s['sha256'] and s['url']==r['print_url'],'Wrong original '+uid)
        name,outcome=compare(f,p,r)
        hits=set()
        for i,row in enumerate(p['line16']):
            if not row['text'] and not row['code']:
                continue
            cited=list(mentions(row['text'],numbers))
            bills=sorted(set(bill for bill,k,m in cited))
            hits.update(bills)
            activities.append(dict(filing_uuid=uid,status=r['status'],client_field=p['client'],quarter=r['quarter'],
                                activity_index=i,issue=row['code'],description=row['text'],bills=' '.join(bills),
                                numbers=' '.join(ch+n for bill,(ch,n),m in cited),html_line=row['html_line'],form_path=s['file']))
        check(set(r['bills'].split())==hits,'Chamber and bill conflict on '+uid)
        if hits and r['status']=='current':
            idx.add(uid)
        def flag(k):
            return '' if p[k] is None else int(p[k])
        summary.append(dict(filing_uuid=uid,status=r['status'],document=p['document'],form=p['form'],quarter=r['quarter'],
                            registrant_id=p['registrant_id'],registrant_print=p['registrant'],registrant_api=r['registrant'],name_note=name,
                            client_print=p['client'],client_api=r['client_field'],local_number=p.get('local_client_id',''),
                            signed_local=p['signed_local'],posted=r['posted'],amendment=flag('amendment'),termination=flag('termination'),
                            no_activity=flag('no_activity'),api_activities=r['activities'],populated_line16=p['line16_count'],
                            registration_line12=p.get('line12',''),bills=' '.join(sorted(hits)),review=outcome,
                            form_path=s['file'],url=s['url'],retrieved_utc=s['retrieved_utc'],sha256=s['sha256']))
    check(idx=={z['filing_uuid'] for z in read(root/'tables/matching_reports.tsv')},'Print-only report tally')
    check(sum(r['populated_line16'] for r in summary)==sum(bool(a['description']) for a in activities),'Issue census')
    return {'forms.tsv':tsv(summary),'line16.tsv':tsv(activities)}
