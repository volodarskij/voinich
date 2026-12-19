import sys
sys.path.insert(0,'..')
import iv,collections
import numpy as np
dev='ACEGIMS'
rs=[r for r in iv.read() if r.kind=='P0' and r.q in dev]
C=collections.Counter
def prefix(w): return w[:2] if w[:2] in ['ch','sh','ct','ck','cp','cf','qo'] else w[:1]
for join in (True, False):
 rs=[r for r in iv.read(join=join) if r.kind=='P0' and r.q in dev]
 sets=collections.defaultdict(list)
 for r in rs:
  for i,w in enumerate(r.words):
   if not w: continue
   p='para' if i==0 and r.start else 'line' if i==0 else 'cut' if r.cuts[i-1]=='<->' else 'middle'
   sets[p].append(w)
   if p=='cut':sets[r.q].append(w)
 for k,ws in sets.items():
  print(k,len(ws),C(map(prefix,ws)).most_common(15),np.mean(list(map(len,ws))),C(ws).most_common(10))
