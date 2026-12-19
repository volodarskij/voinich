import sys,re,itertools
from pathlib import Path
import numpy as np
from collections import defaultdict
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parents[1]/'stage39'))
from source import FILES,read,write
families=[('ckh','cth'),('cph','cfh'),('ch','sh'),('k','t'),('p','f'),('ain','aiin','aiiin')]
which={t:(a[0],a.index(t)) for a in families for t in a}
token=re.compile('|'.join(sorted(which,key=len,reverse=True))+r'|.')
def run(book,mode):
 rng=np.random.default_rng(2026)
 vals=[];groups=[];edges=defaultdict(list);prev=[];examples=[]
 for line in read(book):
  if line.kind!='P0':continue
  by=defaultdict(dict)
  for j,w in enumerate(line.words):
   for t in token.findall(w):
    if t in which:
     f,x=which[t];by[f].setdefault(j,x)
   if re.match('q?o[kt]',w):by['okt'][j]=int(w.lstrip('q')[1]=='t')
  loc={}
  for f,items in by.items():
   groups.append(len(items));last=-1;loc[f]={}
   for j,x in items.items():
    i=len(vals);vals.append(x);prev.append(last);last=i;loc[f][j]=i
  for f,g in itertools.combinations(sorted(loc),2):
   if {f,g}=={'k','okt'}:continue
   for j,i in loc[f].items():
    for h,u in loc[g].items():
     if abs(h-j)>3:continue
     if mode=='clean' and (j==h or g in [k for k in loc if j in loc[k]] or h in loc[f]):continue
     edges[f,g,h-j].append((i,u))
 lens=np.array(groups);base=np.repeat(lens.cumsum()-lens,lens);gid=np.repeat(np.arange(len(lens)),lens)
 vals=np.array(vals);prev=np.array(prev)
 tests=[];blocks=[]
 for key,pairs in sorted(edges.items()):
  a=np.array(pairs)
  for kind in ['state','switch']:
   z=a if kind=='state' else a[(prev[a]>=0).all(1)]
   if len(z)<20:continue
   tests.append(dict(first=key[0],second=key[1],lag=key[2],kind=kind,n=len(z)))
   blocks.append(z)
 start=np.cumsum([0]+list(map(len,blocks[:-1])))
 a,b=np.vstack(blocks).T
 sw=np.repeat([t['kind']=='switch' for t in tests],list(map(len,blocks)))
 def measure(v):
  state=(v>0);change=v!=v[prev]
  same=state[a]==state[b];same[sw]=change[a[sw]]==change[b[sw]]
  return np.add.reduceat(same,start)
 data=[measure(vals)]
 for i in range(1999):
  if mode=='shuffle':
   order=np.argsort(gid+rng.random(len(vals)))
  else:
   shift=(rng.random(len(lens))*lens).astype(int)
   order=base+(np.arange(len(vals))-base+shift[gid])%lens[gid]
  data.append(measure(vals[order]))
 X=np.array(data);sd=X.std(0);Z=abs(X-X.mean(0))/np.maximum(sd,1e-8);mx=Z.max(1)
 for j,t in enumerate(tests):
  t.update(obs=X[0,j],null=X[1:,j].mean(),sd=sd[j],p=(Z[:,j]>=Z[0,j]-1e-8).mean(),pmax=(mx>=Z[0,j]-1e-8).mean())
 write(D/(book+'-'+mode+'.tsv'),sorted(tests,key=lambda t:t['p']))
 print(book,mode,len(tests),sum(sd>0),flush=True)
if __name__=="__main__":
 for mode in ['rotate','shuffle','clean']:
  for book in FILES:run(book,mode)
