from source import *
from dataclasses import dataclass
import numpy as np
from itertools import product,groupby
D=B/'edge'
T=('iin','in','r','l')
@dataclass
class Token:
 id:str
 group:str
 block:str
 stratum:tuple
 target:str
 base:str
 end:int
 left:str
 right:str
 short:int=0
def corpus(book='ZL',join=False):
 rows=read(book,join)
 idx={(r.p,r.line):r for r in rows}
 bb={p:fol(p)['bifolio'] for p in set(r.p for r in rows)}
 for x in rows:
  if x.kind not in ('P0','P1') or x.end or len(x.words)<5:continue
  y=idx.get((x.p,x.line+1))
  for j,w in enumerate(x.words):
   if j==0 or '<' in ''.join(x.cuts[j-1:j+1]):continue
   hit=re.fullmatch('(.*a)(iin|in|r|l|m)',w)
   if not hit: continue
   end=int(j==len(x.words)-1)
   right=(y.words[0] if y and y.kind in ('P0','P1') and not y.start else '') if end else x.words[j+1]
   yield Token(x.name+'.w'+str(j+1),bb[x.p],x.q,(x.lang,x.ill,x.hand),hit[2],hit[1],end,x.words[j-1],right)

def stream(w):
 if not w:return []
 return [(1,w[:1]),(2,w[:2]),(3,w)]
def features(x,side):
 for d in side:
  word=x.left[::-1] if d=='L' else x.right
  yield [(d,i,w) for i,w in stream(word)]
class Fit:
 def __init__(self,src,side,group):
  self.side=side
  self.group=group
  self.stats=defaultdict(Counter)
  for t in src:
   g=getattr(t,group)
   for keys in features(t,side):
    if not keys:continue
    for f in [(keys[0][0],)]+keys:
     self.stats[None,f][t.target]+=1
     self.stats[g,f][t.target]+=1
 def score(self,x,options):
  g=getattr(x,self.group)
  tot=np.zeros(len(options))
  for keys in features(x,self.side):
   if not keys:return None
   def counts(f):
    a=self.stats[None,f];b=self.stats[g,f]
    return np.array([a[t]-b[t] for t in options],dtype=float)
   c=counts((keys[0][0],))
   if min(c)==0:return None
   prior=p=c/sum(c)
   for f in keys:
    z=counts(f)+10*p
    p=z/sum(z)
   tot+=np.log2(p/prior)
  return tot
def wstat(v):
 return float(v>1.e-10)+.5*float(abs(v)<=1.e-10)
def agg(obs,alpha=.025):
 if not obs:return [0,0,0,'','','']
 by=defaultdict(list)
 for q,b,v in obs:by[q,b].append(v)
 q=sorted(set(q for q,_ in by))
 a=np.array([[sum(np.mean(v) for (k,_),v in by.items() if k==j),sum(k==j for k,b in by)]for j in q])
 rng=np.random.default_rng(353501)
 b=rng.integers(len(q),size=(4999,len(q)))
 lo,hi=np.quantile(((a[:,0][b]).sum(axis=1)/(a[:,1][b]).sum(axis=1)),[alpha,1-alpha])
 return [len(obs),len(by),len(q),*[round(v,5)for v in [sum(a[:,0])/len(by),lo,hi]]]
def edge():
 pairs=[];direct=[];choice=[];log=[];keep=[]
 for setting in ['default','IT','join','quire','broad']:
  src=list(corpus('IT' if setting=='IT' else 'ZL',setting=='join'))
  test=[t for t in src if t.base=='da']
  assert all(len(set(t.block for t in test if t.group==g))==1 for g in set(t.group for t in test))
  if setting=='default':write(D/'cases.tsv',[vars(x)for x in test])
  for side in ['L','R','LR']:
   fit=Fit([t for t in (src if setting=='broad' else test) if not t.end and t.target in T],side,'block' if setting=='quire' else 'group')
   for end in [0,1]:
    strata=defaultdict(lambda:defaultdict(list))
    for x in test:
     if x.end!=end:continue
     v=fit.score(x,T)
     if v is None:continue
     strata[x.block,x.group,x.stratum][x.target].append((x,v))
     if setting=='default':
      log.append(dict(side=side,id=x.id,target=x.target,end=x.end,left=x.left,right=x.right,**dict(zip(T,np.round(v,6)))))
    tab=dict(run=setting,side=side,end=end)
    for t in T+('m',):
     z=[(q,b,v) for (q,b,s),a in strata.items() for x,v in a[t]]
     mean=np.mean([v for _,_,v in z],axis=0)
     centers=defaultdict(list)
     for q,b,v in z:centers[q,b].append(v)
     bm=np.mean([np.mean(a,axis=0) for a in centers.values()],axis=0)
     choice.append(dict(**tab,actual=t,n=len(z),guess=T[np.argmax(mean)],**dict(zip(T,np.round(mean,5))),bi_guess=T[np.argmax(bm)],**{'bi_'+k:round(v,5)for k,v in zip(T,bm)}))
     for i in range(1,4):
      d=[(q,b,v[0]-v[i]) for q,b,v in z]
      direct.append(dict(**tab,actual=t,comparison='iin-'+T[i],**dict(zip('n bi q score lo hi'.split(),agg(d,.025/3)))))
    for t in ('iin','m'):
     ab=[]
     for (q,b,s),a in strata.items():
      for i,u in enumerate(T[1:],1):
       for (x,v),(y,w) in product(a[t],a[u]):
        d=v[0]-v[i]-(w[0]-w[i])
        ab.append((q,b,wstat(d)))
        if setting=='default':
         keep.append(dict(**tab,actual=t,other=u,a=x.id,b=y.id,delta=round(d,5),credit=wstat(d)))
     pairs.append(dict(**tab,actual=t,**dict(zip('pairs bi q acc lo hi'.split(),agg(ab)))))
 write(D/'pairs.tsv',pairs);write(D/'scores.tsv',log);write(D/'detail.tsv',keep)
 write(D/'preference.tsv',choice);write(D/'effects.tsv',direct)
if __name__=='__main__':edge()
