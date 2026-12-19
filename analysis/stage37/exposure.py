"""Descriptive collision audit after observing the text matches."""
from iv import *
from collections import defaultdict, Counter
import csv,math
from fractions import Fraction
def audit(ed,mode):
 rows=[r for r in read(ed) if r.kind in ('P0','P1')]
 pool=defaultdict(list)
 for r in rows:
  if r.start and r.words[0].startswith('p'):pool[r.p].append(r)
 tests=defaultdict(lambda:defaultdict(set));actual=0
 for t in csv.DictReader((B/'places.tsv').open(),delimiter='\t'):
  if t['book']!=ed or (mode!='both'and int(t['pre'])!=mode):continue
  k=t['source'];p=k.split('.')[0]
  tests[p][k].add(t['word'])
  actual+=int(t['drop'])
 survival=Fraction(1);mu=Fraction(0)
 for p,sites in tests.items():
  gs=pool[p];n=len(gs)
  # Number of injections from k tested positions to n beginnings, no hits.
  count={0:1}
  for site,v in sites.items():
   nxt=Counter()
   mu+=Fraction(sum(t.words[0][1:] in v for t in gs),n)
   for mask,c in count.items():
    for i,t in enumerate(gs):
     if not mask>>i&1 and t.words[0][1:]not in v:nxt[mask|(1<<i)]+=c
   count=nxt
  survival*=Fraction(sum(count.values()),math.perm(n,len(sites)))
 return ed,mode,len(tests),sum(map(len,tests.values())),actual,float(mu),float(1-survival)
with (B/'exposure.tsv').open('w')as f:
 w=csv.writer(f,delimiter='\t',lineterminator='\n')
 w.writerow('book left pages tested matches expected_sites chance_any'.split())
 for ed in FILES:
  for mode in (0,1,'both'):w.writerow(audit(ed,mode))
