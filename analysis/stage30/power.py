from test import *
import copy
d=samples()
n=sum(v.q=='O' for v in d)
E=compare(d[n:]);C,_=contrasts(d[:n])
P=permutations(d[n:],399);L=permutations(d[n:],399,True)
rng=np.random.default_rng(1013)
for traits,width,keep in [([],0,0)]+[(u,w,p) for u in [[0,2,3,4],[3]] for w in [1,2] for p in [1,.75,.5]]:
 out=[]
 for _ in range(120):
  # randomizing whole backgrounds relative to drawings also moves geometry
  pos=permutations(d,1,seed=rng.integers(2**31))[1]
  h=[copy.copy(d[t]) for t in pos]
  for i,o in enumerate(h):
   o.f=d[i].f
   o.txt+=''.join(str(j)*width for j in traits if o.f[j]==1 and rng.random()<keep)
  _,_,_,pr=scores(h)
  T=acc(pr['text'],E,P)[0];V=acc(pr['text'],E,L)[0]
  geom=acc(pr['geom'],E,P[:1])[0][0]
  sig=pval(T)<=.01 and T[0]>=.65
  out.append((T[0],sig,sig and pval(V)<=.05 and T[0]>geom))
 r=np.array(out)
 print('traits',traits,'width',width,'keep',keep,'mean %.3f'%r[:,0].mean(),'pass',int(r[:,1].sum()),'stricter',int(r[:,2].sum()),'of',len(r),flush=True)
