from pathlib import Path
import sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent))
from data31 import *
from clique import solve
from restore import restore
from itertools import product
from random import Random
# Two independent bounds and direct checks against tiny random instances.
J=json.loads((B/'proof/bound.json').read_text())
for run in J:
 L,A,_=ms(run['book'],run['join'])
 for idx,tag in [(range(17),'all'),(strong,'strong')]:
  assert len(solve([L[i] for i in idx],[A[i] for i in idx])[-1])==run[tag]['maximum']
rng=Random(3110)
for k in range(60):
 def w():return ''.join(rng.choices('abc',k=rng.randint(1,4)))
 L=[w() for _ in range(6)];A=[[w() for _ in range(5)] for _ in range(6)]
 for mode in ('simple','many-out','many-in','back'):
  def score(x):
   t=str.maketrans('abc',''.join(x))
   def legal(w,a):
    if mode=='many-in':return w in [u.translate(t) for u in a]
    return (w[::-1] if mode=='back' else w).translate(t) in a
   return sum(legal(w,a) for w,a in zip(L,A))
  pred=max(score(x) for x in product('abc',repeat=3) if 'many' in mode or len(set(x))==3)
  assert len(solve(L,A,mode)[-1])==pred
print('Bounds consistent with independent enumeration and 240 elementary tests.')
# Replay every prediction from the standalone reader. If both slots are in one line
# mark the other identical frame with k (the value at a blocked neighbour never votes).
for book in FILES:
 rows={r.name:[w or '?' for w in r.words] for r in read(book,True)}
 for tag in ('H','nonH'):
  trials=tsv(B/f'alternation/{book}_{tag}_pred.tsv')
  for a in trials:
   parts=[]
   for n in ('1','2'):
    seq=rows[a['row'+n]].copy();j=int(a['i'+n])-1
    assert seq[j]==a['form'+n]
    if a['row1']==a['row2']:seq[int(a['i'+('2' if n=='1' else '1')])-1]=a['frame'].replace('*','k')
    seq[j]=a['frame'];parts.append(' '.join(seq))
   u,v,p,q=restore(*parts)
   assert [u,v]==[int(a['vote_t_minus_k_'+n]) for n in ('1','2')]
   assert (0 if p=='?' else 1 if p==a['form1'] else -1)==int(a['score'])
  print('Replay',book,tag,len(trials))
