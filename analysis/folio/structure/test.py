from pathlib import Path
import numpy as np
import sys,re
from collections import defaultdict
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parents[1]/'stage39'))
from source import fol,load,write,read,FILES
def run(book):
 rows=defaultdict(list)
 for r in read(book):
  if r.kind=='P0':rows[r.p].extend(filter(bool,r.words))
 pos={p:(ord(x)-65)//2+1 for p,x in re.findall(r'^<(f\d+r)>.*?\$P=([A-Z])',FILES[book].read_text(),re.M)}
 data=[];groups=defaultdict(list)
 for d in load(D.parent/(book+'.tsv')):
  p=d['page']
  if d['paired']!='1' or p[-1]!='r':continue
  b=fol(p)['bifolio'];assert b==fol(p[:-1]+'v')['bifolio']
  groups[tuple(d[k] for k in ('quire','language','hand','illustration'))].append(len(data))
  w=rows[p]+rows[p[:-1]+'v'];t=''.join(w)
  data.append(dict(n=int(p[1:-1]),q=d['quire'],pos=pos[p],b=b,words=len(w),chars=len(t),**{x:t.count(x)/len(t) for x in 'mdh'},o=sum(x.startswith('o') for x in w)/len(w)))
 write(D/(book+'.tsv'),data)
 n,q,pos,b=[np.array([d[k] for d in data]) for k in ['n','q','pos','b']]
 X=np.sqrt([[d[k] for k in 'mdho'] for d in data])
 rng=np.random.default_rng(408)
 P=np.tile(np.arange(len(n)),(20000,1))
 G=[];pairs=[]
 for g in groups.values():
  g=np.array(g)
  X[g]-=X[g].mean(0)
  if len(g)<3:continue
  G.extend(g)
  P[1:,g]=g[rng.random((len(P)-1,len(g))).argsort(1)]
  pairs.extend((i,j) for i in g for j in g if i<j and b[i]==b[j])
 X/=X[G].std(0)
 Z=X[P]
 print(book,len(G),len(pairs))
 scores={}
 for name,v in [('number',n),('position',pos),('depth',np.array([int(x[1:]) for x in b]))]:
  a=v.astype(float)
  for g in groups.values():
   a[g]-=a[g].mean() if len(g)>=3 else a[g]
  scores[name]=((a@Z)**2).sum(1)
 for k in range(2,13):
  scores['mod'+str(k)]=sum(((np.asarray(n%k==j,dtype=float)[G]@Z[:,G])**2).sum(1) for j in range(k))
 for name,v in [('slot',pos),('layer',[int(x[1:]) for x in b])]:
  v=np.array(v)
  scores[name]=sum((Z[:,[i for i in G if v[i]==j]].sum(1)**2).sum(1) for j in set(v))
 for name,ps in [('sheet',pairs),('far',[(i,j) for i,j in pairs if pos[j]-pos[i]>1])]:
  i,j=np.array(ps).T
  dist=((Z[:,i]-Z[:,j])**2).mean(1)
  print(name,len(ps),'actual/control',dist[0].mean(),dist.mean(),list(map(str,b[i])))
  scores[name]=-dist.mean(1)
  for k,x in enumerate('mdho'):scores[name+x]=-dist[:,k]
 R=np.array(list(scores.values()))
 T=(R-R.mean(1,keepdims=True))/R.std(1,keepdims=True)
 result=[]
 for name,s,t in zip(scores,R,T):
  result.append(dict(test=name,z=round(t[0],3),p=np.mean(s>=s[0]-1e-9),p_max=np.mean(T.max(0)>=t[0]-1e-9)))
 write(D/(book+'-tests.tsv'),result)
 print(sorted(result,key=lambda d:d['p'])[:4])
 # Exchange only second halves of comparable complete sheets, preserving first/second half.
 for far in [False,True]:
  blocks=defaultdict(list)
  for i,j in pairs:
   if not far or pos[j]-pos[i]>1:blocks[next(k for k,g in groups.items() if i in g)].append((i,j))
  ds=[]; hits=0; expected=0
  for ps in blocks.values():
   if len(ps)<2:continue
   i,j=np.array(ps).T
   dist=((X[i,None]-X[j])**2).sum(2)
   hits+=int(sum(dist.argmin(1)==np.arange(len(i))))
   expected+=1
   J=np.tile(j,(len(P),1));J[1:]=j[rng.random((len(P)-1,len(j))).argsort(1)]
   ds.append(((X[i]-X[J])**2).mean(2))
  print("nearest",hits,expected)
  y=np.hstack(ds)
  print('half shuffle',far,y.shape[1],y[0].mean(),y.mean(),np.mean(y.mean(1)<=y[0].mean()+1e-9))
for book in FILES:run(book)
