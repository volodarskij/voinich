from pathlib import Path
import numpy as np,csv,itertools,math
from collections import Counter,defaultdict
from functools import lru_cache
P=Path(__file__).resolve().parent
globals().update(dict(np.load(P.parent/'states/lines.npz')))
def save(name,h,rows):
 with open(P/(name+'.tsv'),'w') as f:
  w=csv.writer(f,delimiter='\t');w.writerow(h.split());w.writerows(rows)
def fmt(w):return '.'.join(signs[list(w)]) if w else '∅'
def corpus(stage):
 c=Counter()
 for i in np.where(split<stage)[0]:
  w=W[i,:lens[i]];x=X[i,:lens[i]]
  for v in np.split(x,np.flatnonzero(np.diff(w))+1):c[tuple(v)]+=1
 r=[]
 for ix in np.where(split[qpos[:,0]]==stage)[0]:
  l,j=qpos[ix];ind=np.flatnonzero(W[l]==W[l,j]);word=tuple(X[l,ind]);z=j-ind[0];assert word[z]==cols[Y[ix]]
  r.append((word,z,Y[ix],names[l],j+1))
 return c,r
class Auto:
 def __init__(self,c,order):
  self.o=order;d=defaultdict(Counter)
  for w,n in c.items():
   s=(0,)+w+(0,)
   for i in range(1,len(s)):
    for j in range(min(i,order)+1):d[s[i-j:i]][s[i]]+=n
  self.d=d;self.size=sum(map(len,d.values()))
  self.a={}
  for hist in sorted(d,key=len):
   h=d[hist];base=self.a[hist[1:]] if hist else np.ones(len(signs))/len(signs)
   v=base*(4+len(h))
   for k,n in h.items():v[k]+=n
   self.a[hist]=v/v.sum()
 def score(self,w):
  s=(0,)+w+(0,);v=1.
  for i in range(1,len(s)):
   h=s[max(0,i-self.o):i]
   while h not in self.a:h=h[1:]
   v*=self.a[h][s[i]]
  return v
def triples(w):
 for i in range(min(len(w)-1,6)+1):
  for j in range(max(i+1,len(w)-6),len(w)+1):yield w[:i],w[i:j],w[j:]
