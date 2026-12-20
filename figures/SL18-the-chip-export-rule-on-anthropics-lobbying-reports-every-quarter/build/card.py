#!/usr/bin/env python3
"""Rebuild the four pictures, layout and source records with python3 -I -B build/card.py ."""
from collections import defaultdict
import csv
from datetime import date, timedelta
from functools import cache
import json
from pathlib import Path
import sys
from PIL import Image, ImageDraw, ImageFont

E = Path(sys.argv[1] if len(sys.argv) > 1 else '.')
W, H, M = 3000, 3750, 135
RIGHT, SPAN = W - M, W - 2*M
PAPER, INK, SECOND, MUTED = '#faf9f5', '#141413', '#4a4843', '#77736a'
RULE, PANEL, ACCENT, EMPH = '#e1dcd0', '#eeebe2', '#c96442', '#9a3e20'
FACES = {'r':('inter.woff2',400),'b':('inter.woff2',600),'x':('inter.woff2',700),
         'h':('newsreader.woff2',650),'N':('newsreader.woff2',700)}
FILES = [
    'card_1_the_chip_export_rule_on_anthropics_reports_every_quarter.png',
    'card_2_the_rule_in_its_own_words_and_anthropics_three_asks.png',
    'card_3_fifty_two_on_its_federal_lobbying_reports_eleven_positions_in_print.png',
    'card_4_what_its_federal_reports_name_by_quarter_and_by_kind.png',
]
QTRS = [f'{y} Q{q}' for y in range(2023,2027) for q in range(1,5) if (y,q)<=(2026,3)]
def tsv(name):
    with (E/name).open(encoding='utf-8',newline='') as f:
        return list(csv.DictReader(f,delimiter='\t',quoting=csv.QUOTE_NONE))
def write(name, fields, rows):
    with (E/name).open('w',encoding='utf-8',newline='') as f:
        f.write('\t'.join(fields)+'\n')
        for r in rows:
            assert len(r)==len(fields)
            f.write('\t'.join(str(c).replace('\t',' ').replace('\n',' ') for c in r)+'\n')
POS = tsv('tables/the_11_positions_found_in_print.tsv')
ALL = tsv('tables/the_52_bills_rules_executive_orders_and_other_measures_on_its_reports.tsv')
RQ = tsv('tables/the_rule_by_quarter_with_the_words_each_report_prints.tsv')
C = {r['count']:int(r['value']) for r in tsv('counts.tsv')}
EX = {r['claim_id']:r['quotation'] for r in tsv('data/input/card_excerpts.tsv')}
MATCHES = {r['group']:r['claim_id'] for r in POS}
assert C['positions_found_in_print']==len(MATCHES)==len(POS) and C['measures_named']==len(ALL)
LAYOUT, READING, MARKS = [], [], []
@cache
def font(face,size):
    filename, weight = FACES[face]
    f = ImageFont.truetype(E/'build/fonts'/filename,size)
    f.set_variation_by_axes([weight if a['name']==b'Weight' else min(32,a['maximum'])
                             for a in f.get_variation_axes()])
    return f

