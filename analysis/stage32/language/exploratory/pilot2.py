import sys
sys.path.insert(0,'..')
import iv,collections,numpy as np
dev='ACEGIMS'
rs=[r for r in iv.read(join=True) if r.kind=='P0' and r.q in dev]
C=collections.Counter
def prefix(w): return w[:2] if w[:2] in ['ch','sh','ct','ck','cp','cf','qo'] else w[:1]
def near(r,j,k):return r.words[j+k] if 0<=j+k<len(r.words) and '<->' not in r.cuts[min(j+k,j):max(j+k,j)] else ''
def cat(w): return prefix(w) if prefix(w) in ('y','d','s','ch','sh','qo','o') else '#'
for k in range(-3,5):
 print('OFFSET',k)
 for label in ('start','mid','cut','before'):
  L=[]
  for r in rs:
   for i,w in enumerate(r.words):
    n=len(r.words)
    if label=='start' and (i!=0 or r.start):continue
    if label=='mid' and (i==0 or '<->'==r.cuts[i-1]):continue
    if label=='cut' and (i==0 or '<->'!=r.cuts[i-1]):continue
    if label=='before' and i!=n-1:continue
    if k>=0 and i+k==n-1:continue
    if k<0 and i+k==0:continue
    if k>=0:x=near(r,i,k)
    elif i==0:x=''
    else:x=near(r,i-1,k+1)
    if x:L.append(x)
  if L:
   print(label,len(L),np.mean(list(map(len,L))).round(2),' '.join('%s%d'%(x,C(map(cat,L))[x]/len(L)*100) for x in ('y','d','s','ch','sh','qo','o','#')),' '.join('%s%d'%(x,C([w[-1] for w in L])[x]/len(L)*100) for x in ('r','n','y','l','m','o')))
