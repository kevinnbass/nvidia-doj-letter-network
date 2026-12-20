#!/usr/bin/env python3
"""Check both cards and the evidence tables. Run python3 -I -B check_card.py.
Use --outside FOLDER to include the saved sources outside the entry.
Use --self-test to exercise the checks with deliberately incorrect data in memory.
"""
import argparse
from collections import Counter
import csv
from datetime import datetime
from functools import lru_cache
from hashlib import sha256
import html
import json
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET
from PIL import Image, ImageColor
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'build'))
from disclosure_check import validate_mirror, source_check, classify, UID, TITLE

if not __debug__:
    raise RuntimeError('Use ordinary Python with assertions enabled.')
BILL='pages/govinfo/BILLS-119s5105is.xml'
STATUS='pages/govinfo/BILLSTATUS-119s5105.xml'
SEC='anthropic/prospectus_424b4_20261118_body.html'
PRINT='senate_lda/2026Q3_anthropic_d0b9f104_print.html'
def tsv(p):
    with (ROOT/p).open(encoding='utf-8',newline='') as f:
        out=list(csv.DictReader(f,delimiter='\t',quoting=csv.QUOTE_NONE))
    assert out and all(None not in row and None not in row.values() for row in out),p
    return out
@lru_cache(maxsize=40)
def digest(p):
    return sha256(p.read_bytes()).hexdigest()
def clean(s):
    return ' '.join(s.replace('\u00ad','').replace('\u200b','').replace('’',"'").replace('‘',"'").replace('“','"').replace('”','"').split())
def key(s):
    return re.sub(r'[^a-z0-9]', '', clean(s).casefold())
def strip_html(s):
    return clean(html.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'(?is)<(script|style)\b.*?</\1>', ' ',s))))
@lru_cache(maxsize=24)
def pages(p):
    if p.suffix=='.pdf':
        return {i:clean(t) for i,t in enumerate(subprocess.check_output(['pdftotext','-layout',str(p),'-'],text=True).split('\f'),1)}
    if p.name==Path(SEC).name:
        t=strip_html(p.read_text())
        blocks=re.split(r'\b(\d{1,3}) Table of Contents ',t)
        result={0:blocks[0]}
        for number,text in zip(blocks[1::2],blocks[2::2]):
            result.setdefault(int(number),'')
            result[int(number)]+=' '+text
        return result
    return {}
@lru_cache(maxsize=32)
def raw_key(p):
    if p.suffix=='.pdf':
        return key(' '.join(pages(p).values()))
    text=p.read_text()
    if p.suffix in ('.html','.xml'):
        text=strip_html(text)
    if p.name in (Path(SEC).name, 'prospectus_424b4_20261118_text.txt'):
        text=re.sub(r'\b\d{1,3}\s+Table of Contents\s+', ' ',text)
    return key(text)
def check_claims(claims,outside):
    checked=skipped=negative=0
    for row in claims:
        code=row['id']
        is_positive=code.startswith('C')
        remote=row['document_file'].startswith('(kept outside) ')
        assert is_positive==(row['found_again']=='True') and row['address'].startswith('https://')
        if remote and outside is None:
            skipped+=1
            continue
        path=(outside if remote else ROOT)/row['document_file'].removeprefix('(kept outside) ')
        assert digest(path)==row['sha256'], code
        word=key(row['words_as_searched'])
        assert word and (word in raw_key(path))==is_positive, code
        if 'prospectus_424b4' in path.name:
            path=outside/SEC
            assert (word in raw_key(path))==is_positive,(code,'original HTML')
        assert digest(path)==row['original_sha256'], (code,'source')
        if is_positive and (m:=re.search(r'\bpages? (\d+)(?:-(\d+))?',row['claim'])) and pages(path):
            page_numbers=range(int(m[1]),int(m[2] or m[1])+1)
            assert word in key(' '.join(pages(path)[n] for n in page_numbers)),(code,row['claim'])
        checked+=1
        negative+=int(not is_positive)
    return checked-negative,negative,skipped
