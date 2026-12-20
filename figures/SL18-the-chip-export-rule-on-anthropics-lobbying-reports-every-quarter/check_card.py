#!/usr/bin/env python3
"""python3 -I -B check_card.py [SAVED_PAGES].
Check the local public files. The optional folder enables original company and LDA file checks.
"""
from collections import Counter,defaultdict
from datetime import date
from functools import cache
from pathlib import Path
import calendar,csv,hashlib,html,json,re,subprocess,sys
from xml.etree import ElementTree as ET
from PIL import Image
E=Path(__file__).resolve().parent
OUT=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else None
def rows(name):
    with (E/name).open(encoding='utf-8',newline='') as f:
        return list(csv.DictReader((l for l in f if not l.startswith('#')),delimiter='\t',quoting=csv.QUOTE_NONE))
def by(rows,key):
    val={r[key]:r for r in rows}
    assert len(val)==len(rows), ('duplicate',key)
    return val
def require(condition,message):
    if not condition:
        print("FAIL",message)
        raise SystemExit(1)
    print("PASS",message)
@cache
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def norm(s):
    s=re.sub(r'—\s+(?=conditioned)','—',s)
    s=s.translate(str.maketrans({'’':"'",'“':'"','”':'"','–':'-','—':'-'}))
    s=re.sub(r'\s+',' ',s).strip()
    s=re.sub('BIS- (?=2025-0001)','BIS-',s)
    s=re.sub(r'(\w)- (\w)',r'\1\2',s)
    return re.sub(r' (?=[,.;:)])','',s)
@cache
def text(path):
    if path.suffix=='.pdf':
        s=subprocess.run(['pdftotext',str(path),'-'],text=True,capture_output=True,check=True).stdout
    else:
        s=path.read_text(encoding='utf-8',errors='replace')
        s=re.sub('<script.*?</script>|<style.*?</style>',' ',s,flags=re.S)
        s=html.unescape(re.sub('<[^>]+>',' ',s))
    return tuple(norm(page) for page in s.split('\f'))
def locate(path,quotation,page=None):
    q=norm(quotation)
    pages=text(path) if page is None else [text(path)[page-1]]
    return any(q in p or (path.suffix=='.pdf' and q in re.sub(r'(?<=\s)\d{1,2}(?=\s)','',p).replace('  ',' ')) for p in pages)

index=by(rows('pages/INDEX.tsv'),'file')
require(all(digest(E/p)==r['sha256'] for p,r in index.items()),f"{len(index)} source files match pages/INDEX.tsv")
claims=by(rows('claims.tsv'),'id')
expected={f'P{i:02d}' for i in range(1,12)}|{f'T{i:02d}' for i in range(1,12)}|{f'L{i:02d}' for i in range(1,7)}
expected|={'E01','B01','B02','B03','B04','B11','R1','R2a','R2b','R2c','R2d','R2e','R4','Q01','Q02','Q03','Q04','Q05'}
locators={'R1':1,'R1dk':1,'R1id':1,'R1scope':1,'B04':3,'R1ex4':4,'R1open':4,'R1ex11':11,'R1security':11,'R1ex12':12,'R1fdp':12}
require((expected|set(locators))<=claims.keys(),'required source, scope, date and recount rows')
qcount=private=0
for key,r in claims.items():
    doc=r['document']
    if doc=='-':
        assert r['found_by_script']=='ours' and r['claim']
        continue
    if doc.startswith('pages/'):
        assert doc in index,doc
        path=E/doc
    else:
        assert doc.startswith('outside the entry: '),doc
        if OUT is None:
            private+=1
            continue
        path=OUT/doc.split(': ',1)[1]
    q=r['quotation']
    control=q.split()
    control.insert(min(3,len(control)),'not')
    if (digest(path)!=r['sha256'] or not locate(path,q,locators.get(key)) or locate(path,' '.join(control))
            or r['found_by_script']!='yes' or r['planted_control_found']!='no'):
        require(False,'source, page, hash or altered quotation '+key)
    qcount+=1
require(qcount>20,f'{qcount} primary quotations found, with hashes and changed-word controls')
if private:
    print(f'Outside the entry. {private} company quotations require the saved folder for a fresh check.')
