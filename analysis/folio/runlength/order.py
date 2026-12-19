from pathlib import Path
import numpy as np,csv,itertools
D=Path(__file__).resolve().parent
for b in ['ZL','IT']:
 rng=np.random.default_rng(42);out=[]
 for f,group in itertools.groupby(csv.DictReader(open(D/(b+'-runs.tsv')),delimiter='\t'),lambda r:r['family']):
  runs=[];states=[];pages=[]
  for r in group:
   v=list(map(int,r['runs'].split()))
   assert sum(v)==len(r['symbols'])
   if len(v)<3:continue
   runs.extend(v);states.extend(k for k,g in itertools.groupby(r['symbols']));pages.extend([r['page']]*len(v))
  if not runs:continue
  x=np.array(runs);page=np.array(pages);a=np.where(page[1:]==page[:-1])[0];c=np.where(page[2:]==page[:-2])[0]
  keys=np.unique([p+s for p,s in zip(pages,states)],return_inverse=True)[1]
  idx=keys.argsort();u=x.copy()
  def stat(y):
   return [(y[a]==y[a+1]).sum(),(y[c]==y[c+2]).sum(),((y[c]==y[c+1])&(y[c]==y[c+2])).sum()]
  t=[stat(x)]
  for _ in range(1999):
   u[idx]=x[(keys+rng.random(len(x))).argsort()]
   t.append(stat(u))
  t=np.array(t)
  for test,v,n in zip(['equal','lag2','triple'],t.T,[len(a),len(c),len(c)]):
   if v.std()==0:continue
   out.append([f,test,n,v[0],v[1:].mean(),(abs(v-v.mean())>=abs(v[0]-v.mean())-1e-10).mean()])
 with open(D/(b+'-order.tsv'),'w') as h:
  print('family','test','windows','obs','null','p','bonferroni',sep='\t',file=h)
  for r in sorted(out,key=lambda r:r[-1]):print(*r,min(1,r[-1]*len(out)),sep='\t',file=h)