def prospectus_checks(pros,outside):
    ant=[r for r in pros if r['holds_the_word_antitrust']=='True']
    assert [r['printed_page_start'] for r in ant]==['57','78','86','101','101','101','101','107','246','247','280','280']
    assert ant[6]['printed_page_end']=='102'
    assert ant[10]['sentence_as_printed'].startswith('In October 2026, we paid directly to the FTC, on behalf of Dr. Amodei and Ms. Amodei,')
    assert ant[10]['sentence_as_printed'].endswith('("HSR Filing Fees").') or ant[10]['sentence_as_printed'].endswith('(the "HSR Filing Fees").')
    if outside is not None:
        doc=pages(outside/SEC)
        raw=strip_html((outside/SEC).read_text())
        assert len(re.findall(r'\bantitrust\b',raw,re.I))==len(ant)
        for r in pros:
            page_range=range(int(r['printed_page_start']),int(r['printed_page_end'])+1)
            assert key(r['sentence_as_printed']) in key(' '.join(doc[p] for p in page_range)),r['n']
        for r in tsv('tables/anthropic_dated_sentences_on_antitrust_coordination_and_pace.tsv'):
            p=outside/r['file_outside']
            assert digest(p)==r['saved_copy_sha256']
            if 'prospectus' in p.name: p=outside/SEC
            assert digest(p)==r['original_sha256']
            assert key(r['sentence_whole_as_printed']) in raw_key(p),r['where']
    return ant
def check_crop(meta,doc):
    content=' '.join(meta['printed_lines'])
    assert all(key(m) in key(content) for m in meta['marked'])
    if doc is not None:
        assert digest(doc)==meta['document_sha256'],meta['file']
        assert key(content) in raw_key(doc),meta['file']
def crops_and_layout(layout,outside):
    places=[r for r in layout if r['kind']=='crop']
    ordered=['c1_bill_3a_leadin','c1_bill_3a2','c1_report_line','c1_prospectus_p101','c1_prospectus_p102']
    assert [r['text'].split('|')[0] for r in places]==ordered
    metas=[]
    for loc,name in zip(places,ordered):
        m=json.loads((ROOT/'crops'/(name+'.json')).read_text())
        metas.append(m)
        p=ROOT/BILL if m['document']=='bill' else outside/(PRINT if m['document']=='report' else SEC) if outside else None
        check_crop(m,p)
        im=Image.open(ROOT/'crops'/m['file'])
        assert list(im.size)==m['size']
        assert int(loc['size_or_width'])/im.width*m['x_height_px_as_cut']*390/3000>=5
    assert 'exclusive purpose' in ' '.join(metas[1]['marked']) and 'written notice' in metas[1]['marked']
    assert 'proposed public efforts' in ' '.join(metas[3]['marked']) and 'may warrant a narrow' in ' '.join(metas[4]['marked'])
    assert 'information or assistance' in metas[1]['label']
    for c in {r['card'] for r in layout}:
        image=Image.open(ROOT/c)
        assert image.width==3000 and image.height<=3750
        lines=[r for r in layout if r['card']==c]
        for i,r in enumerate(lines):
            x,y,z,b=[int(r[k]) for k in ('left','top','right','bottom')]
            assert 0<=x<z<=image.width and 0<=y<b<=image.height
            if r['kind']=='text':
                assert int(r['size_or_width'])*390/3000>=9
            for s in lines[i+1:]:
                u,v,w,h=[int(s[k]) for k in ('left','top','right','bottom')]
                assert min(z,w)<=max(x,u) or min(b,h)<=max(y,v),(r['text'],s['text'])
    return metas
def check_marks(layout,ant):
    marks=[r for r in layout if r['kind']=='mark']
    assert len(marks)==len(ant) and len({m['size_or_width'] for m in marks})==1
    im=Image.open(ROOT/marks[0]['card'])
    colored=[]
    for i,(mark,source) in enumerate(zip(marks,ant),1):
        assert mark['text']==f"sentence {source['n']} p. {source['printed_page_start']} {source['kind']}"
        highlight='may warrant a narrow exemption' in source['sentence_as_printed']
        paint='#c96442' if highlight else '#4a4843'
        assert mark['color']==paint
        area=tuple(int(mark[k]) for k in ('left','top','right','bottom'))
        x,y,x2,y2=area
        assert x2-x==y2-y==int(mark['size_or_width'])
        assert im.crop(area).getcolors()==[((x2-x)*(y2-y),ImageColor.getrgb(paint))]
        if highlight: colored.append(i)
    assert colored==[7]
