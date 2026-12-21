"""Rebuild the evidence tables, reader documentation and chart offline. Python 3.10 or later."""
from pathlib import Path
import argparse
import ast
import collections
import importlib.util
import re
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'build'))
import count,context,detail,docs,forms,routes
from count import check,digest,read

def exact(root,name,bs):
    check((root/name).read_bytes()==bs,'Output differs from '+name)

def table_products(root):
    all_out={}
    for fn in (count.recount,routes.reproduce,detail.reproduce,forms.reproduce,context.reproduce):
        for name,bs in fn(root).items():
            key='tables/'+name
            check(key not in all_out,'Two writers for '+name)
            exact(root,key,bs)
            all_out[key]=bs
    check(set(all_out)=={p.relative_to(root).as_posix() for p in (root/'tables').iterdir() if p.is_file()},'Table inventory')
    for name,bs in docs.reproduce(root).items():
        exact(root,name,bs)
        all_out[name]=bs
    return all_out

def figure_products(root):
    spec=importlib.util.spec_from_file_location('chart',root/'figure/build.py')
    chart=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(chart)
    files=chart.generate(False,root)
    check(set(files)=={'figure.png','essay_marked.png','elements.tsv','record.tsv'},'Chart inventory')
    for name,bs in files.items():
        exact(root,'figure/'+name,bs)
    return {'figure/'+n:b for n,b in files.items()}

def inventory(root):
    files=read(root/'MANIFEST.tsv')
    checks=(root/'SHA256SUMS.txt').read_text(encoding='utf8').splitlines()
    seen=set()
    expected=[]
    for r in files:
        p=r['path']
        check(p not in seen and p not in {'MANIFEST.tsv','SHA256SUMS.txt'},'Repeated path or index in manifest')
        bs=(root/p).read_bytes()
        check(r['sha256']==digest(bs) and int(r['bytes'])==len(bs),'Manifest record '+p)
        expected.append(r['sha256']+'  '+p)
        seen.add(p)
    check(checks==expected and len(checks)>0,'Checksum inventory')
    return seen

def verify_links(root):
    for path in [*root.glob('*.md'),root/'figure/FIGURE.md']:
        body=path.read_text(encoding='utf8')
        for link in re.findall(r'\]\(([^)\n]+)\)',body):
            if link.startswith('https://'):
                continue
            rel,sep,fragment=link.partition('#')
            target=(path.parent/rel) if rel else path
            check(target.is_file(),'Missing link '+link)
            if sep:
                headings=re.findall(r'^#+\s+(.+)$',target.read_text(encoding='utf8'),re.M)
                ids={re.sub(r'[^\w -]','',s.lower()).replace(' ','-') for s in headings}
                check(fragment in ids,'Missing heading '+link)
    for x in read(root/'claims.tsv'):
        check((root/x['source']).is_file(),'Unknown claim source '+x['claim'])
    for folder in ['build','figure']:
        for p in (root/folder).glob('*.py'):
            ast.parse(p.read_bytes(),filename=p.name)

def rebuilt(root,tables_only=False):
    index=inventory(root)
    verify_links(root)
    outputs=table_products(root)
    if not tables_only:
        outputs.update(figure_products(root))
    check(set(outputs)<=index,'Product missing from manifest')
    return outputs

def write_new(path,outputs):
    if path.exists():
        raise FileExistsError('Choose a new destination for the reproduction')
    path.mkdir(parents=True,exist_ok=False)
    for name,bs in outputs.items():
        target=path/name
        target.parent.mkdir(parents=True,exist_ok=True)
        with target.open('xb') as f:
            f.write(bs)
        exact(path,name,bs)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--tables-only',action='store_true',help='Skip rendering. Requires only the Python standard library.')
    ap.add_argument('--out',type=Path,help='Optionally create a new directory containing the reproduced products.')
    a=ap.parse_args()
    outputs=rebuilt(ROOT,a.tables_only)
    if a.out:
        write_new(a.out,outputs)
    print(outputs['tables/totals.tsv'].decode().rstrip())
    print('Reproduced',len(outputs),'files. Each matches the supplied result.')
    if 'figure/figure.png' in outputs:
        print('Chart SHA-256',digest(outputs['figure/figure.png']))

if __name__=='__main__':
    main()
