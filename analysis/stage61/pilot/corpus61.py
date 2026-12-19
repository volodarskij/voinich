"""Corpus with versioned source files and indices. All offsets are zero-based."""
from collections import defaultdict
from pathlib import Path
import csv, html, hashlib, re, json, sys
from fetch import items
BASE=Path(__file__).resolve().parent
PROJECT=BASE.parents[1]
OUT=BASE/'out'
OUT.mkdir(exist_ok=True)
sys.path.insert(0,str(BASE.parent/'stage30'))
import iv
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def save(name,rows,fields=None):
    rows=list(rows)
    with (OUT/name).open('w',encoding='utf-8',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=fields or list(rows[0]), delimiter='\t',lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
def tokens(t): return re.findall(r'[^\W\d_]+',t.lower())
def historic():
    src=BASE.parent/'stage31/historical/articles.json'
    lib={r['id']:tokens(r['text']) for r in json.loads(src.read_text())}
    manifest=[]
    def record(name,path,url,revision,n):
        manifest.append(dict(id=name,file=str(path.relative_to(PROJECT)),url=url,revision=revision,words=n,sha256=digest(path)))
    record('macer',src,'https://la.wikisource.org/wiki/De_viribus_herbarum',272959,sum(map(len,lib.values())))
    for name,url in items():
        path=BASE/'sources'/(name+'.html')
        if not path.exists():
            continue
        raw=path.read_text()
        rev=re.search('"wgRevisionId":(\\d+)',raw)[1]
        text=raw.split('id="mw-content-text"')[1].split('<!--')[0].split('<ol class="references"')[0]
        text=re.sub(r'<sup\b[^>]*>.*?</sup>','',text,flags=re.S)
        paras=re.findall(r'<(p|dd)(?: [^>]*)?>(.*?)</\1>',text,re.S)
        words=tokens(html.unescape(re.sub(r'<[^>]+>','', ' '.join(p for _,p in paras if 'Re-review this revision' not in p))))
        record(name,path,url,rev,len(words))
        if len(words)>=64: lib[name]=words
    save('sources.tsv',manifest)
    return lib
def control():
    lib={}; rows=[]
    for name in ('latin','italian','german','french','english','spanish'):
        path=PROJECT/'data/ref'/(name+'.txt')
        lib[name]=tokens(path.read_text())
        rows.append(dict(name=name,words=len(lib[name]),sha256=digest(path)))
    save('references.tsv',rows)
    return lib
def book(v):
    pages=defaultdict(list)
    for r in iv.read(v[:2],join=v.endswith('+')):
        if r.kind.startswith('P'):
            pages[r.p].append((r.name,r.words))
    return pages
def stream(rows):
    return [w for _,line in rows for w in line], [f'{name}:{i+1}' for name,line in rows for i in range(len(line))]
if __name__=='__main__':
    for bank in (historic(),control()):
        print(len(bank),sum(map(len,bank.values())))
    for v in ['ZL','IT','ZL+']:
        p=book(v)
        print(v,len(p),sum(len(stream(r)[0]) for r in p.values()))
