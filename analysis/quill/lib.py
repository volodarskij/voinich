"""Common inputs. Indices within rows are one-based in outputs."""
from pathlib import Path
import collections,csv,hashlib,io,itertools,json,math,os,re,sys,zipfile
from collections import defaultdict, Counter
from functools import lru_cache
import numpy as np
B=Path(__file__).resolve().parent
A=B.parent
REF=A/'stage30/refs/explorer.zip'
CACHE=A/'stage38/cache'
sys.path.insert(0,str(A/'stage30'))
import iv
def tsv(name,rows,keys=None):
    if isinstance(name,str):name=B/name
    name.parent.mkdir(exist_ok=True,parents=True)
    rows=iter(rows)
    if keys is None:
        first=next(rows)
        keys=list(first)
        rows=itertools.chain([first],rows)
    if isinstance(keys,str): keys=keys.split()
    with name.open('w',encoding='utf-8',newline='') as f:
        out=csv.DictWriter(f,fieldnames=keys,delimiter='\t',lineterminator='\n')
        out.writeheader();out.writerows(rows)

def read(name):
    if isinstance(name,str):name=B/name
    with name.open(encoding='utf-8') as f:return list(csv.DictReader(f,delimiter='\t'))
def sha(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()
def mark(*files):
    d=B/'design'
    with (d/'hashes').open('a') as f:
        for i in files:
            path=d/i
            f.write(sha(path)+'  '+path.relative_to(B).as_posix()+'\n')
def numeric(p):
    m=re.match('f([0-9]+)([rv].*)',p)
    return (int(m[1]),m[2]) if m else (9999,p)
@lru_cache(maxsize=1)
def allpages():
    with zipfile.ZipFile(REF) as z:
        return sorted([Path(f).stem for f in z.namelist() if re.search(r'/folio/f[0-9]+[rv]\d?\.json$',f)],key=numeric)
@lru_cache(maxsize=8)
def data(p):
    with zipfile.ZipFile(REF) as z:return json.loads(z.read('data/v1/folio/'+p+'.json'))
def solo(d):return not d['shares_image_with'] and d['panel'] is None
def photo(p):
    for folder in (CACHE,A/'vectors/scans',B/'source/cache'):
        file=folder/(p+'.jpg')
        if file.is_file():return file
    return B/'source/cache'/(p+'.jpg')
def pages(onlysolo=True,onlycached=False,qs=None):
    for p in allpages():
        d=data(p)
        if onlysolo and not solo(d):continue
        if onlycached and not photo(p).exists():continue
        if qs and d['quire'] not in qs:continue
        yield d
def index(d):
    wrows=defaultdict(list); wg=defaultdict(list); gg=defaultdict(list)
    for k,w in enumerate(d['words']):
        if d['lines'][w[1]][1]=='P':wrows[w[1]].append(k)
    for i,g in enumerate(d['glyphs']):
        wg[g[0]].append(i);gg[d['words'][g[0]][1]].append(i)
    return wrows,wg,gg
def checkb(line):
    b=line[4]
    return b and b[4] and not b[11]
def base(line,x):
    b=line[4]
    if b[5] and b[7]:
        u=(x-b[6])/b[7]
        return b[8]+b[9]*u+b[10]*u*u
    return b[0]+b[1]*x
def good(w):return w and re.fullmatch('[a-z]+',w)
def shared(w):return bool(good(w[3]) and w[3]==w[4])
def clipurl(d,box):
    x,y,r,b=[int(round(x)) for x in box]
    x=max(0,x);y=max(0,y);r=min(d['width'],r);b=min(d['height'],b)
    return f"{d['service']}/{x},{y},{r-x},{b-y}/full/0/default.jpg"
def hashgroup(key):
    return int(hashlib.sha256(str(key).encode('utf-8')).hexdigest()[:10],16)
def output(txt):print(txt,flush=True)
def mixdev(q):return 'pilot' if q in ('A','M') else 'T' if q=='T' else 'extra'
if __name__=='__main__':
    manifest=[]
    for d in pages(False):
        p=d['folio'];f=photo(p)
        g=Counter(g[1] for g in d['glyphs'])
        manifest.append(dict(p=p,q=d['quire'],sheet=d['bifolio'],hand=d['hand'],lang=d['language'],section=d['section'],panel=int(not solo(d)),
                             width=d['width'],height=d['height'],url=d['service']+'/full/full/0/default.jpg',sha=sha(f) if f.is_file() else '-',
                             words=len(d['words']),ch=g['ch'],sh=g['sh']))
    tsv('source/pages.tsv',manifest)
    print(len(manifest),sum(r['sha']!='-' for r in manifest),Counter((r['q'],r['panel'])for r in manifest))
    print(sum(r['ch'] for r in manifest),sum(r['sh'] for r in manifest))
    for k in ['quire','language','hand']:print(k,Counter(str(d[k]) for d in pages()))
    print('single pages not cached', [r['p']for r in manifest if not r['panel'] and r['sha']=='-'])
    print('file conditions',Counter((g[3],g[1]) for d in pages()for g in d['glyphs'] if g[1] in ['ch','sh']))
