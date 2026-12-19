"""Decode the card identifiers in a fresh submission. See the two protocols for criteria."""
from pathlib import Path
import csv,sys
D=Path(__file__).absolute().parent
mode=sys.argv[1]
assert mode in ('column','split')
with open(D/mode/'key.tsv') as f:key={r['card']:r['src' if mode=='split' else 'locus'] for r in csv.DictReader(f,delimiter='\t')}
key['-']='-'
with open(sys.argv[2]) as f:raw=[s.split() for s in f if s.strip()]
if mode=='column':
 assert len(raw)==6 and {x[0] for x in raw}=={f'Q{i}' for i in range(1,7)}
 good={1:[37],2:[42],3:[38],4:[25,39,47],5:[21,27,34,49],6:[17,22,33,41,46]}
 for q,a,b,c,u in sorted(raw):
  assert len({a,b,c})==3 and int(u) in range(4) and all(t.startswith('C') for t in (a,b,c))
  print(q,'slot',key[q+'_1'],'loci',key[a],key[b],key[c],'first agrees',int(key[a]) in good[int(q[-1])],'exploratory' if q=='Q2' else '')
else:
 assert len(raw)==16 and {x[0] for x in raw}=={f'B{i:02}' for i in range(1,17)}
 tally=dict(AV=0,V=0,CB=0,controls=0,splits=0)
 for q,a,b,u in sorted(raw):
  assert a[0]=='A' and b[0] in 'A-' and int(u) in range(4)
  k=key[q][:-1];x,y=key[a],key[b]
  if k=='AV':
   tally['AV']+=int(x=='24' and y.startswith('v'));tally['V']+=int(y.startswith('v'))
  elif k=='CB':tally['CB']+=int(x=='37' and y=='38')
  else:
   tally['controls']+=int(y=='-' and x in (['25','39','47'] if k=='X' else ['40','45']))
   tally['splits']+=int(y!='-')
  print(q,k,x,y)
 print(tally)
