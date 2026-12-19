import csv,collections
from pathlib import Path
D=Path(__file__).resolve().parent
for b in ['ZL','IT']:
 counts=collections.defaultdict(collections.Counter)
 for r in csv.DictReader(open(D.parent/('families/'+b+'-map.tsv')),delimiter='\t'):
  if r['kind']=='P0' and r['form'] in ['ckh','cth']:
   counts[r['page']][(r['in_word']=='first')==(r['form']=='cth')]+=1
 print(b)
 for p in ['f51r','f51v','f54r','f54v']:
  print(p,counts[p][True],counts[p].total())
 for s in csv.DictReader(open(D.parent/('structure/surfaces/'+b+'-sheets.tsv')),delimiter='\t'):
  a,d=s['outer'].split();c,e=s['inner'].split()
  pair=[counts[d]+counts[c],counts[a]+counts[e]]
  if all(v[False]>v[True] for v in pair):print(s['sheet'],[(v[True],v.total()) for v in pair])
simple=collections.Counter()
for r in csv.DictReader(open(D/'predictions.tsv'),delimiter='\t'):
 if r['family']=='ckh/cth':simple[r['mask'].startswith('_'),int(r['target'])]+=1
print(simple)
