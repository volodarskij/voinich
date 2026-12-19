from dev import *
from collections import defaultdict
def diag(d):
 n=Counter(r.p for r,i,w,x in d if x)
 m=Counter(r.p for r,i,w,x in d if not x)
 t=defaultdict(Counter)
 for r,i,w,x in d:
  a=re.match(r'(qo|[ylod]?)([kt])',w)
  if a:t[a[1]][int(x),a[2]]+=1 if x else n[r.p]/m[r.p]
 for k,v in t.items():print(k,*[round(v[x,s],2) for x in [0,1] for s in 'kt'])
for join in [False,True]:
 d=prepare(join=join)
 for l in ['A','B','-','']:
  print(l,join);diag([t for t in d if t[0].lang==l or not l])