class Card:
    """All coordinates in pixels. Draw from the top of each line's visible ink."""
    def __init__(self,n):
        self.n=n
        self.name=FILES[n-1]
        self.im=Image.new('RGB',(W,H),PAPER)
        self.d=ImageDraw.Draw(self.im)
        self.boxes=[]
        self.idx=0
        self.text(M,93,"ANTHROPIC   ·   FEDERAL LOBBYING   ·   2023–26",'b',76,MUTED)
        self.text(RIGHT,93,f'{n} / {len(FILES)}','b',76,SECOND,alignment='right')
        self.line(198)
    def cite(self,text,source):
        self.idx+=1
        READING.append((f'C{self.n}.{self.idx:02d}',self.n,' '.join(text.split()),source))
    def add(self,tag,x,y,size,value):
        LAYOUT.append((self.name,tag,round(x),round(y),size,value))
    def line(self,y):
        self.d.rectangle((M,y,RIGHT,y+4),fill=RULE)
    def box(self,box,label):
        x,y,r,b=box
        assert x>=M-10 and r<=RIGHT+10 and y>=0 and b<=H,('outside margins',self.n,box,label)
        for (u,v,a,c),other in self.boxes:
            assert not (min(r,a)>max(x,u) and min(b,c)>max(y,v)),('overlap',self.n,label,box,other,(u,v,a,c))
        self.boxes.append((box,label))
    def text(self,x,y,s,f='r',sz=82,color=INK,alignment='left',limit=None):
        assert sz>=72 and s
        face=font(f,sz)
        left,top,right,bottom=self.d.textbbox((0,0),s,font=face,anchor='lt')
        w=right-left
        if limit is not None:
            assert w<=limit,('too wide',self.n,s,w,limit)
        x=round(x-left-(w if alignment=='right' else w/2 if alignment=='center' else 0))
        y=round(y-top)
        box=self.d.textbbox((x,y),s,font=face,anchor='lt')
        self.box(box,s)
        self.d.text((x,y),s,font=face,fill=color,anchor='lt')
        self.add('text',x,y,sz,s)
        self.add('ink',box[0],box[1],box[2]-box[0],str(box[3]-box[1]))
        return box[3]
    def wrap(self,x,y,s,source,f='r',sz=82,color=INK,width=SPAN,lh=1.22):
        self.cite(s,source)
        face=font(f,sz)
        for part in s.split('\n'):
            line=''
            for word in part.split():
                t=(line+' '+word).strip()
                if line and face.getlength(t)>width-5:
                    self.text(x,y,line,f,sz,color,limit=width+5)
                    y+=round(lh*sz)
                    line=word
                else:
                    line=t
            if line:
                self.text(x,y,line,f,sz,color,limit=width+5)
                y+=round(lh*sz)
        return y
    def crop(self,name,x,y,width):
        meta=json.loads((E/'crops'/(name+'.json')).read_text(encoding='utf-8'))
        with Image.open(E/'crops'/meta['file']) as image:
            scale=min(47/meta['x_height_px_as_cut'],(width-8)/image.width)
            image=image.convert('RGB').resize((round(scale*image.width),round(scale*image.height)),Image.Resampling.LANCZOS)
        xh=scale*meta['x_height_px_as_cut']*390/W
        assert xh>=5, (name,xh)
        self.box((x,y,x+image.width+8,y+image.height+8),name)
        self.d.rectangle((x,y,x+image.width+7,y+image.height+7),fill=RULE)
        self.im.paste(image,(x+4,y+4))
        self.add('crop',x+4,y+4,image.width,f"{name}|scale={scale:.3f}|xh390={xh:.2f}|h={image.height}")
        return y+image.height+8
    def highlight(self,y,big,label,ref,bigsize=248,smallsize=87):
        self.d.rectangle((M,y,M+19,y+bigsize-12),fill=ACCENT)
        right=self.d.textbbox((0,0),big,font=font('N',bigsize),anchor='lt')[2]+M+64
        self.text(M+64,y+9,big,'N',bigsize)
        self.cite(big,ref)
        x=right+70
        end=self.wrap(x,y+8,label,ref,'b',smallsize,EMPH,RIGHT-x,1.14)
        return max(y+bigsize,end)+28
    def save(self,y):
        bottom=max(y,max(b[0][3] for b in self.boxes))
        h=max(2500,round(bottom+78))
        assert h<=H,('too tall',self.n,h)
        self.im.crop((0,0,W,h)).save(E/self.name,compress_level=7)
        print(f'card {self.n} {W}x{h} ratio {h/W:.3f}, {len(self.boxes)} non-overlapping text or crop boxes')
    def foot(self,y,lead,refs,source):
        self.line(y)
        y=self.wrap(M,y+42,lead,refs,'b',77,SECOND,lh=1.16)+14
        y=self.wrap(M,y,source,refs,'r',73,MUTED,lh=1.18)
        self.save(y)