if OUT:
    essay=(OUT/'pace2_202611/body.html').read_text(encoding='utf-8')
    paragraph=re.search('I urge Congress to pass the bipartisan (.+?) acts as part of the National Defense Authorization Act',essay)
    links=set(re.findall(r'<a href="([^"]+)"',paragraph[1]))
    require(re.search(r'<time[^>]+>November 2026</time>',essay) and
            links=={'https://www.congress.gov/bill/119th-congress/house-bill/'+n for n in ['3447','6875','8170']},
            'the November 2026 time element and three House links in the actual essay')
    api=rows('record/filing_sources.tsv')
    original={}
    for src in api:
        file=OUT/src['file']
        assert file.stat().st_size==int(src['bytes']) and digest(file)==src['sha256']
        for row in json.loads(file.read_text())['results']:
            key=row['filing_uuid']
            if key in original:
                assert original[key][0]==row
            else:
                original[key]=(row,src)
    def escaped(s):
        return (s or '').replace('\\','\\\\').replace('\t','\\t').replace('\r','\\r').replace('\n','\\n')
    source_rows=[]
    for k,(r,src) in original.items():
        for a in r['lobbying_activities'] or [{}]:
            q=['first_quarter','second_quarter','third_quarter','fourth_quarter'].index(r['filing_period'])+1
            source_rows.append((k,r['registrant']['name'],r['client']['name'],str(r['filing_year']),f'Q{q}',
                                r['filing_type'],r['dt_posted'],a.get('general_issue_code') or '',escaped(a.get('description')),
                                f'https://lda.gov/filings/public/filing/{k}/print/',src['file'],src['sha256']))
    require(Counter(source_rows)==Counter(tuple(r.values()) for r in rows('pages/lda_filings_rows.tsv')),
            f'{len(source_rows)} issue rows equal the {len(original)} original filings from all {len(api)} saved API pages')

fr=rows('pages/lda_filings_rows.tsv')
fil=by(rows('data/input/filings.tsv'),'filing_uuid')
reports={r['filing_uuid'] for r in fr if r['type'] not in ('RR','RA')}
mbr=rows('data/input/measures_by_report.tsv')
groups=by(rows('data/input/bill_groups.tsv'),'bill_group')
pos=by(rows('data/input/positions_as_read.tsv'),'group')
table=by(rows('tables/the_52_bills_rules_executive_orders_and_other_measures_on_its_reports.tsv'),'bill_or_rule')
eleven=by(rows('tables/the_11_positions_found_in_print.tsv'),'group')
m2g={m.strip():name for name,r in groups.items() for m in r['members'].split(';')}
mapped={r['measure'] for r in mbr}
with_measure={r['filing_uuid'] for r in mbr}
nums={m for m in mapped if m.startswith(('H.R.','S.','BIS-','E.O.','P.L.'))}
counts={r['count']:int(r['value']) for r in rows('counts.tsv')}
require(len(reports)==69 and len(with_measure)==40 and with_measure<=reports and len(fil)==80 and
        set(fil)=={r['filing_uuid'] for r in fr} and all(fil[r['filing_uuid']]['type']==r['type'] for r in fr),
        '69 reports and amendments, 40 naming measures, 11 registrations')
require(len(nums)==50 and len(mapped-nums)==18 and set(m2g)==mapped and
        {m2g[m] for m in mapped}==set(table)==set(groups) and len(table)==52 and
        sum(len(r['members'].split(';')) for r in groups.values())==len(mapped) and
        m2g['P.L.115-232']==m2g['Defense Production Act (P.L.115-232 as printed)'],
        '50 numbered and 18 named labels form 52 groups, with the single printed Defense Production Act item joined')
require(len(pos)==11 and set(pos)==set(eleven)=={n for n,r in table.items() if r['position_found_in_print']=='yes'} and
        set(pos)=={n for n,r in groups.items() if r['printed_position_classes']!='no match in the sources read'},
        '11 public matches among 52 groups, leaving 41 with no match in these sources')
require(Counter(p['source_type'] for p in pos.values())=={'CEO essay':3,'sponsor release':1,'company publication':7},
        'seven matches from company pages, three from one CEO essay, one from a sponsor')
keyline={(r['filing_uuid'],r['issue_code']):i for i,r in enumerate(fr,2)}
assert len(keyline)==len(fr)
links=defaultdict(set)
for r in mbr:
    links[m2g[r['measure']]].add(keyline[(r['filing_uuid'],r['issue_code'])])
