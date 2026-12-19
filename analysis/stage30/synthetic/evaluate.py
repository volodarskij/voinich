from pathlib import Path
import math,json,random
from collections import Counter
D=Path(__file__).resolve().parent
K=json.loads((D/'author/truth.json').read_text())
X=json.loads((D/'reader/guess.json').read_text())
assert X.keys()==K.keys()
bits=math.log2(math.factorial(12))
for k in ['repeat','edges','none']:
 rows=[(v['B_to_A'],X[i]) for i,v in K.items() if v['mechanism']==k]
 good=sum(x==v and v is not None for v,x in rows)
 correct=sum(sum(a==b for a,b in zip(v,x)) for v,x in rows if v and x)
 print(k,'books',len(rows),'abstain',sum(x is None for v,x in rows),'exact',good,'correct addresses',correct,'false readings',sum(x!=v and x is not None for v,x in rows),'bits %.3f'%(bits*good))
print('exact message content %.3f bits'%(sum(X[i]==v['B_to_A'] and v['message'] for i,v in K.items())*bits))
# A stronger negative control: make a graph of the same degree sequence without conditioning on solvability.
# In a union of paths and cycles, unique full matching iff all components are even paths.
rng=random.Random(2069)
def event():
 while True:
  x=list(range(12))+list(range(6));rng.shuffle(x)
  if all(x[2*i]!=x[2*i+1] for i in range(6)):break
 G=[{x[2*i],x[2*i+1]} if i<6 else {x[i+6]} for i in range(12)]
 while G:
  i=next((k for k,g in enumerate(G) if len(g)<2),None)
  if i is None:return 2
  if not G[i]:return 0
  v,=G.pop(i)
  for s in G:s.discard(v)
 return 1
N=20000
tot=Counter((event(),event()) for _ in range(N))
print('random degree-matched unconstrained graphs',N,tot,'one rule uniquely matches',(tot[(1,0)]+tot[(0,1)])/N)
