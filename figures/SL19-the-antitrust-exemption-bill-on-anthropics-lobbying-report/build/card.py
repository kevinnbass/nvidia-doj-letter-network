#!/usr/bin/env python3
"""Render both cards offline. From the entry, run python3 -I -B build/card.py .
Add --check after the entry folder to compare the rendered bytes in memory without writing.
"""
import csv
from io import BytesIO, StringIO
import json
import sys
from pathlib import Path
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont

ENTRY = Path(sys.argv[1] if len(sys.argv)>1 else '.')
CHECK = len(sys.argv)>2 and sys.argv[2]=='--check'
if len(sys.argv)>3 or (len(sys.argv)>2 and not CHECK):
    raise SystemExit('usage: python3 -I -B build/card.py [entry [--check]]')
if not __debug__:
    raise RuntimeError('Run with assertions enabled.')
def output(name, data):
    if CHECK:
        actual=(ENTRY/name).read_bytes()
        if data!=actual:
            raise ValueError('Differences in '+name)
        assert data[:-1]!=actual
    else:
        (ENTRY/name).write_bytes(data)

W, M = 3000, 130
R, FULL = W-M, W-2*M
PAPER, INK, SECOND, MUTED, HAIR, PANEL, ACCENT, RED = '#faf9f5','#141413','#4a4843','#77736a','#e1dcd0','#eeebe2','#c96442','#9a3e20'
TYPE = {'roman':('inter',400), 'label':('inter',600), 'bold':('inter',700), 'display':('newsreader',650), 'number':('newsreader',700)}
CARDS = ['card_1_the_antitrust_exemption_three_documents.png','card_2_antitrust_and_the_pace_of_ai_by_date.png']
LAYOUT = []

def rows(name):
    with (ENTRY/name).open(encoding='utf-8',newline='') as fh:
        return list(csv.DictReader(fh,delimiter='\t',quoting=csv.QUOTE_NONE))
counts = {r['count']: int(r['value']) for r in rows('counts.tsv')}
entries = rows('tables/the_report_lines_naming_s5105.tsv')
cpi, = [r for r in entries if r['issue_code']=='CPI']
pros = [r for r in rows('tables/prospectus_sentences_antitrust_safe_harbor_pace.tsv') if r['holds_the_word_antitrust']=='True']
claims = {r['id']:r['words_as_searched'] for r in rows('claims.tsv') if r['found_again']=='True'}
timeline = rows('tables/card_2_selected_passages.tsv')

@lru_cache(maxsize=64)
def face(style, size):
    family,weight=TYPE[style]
    f=ImageFont.truetype(str(ENTRY/'build/fonts'/(family+'.woff2')), size)
    axes=f.get_variation_axes()
    f.set_variation_by_axes([weight if a['name'] in (b'Weight','Weight') else min(32,a['maximum']) for a in axes])
    return f
def log(kind,x,y,size,content,box,paint):
    left,top,right,bottom = (round(n) for n in box)
    assert left>=M-12 and right<=R+12 and top>=0 and bottom>top,(content,box)
    LAYOUT.append([card,kind,round(x),round(y),size,content,left,top,right,bottom,paint])
def line(x,y,s,style,size,ink=INK):
    f=face(style,size)
    assert size>=70
    box=draw.textbbox((x,y),s,font=f,anchor='lt')
    draw.text((x,y),s,fill=ink,font=f,anchor='lt')
    log('text',x,y,size,s,box,ink)
    return box[2]
def wrap(text,style,size,width):
    f=face(style,size)
    cur=''
    for word in text.split():
        piece = cur+' '+word if cur else word
        if draw.textlength(piece,font=f)>width:
            assert cur,word
            yield cur
            cur=word
        else:
            cur=piece
    if cur: yield cur
def para(x,y,text,width,style='roman',size=76,ink=INK,step=None):
    for row in wrap(text,style,size,width):
        end=line(x,y,row,style,size,ink)
        assert end < x+width+10, (row,x,end,width)
        y+=step if step else round(size*1.19)
    return y
def rule(y):
    draw.rectangle((M,y,R,y+3),fill=HAIR)
def start(i,label):
    global img, draw, card
    card=CARDS[i-1]
    img=Image.new('RGB',(W,5000),PAPER)
    draw=ImageDraw.Draw(img)
    line(M,70,label,'label',72,MUTED)
    count=f'{i} / 2'
    line(round(R-draw.textlength(count,font=face('label',72))),70,count,'label',72,MUTED)
    rule(166)
    return 216
def label(y,date,doc):
    x = line(M,y,date,'bold',77,RED)
    line(x+52,y+3,doc,'label',74,SECOND)
    return y+96
def crop(y,name,width,scale_390=5.05):
    meta=json.loads((ENTRY/'crops'/(name+'.json')).read_text())
    cut=Image.open(ENTRY/'crops'/meta['file']).convert('RGB')
    assert list(cut.size)==meta['size']
    sc=min(scale_390*W/390/meta['x_height_px_as_cut'],(width-6)/cut.width)
    cut=cut.resize((round(cut.width*sc),round(cut.height*sc)),Image.Resampling.LANCZOS)
    x=M
    img.paste(cut,(x+3,y+3))
    draw.rectangle([x,y,x+cut.width+5,y+cut.height+5],outline=HAIR,width=3)
    info=f"{name}|scale={sc:.3f}|xh390={meta['x_height_px_as_cut']*sc*390/W:.2f}|h={cut.height}"
    log('crop',x+3,y+3,cut.width,info,(x+3,y+3,x+3+cut.width,y+3+cut.height),HAIR)
    return x+cut.width+6,y+cut.height+6
