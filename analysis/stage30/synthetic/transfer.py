from pathlib import Path
import sys,csv,random
from collections import defaultdict
import numpy as np
D=Path(__file__).resolve().parent;sys.path.insert(0,str(D.parent))
from lexical import corpus
from echo import occurrences
pairs=list(csv.DictReader((D.parent/'variant/links.tsv').open(),delimiter='\t'))
def links(rows,w,mode):
 result=[]
 for r in rows:
  if r.kind!='P0' or r.ill!='H':continue
  a,b=r.words[0],r.words[-1]
  if mode=='direct':found=w in r.words
  if mode=='edges':found=len(a)>2 and len(b)>len(w)-2 and a[:2]==w[:2] and b.endswith(w[2:])
  if mode=='space':found=any(t==w for _,t in occurrences(r))
  if found:result.append(r.name)
 return result
def maxmatch(g):
 used={}
 def extend(w,visited):
  for p in sorted(g[w]-visited):
   if p in visited:continue
   visited.add(p)
   if p not in used or extend(used[p],visited):
    used[p]=w;return True
  return False
 return sum(extend(w,set()) for w in g)
def trial(book):
 rows,L,*_=corpus(book);words=list(dict.fromkeys([r.w for r in L if r.k=='Lf' and 4<=len(r.w)<=6]))
 p=list(dict.fromkeys(r.p for r in rows if r.ill=='H' and r.kind=='P0'))
 hands={r.p:r.hand for r in rows if r.p in p}
 print(book,'H panels',len(p),'distinct Lf forms 4-6',len(words))
 Q=[r['word'] for r in pairs];H=[r['picture'] for r in pairs];hand=np.array([hands[h] for h in H])
 rgen=np.random.default_rng(452)
 P=np.tile(np.arange(len(Q)),(10000,1))
 for h in sorted(set(hand)):
  idx=np.where(hand==h)[0]
  P[1:,idx]=idx[rgen.random((9999,len(idx))).argsort(1)]
 for mode in ('direct','edges','space'):
  li={w:links(rows,w,mode) for w in sorted(set(words+Q))}
  G={w:{t.split('.')[0] for t in li[w]} for w in words}
  X=np.array([[h in {s.split('.')[0] for s in li[w]} for h in H] for w in Q])
  print(' ',mode,'no candidates',sum(not x for x in G.values()),'one',sum(len(x)==1 for x in G.values()),'max matching',maxmatch(G))
  for t in [True,False]:
   subset=[k for k,w in enumerate(Q) if t or 4<=len(w)<=6]
   S=X[subset,P[:,subset]].sum(axis=1)
   print('n',len(subset),'obs',S[0],'null',round(float(S[1:].mean()),3),'p',np.mean(S>=S[0]),[(Q[i],H[i]) for i in subset if X[i,i]])
  if mode=='space':print('sodar',li['sodar'])
  with (D/f'lookup_{book}_{mode}.tsv').open('w') as f:
   print('form','loci',sep='\t',file=f)
   for w,l in li.items():print(w,','.join(l) or '-',sep='\t',file=f)
for b in ['ZL','IT']:trial(b)
