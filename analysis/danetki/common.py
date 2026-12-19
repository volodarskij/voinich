"""Corpus and statistical routines for quick screens. No network."""
from pathlib import Path
import numpy as np
import csv, json, zipfile, re
from collections import defaultdict, Counter
from functools import lru_cache

B=Path(__file__).resolve().parent
ST=B.parent/'showthrough'
REF=B.parent/'stage30/refs/explorer.zip'
SCANS=B.parent/'stage38/cache'
N=9999
CUT=.003

def read(fn):
    with open(fn,encoding='utf-8') as f:return list(csv.DictReader(f,delimiter='\t'))

def save(fn,rows):
    rows=list(rows)
    if not rows:return
    with open(fn,'w',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys(),delimiter='\t',lineterminator='\n')
        w.writeheader();w.writerows(rows)

def docs():
    with zipfile.ZipFile(REF) as z:
        return sorted([Path(fn).stem for fn in z.namelist() if re.search(r'/folio/f\d+[rv]\.json$',fn)],key=lambda p:(int(p[1:-1]),p[-1]))

@lru_cache(maxsize=6)
def data(p):
    with zipfile.ZipFile(REF) as z:
        return json.loads(z.read('data/v1/folio/'+p+'.json'))

def valid(d):
    return not d['shares_image_with'] and d['panel'] is None

def pages():
    for p in docs():
        d=data(p)
        if valid(d):yield d

def index(d):
    lines=defaultdict(list); glyphs=defaultdict(list)
    for i,w in enumerate(d['words']):
        if d['lines'][w[1]][1]=='P':lines[w[1]].append(i)
    for g in d['glyphs']:glyphs[g[0]].append(g)
    return lines,glyphs

def point(box):
    a,b,c,d=box
    return (a+c)/2,(b+d)/2

def tall(g):
    return int(any(c in g for c in 'ktpf'))

def good(s):
    return bool(s and re.fullmatch('[a-z]+',s))

def role(j,l):
    return int(j==0)+2*int(j==l-1)

def score(tag,obs,null,*,alpha=CUT,twosided=False,threshold=0,n=None):
    if twosided:
        p=(1+int(np.sum(abs(null)>=abs(obs)-1e-10)))/(1+len(null))
        limit=float(np.quantile(abs(null),1-alpha))
    else:
        p=(1+int(np.sum(null>=obs-1e-10)))/(1+len(null))
        limit=float(np.quantile(null,1-alpha))
    return dict(test=tag,n=n,observed=round(float(obs),7),mean=round(float(null.mean()),7),sd=round(float(null.std()),7),
                cutoff=round(limit,7),p=round(p,7),yes=int(p<=alpha and abs(obs)>=threshold))

def sign(tag,weights,seed,num=N,**kw):
    rng=np.random.default_rng(seed)
    values=np.asarray(list(weights),float)
    null=(rng.integers(0,2,(num,len(values)),dtype='int8')*2-1)@values
    return score(tag,values.sum(),null,**kw)

def high_test(tag,groups,seed):
    # For exchangeable groups of flags, the number of successes on target
    # positions is exactly hypergeometric, independently within each group.
    rng=np.random.default_rng(seed); null=np.zeros(N,int)
    obs=tot=pos=cases=0
    for hit,mark in groups:
        a=np.asarray(hit,dtype=int); b=np.asarray(mark,dtype=int)
        count=int(a@b)
        obs+=count; tot+=len(a); pos+=int(a.sum()); cases+=int(b.sum())
        if a.max()==a.min() or b.max()==b.min():null+=count
        else:null+=rng.hypergeometric(int(a.sum()),len(a)-int(a.sum()),int(b.sum()),N)
    return score(tag,obs,null,n=tot),pos,cases

def maps(src='refined.tsv'):
    for row in read(ST/src):
        if row['use']!='1':continue
        n=row['leaf']
        M=np.array([float(row[k]) for k in 'm00 m01 m10 m11 tx ty'.split()]).reshape(3,2)
        yield int(n),data('f'+n+'r'),data('f'+n+'v'),M

def xy(d,x,y,M):
    if M is None: return x,y
    return (d['width']-x)*M[0]+y*M[1]+M[2]

def baseln(line,x):
    b=line[4]
    if not b or b[11]:return None
    if b[5] and b[7]:
        u=(x-b[6])/b[7]
        return b[8]+b[9]*u+b[10]*u*u
    return b[0]+b[1]*x
