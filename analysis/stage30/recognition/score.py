"""Derive every eligible pair before reading the two coded judgement files."""
from build import D,mapping
from lexical import corpus
from echo import occurrences
from collections import defaultdict
from statistics import mean
from itertools import permutations
import csv
def lookup(book):
 rows,L,*_=corpus(book);d=defaultdict(list)
 for r in rows:
  if r.kind=='P0' and r.ill=='H':
   for i,w in occurrences(r):d[w].append(r.name)
 return {r.name:(r.w,d[r.w][0]) for r in L if r.k=='Lf' and r.n>=4 and len(d[r.w])==1}
def consensus():
 coords={v['locus'] for v in csv.DictReader((D.parent/'geometry.tsv').open(),delimiter='\t') if v['x0']}
 z,it=lookup('ZL'),lookup('IT')
 return {l:(w,p.split('.')[0]) for l,(w,p) in z.items() if l in coords and l in it and (w,p.split('.')[0])==(it[l][0],it[l][1].split('.')[0])}
target=consensus();print('Predictions',target,flush=True)
ctrl={'f89v2.6':'f48v','f102r2.21':'f18v','f102r2.22':'f23r','f102v1.17':'f19r'}
ids={l:i for i,l,u in mapping()}
assert set(target)|set(ctrl)=={l for l,i in ids.items() if i.startswith('A')}
def readrank(n):
 ranks={}
 for line in (D/f'J{n}.txt').read_text().splitlines():
  if not line.strip():continue
  q,*lst=line.split()
  assert len(lst)==10 and set(lst)=={i for i in ids.values() if i.startswith('B')} and q not in ranks
  ranks[q]=lst
 assert set(ranks)=={i for i in ids.values() if i.startswith('A')}
 return ranks
ratings=[readrank(i) for i in (1,2)]
def scores(q,p):return [r[ids[q]].index(ids[p])+1 for r in ratings]
def show(q,p,kind):
 print(kind,q,ids[q],p,ids[p],*scores(q,p))
for q,(w,p) in target.items():show(q,p,w)
for q,p in ctrl.items():show(q,p,'control')
show('f102v2.14','f36r','rival')
groups=defaultdict(list);labels={}
for q,(w,p) in target.items():
 groups[w].append(q);labels[w]=p
assert len(set(labels.values()))==len(labels)==6
def stat(assign):
 return mean(mean(mean(scores(q,p)) for q in ls) for ls,p in zip(groups.values(),assign))
values=[stat(ps) for ps in permutations(labels.values())]
print('both judges top1',sum(all(max(scores(q,labels[w]))==1 for q in ls) for w,ls in groups.items()),'of',len(groups))
print('control both top2',sum(max(scores(q,p))<=2 for q,p in ctrl.items()),'of',len(ctrl))
print('avg control',mean(mean(scores(q,p)) for q,p in ctrl.items()))
print('mean observed',values[0],'null mean',mean(values),'as good',sum(t<=values[0]+1e-12 for t in values),'/',len(values),'p exact',mean(t<=values[0]+1e-12 for t in values))
