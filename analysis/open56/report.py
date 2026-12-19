import csv,numpy as np
rows=list(csv.DictReader(open('pred.tsv'),delimiter='\t'))
names=[k[:-4] for k in rows[0] if k.endswith('Rank') and 'New' not in k]
assert len(rows)==7416
for k in ['freq','position','flat','hier']:
 print(k,sum(int(v['wordHits']) for v in csv.DictReader(open('scores.tsv'),delimiter='\t') if v['model']==k))
for title,S in [('all',rows),('new',[r for r in rows if r['known']=='False']),('unique',[r for r in rows if r['known']==r['local']=='False'])]:
 print(title,len(S),sum(int(r['available']) for r in S))
 for k in names:
  arr=np.array([[int(r[k+s+'Rank']) for s in ('','New')] for r in S])
  assert all((r[k]==r['target'])==(int(r[k+'Rank'])==1) for r in S)
  print(k,*[int(n) for n in np.stack([(arr==1).sum(0),((arr>0)&(arr<=10)).sum(0)],1).flatten()])
a=np.array([[sum(r[k+'Rank']=='1' for k in [name] for r in rows if r['line'][:4]==p) for name in ['cache','mix','char']]+[sum(r['line'][:4]==p for r in rows)] for p in sorted(set(r['line'][:4] for r in rows))])
b=a[np.random.default_rng(42).integers(9,size=(10000,9))].sum(1)
print('CI',np.percentile(100*(b[:,1]-b[:,0])/b[:,-1],[2.5,97.5]))
