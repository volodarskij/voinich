from build import D,mapping
from itertools import permutations
from collections import defaultdict
from statistics import mean
from lexical import corpus
import csv,numpy as np
def target(book):
 rows,L,*_=corpus(book)
 g={r['locus'] for r in csv.DictReader((D.parent/'geometry.tsv').open(),delimiter='\t') if r['x0']}
 lookup=dict(line.strip().split('\t') for line in (D.parent/f'synthetic/lookup_{book}_edges.tsv').read_text().splitlines()[1:])
 return {r.name:(r.w,lookup[r.w]) for r in L if r.name in g and r.k=='Lf' and 4<=len(r.w)<=6 and r.w!='sodar' and lookup[r.w]!='-' and ',' not in lookup[r.w]}
z=target('ZL');it=target('IT')
T={n:(q,l.split('.')[0]) for n,(q,l) in z.items() if it.get(n)==(q,l)}
print(T,flush=True)
C={'f102r2.21':'f18v','f102v1.17':'f19r'}
ids={l:i for i,l,u in mapping()}
assert set(T)|set(C)=={l for l,i in ids.items() if i.startswith('A')}
def get(j):
 rows={}
 for li in (D/f'J{j}.txt').read_text().splitlines():
  if not li.strip():continue
  a,*bs=li.split()
  assert a not in rows and len(bs)==10 and set(bs)=={i for i in ids.values() if i.startswith('B')}
  rows[a]=bs
 assert set(rows)=={i for i in ids.values() if i.startswith('A')}
 return rows
judges=list(map(get,(1,2)))
def ranks(l,p):return [j[ids[l]].index(ids[p])+1 for j in judges]
for n,(q,p) in T.items():print(n,q,ids[n],p,ids[p],*ranks(n,p))
for n,p in C.items():print(n,'control',ids[n],p,ids[p],*ranks(n,p))
for omit in [[],['sheol'],['sorory'],['sheol','sorory']]:
 g=defaultdict(list);labels={}
 for n,(q,p) in T.items():
  if q not in omit:g[q].append(n);labels[q]=p
 assert len(g)==len(set(labels.values()))
 R=np.array([[mean(mean(ranks(n,p)) for n in g[q]) for p in labels.values()] for q in g])
 k=np.arange(len(g));perms=np.array(list(permutations(k)))
 null=R[k,perms].mean(axis=1)
 print('omit',omit,'rank',null[0],'null',null.mean(),'count',sum(null<=null[0]+1e-10),'of',len(null),'p',np.mean(null<=null[0]+1e-10),'both first',sum(R.diagonal()==1))
