from measure import *
from collections import Counter,defaultdict
import numpy as np
def tokens(r,i):
 if not r.words[i]:return
 yield r.words[i]
 if i+1<len(r.words) and r.cuts[i] in ',.' and r.words[i+1]:yield r.words[i]+r.words[i+1]
def main(book):
 rows=read(book);print(book)
 chosen=['dairal','dairol']
 def test(c,tag):
  k=0;z=np.array([1.]);tot=0;ex=0;q=Counter();classes=Counter()
  for r in rows:
   if r.kind!='P0':continue
   ids=[i for i in range(len(r.words)) if any(w in chosen for w in tokens(r,i))]
   if not ids:continue
   cand=[i for i,w in enumerate(r.words) if w and w.startswith(c)]
   assert all(i in cand for i in ids)
   tot+=len(ids);k+=int(0 in ids);classes.update(['P' if r.start else 'other'] if 0 in ids else [])
   p=len(ids)/len(cand) if 0 in cand else 0
   z=np.convolve(z,[1-p,p]);ex+=p;q[r.q]+=int(0 in ids)
  print(tag,tot,k,classes,'expected',round(ex,3),'right',round(float(z[k:].sum()),6),'q',sorted(q.items()))
 for c in ['', 'd','da','dai','dair']:test(c,'initial '+c)
 # Given an initial candidate with the same prefix; compare across all P0 except paragraph starts.
 for prefix in ['dair','dai','da']:
  for excl in [0,1]:
   tab=Counter()
   for r in rows:
    if r.kind!='P0' or excl and r.start:continue
    for i,w in enumerate(r.words):
     if w.startswith(prefix):
      tab[i==0,any(z in chosen for z in tokens(r,i))]+=1
   print(prefix,excl,sorted(tab.items()))
 # leave letters unchanged; normalize penultimate a/o only for 6-position tests
 def norm(w):return w[:4]+'V'+w[-1] if len(w)==6 and w[-2] in 'oa' else w
 L={norm(r.words[0]) for r in rows if r.kind.startswith('L') and len(r.words)==1 and len(r.words[0])==6}
 D=defaultdict(list)
 for r in rows:
  if r.kind=='P0':
   for i in range(len(r.words)):
    for w in tokens(r,i):
     if norm(w) in L:D[norm(w)].append(i==0)
 print('six letter labels',len(L),'shared',len(D),'at least 5',sum(len(v)>=5 for v in D.values()))
 print('count >=5',[(k,sum(v),len(v)) for k,v in sorted(D.items()) if len(v)>=5 and 2*sum(v)>=len(v)])
 print('all Cc',[(r.name,i+1,z) for r in rows if r.kind=='Cc' for i in range(len(r.words)) for z in tokens(r,i) if norm(z) in L and i==0])
if __name__=='__main__':
 for book in ['ZL','IT']:main(book)