def check_timeline(timeline,claims,display):
    assert [r['position'] for r in timeline]==['dated']*6+['separate']*2
    assert [r['display_date'] for r in timeline]==['June 13,|2023','June 2026','July 23,|2026','Sept.|2026','Oct. 20,|2026','Nov. 18,|2026','Nov.|2026','2026']
    assert timeline[3]['claims']=='C29' and timeline[-1]['claims']=='C10' and timeline[-2]['claims']=='C11'
    source={c['id']:c['words_as_searched'] for c in claims if c['id'].startswith('C')}
    disclosure=timeline[5]
    assert disclosure['claims']=='C01 C55'
    assert disclosure['treatment']=='paraphrase of an earlier, undated suggestion'
    assert disclosure['body'].startswith('Anthropic reported its earlier suggestion that ')
    assert disclosure['body'].endswith('may warrant a narrow antitrust exemption.')
    assert source['C55']=='Prospectus dated November 18, 2026'
    assert 'have suggested that such collaboration may warrant a narrow exemption' in source['C01']
    for row in timeline:
        assert set(row['claims'].split())<=set(source)
        assert row['body'] in display and row['source'] in display
        assert len(row['body'].split())<=25
        if row['treatment']=='whole sentence':
            assert row['body']==source[row['claims']]
    assert re.findall(r'"([^"]+)"',display)==[source['C08'],'antitrust']
    for phrase in ('faster or slower','industry-wide standards for using AI to accelerate AI development','non-Federal entities','exclusively to reduce covered AI security risks',
                   'advance written notice','information or assistance','private suits for nonexempt violations',
                   'Claimants must prove good faith and exclusive purpose','public work on safety standards','U.S. government','other frontier developers',
                   "For delays, S. 5105 calls for prior written notice of risk and scope to DOJ's antitrust chief.",
                   'For both branches, §2(7) allows at most an insubstantial part for other purposes.',
                   '§3(d)(1) bars reading §3(a)(1) on information or assistance to allow boycotts.'):
        assert phrase in display,phrase

def outside_index(documents,claims):
    """The public entry can verify structure and claim links. The original logs are private."""
    links={(c['address'],c['original_sha256']) for c in claims
           if c['id'].startswith('C') and c['document_file'].startswith('(kept outside) ')
           and 'senate_lda/api/' not in c['document_file']}
    assert len(links)==len(documents)==7
    assert {(d['address'],d['saved_copy_sha256']) for d in documents}==links
    for row in documents:
        utc=row.get('read_time_utc','')
        assert re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ',utc), row['document']
        assert row['date_as_printed'] and row['date_as_printed']!=utc
        datetime.strptime(utc,'%Y-%m-%dT%H:%M:%SZ')

def check_scope(claims,dated,limits,summary):
    by_id={r['id']:r for r in claims}
    assert len(by_id)==len(claims) and {'C59','P07','P08'} <= set(by_id)
    effect=by_id['C59']
    assert 'prospectus, page 73,' in effect['claim']
    sentence=effect['words_as_searched']
    assert sentence.startswith('Regulatory or other measures of the kind we advocate, if adopted, would apply to us and could ')
    assert 'affect how and when we develop or release new models' in sentence
    found=[r for r in dated if r['where']=='printed page 73']
    assert len(found)==1
    r=found[0]
    assert r['who']=='Anthropic' and r['sort_key']=='2026-11-18' and r['date_as_printed']=='Nov. 18, 2026'
    assert r['sentence_whole_as_printed']==sentence and r['on_card_2']=='no'
    assert r['original_sha256']==effect['original_sha256'] and r['address']==effect['address']
    assert r['saved_copy_sha256']==effect['sha256'] and r['found_again_in_saved_copy']=='True'
    assert 'printed page 73, C59' in limits and 'printed page 73' in summary
    assert 'if adopted, would apply to it and could affect how and when it develops or releases new models' in limits
    assert 'would apply to it if adopted and could affect how and when it develops or releases new models' in summary
    provisions={r['provision']:r['text_as_printed'] for r in tsv('tables/bill_s5105_every_provision_as_introduced.tsv')}
    for code,ref in [('C34','2. (7)'),('C36','3. (a) (1)'),('C12','3. (a) (2)'),('C15','3. (c)')]:
        assert by_id[code]['document_file']==BILL and by_id[code]['words_as_searched']==provisions[ref]
        assert 'exclusive purpose' in provisions[ref]
    assert 'not more than an insubstantial part of the relevant action being for other purposes' in provisions['2. (7)']
    assert 'both §3(a)(1) and §3(a)(2)' in limits and 'For both branches of §3(a)' in summary

