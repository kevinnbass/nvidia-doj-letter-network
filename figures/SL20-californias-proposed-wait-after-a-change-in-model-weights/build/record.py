"""Build the evidence table from California's print and the retained essay excerpts."""
from pathlib import Path
from datetime import date,datetime
from xml.etree import ElementTree as ET
import csv,hashlib,re,json

BASE = Path(__file__).resolve().parents[1]


def read_table(path):
    with path.open(encoding='utf-8',newline='') as f:
        return list(csv.DictReader(f,delimiter='\t',quoting=csv.QUOTE_NONE))


def table(path, columns, records):
    with path.open('w', encoding='utf-8', newline='') as f:
        w=csv.writer(f,delimiter='\t',quoting=csv.QUOTE_NONE,quotechar=None,lineterminator='\n')
        w.writerow(columns)
        w.writerows(records)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(ok,message):
    if not ok:
        raise ValueError(message)


def extract():
    sources={r['id']:r for r in read_table(BASE/'sources.tsv')}
    docs={r['file']:r for r in read_table(BASE/'pages/SOURCE.tsv')}
    for file,meta in docs.items():
        path=BASE/'pages'/file
        require(path.stat().st_size == int(meta['bytes']) and sha(path)==meta['sha256'],f'Government source mismatch {file}')
    b=sources['B']
    printfile=BASE/b['location_or_member']
    require(sha(printfile)==b['sha256'] and b['sha256']==docs[printfile.name]['sha256'],'Bill print mismatch')
    require(set(f.name for f in (BASE/'pages').iterdir())==set(docs)|{'SOURCE.tsv'},'Unexpected file in government files')
    xml=ET.parse(printfile)
    read=lambda k: xml.findtext('.//{*}'+k)
    item=read('MeasureType')+' '+read('MeasureNum')
    day=read('ActionDate')
    require(read('ActionText')=='INTRODUCED' and day==b['as_dated'] and read('VersionNum')=='99','Introduced print expected')
    sec={p[0].text:p for p in xml.findall('.//{*}BillSection')}
    paragraphs={}
    for n,label,code in [(1,'SECTION 1.',None),(2,'SEC. 2.','22757.11.'),(5,'SEC. 5.','22757.22.'),(10,'SEC. 10.',None)]:
        if code:
            require(sec[label].findtext('.//{*}LawSection/{*}Num')==code, 'Wrong section')
        paragraphs[n]=[' '.join(' '.join(p.itertext()).split()) for p in sec[label].findall('.//{*}p')]
    out=[]
    def add(key,loc,value):
        out.append((key,'B',loc,value))
    add('B0','MeasureType and MeasureNum',item)
    add('B1','ActionText, ActionDate',read('ActionText')+' '+day)
    add('B2','AuthorText',read('AuthorText'))
    add('B3','§1(e)–(f)',' '.join(paragraphs[1][5:7]))
    for key,loc,n,i,j in [
            ('B4','§22757.11(a)',2,1,2), ('B5','§22757.11(i)',2,25,29),
            ('B6','§22757.11(k)',2,30,31), ('B7','§22757.11(l)',2,31,33),
            ('B8','§22757.11(o)',2,35,36), ('B9','§22757.11(s)',2,40,46),
            ('B10','§22757.11(u)',2,47,53), ('B11','§22757.11(v)',2,53,54),
            ('B12','§22757.22(a)(1)–(2) opening',5,0,2),
            ('B13','§22757.22(b)',5,6,7), ('B14','§22757.22(b)(1)',5,7,8),
            ('B15','§22757.22(b)(2)',5,8,9),
            ('B16','§10, opening sentence',10,0,1)]:
        fragment=' '.join(paragraphs[n][i:j])
        if key=='B16':
            fragment=fragment.split('. ',1)[0]+'.'
        add(key,loc,fragment)
    for p in read_table(BASE/'record/third_party_pages.tsv'):
        ref=sources[p['source']]
        require(all(ref[k]==p[k] for k in ('address','sha256','saved_utc')), 'Essay provenance mismatch')
        out.append((p['id'],p['source'],p['where'],p['excerpt']))
    values={k:v for k,s,l,v in out}
    for name,key in [('bill','B13'),('essay','E2')]:
        md=json.loads((BASE/'crops'/(name+'.json')).read_text(encoding='utf-8'))
        require(md['text'] in values[key] and md['marked'] in md['text'],'Crop text mismatch')
        require(md['first_line']+' '+md['second_line']==md['text'],'Crop continuity')
        require(sha(BASE/'crops'/(name+'.png'))==md['png_sha256'],'Crop pixels mismatch')
        if name=='bill':
            require(md['pdf_sha256']==sha(BASE/'crops/bill.print.pdf'),'Bill rendering mismatch')
        if name=='essay':
            require(md['pdf_sha256']==sources['P']['sha256'],'Essay print mismatch')
    return out,values,sources


def facts(values,sources):
    def find(key,pattern):
        hit=re.search(pattern,values[key])
        require(hit is not None,'Expected source wording in '+key)
        return hit.group(1)
    blank=find('B13',r'during the first (____ days) after its model weights were last changed:')
    period=find('E2',r'perhaps (\d+ to \d+ days) initially')
    limit=int(find('B11',r'more than one billion dollars \(\$([,\d]+)\)').replace(',',''))
    months=int(find('B11',r'in the preceding (\d+) months'))
    require(limit==10**9 and months==12,'Spending rule')
    date0=find('B13',r'Beginning ([A-Za-z]+ \d+, \d{4}), or beginning')
    require('first day of the second calendar month after qualifying' in values['B13'] and
            'whichever is later' in values['B13'],'Calendar provision')
    require('collectively with its affiliates' in values['B11'],'Affiliate provision')
    require('significantly greater capabilities' in values['E2'] and 'future frontier AI models' in values['E2'],'Essay condition')
    intro=date.fromisoformat(sources['B']['as_dated'])
    essay=sources['E']['as_dated']
    require(essay==values['E1'],'Essay date')
    value=dict(bill=values['B0'],blank=blank,period=period,threshold='$'+str(limit//10**9)+' billion',
               months=str(months),start=date0,section='§22757.22(b)',intro=f'{intro:%b}. {intro.day}, {intro.year}',
               author=values['E0'].split(' — ')[0],essay_date=essay.replace('November','Nov.'),
               title=values['E0'].split(' — ')[1])
    for key,name in [('B','bill'),('E','essay')]:
        d=datetime.fromisoformat(sources[key]['saved_utc'])
        value[name+'_saved']=f'{d:%b}. {d.day}'
        value[name+'_page']=str(json.loads((BASE/'crops'/(name+'.json')).read_text())['rendered_page'])
    return value


def make(folder):
    rows,values,sources=extract()
    table(folder/'record.tsv',('id','source','where','source_text'),rows)
    return facts(values,sources)