class Parts:
 def __init__(self,c,limit,kind):
  self.kind=kind;self.limit=limit
  cnt=Counter()
  for w,n in c.items():
   for i in range(len(w)):
    for j in range(i+1,min(i+6,len(w))+1):cnt[w[i:j]]+=n
  self.b=np.array([cnt[(j,)]+1 for j in range(len(signs))],float);self.b[0]=0;self.b/=self.b.sum()
  vocab=[(j,) for j in range(1,len(signs))]+[w for w,n in cnt.most_common() if len(w)>1 and 1 not in w][:limit]
  if kind=='slots':vocab=[()]+vocab
  self.idx={w:i for i,w in enumerate(vocab)};V=len(vocab);self.size=V*(3 if kind=='slots' else 1)
  self.bg=lru_cache(None)(lambda w:math.prod(self.b[x] for x in w))
  raw=np.array([cnt[w]**.7+.01 for w in vocab])
  if kind=='slots':
   raw[0]=raw.sum()/4
   params=np.tile(raw,(3,1));params[1,0]=0;params/=params.sum(1,keepdims=True)
   rows=[];labels=[]
   for z,w in enumerate(c):
    for parts in triples(w):rows.append(parts);labels.append(z)
   ids=np.array([[self.idx.get(t,V) for t in parts] for parts in rows]);labels=np.array(labels)
   bg=np.array([[self.back(i,t) for i,t in enumerate(parts)] for parts in rows])*.12
   weights=np.array(list(c.values()))
   for epoch in range(24):
    main=np.stack([np.r_[.88*params[i],0][ids[:,i]] for i in range(3)],1)
    prob=main+bg;mass=prob.prod(1)
    resp=mass*(weights/np.bincount(labels,mass))[labels]
    for i in range(3):
     v=np.bincount(ids[:,i],resp*main[:,i]/prob[:,i],minlength=V+1)[:V]+.005
     if i==1:v[0]=0
     params[i]=v/v.sum()
   self.prob=params
  else:
   # Exact forward-backward under a geometric prior on number of blocks
   lattice=[]
   for w,n in c.items():
    edges=[[(i,self.idx[w[i:j]]) for i in range(max(0,j-6),j) if w[i:j] in self.idx] for j in range(1,len(w)+1)]
    lattice.append((edges,n))
   p=raw/raw.sum()
   for _ in range(16):
    v=np.full(V,.01);q=p*.55
    for edges,n in lattice:
     f=[1.]
     for e in edges:f.append(sum(f[i]*q[t] for i,t in e))
     b=[0.]*len(edges)+[n/f[-1]]
     for j in range(len(edges),0,-1):
      for i,t in edges[j-1]:
       u=b[j]*q[t];b[i]+=u;v[t]+=u*f[i]
    p=v/v.sum()
   self.prob=p
 def back(self,i,t):
  n=len(t)
  return self.bg(t)*(.4*.6**(n-1) if i==1 else 1/7)
 def part(self,i,t):
  return (.88*self.prob[i,self.idx[t]] if t in self.idx else 0)+.12*self.back(i,t)
 def options(self,w):
  if self.kind=='slots':
   for l,m,r in triples(w):yield self.part(0,l)*self.part(1,m)*self.part(2,r),(l,m,r)
  else:
   for j in range(1,min(6,len(w))+1):
    if w[:j] not in self.idx:continue
    q=self.prob[self.idx[w[:j]]]
    if j==len(w):yield q*.45,(w,)
    else:
     for v,t in self.options(w[j:]):yield q*.55*v,(w[:j],)+t
 def score(self,w):
  if self.kind=='slots':return sum(v for v,_ in self.options(w))
  f=[1.]
  for j in range(1,len(w)+1):f.append(.55*sum(f[i]*self.prob[self.idx[w[i:j]]] for i in range(max(0,j-6),j) if w[i:j] in self.idx))
  return f[-1]*.45/.55
def predict(model,r):
 @lru_cache(None)
 def masked(left,right):
  a=np.array([model.score(left+(k,)+right) for k in cols]);return a/a.sum()
 return np.array([masked(w[:z],w[z+1:]) for w,z,*_ in r])
def metric(q,t):return (q.argmax(1)==t).mean(),-np.log2(q[np.arange(len(t)),t]).mean()
def run(kind):
 c,r=corpus(1);t=np.array([a[2] for a in r]);res=[]
 def make(h):return Auto(c,h) if kind=='auto' else Parts(c,h,kind)
 for h in (range(6) if kind=='auto' else [16,64,256,1024]):
  m=make(h);q=predict(m,r);res.append([h,m.size,*metric(q,t)]);print(kind,res[-1],flush=True)
 best=min(row[3] for row in res);h=next(a[0] for a in res if a[3]<=best+.02)
 save(kind+'_val','parameter entries accuracy bits selected',([*a,int(a[0]==h)] for a in res))
 c,r=corpus(2);m=make(h);q=predict(m,r);np.save(P/(kind+'.npy'),q)
 if kind=='auto':
  save('transitions','history next count probability',((fmt(a),signs[j],n,m.a[a][j]) for a,row in m.d.items() for j,n in row.items()))
 else:
  save(kind+'_rules','role part probability',([i,fmt(w),v[j]] for i,v in enumerate(np.atleast_2d(m.prob)) for w,j in m.idx.items()))
  out=[]
  for w in set(a[0] for a in r):
   opts=sorted(m.options(w),reverse=True)
   assert np.isclose(sum(t[0] for t in opts),m.score(w),rtol=1e-6,atol=1e-25)
   out.append([fmt(w),c[w], ' | '.join(map(fmt,opts[0][1])),opts[0][0]/m.score(w),' | '.join(map(fmt,opts[1][1])) if len(opts)>1 else ''])
  save(kind+'_cuts','word trainCount best posterior second',sorted(out))
P=P/'six'
if __name__=='__main__':
 from multiprocessing import Pool
 with Pool(3) as pool:pool.map(run,['blocks','slots'])
