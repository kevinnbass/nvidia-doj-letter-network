"""Draw a single square card from the original bill and the essay excerpts."""
import argparse
import json
import sys
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageChops

sys.path.insert(0, str(Path(__file__).resolve().parent))
from record import BASE, make, read_table, require, table

PAPER, INK, SECOND, MUTED, HAIR, ACCENT, KEY = (
    '#faf9f5', '#141413', '#4a4843', '#77736a', '#e1dcd0', '#c96442', '#9a3e20')
FACES = {
    'regular': ('inter', 420, 24), 'bold': ('inter', 700, 24),
    'medium': ('inter', 600, 24), 'heading': ('newsreader', 650, 38),
    'display': ('newsreader', 650, 48)
}
SIZE, PAD, GUTTER = 3000, 135, 116
WIDTH = SIZE - 2*PAD
COL = (WIDTH - GUTTER)//2
STARTS = [PAD,SIZE-PAD-COL]
CARD = 'card_californias_proposed_wait.png'


@lru_cache(None)
def font(key, size):
    family, weight, optic = FACES[key]
    f = ImageFont.truetype(BASE/'build'/'fonts'/(family+'.woff2'), size)
    f.set_variation_by_axes([weight if axis['name']==b'Weight' else optic for axis in f.get_variation_axes()])
    return f


def source_image(name):
    """The line break is at the recorded space. Every pixel comes from the continuous original strip."""
    meta=json.loads((BASE/'crops'/(name+'.json')).read_text(encoding='utf-8'))
    source=Image.open(BASE/'crops'/(name+'.png')).convert('RGB')
    br=meta['split_px']
    left,right=meta['mark_px']
    require(0<left<right<source.width and (right<br or br<left),'Highlight crosses a word break')
    alpha=Image.blend(Image.new('RGB',source.size,'white'),Image.new('RGB',source.size,ACCENT),0.30)
    film=Image.new('RGB',source.size,'white')
    rect=(left,8,right,source.height-4)
    film.paste(alpha.crop(rect), rect)
    marked=ImageChops.multiply(source,film)
    box=Image.new('RGB',(max(br,source.width-br)+48, source.height*2+78),'white')
    box.paste(marked.crop((0,0,br,source.height)),(24,19))
    box.paste(marked.crop((br,0,source.width,source.height)),(24,source.height+53))
    return box.resize((COL,round(COL*box.height/box.width)),Image.Resampling.LANCZOS),meta


