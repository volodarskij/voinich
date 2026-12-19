from frame_chain import *
from itertools import combinations
for ed in ['ZL','IT']:
 _,obs=build(ed)
 d=defaultdict(lambda:defaultdict(set))
 for (q,p),rows in obs.items():
  for a,w,b in rows:
   if w not in (a,b):d[a,b][w].add(p)
 pairs=defaultdict(list)
 for (a,b),m in d.items():
  for u,v in combinations(sorted(m),2):
   if len(m[u]|m[v])>=2:pairs[u,v].append((a,b))
 rows=[dict(u=u,v=v,count=len(z),frames=' '.join(a+'_'+b for a,b in z)) for (u,v),z in sorted(pairs.items(),key=lambda z:-len(z[1])) if len(z)>1]
 print(ed,len(rows))
 write(D/(ed+'_frame_slots.tsv'),rows)