for name,row in table.items():
    source=[fr[i-2] for i in links[name]]
    qs=sorted({r['year']+' '+r['quarter'] for r in source})
    uuids=sorted({r['filing_uuid'] for r in source})
    assert row['quarters_named']==';'.join(qs) and row['first_quarter']==qs[0],name
    assert row['filing_uuids']==';'.join(uuids) and int(row['quarterly_reports_naming_it'])==len(uuids)
    assert row['issue_lines_in_lda_filings_rows_tsv']==';'.join(str(i) for i in sorted(links[name]))
    assert row['position_scope']==groups[name]['printed_position_classes']
    if name not in pos:
        assert not row['claim_id'] and not row['position_source']
        continue
    r=pos[name]
    assert r['claim_id']==row['claim_id'] and row['position_scope']==r['scope'] and r['card_kind']==row['kind_on_card']
    assert r['source_type']==row['position_source'] and r['saved_copy_sha256']==claims[row['claim_id']]['sha256']
    assert norm(r['position_words'])==norm(claims[row['claim_id']]['quotation'])
    assert all(eleven[name][k]==v for k,v in r.items())
    for k in ('quarters_named','kind_on_card','issue_lines_in_lda_filings_rows_tsv'):
        assert row[k]==eleven[name][k]
require(len(links)==52,'each group links to its exact LDA issue rows, filing IDs, dates and position claim')
for name in ('Chip Security Act','AI OVERWATCH Act','MATCH Act'):
    r=pos[name]
    assert r['date_as_printed']==claims[r['claim_id']]['date_as_printed']=='November 2026'
    assert r['linked_house_bill'].endswith('/house-bill/'+r['numbers'].split(';')[0].split()[-1])
    assert r['senate_companion_for_counting']==r['numbers'].split('; ')[1]
require("amendment" in pos['H.R.1']['scope'] and "ten-year" in pos['H.R.1']['scope'] and
        all(pos[n]['scope'].startswith('Policy position') for n in ['Federal AI Framework (unnumbered)','AI Moratorium (unnumbered)'])
        and 'if the federal government fails to act' in pos['AI Moratorium (unnumbered)']['scope']
        and table['AI Moratorium (unnumbered)']['first_quarter']=='2025 Q4'
        and pos['AI Moratorium (unnumbered)']['date_as_printed']=='Jul 23, 2025',
        'one H.R. 1 amendment and two unnumbered policy topics, including the July condition before the Q4 mention')
bill=ET.parse(E/'pages/govinfo/BILLSTATUS-119s3741.xml').find('bill')
require((bill.findtext('number'),bill.findtext('type'),bill.findtext('congress'),bill.findtext('sponsors/item/lastName'))==('3741','S','119','Cotton') and
        bill.findtext('title')==claims['T03']['quotation'] and any(a.findtext('actionDate')=='2026-11-18' and
        a.findtext('text')==claims['T05']['quotation'] for a in bill.findall('actions/item')),
        'S. 3741, sponsor, title and Nov. 18 Senate committee action from the bill status XML')
def endorsement(day):
    html_page=(E/f'pages/senate/cotton_2026-{day}.html').read_text(encoding='utf-8')
    p=re.findall('<p[^>]*>(The Biosecurity Modernization and Innovation Act is endorsed by [^<]+)</p>',html_page)
    assert len(p)==1
    return html.unescape(p[0])
nov,feb=endorsement('11-18'),endorsement('02-04')
require(nov==claims['P11']['quotation'] and 'and Anthropic,' in nov and
        feb==claims['T06']['quotation'] and 'Anthropic' not in feb and
        pos['S.3741']['source_type']=='sponsor release' and
        claims['P11']['document']=='pages/senate/cotton_2026-11-18.html',
        'sponsor list contains Anthropic in November, with the February list as a negative control')
s3741=[r for r in fr if re.search(r'\bS\.\s*3741\b',r['issue_line_whole'])]
require(len(s3741)==2 and {r['issue_code'] for r in s3741}=={'CPI','SCI'} and
        {r['filing_uuid'] for r in s3741}=={'d0b9f104-2212-4fcc-8304-5c978c366768'} and
        links['S.3741']=={125,126} and table['S.3741']['first_quarter']=='2026 Q3',
        'the two S. 3741 issue lines belong to one Q3 2026 in-house filing')
