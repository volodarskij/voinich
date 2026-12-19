import sys
sys.path.insert(0,'../sync')
from scan import token
import csv,numpy as np
from collections import defaultdict,Counter
for b in ['ZL','IT']:
 rows=list(csv.DictReader(open(b+'-words.tsv'),delimiter='\t'))
 for r in rows:
  r['size']=len(token.findall(r['word']));r['head']=r['word'][0];r['reverse']=int(r['delta'])<0;r['gap']=abs(int(r['delta']))>1
 for x,y in [('lefty','reverse'),('cs','gap'),('first','reverse')]:
  print(b,x,y,Counter((r[x],r[y]) for r in rows if r[x]))
  for keys in [('page',),('page','head'),('page','head','pf'),('q','head','reverse','size'),('page','head','reverse','size')]:
   if 'reverse' in keys and y=='reverse':continue
   g=defaultdict(list)
   for r in rows:
    if r[x]:g[tuple(r[k] for k in keys)].append((r[x] in ('1','sh'),r[y]))
   n=obs=mu=0;null=np.zeros(19999);rng=np.random.default_rng(42)
   for v in g.values():
    a,c=np.sum(v,0);m=len(v)
    if not 0<a<m or not 0<c<m:continue
    n+=m;obs+=sum(i*j for i,j in v);mu+=a*c/m
    null+=rng.hypergeometric(c,m-c,a,len(null))
   print(keys,n,obs,round(mu,2),(1+np.sum(abs(null-mu)>=abs(obs-mu)-1e-10))/20000)
