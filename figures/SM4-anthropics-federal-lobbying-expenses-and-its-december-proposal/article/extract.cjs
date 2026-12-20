#!/usr/bin/env node
// Offline Chrome reflow. Node, Google Chrome or Chromium, Python and Poppler.
// The --reflow mode only needs Node, Chrome and the two archived HTML excerpts.
'use strict';
const fs = require('node:fs'), path = require('node:path'), os = require('node:os');
const {spawn,execFileSync} = require('node:child_process');
const assert = require('node:assert/strict');
const hash = data => require('node:crypto').createHash('sha256').update(data).digest('hex');
const style = {
  paper:'#ffffff', mark:'#c96442', family:'Liberation Serif', width:2700,
  fontSize:112, lineHeight:147, padding:18, underlineWidth:8
};
const pins = [
  '5b305a6c1b8b9bd4e36080be3a810126594ccbc5fd652d19e4c3d766db2fac94',
  'e287f9492b6815a088513da5e9543d299f4e59321d626fe38c2c9117cd569222',
  'b1e2eba4a058edf4955747ed4e7c62c7a3480914634e214b36b4f99e09380ef2'
];
const replay = process.argv[2] === '--reflow';
const [article,essay,print,out] = replay ? [null,null,null,process.argv[4]] : process.argv.slice(2);
assert(out && process.argv.length === (replay ? 5 : 6),
  'Usage: node extract.cjs article.html essay.html print.pdf new_directory OR node extract.cjs --reflow record.json new_directory');
