from decode import *
rng=np.random.default_rng(1007);res=[]
# Only first and last hidden words interact with observed neighbors.
for n in (2,3):
 rows=list(cases(n));line=np.array([i for i,*_ in rows]);groups=[np.unique(line[pages[line]==p]) for p in focus]
 draw=np.hstack([rng.choice(g,(5000,len(g))) for g in groups])
 for h in (0,1):
  A=models['compact'];fn=decoder(A,options)
  first=np.array([w[0] for w in V]);last=np.array([w[-1] for w in V])
  c=np.array([freq[w] for w in V]);ln=np.array(list(map(len,V)))
  values=[]
  for i,j,l,a,r in rows:
   full=fn(l[-1],tuple(len(w)*h for w in a),r[0])
   true=tuple(index.get(w,-1) for w in a)
   edge=[]
   for b,w in enumerate(a):
    q=c.astype(float)
    if h:q[ln!=len(w)]=0
    if b==0:q*=A[l[-1],first]
    if b==n-1:q*=A[last,r[0]]
    edge.append(q.argmax() if q.max()>0 else -2)
   indep=[max(options(len(w)*h),key=lambda x:freq[V[x]],default=-2) for w in a]
   values.append([int(true==tuple(indep)),int(true==tuple(edge)),int(bool(full) and full[0]==true)])
  v=np.array(values)
  for x,name in [(0,'frequency'),(1,'external')]:
   diff=v[:,2]-v[:,x]
   u=np.stack([np.bincount(line,weights=g,minlength=len(X)) for g in [None,diff]],1)
   count,delta=u[draw].sum(1).T
   res.append([n,h,name,len(rows),sum(v[:,x]),sum(v[:,2]),sum(diff>0),sum(diff<0),diff.mean(),*np.percentile(delta/count,[2.5,97.5])])
save('ablation','hidden lengthKnown baseline n baseHits compactHits gains losses delta lo hi',res)