def card1():
    a=Card(1)
    y=a.wrap(M,260,"Anthropic kept listing the chip export rule in its lobbying reports","R4, Q01, Q02",'h',145,lh=1.08)+20
    y=a.highlight(y,str(C['rule_quarters_named']),"consecutive quarters, from early 2025\nthrough September 2026","R4, Q01",255,96)
    y+=5
    dates=[("2025-01-15","Jan. 15, 2025","Commerce published its chip export rule.","R1, R2d"),
           ("2025-04-30","April 30, 2025",'Anthropic said its submission "recommends strengthening the rule".',"P04"),
           ("2025-05-13","May 13, 2025",'Commerce "announced a rescission" and said a replacement rule would follow.',"R2a, R2b, R2e")]
    left=date.fromisoformat(RQ[0]['quarter_starts'])
    right=date.fromisoformat(RQ[-1]['quarter_ends'])+timedelta(days=1)
    def x(d):
        return M+round(SPAN*(d-left).days/(right-left).days)
    base=y+len(dates)*222+24
    for i,(iso,dt,words,refs) in enumerate(dates):
        xx=x(date.fromisoformat(iso))
        yy=y+i*222
        color=EMPH if i==2 else SECOND
        a.add('mark',xx,yy,6,iso+'|'+words)
        a.d.rectangle((xx-3,yy+26,xx+3,base),fill=ACCENT if i==2 else MUTED)
        a.d.ellipse((xx-12,yy+17,xx+12,yy+41),fill=color)
        a.text(xx+38,yy,dt,'x',80,color)
        a.cite(dt,refs)
        a.wrap(xx+610,yy,words,refs,'r',83,INK,RIGHT-xx-610,1.17)
    for r in RQ:
        p=x(date.fromisoformat(r['quarter_starts']))+4
        q=x(date.fromisoformat(r['quarter_ends'])+timedelta(days=1))-4
        a.d.rectangle((p,base+5,q,base+151),fill=EMPH if r['quarter']=='2025 Q2' else SECOND)
        a.text((p+q)/2,base+44,r['quarter'][-2:],'x',85,PAPER,'center')
        if r['quarter'].endswith('Q1'):
            a.text(p,base+189,r['quarter'][:4],'b',80,SECOND)
        a.add('quarter',p,base+5,q-p,r['quarter']+'|'+r['words_as_printed'])
    y=base+304
    y=a.wrap(M,y,f"{C['rule_quarters_ending_after_the_announcement']} quarters ended after May 13. {C['rule_quarters_starting_after_the_announcement']} began after it. The April–June report covered both sides of that date.","Q01, R2e",'b',88,EMPH,lh=1.18)+25
    y=a.wrap(M,y,f'All {C["rule_reports_including_amendments"]} filings, including the April–June amendment, list "{EX["R4"]}".',"R4, Q02, the rule-by-quarter table",'r',81,SECOND,lh=1.2)+14
    y=a.wrap(M,y,"In-house filing d0b9f104 · July–September 2026","R4",'r',73,MUTED)+32
    a.line(y)
    y+=44
    y=a.crop('c1_bis_dateline',M,y,SPAN)+18
    y=a.crop('c1_bis_rescission_replacement',M,y,SPAN)+26
    y=a.wrap(M,y,"Bureau of Industry and Security · May 13, 2025 · press release, p. 1 of the saved print. Highlights added.","R2b, R2e",'r',73,MUTED,lh=1.16)+21
    a.foot(y,"The filings identify the topic. They leave open what Anthropic asked for after the announcement.","R1, R2a, R2b, P04, R4, Q01, Q02",
           "Senate lobbying disclosures · Federal Register, Jan. 15, 2025 · Anthropic, April 30, 2025 · Commerce, May 13, 2025.")

def card2():
    a=Card(2)
    y=a.wrap(M,260,"Anthropic asked for stronger\nchip export controls","P04, X07, X08, X09",'h',146,lh=1.08)+24
    y=a.wrap(M,y,"The January rule covered advanced chips and certain AI model weights. It also provided exceptions.","B04, R1scope, R1ex4, R1open, R1ex11, R1ex12",'b',92,lh=1.19)+26
    ycrop=a.crop('c2_diffusion_license',M,y,1730)
    yy=a.wrap(M+1790,y+7,"Open-weight models were exempt. Some exports also qualified for a license exception under security conditions.","R1open, R1ex4, R1ex11, R1security, R1ex12",'r',79,SECOND,SPAN-1790,1.17)
    y=max(ycrop,yy)+22
    meta=json.loads((E/'crops/c2_diffusion_license.json').read_text())
    y=a.wrap(M,y,meta['label']+". Exceptions on pp. 4 and 11–12. Highlights added.","B04, R1id, R1ex4, R1ex11, R1ex12",'r',73,MUTED,lh=1.15)+33
    a.line(y)
    y=a.highlight(y+53,"3",'changes Anthropic recommended\non April 30, 2025',"P04, X07, X08, X09",246,100)
    y=a.wrap(M,y,'"'+EX['P04']+'"',"P04",'b',86,INK,lh=1.18)+15
    for i,cid in enumerate(('X07','X08','X09'),1):
        a.line(y)
        a.text(M,y+39,str(i),'x',84,EMPH)
        y=a.wrap(M+146,y+39,EX[cid].rstrip('.')+'.',cid,'r',90,INK,SPAN-146,1.17)+26
    a.line(y)
    y=a.wrap(M,y+44,"The first change would allow more chips for some Tier 2 countries.","X01, X07",'b',90,EMPH,lh=1.17)+10
    y=a.wrap(M,y,'"'+EX['X01']+'"',"X01",'r',85,SECOND,lh=1.2)+28
    a.foot(y,"The proposal tied those extra chips to agreements between governments.","P04, X01, X07, X08, X09, B04, R1ex4, R1ex11, R1ex12",
           "Anthropic, April 30, 2025 · Framework for Artificial Intelligence Diffusion, Federal Register, Jan. 15, 2025.")

