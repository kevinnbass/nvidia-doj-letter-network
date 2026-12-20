"""Recount the comparison from the chosen client names and the saved filings."""
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
import json
import html
import re

CLIENTS = ['OPENAI','GOOGLE','META PLATFORMS','MICROSOFT']
GROUPS = ['OpenAI','Google','Meta','Microsoft']
EXTRA = 'CORNERSTONE GOVERNMENT AFFAIRS OBO GOOGLE CLIENT SERVICES LLC'
NEAR = 'H.R. 9941, Collaboration on Adversarial and AI Security Act'
TITLE = 'Collaboration on Adversarial Threats and Security Risks Act'
UID = 'd0b9f104-2212-4fcc-8304-5c978c366768'
FIELDS = ['S5105','full_title','title_prefix','HR9914','HR9941','planted_S9999']
CONTROL = 'control_2026_HR8800_or_S4784'
STRICT = 'control_2026_with_periods'

def printed_group(client):
    c=client.upper()
    if c==EXTRA:
        return 'Google additional OBO'
    for prefix,g in zip(CLIENTS,GROUPS):
        if c.startswith(prefix):
            return g

def validate_mirror(groups, members, scope):
    assert len(members)==len({x['filing_uuid'] for x in members})
    for row in members:
        assert printed_group(row['printed_client'])==row['group']
        assert not row['type'].startswith('R')
    assert [r['group'] for r in groups]==GROUPS
    assert [r['group'] for r in scope]==['Google additional OBO','Google expanded']
    for item in groups+scope:
        group = item['group']
        names = {group} if group!='Google expanded' else {'Google','Google additional OBO'}
        subset = [x for x in members if x['group'] in names]
        assert len(subset)==int(item['filings_excluding_registrations'])
        assert ', '.join(sorted({x['year'] for x in subset}))==item['years']
        for field in FIELDS+[CONTROL,STRICT]:
            assert sum(int(x[field]) for x in subset)==int(item[field]),(group,field)
        assert all(item[field]=='0' for field in ['S5105','full_title','HR9914','planted_S9999'])
        matched = [x for x in subset if int(x['title_prefix']) or int(x['HR9941'])]
        assert len(matched)==int(group in ('Google','Google expanded'))
        if matched:
            z=matched[0]
            assert z['filing_uuid']==item['near_match_filing_uuid']=='08837d92-519d-4607-b01a-9186702f755c'
            assert z['printed_client']==item['near_match_printed_client']=='GOOGLE CLIENT SERVICES LLC'
            assert z['near_match_issue_code']==item['near_match_issue_code']=='HOM'
            assert z['near_match_as_printed']==item['near_match_as_printed']==NEAR
    assert {x['filing_uuid'] for x in members if int(x[CONTROL])>int(x[STRICT])}=={
        'da72a2f0-8c0f-4c57-9fe2-143d960ee000','0fc07fd8-b0d6-4af4-bd6a-da6e42de104e'}
    assert all(x['group']=='Microsoft' for x in members if int(x[CONTROL]))

def classify(activities):
    # Preserve the issue boundaries. A title cannot be assembled across activities.
    flags=[]
    for a in activities:
        raw=a['description'] or ''
        plain=' '.join(raw.casefold().split())
        numbers=set()
        for chamber,n in re.findall(r'(?i)\b(h\s*\.?\s*r|s)\s*\.?\s*([0-9]+)\b',raw):
            numbers.add(('HR' if chamber[0].lower()=='h' else 'S')+n)
        flags.append(('S5105' in numbers, TITLE.casefold() in plain,'collaboration on adversarial' in plain,
            'HR9914' in numbers,'HR9941' in numbers,'S9999' in numbers,
            bool(numbers.intersection({'S4784','HR8800'})),bool(re.search(r'(?i)\b(H\.R\.\s*8800|S\.\s*4784)\b',raw))))
    return flags