class Card:
    def __init__(self, out):
        self.im=Image.new('RGB',(SIZE,SIZE),PAPER)
        self.d=ImageDraw.Draw(self.im)
        self.out=out
        self.values=make(out)
        self.labels={}
        self.used=[]
        self.elements=[]
        self.layout=[]
        for row in read_table(BASE/'build/labels.tsv'):
            self.labels[row['id']]=(row['kind'],row['wording'].format_map(self.values),row['record_ids'])

    def content(self,key):
        self.used.append(key)
        return self.labels[key][1]

    def note(self,key,text,x,y,w,h,size=0):
        require(x>=PAD and x+w<=SIZE-PAD and y>=0,'Horizontal overflow in '+key)
        self.layout.append([key, x, y, w, h, size, text])

    def bar(self, x,y,w,h, color=HAIR):
        self.d.rectangle((x,y,x+w-1,y+h-1),fill=color)

    def label(self,key,x,y,w,style,size,color=INK,step=0,align='left'):
        text=self.content(key)
        fnt=font(style,size)
        lines=[]
        current=''
        for word in text.split(' '):
            candidate=(current+' '+word).lstrip()
            if fnt.getlength(candidate)>w and current:
                lines.append(current)
                current=word
            else:
                current=candidate
        lines.append(current)
        require(step or len(lines)==1, 'Label too wide '+key+' '+str(fnt.getlength(text)))
        for line in lines:
            bounds=fnt.getbbox(line,anchor='lt')
            if key in ('tag','right'):
                tracking=7
                tw=round(sum(fnt.getlength(t) for t in line)+tracking*(len(line)-1))
                lx=x if align=='left' else x+w-tw
                dx=lx
                for t in line:
                    self.d.text((round(dx),y+round(size*0.75)),t,font=fnt,fill=color,anchor='ls')
                    dx+=fnt.getlength(t)+tracking
                self.note(key,line,lx,y,tw,round(size*0.8),size)
                continue
            lx=x if align=='left' else x+w-bounds[2]
            self.d.text((lx,y),line,font=fnt,fill=color,anchor='lt')
            self.note(key,line,lx,y,bounds[2],bounds[3],size)
            y+=step
        self.elements.append([key,self.labels[key][0],text,text if key.endswith('value') else '',self.labels[key][2]])
        return y

    def crop(self,key,x,y):
        name=self.content(key)
        strip,meta=source_image(name)
        self.im.paste(strip,(x,y))
        self.note(key,meta['text'],x,y,*strip.size)
        self.elements.append([key,'marked crop',meta['text'],meta['marked'],self.labels[key][2]])
        return y+strip.height

    def para(self,key,y,size,step,bold,accent=()):
        text=self.content(key)
        groups=[('regular',INK)]*len(text.split())
        tokens=text.split()
        for phrase,face,color in [(bold,'bold',INK)]+[(s,'bold',KEY) for s in accent]:
            p=phrase.split()
            start=next(i for i in range(len(tokens)) if tokens[i:i+len(p)]==p)
            groups[start:start+len(p)]=[(face,color)]*len(p)
        words=[]
        width=0
        rows=[]
        for token,(face,color) in zip(tokens,groups):
            f=font(face,size)
            extent=f.getlength(token)
            space=f.getlength(' ')
            if words and width+extent>WIDTH:
                rows.append(words)
                words=[]
                width=0
            words.append((token,face,color,round(width)))
            width+=extent+space
        rows.append(words)
        for row in rows:
            for word,face,color,dx in row:
                self.d.text((PAD+dx,y+round(size*0.79)),word,anchor='ls',font=font(face,size),fill=color)
            last,face,color,dx=row[-1]
            self.note(key,' '.join(v[0] for v in row),PAD,y,dx+round(font(face,size).getlength(last)),size,size)
            y+=step
        self.elements.append([key,'row',text,' | '.join([bold,*accent]),self.labels[key][2]])
        return y

    def draw(self):
        self.label('tag',PAD,72,WIDTH,'medium',73,MUTED)
        self.label('right',PAD,72,WIDTH,'medium',73,MUTED,align='right')
        self.bar(PAD,165,WIDTH,4)
        y=self.label('headline',PAD,208,WIDTH,'heading',148,step=150)
        y+=22
        bottom=[]
        for x,n in zip(STARTS,('bill','essay')):
            self.label(n+'name',x,y,COL,'bold',108)
            self.label(n+'date',x,y+117,COL,'medium',77,SECOND)
            self.bar(x,y+217,16,194,ACCENT)
            self.label(n+'value',x+64,y+227,COL-64,'display',189,INK)
            self.crop(n+'crop',x,y+445)
            bottom.append(self.label(n+'rule',x,y+716,COL,'regular',84,SECOND,step=97))
        y=max(bottom)+22
        self.bar(SIZE//2-2,530,4,y-568)
        for k,bold,accent in [
            ('who','Who would wait under '+self.values['bill']+'?',('over '+self.values['threshold'],)),
            ('when','The rule would start',()),
            ('allowed','During the wait,',()),
            ('paused','It could not',('materially improve',))]:
            self.bar(PAD,y,WIDTH,4)
            y=self.para(k,y+31,83,95,bold,accent)+23
        self.bar(PAD,y,WIDTH,4)
        y=self.label('caveat',PAD,y+31,WIDTH,'medium',70,SECOND,step=89)
        y=self.label('credit',PAD,y+3,WIDTH,'regular',70,MUTED,step=84)
        require(sorted(self.used)==sorted(self.labels),'Unused or repeated label')
        table(self.out/'layout.tsv',('id','x','y','width','height','font_px','text'),self.layout)
        require(y<=SIZE-45,'Vertical overflow')
        self.im.save(self.out/CARD)
        table(self.out/'elements.tsv',('id','kind','text','emphasis','record_ids'),self.elements)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,required=True)
    opts=parser.parse_args()
    if opts.out.resolve()==BASE:
        parser.error('Select a separate output directory')
    opts.out.mkdir(parents=True,exist_ok=True)
    Card(opts.out).draw()
    print('Rebuilt record.tsv, elements.tsv, layout.tsv and '+CARD)


if __name__=='__main__':
    main()