six={r['bill'].split()[0] for r in rows('data/input/LIABILITY_BILLS.tsv')}
four={name for name,r in table.items() if r['kind_on_card']=='LIABILITY CLAUSE'}
require(four=={'H.R.7757','S.1748','S.3741','S.5105'} and four&set(pos)=={'S.3741'} and
        six==four|{'H.R.9925','S.5061'} and all(table[n]['kind_on_card']=='FRONTIER AI SAFETY AND TRANSPARENCY' for n in six-four),
        'one of four in the liability chart row, one of six across all categories')

rule=rows('tables/the_rule_by_quarter_with_the_words_each_report_prints.tsv')
allq=[f'{y} Q{q}' for y in range(2023,2027) for q in range(1,5) if (y,q)<=(2026,3)]
rule_rows=[r for r in fr if 'BIS-2025-0001' in r['issue_line_whole']]
rule_ids={r['filing_uuid'] for r in rule_rows}
require(len(rule_ids)==8 and {r['registrant'] for r in rule_rows}=={'ANTHROPIC'} and
        {r['type'] for r in rule_rows if (r['year'],r['quarter'])==('2025','Q2')}=={'Q2','2A'} and
        [r['quarter'] for r in rule]==allq[-7:] and all(claims['R4']['quotation'] in r['issue_line_whole'] for r in rule_rows),
        'eight in-house filings in seven consecutive quarters, including the Q2 2025 amendment')
for row in rule:
    year=int(row['quarter'][:4])
    end=int(row['quarter'][-1])*3
    qlines=[(i,r) for i,r in enumerate(fr,2) if r['year']+' '+r['quarter']==row['quarter'] and r['filing_uuid'] in rule_ids and 'BIS-2025-0001' in r['issue_line_whole']]
    assert row['quarter_starts']==date(year,end-2,1).isoformat()
    assert row['quarter_ends']==date(year,end,calendar.monthrange(year,end)[1]).isoformat()
    assert {r['public_page'] for _,r in qlines}==set(row['public_pages'].split(';'))
    assert {r['filing_uuid'][:8]+' '+r['type'] for _,r in qlines}==set(row['reports_naming_it'].split(';'))
    assert {i for i,r in qlines}==set(map(int,row['issue_lines_in_lda_filings_rows_tsv'].split(';')))
    assert all(any(w in r['issue_line_whole'] for _,r in qlines) for w in row['words_as_printed'].split(' | '))
ends=sum(r['quarter_ends']>'2025-05-13' for r in rule)
starts=sum(r['quarter_starts']>'2025-05-13' for r in rule)
require((ends,starts)==(6,5) and (rule[1]['quarter_starts'],rule[1]['quarter_ends'])==('2025-04-01','2025-06-30'),
        'six quarters ended after May 13, five began after it')
categories=Counter(r['kind_on_card'] for r in table.values())
matched=Counter(r['kind_on_card'] for r in eleven.values())
expected_counts=dict(measures_named=len(table),positions_found_in_print=len(pos),named_without_a_position_found=len(table)-len(pos),
    quarterly_reports_and_amendments=len(reports),reports_naming_at_least_one_measure=len(with_measure),reports_naming_no_measure=len(reports-with_measure),
    filings_held=len(fil),registrations=len(fil)-len(reports),measures_before_companions_joined=len(mapped),numbered_labels=len(nums),named_labels=len(mapped-nums),
    positions_company_publications=7,positions_ceo_essay=3,positions_sponsor_release=1,rule_reports_including_amendments=len(rule_ids),
    quarters_in_period=len(allq),rule_quarters_named=len(rule),diffusion_rule_quarters_named=len(rule),rule_quarters_named_in_a_row=len(rule),
    rule_quarters_ending_after_the_announcement=ends,rule_quarters_starting_after_the_announcement=starts,
    liability_clause_bills=len(six),liability_clause_bills_with_a_position=len(six&set(pos)),
    chip_rules_with_a_position=matched['CHIPS'],preemption_with_a_position=matched['PREEMPTION'],
    bills_urged_to_pass=sum(p['verb_on_card']=='urged Congress to pass' for p in pos.values()),moratorium_oppositions=2,
    days_page_to_announcement=(date(2025,5,13)-date(2025,4,30)).days,
    days_announcement_to_compliance_date=(date(2025,5,15)-date(2025,5,13)).days,
    days_publication_to_compliance_date=(date(2025,5,15)-date(2025,1,15)).days)
for k in categories:
    id='kind_'+k.lower().replace(' ','_')
    expected_counts[id]=categories[k]
    expected_counts[id+'_with_position']=matched[k]