def source_check(tsv, outside, every, members, printed, items):
    base=Path(outside)/'senate_lda'
    api=base/'api'
    files=tsv('record/disclosure_api_pages.tsv')
    assert len({x['file'] for x in files})==len(files)
    assert {x['file'] for x in files}=={p.name for p in api.glob('*.json')}
    copies, seen, main, compare = defaultdict(list), {}, {}, {}
    for source in files:
        name=source['file']
        body=(api/name).read_bytes()
        assert sha256(body).hexdigest()==source['sha256']
        data=json.loads(body)['results']
        assert len(data)==int(source['results_before_selection'])
        for r in data:
            uid=r['filing_uuid']
            client=r['client']['name']
            if uid in seen:
                assert r==seen[uid],uid
            seen[uid]=r
            copies[uid].append(name)
            if name.startswith('anthropic_'):
                assert 'ANTHROPIC' in client.upper()
                main[uid]=r
            if name.startswith('rival_') and not r['filing_type'].startswith('R') and printed_group(client):
                compare[uid]=r
    repeats=tsv('record/repeated_filing_origins.tsv')
    assert {x['filing_uuid'] for x in repeats}=={u for u in main.keys()|compare.keys() if len(copies[u])>1}
    for row in repeats:
        assert sorted(copies[row['filing_uuid']])==sorted(row['all_pages_after_field_equality_check'].split(', '))
    for actual, rows, own in ((main,every,True),(compare,members,False)):
        assert set(actual)=={x['filing_uuid'] for x in rows} and len(actual)==len(rows)
        for row in rows:
            uid=row['filing_uuid']
            r=actual[uid]
            assert row['api_page'] in copies[uid] and row['type']==r['filing_type']
            assert row['registrant']==r['registrant']['name']
            assert row['client' if own else 'printed_client']==r['client']['name']
            assert row['year']==str(r['filing_year']) and row['print_address']==(r['filing_document_url'] or '')
            act=r['lobbying_activities'] or []
            flags=classify(act)
            answer=[int(any(x[i] for x in flags)) for i in range(8)]
            for j,field in enumerate(FIELDS):
                assert int(row[field])==answer[j],(uid,field)
            if own:
                assert row['posted_date']==(r['dt_posted'] or '')[:10]
                assert int(row['issue_lines_naming_s5105'])==sum(x[0] for x in flags)
                assert int(row['issue_lines_naming_planted_S9999'])==sum(x[5] for x in flags)
                assert int(row['control_HR8800_or_S4784'])==answer[6]
            else:
                assert row['posted']==(r['dt_posted'] or '')
                expected=answer[6:] if r['filing_year']==2026 else [0,0]
                assert [int(row[CONTROL]),int(row[STRICT])]==expected,(uid,answer)
                if row['near_match_as_printed']:
                    assert any(a['general_issue_code']=='HOM' and NEAR in (a['description'] or '') for a in act)
    p=base/'2026Q3_anthropic_d0b9f104_print.html'
    raw=p.read_text()
    as_lines=[s.strip() for s in html.unescape(re.sub(r'<[^>]*>', '\n',raw)).splitlines() if s.strip()]
    for row in printed:
        code=row['issue_code']
        i=as_lines.index('15. General issue area code '+code)
        j=as_lines.index('16. Specific lobbying issues',i)
        k=next(n for n in range(j+1,len(as_lines)) if as_lines[n].startswith('17.'))
        block=[' '.join(s.split()) for s in as_lines[j+1:k]]
        assert block==[z['item_as_printed'] for z in items if z['issue_code']==code]
        a,=[a for a in main[UID]['lobbying_activities'] if a['general_issue_code']==code]
        assert ' '.join(block)==' '.join(a['description'].split())
        assert a['general_issue_code_display']==row['issue_code_name']
        assert row['api_posted_with_offset']==main[UID]['dt_posted']
        assert row['print_sha256']==sha256(p.read_bytes()).hexdigest()
    return len(files),len(main),len(compare)
