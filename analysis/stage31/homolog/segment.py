"""Prefix length determined by the first sign. Enumerate closures by suffix constraints."""
from collections import Counter,defaultdict
from functools import lru_cache
import math
def possible(words):
 # If trailing 2k+1 letters are all doublet starts, predecessor must be too.
 # If no predecessor, the combination is impossible. Empty set always satisfies.
 cons=defaultdict(set)
 for w in set(words):
  tail=set()
  for j,c in enumerate(w[::-1]):
   tail.add(c)
   if j%2==0:
    t=w[-j-2] if j+1<len(w) else '#'
    if t not in tail:cons[frozenset(tail)].add(t)
 def closure(s):
  while '#' not in s:
   old=len(s)
   for a,b in cons.items():
    if a<=s:s.update(b)
   if len(s)==old:return frozenset(s)
  return None
 base=sorted(set(''.join(words)))
 out=set([frozenset()])
 for x in base:
  if closure({x}) is None:continue
  out.update(t for t in [closure(set(s)|{x}) for s in sorted(out,key=lambda a:tuple(sorted(a)))] if t is not None)
 return sorted(map(lambda s:''.join(sorted(s)),out))
def parse(w,s):
 p=0;z=[]
 while p<len(w):
  d=1+(w[p] in s)
  if p+d>len(w):return
  z.append(w[p:p+d]);p+=d
 return tuple(z)
def cost(words,s):
 # Empirical iid bits + dictionary approximation. Word lengths and delimiters implicit in letters.
 counts=Counter(c for w in words for c in parse(w,s))
 n=counts.total()
 return sum(k*math.log2(n/k) for k in counts.values())+len(counts)*(.5*math.log2(n)+7),len(counts),n
def select(words):
 return min((cost(words,s),s) for s in possible(words))
if __name__=='__main__':
 from pathlib import Path
 import json,sys
 D=Path(__file__).resolve().parent
 sys.path.insert(0,str(D.parent))
 from data31 import *
 for r,k in zip(*[json.loads((B/'challenge'/f).read_text()) for f in ('trials.json','private/key.json')]):
  if k['family']!='homophones': continue
  words=r['labels']+sum(r['articles'],[])
  sets=possible(words);print(k['id'],len(sets),max(sets,key=len),select(words))
 for b in FILES:
  for tag in ['H','all']:
   words=[w for r in read(b,True) if r.kind=='P0' and (tag=='all' or tag==r.ill) for w in r.words if w]
   print(b,tag,len(words),possible(words)[:45],select(words))