def card3():
    a=Card(3)
    big=f"{len(POS)} of {len(ALL)}"
    y=a.highlight(252,big,"bills, rules, executive orders and other measures matched to a public position.","Q03",209,82)
    y=a.wrap(M,y,"Sources include Anthropic, its CEO and one sponsor’s release.","Q03, P01–P11, E01",'b',81,SECOND,lh=1.15)+18
    # Every matched measure first appears in the last seven quarters. Show all seven, even for gaps.
    strips=[r['quarter'] for r in RQ]
    xstr, xtext = 1080, 1525
    assert all(set(p['quarters_named'].split(';'))<=set(strips) for p in POS)
    a.text(M,y,'Measure','b',74,MUTED)
    a.text(xstr,y,'2025','b',72,MUTED)
    a.text(xstr+233,y,'2026','b',72,MUTED)
    a.text(xtext,y,'Public position','b',74,MUTED)
    y+=86
    descriptions={
        'P01':('Chip Security Act','H.R. 3447  ·  S. 1705','Amodei urged passage.\nChip location checks.','B01, E01'),
        'P02':('AI OVERWATCH Act','H.R. 6875  ·  S. 4456','Amodei urged passage.\nChip export licenses.','B02, E01'),
        'P03':('MATCH Act','H.R. 8170  ·  S. 4281','Amodei urged passage.\nChipmaking equipment.','B03, E01'),
        'P04':('Chip export rule','BIS-2025-0001','Recommended stronger\nexport controls.','X07, X08, X09'),
        'P05':('Proposed amendment','H.R. 1 · state AI laws','"respectfully disagreed" with\nthe ten-year moratorium.','T09'),
        'P06':('AI moratorium','Policy position · July 2025','"continue to oppose" limits on\nstates "if the federal\ngovernment fails to act".','T10'),
        'P07':('Federal AI framework','Policy position','A "uniform federal approach\nis preferable".','T11'),
        'P08':('U.S. AI Action Plan','Participation','"aligned" on sharing the\nbenefits of AI widely.',''),
        'P09':('AI use policy','Department of War','Two uses "should not be\nincluded" in its contracts.',''),
        'P10':('Supply chain risk','Designation','Said it would "challenge it\nin court".',''),
        'P11':('S. 3741 · Biosecurity','Nov. 18, 2026','Sen. Cotton’s release listed\nAnthropic as an endorser.','T01–T07, B11'),
    }
    for p in POS:
        code=p['claim_id']
        label,detail,body,refs=descriptions[code]
        a.line(y)
        y+=19
        a.text(M,y,label,'x',76,EMPH if code=='P11' else INK,limit=xstr-M-12)
        a.text(M,y+82,detail,'r',73,SECOND,limit=xstr-M-15)
        a.cite(label+' · '+detail,code+', tables/the_11_positions_found_in_print.tsv')
        qs=p['quarters_named'].split(';')
        for i,q in enumerate(strips):
            x=xstr+54*i+(17 if i>=4 else 0)
            a.d.rectangle((x,y+45,x+44,y+102),fill=ACCENT if q in qs else RULE)
        a.add('strip',xstr,y+45,58,code+'|'+p['group']+'|'+p['quarters_named'])
        yy=a.wrap(xtext,y,body,code+(', '+refs if refs else ''),'b' if code=='P11' else 'r',76,EMPH if code=='P11' else INK,RIGHT-xtext,1.08)
        y=max(yy,y+164)+5
    a.line(y)
    y=a.wrap(M,y+25,"Bars mark report quarters from Q1 2025 to Q3 2026. Amodei linked the House bills. Senate companions share their rows.","E01, P01–P03 and the 11-row table",'r',73,SECOND,lh=1.13)+10
    y=a.wrap(M,y,'Anthropic, Dec. 18, 2026 · "'+EX['X02']+'"',"X02",'r',74,INK,lh=1.12)+14
    a.foot(y,"Other large AI companies’ reports name the same chip bills.","Q03, E01, T01–T07, X02, data/input/BASE_RATE_SAME_BILL_ON_RIVAL_REPORTS.tsv",
           "Senate disclosures · Most sponsors’ releases fell outside the review.")