def government_pages(index):
    allowed={'govinfo/BILLS-119s5105is.xml':'www.govinfo.gov',
             'govinfo/BILLSTATUS-119s5105.xml':'www.govinfo.gov',
             'senate_offices/schiff_release_s5105_20260723.html':'www.schiff.senate.gov'}
    assert len(index)==len(allowed)
    files={p.relative_to(ROOT/'pages').as_posix() for p in (ROOT/'pages').rglob('*') if p.is_file()}
    assert files==set(allowed)|{'INDEX.tsv'}
    assert {r['file']:urlsplit(r['address']).hostname for r in index}==allowed
    assert all(r['http_status']=='200' and r['address'].startswith('https://') for r in index)

def official():
    index=tsv('pages/INDEX.tsv')
    government_pages(index)
    for r in index:
        p=ROOT/'pages'/r['file']
        assert digest(p)==r['sha256'] and p.stat().st_size==int(r['bytes'])
    s=ET.parse(ROOT/STATUS).find('bill')
    status=tsv('tables/bill_s5105_status.tsv')
    actions=[r['value_as_printed_in_the_status_file'] for r in status if r['field']=='action 2026-07-23']
    assert actions==[e.text for e in s.findall('actions/item/text')]
    assert len(actions)==2 and actions[0]==s.findtext('latestAction/text') and 'Judiciary' in actions[0]
    assert s.findtext('updateDate')==status[-1]['value_as_printed_in_the_status_file']=='2026-09-04T16:38:50Z'
    assert s.findtext('relatedBills/item/number')=='9914'
    assert s.findtext('relatedBills/item/title')==s.findtext('title')==TITLE
    root=ET.parse(ROOT/BILL).find('legis-body')
    sections=tsv('tables/bill_s5105_every_provision_as_introduced.tsv')
    numbered=[node for node in root.iter() if node.find('enum') is not None]
    assert len(numbered)==len(sections)==46
    parents={ch:node for node in root.iter() for ch in node}
    for node,r in zip(numbered,sections):
        item=node.find('text')
        assert (clean(''.join(item.itertext())) if item is not None else '')==r['text_as_printed']
        assert (node.findtext('header') or '')==r['header']
        path=[]
        while node!=root:
            path.insert(0,node.findtext('enum'))
            node=parents[node]
        assert ' '.join(path)==r['provision']
    law=clean(' '.join(root.itertext())).lower()
    assert 'exemption' in law and not re.search('sunset|expir|cease to|shall terminate|effective date',law)
    release=strip_html(next((ROOT/'pages/senate_offices').glob('*.html')).read_text())
    paragraph=release.split(' is endorsed by the ',1)[1].split(' (SIIA).',1)[0]+' (SIIA)'
    names=paragraph.replace(', and ',', ').split(', ')
    assert names==[r['endorser_as_printed'] for r in tsv('tables/sponsors_release_endorsers_as_printed.tsv')]
    assert 'Google' in names and 'anthropic' not in release.lower() and 'Fictitious endorser' not in release
    return names
