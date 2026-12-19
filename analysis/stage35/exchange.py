from pairs import *
def exchange():
 effects=[];comparisons=[]
 for test in ['ZL','IT','join','quire']:
  v=[t for t in corpus('IT' if test=='IT'else 'ZL',test=='join') if t.base=='da' and t.left]
  model=Fit([t for t in v if not t.end and t.target in T],'L','group' if test!='quire' else 'block')
  groups=defaultdict(list)
  for t in v:
   if t.target in ('m','iin') and t.end:
    groups[t.block,t.group,t.stratum].append((t,model.score(t,T)[0]))
  rng=np.random.default_rng(35311)
  rand=defaultdict(list);obs=[];n=0;z=0
  for (q,b,s),g in groups.items():
   x=[(t,a)for t,a in g if t.target=='iin']
   y=[(t,a)for t,a in g if t.target=='m']
   if not x or not y:continue
   n+=len(x);z+=len(y)
   for (t,a),(u,d) in product(x,y):
    obs.append((q,b,a-d))
    comparisons.append(dict(setting=test,q=q,bi=b,daiin=t.id,leftI=t.left,dam=u.id,leftM=u.left,difference=round(a-d,5)))
   v1=np.array([a for t,a in x+y])
   k=len(x)
   perm=rng.permuted(np.broadcast_to(v1,(19999,len(g))),axis=1)
   rand[q,b].append((len(x)*len(y),perm[:,:k].mean(axis=1)-perm[:,k:].mean(axis=1)))
  null=np.mean([sum(n*v for n,v in s)/sum(n for n,v in s)for s in rand.values()],axis=0)
  mean=np.mean([np.mean([u for q,b,u in obs if b==j and q==k]) for k,j in rand])
  s=agg(obs)
  assert abs(mean-s[3])<=.00001
  effects.append(dict(setting=test,daiin=n,dam=z,**dict(zip('pairs bi q delta lo hi'.split(),s)),p=(1+sum(null>=mean-1e-10))/20000))
 write(D/'exchange.tsv',effects);write(D/'exchange_pairs.tsv',comparisons)
if __name__=='__main__':exchange()
