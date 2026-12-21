#!/usr/bin/env python3
"""Recompute every table from the saved register, forms and cited source rows."""
import argparse
from pathlib import Path
import sys
from importlib.util import module_from_spec, spec_from_file_location
from collections import Counter
from datetime import datetime
import re

BUILD=Path(__file__).resolve().parent
ROOT=BUILD.parent
sys.path.insert(0,str(BUILD))
from evidence import government_files,bill_map,require,sha,tsv,read,index,unpack,DIRECT
import additional, compare, detail, ld2_forms, positions, roster, routes

def add(table,part):
    require(not set(table).intersection(part),'Table name repeated')
    table.update(part)

def tables(root):
    sources=government_files(root)
    bills,outputs=bill_map(root)
    forms=ld2_forms.read_forms(root)
    add(outputs,{'tables/'+key:ld2_forms.table_bytes(key,value) for key,value in forms.items()})
    add(outputs,compare.results(root,forms,bills))
    add(outputs,roster.reproduce(root))
    add(outputs,positions.results(root,sources,outputs))
    add(outputs,routes.reproduce(root))
    detail.join_versions(root,outputs)
    add(outputs,detail.forms_check(root,outputs,forms['forms.tsv']))
    add(outputs,detail.context(root,outputs))
    add(outputs,additional.results(root,sources,outputs))
    findings=read(root/'record/filing_notes.tsv')
    require(len(index(findings,'finding_id'))==75,'Disposition count')
    forms_by_id=index(forms['forms.tsv'],'filing_uuid')
    for item in findings:
        uid,tag=item['finding_id'].split('/')
        require(uid in forms_by_id and item['action'] and item['decision'] and tag,'Filing note')
    out=unpack(outputs['tables/time_series.tsv'])
    reports=unpack(outputs['tables/reports.tsv'])
    matches=unpack(outputs['tables/matches.tsv'])
    totals={(r['company'],r['period']):r for r in out}
    for name,period,expected in [('Total','all',(712,23,6,17,4,21)),('Google','all',(134,12,0,6,0,12)),
                 ('Anthropic','all',(41,8,5,8,3,8)),('Amazon','all',(176,1,1,1,1,1)),
                 ('Microsoft','all',(140,2,0,2,0,0)),('Meta','all',(155,0,0,0,0,0)),
                 ('OpenAI','all',(35,0,0,0,0,0)),('Scale AI','all',(31,0,0,0,0,0)),
                 ('Anthropic','2026',(27,8,5,8,3,8)),('Google','2026',(57,6,0,3,0,6))]:
        require(tuple(int(totals[name,period][k]) for k in
                ('reports','any3','all3','house_any3','house_all3','without_labor_any3'))==expected,
                'Report counts '+name+' '+period)
    require(len(matches)==23 and all(int(r['any3']) and r['numbers'] for r in matches), 'Three and four')
    require(len(reports)==712 and sum(int(r['line16']) for r in reports)==2111,'Included Line 16')
    require(max(datetime.fromisoformat(r['posted']) for r in matches).date().isoformat()=='2026-10-20',
            'Posting dates for matching reports')
    require(all(v['proposals']==v['names'] for v in matches),'Compare names with numbers')
    refs=unpack(outputs['tables/references.tsv'])
    require(len({(a['filing_uuid'],a['print_index']) for a in refs})==29, 'Matched issue boxes')
    changes=unpack(outputs['tables/iti_changes.tsv'])
    require(changes[-1]['missing']=='Anthropic' and changes[-1]['in_both']=='79' and
            changes[-1]['added']=='IonQ | Reflection AI','Page comparison')
    return outputs

def render(folder):
    spec=spec_from_file_location('render_'+folder.name,folder/'build.py')
    renderer=module_from_spec(spec)
    spec.loader.exec_module(renderer)
    blobs=renderer.generate()
    require(set(blobs)=={'figure.png','elements.tsv','record.tsv'}, 'Picture result names')
    return {folder.name+'/'+k:data for k,data in blobs.items()}

def files(root):
    return {p.relative_to(root).as_posix():p for p in root.rglob('*')
            if p.is_file() and '__pycache__' not in p.parts}

def check_manifest(root):
    entries=read(root/'MANIFEST.tsv')
    inventory=files(root)
    pins=index(entries,'path')
    sums=''.join(x['sha256']+'  '+x['path']+'\n' for x in entries).encode()
    require(sums==(root/'SHA256SUMS.txt').read_bytes(),'Manifest differs from checksum list')
    require(set(inventory)==set(pins)|{'MANIFEST.tsv','SHA256SUMS.txt'},'File list differs')
    for path,item in pins.items():
        data=inventory[path].read_bytes()
        require(len(data)==int(item['bytes']) and sha(data)==item['sha256'], 'File changed '+path)
    return len(inventory)

def check_files(root,out):
    for path,data in out.items():
        require((root/path).read_bytes()==data,'Rebuilt data differ at '+path)
    require({'tables/'+p.name for p in (root/'tables').iterdir()}=={p for p in out if p.startswith('tables/')},
            'Table names differ')

def check_guide(root,outputs):
    keys=index(read(root/'claims.tsv'),'claim')
    for row in keys.values():
        require((root/row['source']).is_file() and row['statement'] and row['read'],row['claim'])
    for name in ('README.md','LIMITS.md','CHECKS.md','REPRODUCE.md','DATES.md'):
        text=(root/name).read_text(encoding='utf-8')
        for target in re.findall(r'\]\(([^)]+)\)',text):
            if not target.startswith(('https://','#')):
                require((root/target.split('#')[0]).exists(),'Unresolved local link '+target)

def emit(root,outputs,dest):
    target=dest.resolve()
    require(target!=root.resolve() and root.resolve() not in target.parents,'Use a new location outside the source directory')
    if dest.exists():
        existing=files(dest)
        require(set(existing)<=set(outputs),'Other files already present in the requested destination')
        for name,f in existing.items():require(f.read_bytes()==outputs[name],'Different output '+name)
    for name,data in outputs.items():
        path=dest/name
        path.parent.mkdir(parents=True,exist_ok=True)
        if not path.exists():
            with path.open('xb') as f:f.write(data)
        require(path.read_bytes()==data,'Write error '+name)

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--pictures',action='store_true',help='also render both pictures and their record and element tables')
    p.add_argument('--original-lists',type=Path,help='directory containing the three original member lists named YYYY-MM-DD.html')
    p.add_argument('--out',type=Path,help='also write the rebuilt results to a new directory outside this entry')
    a=p.parse_args(argv)
    n=check_manifest(ROOT)
    if a.original_lists:roster.compare_originals(ROOT,a.original_lists)
    out=tables(ROOT)
    nt=len(out)
    if a.pictures:
        for directory in ('figure','comparison_figure'):add(out,render(ROOT/directory))
    check_files(ROOT,out)
    check_guide(ROOT,out)
    if a.out:emit(ROOT,out,a.out)
    print('Matched',n,'files in the entry and',nt,'recomputed tables.')
    print('Lists: 80 then 81 names, 79 common, one omitted and two added.')
    print('Reports: 712 selected, 23 naming at least one and 6 naming all three by bill number.')
    if a.pictures:print('Matched both pictures, their source maps and their element tables.')
    if a.original_lists:print('Matched all three original membership pages.')

if __name__=='__main__':main()
