from experiment import *
from difflib import SequenceMatcher
def cycle(rows):
 rng=np.random.default_rng(42)
 gs=defaultdict(list)
 x=[];y=[];a=[];q=[];page=None
 for i,r in enumerate(rows):
  if r['page']!=page:seq=[];flips=0;page=r['page']
  r['flips']=flips;r['n0']=seq.count(0);r['n1']=seq.count(1);r.pop('run',None);x.append(flips);a.append(r['A']);y.append(r['B']);q.append(r['q'])
  gs[page,r['A']].append(i)
  if seq and r['A']!=seq[-1]:flips+=1
  seq.append(r['A'])
 x=np.array(x);y=np.array(y);q=np.array(q);a=np.array(a)
 z=y.astype(float)
 for g in gs.values():z[g]-=z[g].mean()
 v=np.array([np.cos(x*np.pi/2),np.sin(x*np.pi/2)]).T
 for group in ['all','M','T']:
  ix=np.where(q==group)[0] if group!='all' else np.arange(len(y))
  X=np.tile(z,(9999,1))
  for g in gs.values():
   if np.ptp(z[g]):X[:,g]=rng.permuted(X[:,g],axis=1)
  vec=z[ix]@v[ix];score=np.sum(vec**2);null=np.sum((X[:,ix]@v[ix])**2,axis=1)
  print(group,len(ix),np.round(vec,2),round((1+sum(null>=score-1e-8))/10000,4))
 for train,test in [('T','M'),('M','T')]:
  tr=q==train;te=q==test
  prob=[]
  for f in [np.column_stack([np.ones(len(y)),a]),np.column_stack([np.ones(len(y)),a,v])]:
   beta=np.zeros(f.shape[1])
   for _ in range(10):
    p=1/(1+np.exp(-f[tr]@beta))
    beta+=np.linalg.solve((f[tr].T*(p*(1-p)))@f[tr]+2*np.eye(len(beta)),f[tr].T@(y[tr]-p)-2*beta)
   p=1/(1+np.exp(-f[te]@beta));prob.append(-np.log2(np.where(y[te],p,1-p)).mean())
  print(train,test,round(prob[0]-prob[1],6))
books=[]
for b in FILES:
 rows,_=build(b,'qok')
 print(b);cycle(rows)
 lines=defaultdict(list)
 for r in rows:lines[r['id'].split('.w')[0]].append(r)
 books.append(lines)
common=[]
for name,rows in books[0].items():
 t=books[1][name]
 s=SequenceMatcher(None,[r['word'] for r in rows],[r['word'] for r in t],autojunk=False)
 for i,j,n in s.get_matching_blocks():common.extend(rows[i:i+n])
print('aligned');cycle(common)
for r in common:r.pop('A0',None)
write(D/'aligned.tsv',common)
print([r for r in cycles('aligned',common) if r['counter']=='flips' and r['period']==4])
