"""Exploration only. Hold source text fixed. Shuffle *which second token* follows each
first token among edges in the manuscript. This is a conditional null on ordered pairs."""
from links import *
import numpy as np
def run():
 L=[];tops=[]
 for ed,join in product(FILES,[0,1]):
  R=[r for r in read(ed,join) if r.kind in ('P0','P1') and r.q=='T']
  W=defaultdict(set)
  for r in R:
   for w in set(r.words):
    if len(w)>=5:W[w[-5:]].add((w,r.p))
  @lru_cache(None)
  def opts(u):
    D=defaultdict(set)
    if len(u)>5:
     for w,p in W[u[-5:]]:
      n=co(u,w)
      if n<len(u):D[n].add(p)
    return D
  @lru_cache(None)
  def options(u,p):
    return {i:S-{p} for i,S in opts(u).items() if S-{p}}
  K=list(pairs(R))
  U=[options(u,r.p) for r,i,u,v in K]
  upper=[max(opts(v),default=0) for r,i,u,v in K]
  # Test all pairs of distinct source sides, both left extensions nonempty.
  for model in ['page','role','length','both','full']:
   def group(i):
    r,j,u,v=K[i]
    roles=('first' if j==0 and r.start else 'restart' if j==0 else 'inside',j+2==len(r.words))
    c=(r.p,roles,min(10,len(v)))
    return {'page':c[:1],'role':c[1:2],'length':c[2:],'both':c[1:],'full':c}[model]
   # When shuffling across pages re-evaluate source exclusion for that destination.
   G=defaultdict(list)
   for i in range(len(K)):G[group(i)].append(i)
   rng=np.random.default_rng(41388)
   nr=5000
   mx=np.zeros(nr+1,dtype=int);n17=np.zeros(nr+1,dtype=int)
   for g,I in G.items():
    # Build edges only where a maximum of at least 14 is possible.
    m=max(upper[i] for i in I)
    A=[i for i in I if U[i] and max(U[i])+m>=14]
    if not A:continue
    scores=np.zeros((len(A),len(I)),dtype=np.int8)
    eligible={b:[(z,j) for z,j in enumerate(I) if upper[j]>=14-b] for b in sorted(set(max(U[i]) for i in A))}
    for t,i in enumerate(A):
     for z,j in eligible[max(U[i])]:
      y=K[j][3]
      D=options(y,K[i][0].p)
      scores[t,z]=max((a+b for a,S in U[i].items() for b,Q in D.items() if len(S|Q)>=2),default=0)
    if scores.max()<14:continue
    ids=np.where(scores.max(axis=1)>=14)[0]
    # The marginal distribution of the columns consumed by these rows is
    # a uniform random sample without replacement.
    for t in ids:
     pi=I.index(A[t]);s=int(scores[t,pi])
     if s>=17 and model=='page':
      r,k,u,v=K[A[t]]
      tops.append(dict(ed=ed,join=join,loc=r.name,k=k+1,u=u,v=v,max=s,page_slots=len(I),eligible=int((scores[t]>=17).sum())))
    active=np.array([I.index(A[t]) for t in ids])
    z0=scores[ids,active];mx[0]=max(mx[0],z0.max());n17[0]+=(z0>=17).sum()
    # Sample columns without replacement by partial Fisher-Yates permutation.
    draw=np.empty((len(ids),nr),dtype=np.int32)
    cols=np.broadcast_to(np.arange(len(I),dtype=np.int32)[:,None],(len(I),nr)).copy()
    for k in range(len(ids)):
     which=rng.integers(k,len(I),size=nr)
     draw[k]=cols[which,np.arange(nr)]
     cols[which,np.arange(nr)]=cols[k]
    del cols
    vv=scores[ids[:,None],draw]
    mx[1:]=np.maximum(mx[1:],vv.max(axis=0));n17[1:]+=(vv>=17).sum(axis=0)
   L.append(dict(ed=ed,join=join,model=model,edges=len(K),raw=int(mx[0]),n=int(n17[0]),nshuf=nr,**{'ge%d'%q:int((mx[1:]>=q).sum()) for q in range(14,19)},at_least_as_many=int((n17[1:]>=n17[0]).sum())))
 write(T/'shift.tsv',L);write(T/'top.tsv',tops)
if __name__=='__main__':run()
