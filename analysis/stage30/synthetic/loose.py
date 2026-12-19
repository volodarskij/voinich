"""No intended mapping. Reuse the original writer and reader, remove the forced absence of an answer."""
from author import generate as author
from reader import solve
from collections import Counter
import json,random
from pathlib import Path
D=Path(__file__).resolve().parent
def independent(_):
 rng=author.R
 while True:
  m=list(range(12))+list(range(6));rng.shuffle(m)
  G=[[m[2*i],m[2*i+1]] if i<6 else [m[i+6]] for i in range(12)]
  if all(len(set(a))==len(a) for a in G):break
 rng.shuffle(G)
 perm=rng.sample(range(12),12)
 return [[j for j,row in enumerate(G) if perm[i] in row] for i in range(12)],None
author.graph_design=independent
author.R.seed(2979)
out=Counter();example={}
def candidate(b):
 # Enumerate up to 2 perfect solutions, equivalent to count == 1 or > 1
 both=[]
 for M in solve.matrices(b):
  t=author.order([[i for i,a in enumerate(row) if a] for row in M])
  both.append(t)
 return both
for i in range(600):
 b,a=author.make_book('none')
 p,q=candidate(b)
 name='literal' if len(p)==1 and not q else 'boundary' if len(q)==1 and not p else 'abstain'
 if name not in example or i<10:
  x,_,d=solve.analysis(b)
  assert (d['accepted'] or 'abstain')==name
  if name not in example:example[name]=dict(book=b,false_answer=x,decision=d)
 out[name]+=1
print('no planned permutation, all 600',out,'false positives',600-out['abstain'])
(D/'false_examples.json').write_text(json.dumps(example,indent=2)+'\n')
