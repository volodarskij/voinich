from solve import *
from math import log2
private=B/'challenge/private'
ans=json.loads((private/'key.json').read_text())
texts=json.loads((B/'challenge/trials.json').read_text())
pred=json.loads((D/'predictions.json').read_text())
audit=json.loads((private/'audit.json').read_text())['trials']
total=defaultdict(Counter)
with (D/'details.tsv').open('w') as f:
 print('id','family','key','forced_guess','mode','reverse','declared','correct_items','bits','exact_oracle','peak','chapters',sep='\t',file=f)
 for a,p,r,g in zip(ans,pred,texts,audit,strict=True):
  assert a['id']==p['id']==r['id']==g['id']
  family=a['family'];k=a['answer'];b=p['answer'];yes=p['claim'];c=Counter(trials=1,declared=int(yes))
  n=bits=tie='-'
  if k is not None:
   i=P.index(tuple(k));bits=log2(120*p['probs'][i]);n=sum(u==v for u,v in zip(k,b))
   v=[sum(r['labels'][12+i] in r['articles'][12+j] for i,j in enumerate(z)) for z in P]
   tie=(v[i]==max(v))/v.count(max(v))
   c.update(dict(right_declared=int(k==b and yes),forced_correct=int(k==b),pairs=n,bits=bits,oracle=tie,possible_bits=log2(120)))
  if yes and k!=b:c['false']+=1
  for cat in (family,'real' if k is not None else 'null'):total[cat].update(c)
  seq=lambda arr: ''.join(map(str,arr)) if arr else '-'
  print(a['id'],family,seq(k),seq(b),p['mode'],p['reverse'],yes,n,bits,tie,'%.5f'%max(p['probs']),g['label_source'][12:] if k else '-',sep='\t',file=f)
for fam in sorted(total):print(fam,' '.join(k+'='+str(round(v,3)) for k,v in total[fam].items()))
