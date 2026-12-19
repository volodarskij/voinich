import sys,re
from pathlib import Path
import numpy as np
from collections import defaultdict
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parents[1]/'stage39'))
from source import read,write
def run(book):
 rows=[];lines=[];cross=[];inside=[];last=None
 for l in read(book):
  if l.kind!='P0':last=None;continue
  ids=[]
  for j,w in enumerate(l.words):
   m=re.match('^(q?o)([kt])',w)
   if not m:continue
   ids.append(len(rows))
   rows.append(dict(line=l.name,page=l.p,word=w,index=j+1,bit=int(m[2]=='t'),frame=m[1]+'_'+w[m.end():],edge=w[0]+w[-1],pos=min(len(ids),3)))
  if ids and last and last.p==l.p and not l.start and not last.end and lines[-1]:
   cross.append((lines[-1][-1],ids[0],len(last.words)-rows[lines[-1][-1]]['index']+rows[ids[0]]['index']))
  inside.extend((a,b,rows[b]['index']-rows[a]['index']) for a,b in zip(ids,ids[1:]))
  lines.append(ids);last=l
 write(D/(book+'-markers.tsv'),rows)
 bits=np.array([r['bit'] for r in rows]);frames=np.array([r['frame'] for r in rows])
 pairs=[]
 for edges in (inside,cross):
  a,b,g=np.array(edges).T;keep=frames[a]!=frames[b]
  pairs.append((a[keep],b[keep],g[keep]))
 print(book,len(bits),len(lines),[len(a) for a,b,g in pairs])
 weights=np.array([[np.sum(g==i) for i in range(1,7)] for a,b,g in pairs])
 common=weights.min(0);common=common/common.sum()
 windows=[]
 for n in range(3,7):
  x=np.array([s[j:j+n] for s in lines for j in range(len(s)-n+1)])
  windows.append((x,2**np.arange(n)))
 def stats(v):
  out={};rates=[]
  for tag,(a,b,g) in zip(['within','across'],pairs):
   eq=v[a]==v[b];out[tag]=eq.mean()
   rates.append((np.bincount(g,weights=eq)[1:7]/weights[len(rates)])@common)
  out['gap_matched_difference']=rates[0]-rates[1]
  for x,p in windows:
   n=len(p);codes=v[x]@p;c=np.bincount(codes,minlength=2**n)
   out['repeat'+str(n)]=(c@(c-1))//2
   out['constant'+str(n)]=c[0]+c[-1]
   alt=sum(p[::2]);out['alternate'+str(n)]=c[alt]+c[-1-alt]
   if n==3:out['switch_twice_minus_once']=(c[2]+c[5])-(c[1]+c[6])
  return out
 results=[]
 for mode,keys in [('page',['page','edge']),('frame',['page','frame']),('position',['page','edge','pos']),('line',['line']),('line_edge',['line','edge'])]:
  groups=defaultdict(list)
  for i,r in enumerate(rows):groups[tuple(r[k] for k in keys)].append(i)
  groups=[g for g in groups.values() if len(set(bits[g]))>1]
  idx=np.array(sum(groups,[]));lens=list(map(len,groups));base=np.repeat(np.cumsum(lens),lens)
  rng=np.random.default_rng(815);v=bits.copy();s=stats(v);t=[list(s.values())]
  for _ in range(1999):
   v[idx]=bits[idx[np.argsort(base+rng.random(len(idx)))]]
   t.append(list(stats(v).values()))
  t=np.array(t);z=abs(t-t.mean(0))/np.maximum(t.std(0),1e-10);mx=z.max(1)
  for j,name in enumerate(s):
   results.append(dict(mode=mode,movable=len(idx),test=name,obs=t[0,j],null=t[1:,j].mean(),pmax=(mx>=z[0,j]-1e-9).mean()))
 write(D/(book+'-tests.tsv'),results)
for b in ['ZL','IT']:run(b)