def check_counts(C,ant,printed,every,groups,scope,members,names,items):
    assert len({r['filing_uuid'] for r in every})==len(every)==80
    assert [r['filing_uuid'] for r in every if any(int(r[k]) for k in ('S5105','full_title','title_prefix','HR9914','HR9941'))]==[UID]
    assert all(int(r['planted_S9999'])==0 for r in every)
    assert {r['filing_uuid'] for r in printed}=={UID}
    positions={}
    for row in printed:
        code=row['issue_code']
        subset=[r for r in items if r['issue_code']==code]
        assert [int(r['item']) for r in subset]==list(range(1,len(subset)+1))
        target,=[r for r in subset if 'S.5105' in r['item_as_printed']]
        assert row['s5105_item_as_printed']==target['item_as_printed']=='S.5105 - '+TITLE+'; provisions related to Artificial Intelligence'
        assert int(row['items_on_the_line'])==len(subset)
        assert target['item']==row['position_of_s5105_on_the_line'] and target['names_S5105']=='1'
        positions[code]=int(target['item']),len(subset)
    assert positions=={'CPI':(17,28),'SCI':(17,28),'DEF':(8,20)}
    inputs=tsv('record/company_bill_search.tsv')
    assert Counter(r['kind'] for r in inputs)=={'indexed':21,'supplemental render':3}
    assert sum(int(r['control_contains_literal_SB_53']) for r in inputs)==12
    assert not any(int(r[k]) for r in inputs for k in ('S5105','full_title','title_prefix','HR9914','HR9941','planted_S9999','planted_phrase'))
    validate_mirror(groups,members,scope)
    status=tsv('tables/bill_s5105_status.tsv')
    registrations=sum(r['type'].startswith('R') for r in every)
    counts=[len(ant),sum('may warrant a narrow' in r['sentence_as_printed'] for r in ant),len(every),
        sum(bool(int(r['issue_lines_naming_s5105'])) for r in every),len(printed),positions['CPI'][1],len(names),
        names.count('Anthropic'),len(groups),*[sum(int(r[k]) for r in groups) for k in ('S5105','full_title','title_prefix')],
        sum(r['field'] in ('sponsor','original cosponsor') for r in status),sum(r['kind']=='indexed' for r in inputs),
        sum(r['kind']=='supplemental render' for r in inputs),registrations,len(every)-registrations,
        positions['CPI'][0],*positions['DEF'],sum(int(r['filings_excluding_registrations']) for r in groups),
        int(groups[-1]['control_2026_HR8800_or_S4784']),int(groups[-1]['control_2026_with_periods']),
        int(ET.parse(ROOT/STATUS).findtext('bill/number')),int(ET.parse(ROOT/STATUS).findtext('bill/relatedBills/item/number'))]
    assert [int(r['value']) for r in C]==counts
    assert all((ROOT/r['table']).is_file() for r in C)
def rejected(label,func,*args):
    try:
        func(*args)
    except AssertionError:
        print('caught',label)
        return
    raise AssertionError('missed control '+label)