def card4():
    a=Card(4)
    y=a.wrap(M,260,"First mentions by quarter","Q03, the 52-row table",'h',139,lh=1.08)+30
    y=a.highlight(y,str(len(ALL)),"bills, rules, executive orders and other measures, with companion bills grouped.","Q03",246,90)
    y=a.wrap(M,y,"A public position can predate or follow the first mention.","Q01, P06, T10, P11, T01, T07",'r',86,SECOND,lh=1.2)+25
    def dot(x,y,match):
        if match:
            a.d.ellipse((x-40,y-40,x+40,y+40),outline=EMPH,width=15)
        else:
            a.d.rectangle((x-26,y-26,x+26,y+26),fill=MUTED)
    dot(M+40,y+36,True)
    s=f"{len(POS)} with a public position"
    a.text(M+121,y,s,'b',79,EMPH)
    a.cite(s,"Q03")
    dot(1550,y+36,False)
    s=f"{len(ALL)-len(POS)} without a match"
    a.text(1627,y,s,'b',79,SECOND)
    a.cite(s,"Q03")
    y+=135
    a.line(y)
    y+=41
    x0=1135
    step=(RIGHT-x0)//len(QTRS)
    def center(i):return x0+step*i+step//2
    for i,q in enumerate(QTRS):
        if q.endswith('Q1'):
            n=4 if i<12 else 3
            a.text((center(i)+center(i+n-1))/2,y,q[:4],'x',81,SECOND,'center')
        a.text(center(i),y+110,q[-1],'b',72,MUTED,'center')
    a.text(M,y,"Type of measure",'x',81,SECOND)
    a.text(M,y+110,"Positions / total",'b',74,MUTED)
    y+=196
    kinds=[
        ('CHIPS','Chip exports'),
        ('PREEMPTION','Moratorium or\nfederal framework'),
        ('FRONTIER AI SAFETY AND TRANSPARENCY','Reporting, checks\nand AI safety'),
        ('LIABILITY CLAUSE','Liability clauses'),
        ('OTHER','Other'),
    ]
    origin=y-204
    for k,short in kinds:
        a.line(y)
        rows=[r for r in ALL if r['kind_on_card']==k]
        n=sum(r['bill_or_rule'] in MATCHES for r in rows)
        by_q=defaultdict(list)
        for r in rows: by_q[r['first_quarter']].append(r)
        height=max(156+len(short.splitlines())*89, 58+max(map(len,by_q.values()))*92)
        bottom=y+height
        y0=a.wrap(M,y+34,short,"the 52-row table, kind_on_card",'b',82,INK,x0-M-25,1.13)
        a.text(M,y0+12,f"{n} of {len(rows)}",'x',80,EMPH if n else SECOND)
        a.cite(f"{short} · {n} of {len(rows)}","counts.tsv kind_"+k.lower().replace(' ','_')+" and the corresponding _with_position row")
        for i,q in enumerate(QTRS):
            for j,r in enumerate(by_q[q]):
                name=r['bill_or_rule']
                xx,yy=center(i), y+height//2-46*(len(by_q[q])-1)+92*j
                matched=name in MATCHES
                dot(xx,yy,matched)
                shape='ring' if matched else 'square'
                size=80 if matched else 52
                a.add('mark',xx-size//2,yy-size//2,size,name+'|'+k+'|'+q+'|'+shape)
                MARKS.append((name,k,q,shape,xx,yy,MATCHES.get(name,''),r['issue_lines_in_lda_filings_rows_tsv']))
        y=bottom
    for i in (4,8,12):
        x=x0+step*i
        a.d.rectangle((x-2,origin,x+1,y),fill=RULE)
    a.line(y)
    y=a.wrap(M,y+43,"S. 3741 is the ring in the liability row. The bill’s sponsor, Sen. Cotton, listed Anthropic as an endorser on Nov. 18, 2026.","P11, T01–T07, Q04",'b',84,EMPH,lh=1.17)+30
    a.foot(y,"Two more bills with liability clauses appear under reporting and checks.","L01–L06, Q03, Q04, E01, the 52-row table",
           "69 reports and amendments · Senate disclosures, Q1 2023 to Q3 2026.")

for draw in (card1,card2,card3,card4):
    draw()
assert len(MARKS)==len(ALL) and sum(m[3]=='ring' for m in MARKS)==len(POS)
write('layout.tsv',('card','kind','x','y','size','what'),LAYOUT)
write('record/card_text.tsv',('id','card','text','source'),READING)
write('record/card_marks.tsv',('bill_or_rule','kind_on_card','first_quarter','shape','center_x','center_y','claim_id','issue_lines_in_lda_filings_rows_tsv'),MARKS)