for key,kind in [('most_quarters_any_chip_bill','CHIPS'),('most_quarters_any_other_measure',None)]:
    expected_counts[key]=max(len(r['quarters_named'].split(';')) for r in table.values() if
                             r['bill_or_rule']!='BIS-2025-0001' and (kind is None or r['kind_on_card']==kind))
require(counts==expected_counts and (counts|{'measures_named':53})!=expected_counts,
        f'all {len(counts)} counts agree with the source tables, changed denominator fails')

layout=rows('layout.tsv')
files=sorted(E.glob('card_*.png'))
require(len(files)==4 and set(f.name for f in files)=={r['card'] for r in layout},'four cards, all in layout.tsv')
sources=by(rows('record/card_text.tsv'),'id')
require(all(claims[k]['quotation']==r['text'] and claims[k]['claim']==r['source'] for k,r in sources.items()),
        'every reading-order entry in the claim ledger')
marks=by(rows('record/card_marks.tsv'),'bill_or_rule')
require(set(marks)==set(table) and {n for n,r in marks.items() if r['shape']=='ring'}==set(pos),
        'all 52 chart marks, exactly the 11 matched measures ringed')
for number,filename in enumerate(files,1):
    items=[r for r in layout if r['card']==filename.name]
    with Image.open(filename) as im:
        assert im.width==3000 and im.height<=1.25*im.width
        assert min(int(r['size']) for r in items if r['kind']=='text')>=72
        boxes=[]
        for r in items:
            x,y,size=[int(r[k]) for k in ('x','y','size')]
            if r['kind']=='ink':
                box=(x,y,x+size,y+int(r['what']))
            elif r['kind']=='crop':
                h=int(r['what'].split('|h=')[1])
                cropname=r['what'].split('|')[0]
                meta=json.loads((E/'crops'/(cropname+'.json')).read_text())
                assert digest(E/meta['document_in_pages'])==meta['document_sha256']
                assert float(r['what'].split('xh390=')[1].split('|')[0])>=5
                with Image.open(E/'crops'/meta['file']) as cut:
                    render=cut.convert('RGB').resize((size,h),Image.Resampling.LANCZOS)
                    assert im.crop((x,y,x+size,y+h)).tobytes()==render.tobytes()
                box=(x,y,x+size,y+h)
            else:
                continue
            assert 0<=x<box[2]<=im.width and 0<=y<box[3]<=im.height
            for u,v,a,b in boxes:
                assert min(a,box[2])<=max(u,x) or min(b,box[3])<=max(v,y)
            boxes.append(box)
        if number==1:
            qbars=[r for r in items if r['kind']=='quarter']
            assert [r['what'].split('|')[0] for r in qbars]==allq[-7:]
            for i,r in enumerate(qbars):
                assert im.getpixel((int(r['x'])+20,int(r['y'])+20))==((154,62,32) if i==1 else (74,72,67))
        if number==3:
            strips=[r for r in items if r['kind']=='strip']
            assert len(strips)==len(pos) and {r['what'].split('|')[1] for r in strips}==set(pos)
            for r in strips:
                code,name,qs=r['what'].split('|')
                assert code==table[name]['claim_id'] and qs==table[name]['quarters_named']
                for i,q in enumerate(allq[-7:]):
                    x=int(r['x'])+54*i+(17 if i>=4 else 0)+22
                    y=int(r['y'])+27
                    assert im.getpixel((x,y))==((201,100,66) if q in qs.split(';') else (225,220,208))
        if number==4:
            records=[r['what'] for r in items if r['kind']=='mark']
            assert len(records)==52
            for name,m in marks.items():
                r=table[name]
                assert all(m[k]==r[k] for k in ('first_quarter','kind_on_card','claim_id','issue_lines_in_lda_filings_rows_tsv'))
                assert '|'.join([name,m['kind_on_card'],m['first_quarter'],m['shape']]) in records
                x,y=int(m['center_x']),int(m['center_y'])
                assert x==1192+115*allq.index(r['first_quarter'])
                if name in pos:
                    assert m['shape']=='ring' and im.getpixel((x,y))==(250,249,245) and all(im.getpixel((x+dx,y+dy))==(154,62,32) for dx,dy in [(32,0),(-32,0),(0,32),(0,-32)])
                else:
                    assert m['shape']=='square' and im.getpixel((x,y))==(119,115,106)
        require(bool(boxes),f'card {number}, {im.width}x{im.height}, labels, bounds, crops and marks')
print('RESULT PASS')
