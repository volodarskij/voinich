import re
from experiment import *
for b in FILES:
 rows=load(D.parent/('runs/'+b+'-words.tsv'));g=defaultdict(list)
 for r in rows:
  if not r['right'] or r['word'][-1] not in 'yn':continue
  t=r['word']
  group='qok' if re.fullmatch('qok(eedy|edy|aiin|ain)',t) else 'other'
  g[r['page'],t[-1],group].append(int(r['right'].startswith('q')))
 rng=np.random.default_rng(42)
 for final in 'yn':
  n=obs=0;null=np.zeros(9999)
  for p in sorted(set(r['page'] for r in rows)):
   a=g[p,final,'qok'];c=g[p,final,'other']
   if not a or not c:continue
   n+=len(a);obs+=sum(a);k=sum(a+c)
   null+=rng.hypergeometric(k,len(a+c)-k,len(a),len(null))
  print(b,final,n,obs,null.mean(),(1+sum(abs(null-null.mean())>=abs(obs-null.mean())-1e-10))/10000)