def finish(y):
    h=y+42
    print(card, W, h)
    assert h<=3750,(card,h,'too tall')
    ink=[r for r in LAYOUT if r[0]==card]
    assert max(r[9] for r in ink)<=h-20
    for i,a in enumerate(ink):
        for b in ink[i+1:]:
            if min(a[8],b[8])>max(a[6],b[6]) and min(a[9],b[9])>max(a[7],b[7]):
                raise ValueError(('overlap',a,b))
    buf=BytesIO()
    img.crop((0,0,W,h)).save(buf,format='PNG',compress_level=7)
    output(card,buf.getvalue())

# Document excerpts in order of the dates printed on them.
y=start(1,'ANTHROPIC   ·   THREE DOCUMENTS   ·   2026')
draw.rectangle((M,y,M+17,y+212),fill=ACCENT)
x=line(M+48,y+24,'S. 5105','number',205,RED)
line(x+85,y,'The antitrust bill on','display',106)
line(x+85,y+112,"Anthropic's lobbying report",'display',106)
y=para(M,y+235,"The filing gives no position on S. 5105. Anthropic separately said public work on safety standards may warrant a narrow exemption.",FULL,'roman',75,SECOND,87)+16
rule(y)
y=label(y+28,'July 23, 2026','Senate bill as introduced, §3(a), then §3(a)(2)')
_,y=crop(y,'c1_bill_3a_leadin',FULL)
_,y=crop(y+10,'c1_bill_3a2',FULL)
x,bottom=crop(y+30,'c1_report_line',FULL,5.14)
x+=27
for i,(s,style,ink) in enumerate([('Oct. 20, 2026','bold',RED),('July–Sept. filing','label',SECOND),('Computer Industry','roman',SECOND),(f"Item {cpi['position_of_s5105_on_the_line']} of {cpi['items_on_the_line']}",'roman',SECOND)]):
    assert line(x,y+35+88*i,s,style,72,ink)<=R
y=label(max(bottom,y+390)+26,'Nov. 18, 2026',"Anthropic's prospectus, pages 101–102")
for page in [101,102]:
    x,b=crop(y,'c1_prospectus_p'+str(page),FULL-300)
    line(x+34,y+65,'p. '+str(page),'label',72,SECOND)
    y=b+10
rule(y+13)
line(M,y+40,"Bill rendered from U.S. Government Publishing Office XML, §3(a)(1) omitted.",'roman',70,MUTED)
line(M,y+121,"Senate print, field 16. SEC HTML, long lines split in two. Adjacent text cut.",'roman',70,MUTED)
y+=202
finish(y)

# The issue entries share one filing. Year- and month-only publications are separated below.
y=start(2,'ANTHROPIC   ·   ANTITRUST AND AI   ·   SELECTED DATES')
y=para(M,y,"How Anthropic described the pace of AI",FULL,'display',118,INK,124)+9
y=para(M,y,"If governments set industry-wide standards for using AI to accelerate AI development, progress could be faster or slower. Prospectus, p. 241.",FULL,'roman',77,SECOND,89)+17

def row(y,r):
    rule(y)
    y+=20
    x=M+555
    date=r['display_date'].split('|')
    for i,text in enumerate(date):
        line(M,y+2+87*i,text,'number',83,RED if r['accent']=='yes' else INK)
    right=para(x,y,r['source'],R-x,'label',73,SECOND,82)
    body=r['body']
    if r['treatment']=='whole sentence':
        assert body==claims[r['claims']]
        body='"'+body+'"'
    assert len(body.split())<=25,(r['source'],len(body.split()))
    right=para(x,right+3,body,R-x,'roman',74,INK,85)
    return max(y+len(date)*87,right)+8
for item in timeline:
    if item['position']=='dated':
        y=row(y,item)
rule(y)
y=para(M,y+21,'Other passages · exact order unknown',FULL,'label',72,RED,83)
for item in timeline:
    if item['position']=='separate':
        y=row(y,item)
rule(y)
n=counts['prospectus sentences that hold the word antitrust']
k=counts['of them, sentences on the proposal and the exemption or safe harbor']
assert n==len(pros)
y=para(M,y+32,f'{k} of {n} prospectus sentences with "antitrust" mentions a narrow exemption.',FULL,'label',76,INK,85)+7
sq,gap=109,22
x=M
for r in pros:
    fill=ACCENT if r['kind']=='the proposal and the exemption' else SECOND
    draw.rectangle((x,y,x+sq-1,y+sq-1),fill=fill)
    log('mark',x,y,sq,f"sentence {r['n']} p. {r['printed_page_start']} {r['kind']}",(x,y,x+sq,y+sq),fill)
    x+=sq+gap
line(x+38,y+24,'In orange · pp. 101–102','label',72,RED)
y+=sq+23
rule(y)
y=para(M,y+18,"For delays, S. 5105 calls for prior written notice of risk and scope to DOJ's antitrust chief. Claimants must prove good faith and exclusive purpose. For both branches, §2(7) allows at most an insubstantial part for other purposes. §3(d)(1) bars reading §3(a)(1) on information or assistance to allow boycotts. §3(d)(2) preserves private suits for nonexempt violations.",FULL,'roman',70,SECOND,81)
y=para(M,y+6,"Sen. Schiff's July 23 list of endorsers omits Anthropic.",FULL,'label',70,MUTED,81)
finish(y)
with StringIO() as out:
    out.write('card\tkind\tx\ty\tsize_or_width\ttext\tleft\ttop\tright\tbottom\tcolor\n')
    for row in LAYOUT:
        out.write('\t'.join(map(str,row))+'\n')
    output('layout.tsv',out.getvalue().encode('utf-8'))