const prior = replay ? JSON.parse(fs.readFileSync(process.argv[3], 'utf8')) : null;
const inputs = replay ? [] : [article,essay,print].map((p,i)=>{
  const data=fs.readFileSync(p);
  assert.equal(hash(data),pins[i], 'Source changed. Check the saved edition before using a new one.');
  return data;
});
function browser() {
  const profile = fs.mkdtempSync(path.join(os.tmpdir(), 'article-proof-'));
  const proc = spawn(process.env.CHROME || 'google-chrome',[
    '--headless','--remote-debugging-pipe','--user-data-dir='+profile,'--no-first-run',
    '--no-default-browser-check','--disable-background-networking','--disable-sync',
    '--disable-component-update','--disable-breakpad','--disable-default-apps',
    '--host-resolver-rules=MAP * ~NOTFOUND','--disable-gpu','--disable-extensions','about:blank'
  ],{stdio:['ignore','ignore','pipe','pipe','pipe']});
  const inflight=new Map();
  let count=0, buffer='', errors='';
  proc.stderr.on('data',d=>{errors+=d.toString()});
  proc.on('error', e=>{throw e});
  proc.on('exit',code=>{
    for(const request of inflight.values()) request.reject(Error('Chrome exited '+code+' '+errors));
    inflight.clear();
  });
  proc.stdio[4].setEncoding('utf8').on('data',d=>{
    const lines=(buffer+d).split('\0'); buffer=lines.pop();
    for(const line of lines){
      const msg=JSON.parse(line), request=inflight.get(msg.id);
      if(!request) continue;
      inflight.delete(msg.id);
      if(msg.error) request.reject(Error(JSON.stringify(msg.error)));
      else request.resolve(msg.result);
    }
  });
  return (method,params={},sessionId)=>new Promise((resolve,reject)=>{
    const id=++count;
    inflight.set(id,{resolve,reject});
    proc.stdio[3].write(JSON.stringify({id,method,params,sessionId})+'\0');
  });
}
// This function runs inside the offline browser. Parse the two saved pages as
// inert DOMs. Only the selected original nodes are attached to the print view.
function extract(a,e,s,prior) {
  const parse=html=>new DOMParser().parseFromString(html,'text/html');
  function originals() {
    const main=parse(a), linked=parse(e);
    const ah=main.getElementById('what-about-our-own-work');
    const eh=linked.getElementById('proposed-principles-for-ai-legislation');
    const section=h=>{
      const nodes=[];
      for(let el=h.nextElementSibling;el && el.tagName!==h.tagName;el=el.nextElementSibling) nodes.push(el);
      return nodes;
    };
    const paras=section(ah).filter(n=>n.matches('p.post-text'));
    if(paras.length!==5) throw Error('Unexpected number of article paragraphs');
    const proposal=paras[3].cloneNode(true);
    const excerpt=document.createRange(), original=paras[0].firstChild;
    excerpt.setStart(original,0); excerpt.setEnd(original,original.data.indexOf('. ')+1);
    const defense=paras[0].cloneNode(false); defense.append(excerpt.cloneContents());
    const ls=section(eh), principles=ls.find(el=>el.matches('ol'));
    const data=(doc,h)=>({
      title:doc.querySelector('h1').textContent, date:doc.querySelector('time').textContent,
      datetime:doc.querySelector('time').getAttribute('datetime'),
      url:doc.querySelector('link[rel="canonical"]').getAttribute('href')+'#'+h.id,
      heading:h.textContent
    });
    const sources={
      article:{...data(main,ah),byline:main.querySelector('[data-article-body] p em').textContent},
      essay:{...data(linked,eh),author:linked.title.split(' — ')[0]}
    };
    const anchor=proposal.querySelector('a');
    const link={label:anchor.textContent,url:anchor.getAttribute('href')};
    if(link.url!==sources.essay.url) throw Error('The article links elsewhere');
    const point2=principles.children[1].textContent;
    const risk=point2.slice(point2.indexOf('The government should'),point2.indexOf(' Included in'));
    const quotes={defense:defense.textContent,proposal:proposal.textContent,
      advocacy:ls.at(-1).textContent,risk_process:risk};
    const fragments={proposal:proposal.outerHTML, defense:defense.outerHTML};
    if(!a.includes(fragments.proposal)) throw Error('The original paragraph markup changed');
    return {sources,link,quotes,fragments};
  }
  const raw=prior||originals();
  const {sources,link,quotes,fragments}=raw;
  // Pass only the two excerpts to the view, preserving the source HTML and link.
  // The complete proposal already passed the byte-for-byte markup test above.
  const proposal=parse(fragments.proposal).querySelector('p');
  const defense=parse(fragments.defense).querySelector('p');
  const sheet=document.createElement('style');
  sheet.textContent='html, body { margin:0; padding:0; background:'+s.paper+' }'+
    'p { box-sizing:border-box; margin:0; width:'+s.width+'px; padding:'+s.padding+'px;'+
    'font:'+s.fontSize+'px/'+s.lineHeight+'px "'+s.family+'",serif; text-wrap:pretty; } p:nth-of-type(2) { text-wrap:balance; }';
  document.head.appendChild(sheet);
  const views={};
  for(const [key,el] of Object.entries({proposal,defense})){
    if(el.textContent!==quotes[key]) throw Error('Excerpt text differs from saved source');
    document.body.append(el);
    const b=el.getBoundingClientRect(), node=el.lastChild;
    const start=node.data.indexOf(key==='proposal'?'government power':'same risks');
    const range=document.createRange();
    range.setStart(node,start); range.setEnd(node,node.length);
    const marks=[];
    for(const r of range.getClientRects()){
      const x=Math.floor(r.left), y=Math.round(r.bottom+4), w=Math.ceil(r.right)-x;
      const line=document.createElement('div');
      Object.assign(line.style,{position:'absolute',left:x+'px',top:y+'px',width:w+'px',
        height:s.underlineWidth+'px',background:s.mark,pointerEvents:'none'});
      document.body.append(line);
      marks.push([x-b.left,y-b.top,w,s.underlineWidth]);
    }
    const lines={};
    const textNodes=document.createTreeWalker(el,NodeFilter.SHOW_TEXT);
    while(textNodes.nextNode()){
      const t=textNodes.currentNode;
      for(let i=0;i<t.length;i++){
        const char=document.createRange();char.setStart(t,i);char.setEnd(t,i+1);
        const r=char.getBoundingClientRect();
        if(r.width) lines[r.y]=(lines[r.y]||'')+char.toString();
      }
    }
    views[key]={clip:{x:b.x,y:b.y,width:b.width,height:b.height,scale:1},
      underline:range.toString(),marks,lines:Object.values(lines).map(x=>x.trim())};
  }
  return {sources,link,quotes,fragments,views};
}
async function run(){
  const send=browser();
  try{
    const {targetId}=await send('Target.createTarget',{url:'about:blank'});
    const {sessionId}=await send('Target.attachToTarget',{targetId,flatten:true});
    const call=(method,params)=>send(method,params,sessionId);
    await call('Network.enable');
    await call('Network.emulateNetworkConditions',{offline:true,latency:0,downloadThroughput:0,uploadThroughput:0});
    await call('Emulation.setDeviceMetricsOverride',{width:style.width,height:2000,deviceScaleFactor:1,mobile:false});
    const args=[inputs[0]?.toString() || "",inputs[1]?.toString() || "",style,prior].map(x=>JSON.stringify(x)).join(',');
    const result=await call('Runtime.evaluate',{expression:'('+extract.toString()+')('+args+')',returnByValue:true});
    if(result.exceptionDetails) throw Error(result.exceptionDetails.exception.description);
    const rec=result.result.value;
    rec.render={...style,chrome:(await send('Browser.getVersion')).product};
    const artifacts=new Map();
    if(!replay) {
      rec.sources.index={sha256:'6b636c638cabae8e7675b79108dca3430d678b48324a1e20e0d8d233f35f8006',
        description:'Saved acquisition index. Times are its read_utc fields.'};
      const rows=fs.readFileSync(path.join(__dirname,'reads.tsv'),'utf8').trimEnd().split('\n').slice(1);
      for(const [i,k] of ['article','essay'].entries()){
        const [row,url,read_utc,status,digest,bytes]=rows[i].split('\t');
        assert.equal(digest,pins[i]);
        assert.equal(Number(bytes),inputs[i].length);
        assert.equal(url,rec.sources[k].url.split('#')[0]);
        assert.equal(status,'200');
        Object.assign(rec.sources[k],{sha256:digest,bytes:Number(bytes),
          index_row:Number(row),read_utc,http_status:Number(status)});
      }
      rec.sources.print={sha256:pins[2],bytes:inputs[2].length,page:4};
      const evidence=JSON.parse(execFileSync(process.env.PYTHON || 'python3',
        ['-I',path.join(__dirname,'print_proof.py'),path.resolve(print)],
        {input:JSON.stringify(rec.quotes),maxBuffer:4*1024*1024}));
      rec.print=evidence.info;
      artifacts.set(rec.print.image,Buffer.from(evidence.png,'base64'));
      rec.locators={};
      for(const [key,source,position] of [
        ['defense','article','Paragraph 1, sentence 1'],
        ['proposal','article','Paragraph 4, in full, including its link'],
        ['risk_process','essay','Item 2, Testing and Auditing, sentence on government authority'],
        ['advocacy','essay','Last paragraph before Voluntary Actions Taken by Anthropic Towards These Principles']
      ]) {
        const buf=inputs[source==='article'?0:1];
        const fragment=key==='proposal' ? rec.fragments[key] : rec.quotes[key];
        const start=buf.indexOf(fragment);
        assert(start>=0 && start<buf.indexOf('</body>'),'Original HTML location missing');
        rec.locators[key]={source,position,bytes:[start,start+Buffer.byteLength(fragment)],
          content:key==='proposal' ? 'HTML paragraph' : 'UTF-8 text'};
      }
    }
    for(const [name,v] of Object.entries(rec.views)){
      assert.equal(v.lines.join(' '),rec.quotes[name]);
      const pic=await call('Page.captureScreenshot',{format:'png',clip:v.clip,captureBeyondViewport:true});
      v.image=name+'.png';
      const data=Buffer.from(pic.data,'base64');
      v.sha256=hash(data);
      artifacts.set(v.image,data);
    }
    fs.mkdirSync(out,{recursive:true});
    if(!replay) artifacts.set('record.json',JSON.stringify(rec,null,2)+'\n');
    for(const [k] of artifacts) assert(!fs.existsSync(path.join(out,k)), 'Output exists: '+k);
    for(const [k,v] of artifacts) {
      fs.writeFileSync(path.join(out,k),v,{flag:'wx'});
      console.log(hash(v),k);
    }
  } finally {
    await send('Browser.close');
  }
}
run().catch(e=>{console.error(e);process.exitCode=1;});