def changed(rows,i,col,val):
    result=list(rows)
    result[i]=dict(result[i],**{col:val})
    return result
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--outside',type=Path)
    parser.add_argument('--self-test',action='store_true')
    options=parser.parse_args()
    outside=options.outside
    counts=tsv('counts.tsv')
    claims=tsv('claims.tsv')
    dated=tsv('tables/anthropic_dated_sentences_on_antitrust_coordination_and_pace.tsv')
    documents=tsv('record/company_documents_and_kept_outside.tsv')
    limits=(ROOT/'LIMITS.md').read_text()
    summary=(ROOT/'README.md').read_text()
    outside_index(documents,claims)
    check_scope(claims,dated,limits,summary)
    layout=tsv('layout.tsv')
    printed=tsv('tables/the_report_lines_naming_s5105.tsv')
    items=tsv('tables/filing_items_by_issue.tsv')
    every=tsv('tables/every_anthropic_federal_report_read.tsv')
    groups=tsv('tables/mirror_client_groups.tsv')
    scope=tsv('tables/mirror_scope_sensitivity.tsv')
    members=tsv('tables/mirror_filings.tsv')
    timeline=tsv('tables/card_2_selected_passages.tsv')
    pros=tsv('tables/prospectus_sentences_antitrust_safe_harbor_pace.tsv')
    ant=prospectus_checks(pros,outside)
    names=official()
    hit,negative,skipped=check_claims(claims,outside)
    meta=crops_and_layout(layout,outside)
    display=[' '.join(r['text'] for r in layout if r['kind']=='text' and r['card'].startswith('card_'+str(i))) for i in (1,2)]
    assert 'no position on S. 5105' in display[0] and 'may warrant a narrow exemption' in display[0]
    assert 'Item 17 of 28' in display[0] and f'{len(printed)} issue codes' in display[1]
    assert f'1 of {len(ant)} prospectus sentences' in display[1]
    check_timeline(timeline,claims,display[1])
    check_marks(layout,ant)
    check_counts(counts,ant,printed,every,groups,scope,members,names,items)
    if outside:
        files,main_count,other_count=source_check(tsv,outside,every,members,printed,items)
        print(f'Saved API pages {files}. Anthropic filings {main_count}. Comparison IDs including additional scope {other_count}.')
    else:
        print('Company sources, Senate print and API pages outside the entry are not checked here.')
    if options.self_test:
        rejected('wrong denominator',check_counts,changed(counts,0,'value','13'),ant,printed,every,groups,scope,members,names,items)
        rejected('altered bill crop',check_crop,dict(meta[1],printed_lines=['wrong intro']+meta[1]['printed_lines'][1:]),ROOT/BILL)
        rejected('altered quotation',check_timeline,timeline,claims,display[1].replace('permissible AI industry','permitted AI industry'))
        row=next(c for c in claims if c['id']=='C12')
        rejected('altered bill claim',check_claims,[dict(row,words_as_searched=row['words_as_searched'].replace('exclusive purpose','possible purpose'))],None)
        rejected('missing direction of progress',check_timeline,timeline,claims,display[1].replace('faster or slower','slower'))
        rejected('civil remedy broadened',check_timeline,timeline,claims,display[1].replace('private suits for nonexempt violations','private suits for all violations'))
        rejected('assistance omitted',check_timeline,timeline,claims,display[1].replace('information or assistance','information'))
        rejected('wrong comparator number',validate_mirror,changed(groups,1,'near_match_as_printed','H.R. 9914, '+TITLE),members,scope)
        rejected('punctuation undercount',validate_mirror,changed(groups,3,'control_2026_HR8800_or_S4784','10'),members,scope)
        rejected('partial HSR sentence',prospectus_checks,changed(pros,16,'sentence_as_printed','Amodei, the filing fees.'),None)
        rejected('year-only report treated as dated',check_timeline,changed(timeline,-1,'position','dated'),claims,display[1])
        bad=timeline[5]['body'].replace('reported its earlier suggestion that','suggested')
        rejected('disclosure dated as suggestion',check_timeline,changed(timeline,5,'body',bad),claims,display[1].replace(timeline[5]['body'],bad))
        bad=timeline[5]['body'].replace('may warrant','warrants')
        rejected('conditional exemption made certain',check_timeline,changed(timeline,5,'body',bad),claims,display[1].replace(timeline[5]['body'],bad))
        rejected('missing save time',outside_index,changed(documents,0,'read_time_utc',''),claims)
        rejected('wrong original in source index',outside_index,changed(documents,0,'saved_copy_sha256',documents[1]['saved_copy_sha256']),claims)
        rejected('omitted issuer counterfact',check_scope,claims,[r for r in dated if r['where']!='printed page 73'],limits,summary)
        rejected('issuer applicability reversed',check_scope,claims,dated,limits.replace('would apply to it','would not apply to it'),summary)
        rejected('purpose definition limited to delays',check_scope,claims,dated,limits.replace('both §3(a)(1) and §3(a)(2)','only §3(a)(2)'),summary)
        rejected('no other purpose allowed',check_timeline,timeline,claims,display[1].replace('at most an insubstantial part','no part'))
        rejected('wrong government host',government_pages,changed(tsv('pages/INDEX.tsv'),0,'address','https://www.anthropic.com/'))
        if outside:
            effect=next(r for r in claims if r['id']=='C59')
            rejected('counterfact on wrong printed page',check_claims,[dict(effect,claim=effect['claim'].replace('page 73','page 74'))],outside)
        assert classify([{'description':'HR 8800 or S 4784'}])[0][-2:]==(True,False)
        assert classify([{'description':'S.5105'}])[0][0] and not classify([{'description':'S.51050'}])[0][0]
    print(f'check_card PASS, {hit} source matches, {negative} planted misses, {skipped} skipped rows, {len(counts)} counts checked.')
if __name__=='__main__':
    main()
