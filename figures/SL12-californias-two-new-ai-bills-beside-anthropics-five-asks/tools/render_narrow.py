#!/usr/bin/env python3
"""render_narrow.py (round tool, adapted from listed_bills_card_round1/tools/render_list_page.py): renders a saved copy of a
company page (kept outside the entry) in headless Chrome with the network blocked, at a narrow window, and returns the page's
pixels and the boxes of one sentence's printed lines and of its marked words, read from the browser's own layout
(Range.getClientRects).
  python3 -I -B tools/render_narrow.py <saved.html> <scratch folder> <keys.json>
keys.json: {"s1": <the sentence as the page prints it>, "m1": <marked words>, ...}
Writes <scratch>/page.png and <scratch>/boxes.json. The saved copy is not changed: a copy in scratch gets one script appended
that reports the boxes in document.title (title text is not laid out)."""
import json, os, re, subprocess, sys, html
SRC, SCR, KEYS = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(SCR, exist_ok=True)
WIN_W, WIN_H, DSF = 520, 9000, 3
JS = r"""<script>(function(){
function go(){
 var w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT,null);var n,all=[],txt='';
 while(n=w.nextNode()){all.push([n,txt.length]);txt+=n.nodeValue;}
 var S1AT=0;function rng(s,from){var re=new RegExp(s.replace(/[.*+?^${}()|[\]\\]/g,'\\$&').split(' ').join('\\s+'),'g');re.lastIndex=from||0;var mm=re.exec(txt);if(!mm)return null;var i=mm.index;if(!from)S1AT=i;var j=i+mm[0].length;var r=document.createRange();
  for(var k=0;k<all.length;k++){var a=all[k],L=a[0].nodeValue.length;if(i>=a[1]&&i<=a[1]+L){r.setStart(a[0],i-a[1]);break;}}
  for(var k=0;k<all.length;k++){var a=all[k],L=a[0].nodeValue.length;if(j>=a[1]&&j<=a[1]+L){r.setEnd(a[0],j-a[1]);break;}}
  var out=[];var rs=r.getClientRects();for(var q=0;q<rs.length;q++){var b=rs[q];if(b.width>0.5)out.push([b.left+scrollX,b.top+scrollY,b.right+scrollX,b.bottom+scrollY]);}return out;}
 var res={}; var K=%s; res.s1=rng(K.s1,0);var at=S1AT;for(var key in K){if(key!=='s1')res[key]=rng(K[key],key.charAt(0)==='m'?at:0);}
 var r0=res.s1; if(r0&&r0.length){var el=document.elementFromPoint(r0[0][0]+2,r0[0][1]-scrollY+2);
 if(el){var bb=el.getBoundingClientRect();res.block=[bb.left+scrollX,bb.top+scrollY,bb.right+scrollX,bb.bottom+scrollY];res.block_tag=el.tagName;}}
 res.doc=[document.documentElement.scrollWidth,document.documentElement.scrollHeight];
 document.title='BOXES'+JSON.stringify(res);}
if(document.readyState==='complete')go();else window.addEventListener('load',go);})();</script>"""
keys = json.load(open(KEYS, encoding='utf-8'))
raw = open(SRC, encoding='utf-8').read()
i = raw.rfind('</body>')
page = raw[:i] + JS % json.dumps(keys) + raw[i:] if i >= 0 else raw + JS % json.dumps(keys)
cp = os.path.join(SCR, 'page_with_box_script.html'); open(cp, 'w', encoding='utf-8').write(page)
prof = os.path.join(SCR, 'chrome_profile')
os.environ['HOME'] = os.path.join(SCR, 'home'); os.makedirs(os.environ['HOME'], exist_ok=True)
base = ['google-chrome', '--headless=new', '--no-sandbox', '--disable-crash-reporter', '--disable-breakpad', '--disable-gpu', '--no-first-run', '--user-data-dir=' + prof,
        '--host-resolver-rules=MAP * ~NOTFOUND , EXCLUDE localhost', '--proxy-server=http://127.0.0.1:9', '--proxy-bypass-list=<-loopback>',
        '--hide-scrollbars', f'--window-size={WIN_W},{WIN_H}', f'--force-device-scale-factor={DSF}', '--virtual-time-budget=4000']
dom = subprocess.run(base + ['--dump-dom', 'file://' + cp], capture_output=True, text=True, timeout=120).stdout
m = re.search(r'<title>BOXES(.*?)</title>', dom, re.S)
if not m:
    raise SystemExit('the page did not report its boxes')
boxes = json.loads(html.unescape(m.group(1)))
if not boxes.get('s1'):
    raise SystemExit('sentence not found on the rendered page')
subprocess.run(base + ['--screenshot=' + os.path.join(SCR, 'page.png'), 'file://' + cp], capture_output=True, timeout=120, check=True)
boxes.update(window=[WIN_W, WIN_H], device_scale_factor=DSF, how=('the saved copy rendered by headless Google Chrome (network blocked: every host name '
             'resolves to nothing; the page\'s own fonts and images not loaded unless held in the copy), window %d px wide, device scale %d' % (WIN_W, DSF)))
json.dump(boxes, open(os.path.join(SCR, 'boxes.json'), 'w'), indent=1)
print(json.dumps({k: (len(v) if isinstance(v, list) else v) for k, v in boxes.items() if k != 'how'}))
