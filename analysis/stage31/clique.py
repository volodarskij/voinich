"""Find a largest mutually compatible set of label→word matches. No statistical training."""
from data31 import *
import numpy as np
from random import Random
import itertools
from string import ascii_lowercase
def units(s):
 for i,x in enumerate(('ckh','cth','cph','cfh','ch','sh')):s=s.replace(x,str(i))
 return s
@lru_cache(maxsize=200000)
def fit(w,t,mode='simple'):
 if mode=='glyph':w,t=units(w),units(t)
 if mode=='back':w=w[::-1]
 if mode=='suffix':
  n=max(4,len(w)-2,len(t)-2)
  if min(len(w),len(t))<n:return
  w,t=w[:n],t[:n]
 if not w or len(w)!=len(t):return
 pairs=set(zip(w,t))
 if mode!='many-in' and len(set(w))!=len(pairs):return
 if mode!='many-out' and len(set(t))!=len(pairs):return
 return tuple(sorted(pairs))
def candidates(L,A,mode='simple'):
 for i,(w,art) in enumerate(zip(L,A)):
  seen=set()
  for j,t in enumerate(art):
   pairs=fit(w,t,mode)
   if pairs and pairs not in seen:
    seen.add(pairs);yield (i,w,t,j,pairs)
def build(nodes,mode='simple',extra=None):
 # Bit sets of vertices conflicting at each source letter, target letter, or page.
 # Every vertex with a different value for any of the same keys is incompatible.
 features=[];allsets=defaultdict(int);same=defaultdict(int)
 for j,(i,w,t,_,rel) in enumerate(nodes):
  f=[(('i',i),j)]
  if mode!='many-in':f.extend((('a',a),b) for a,b in rel)
  if mode!='many-out':f.extend((('b',b),a) for a,b in rel)
  if extra:f.extend(extra(j))
  features.append(f)
  for k,v in f:allsets[k]|=1<<j;same[k,v]|=1<<j
 full=(1<<len(nodes))-1
 for j,f in enumerate(features):
  adj=full^(1<<j)
  for k,v in f:adj&=~(allsets[k]^same[k,v])
  yield adj
def clique(nodes,mode='simple',extra=None):
 adj=list(build(nodes,mode,extra));best=[]
 def visit(allowed,path):
  nonlocal best
  if len(path)>len(best):best=path
  # Each colour class is constructed as an independent set. A clique takes ≤1 per class.
  verts=[];colour=[];count=0;free=allowed
  while free:
   count+=1;avail=free
   while avail:
    bit=avail&-avail;i=bit.bit_length()-1
    free^=bit;avail^=bit;avail&=~adj[i];verts.append(i);colour.append(count)
  for pos in range(len(verts)-1,-1,-1):
   if len(path)+colour[pos]<=len(best):return
   i=verts[pos];visit(allowed&adj[i],path+[i]);allowed^=1<<i
 visit((1<<len(nodes))-1,[])
 return [nodes[x] for x in sorted(best)]
def solve(L,A,mode='simple'):
 nodes=list(candidates(L,A,mode))
 return len(nodes),len({x[0] for x in nodes}),clique(nodes,mode)
def test():
 for b,j in [('ZL',True),('IT',True),('ZL',False)]:
  print(b,'comma joined',j)
  for mode in ('simple','back','glyph','two','many-out','many-in','suffix'):
   L,A,H=ms(b,j,mode=='two')
   n,k,best=solve(L,A,mode)
   ns,ks,bs=solve([L[i] for i in strong],[A[i] for i in strong],mode)
   print(f'{mode:9} nodes {n:4} any {k:2} max {len(best):2} /17   nodes {ns:4} any {ks:2} max {len(bs):2} /5   '+','.join(links[i]['id']+'='+t for i,w,t,jj,rel in best))
  L,A,H=ms(b,j);rng=Random(31129)
  mat=[[list(candidates([w],[a])) for a in A] for w in L]
  groups=[[i for i,h in enumerate(H) if h==s] for s in sorted(set(H))]
  def sim():
   x=list(range(len(L)))
   for g in groups:
    for i,k in zip(g,rng.sample(g,len(g))):x[i]=k
   nodes=[(i,*z[1:]) for i,k in enumerate(x) for z in mat[i][k]]
   return len(clique(nodes))
  vals=Counter(sim() for _ in range(1999));obs=len(solve(L,A)[-1])
  print('perm',sorted(vals.items()),'p',(1+sum(v for k,v in vals.items() if k>=obs))/2000)
  with (B/f'tests/candidates_{b}_{int(j)}.tsv').open('w') as f:
   print('id','label','target','word','position','partial_map',sep='\t',file=f)
   for i,w,t,pos,m in candidates(L,A):
    print(links[i]['id'],w,links[i]['picture'],t,pos+1,','.join(a+'='+b for a,b in m),sep='\t',file=f)
def control():
 rng=Random(31)
 for rep in range(20):
  L,A,H=ms();tab=str.maketrans(ascii_lowercase,''.join(rng.sample(ascii_lowercase,26)))
  forged=[rng.sample(a+[w.translate(tab)],len(a)+1) for w,a in zip(L,A)]
  best=solve(L,forged)[-1]
  assert len(best)==17
 print('20/20 forged random substitution full cover')
if __name__=='__main__':test();control()
