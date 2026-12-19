from run import *
from collections import Counter
def positions(book):
 clocks0,_=clocks(book);out={}
 rows=load(S/(book+'-events.tsv'))
 offset=0;loc={}
 for r in read(book):
  if r.kind!='P0':continue
  for i,t in enumerate(r.words):
   offset+=1
   if t:loc[offset]=(r.name,t)
 counts=Counter(loc.values())
 for r in rows:
  if r['family']!='k/t':continue
  i=int(r['wid']);key=loc[i]
  if counts[key]==1:out[key]=(int(clocks0[i-1,0]),r['page'])
 return out
a,b=map(positions,FILES)
common=a.keys()&b.keys()
print('common',len(common),'equal phase',sum((a[u][0]-b[u][0])%7==0 for u in common))
for book in FILES:
 rows=load(S/(book+'-events.tsv'));data=np.load(S/(book+'.npz'))
 clock,labels=clocks(book)
 ix=np.array([i for i,r in enumerate(rows) if r['family']=='k/t'])
 sel=[rows[i] for i in ix];y=np.array([int(r['target']) for r in sel])
 w=np.array([int(r['wid'])-1 for r in sel])
 page=np.array([r['page'] for r in sel])
 fold=data['folds'][ix]
 out=[]
 for k in range(4):
  tr=fold!=k;te=~tr;b=data['scores'][k,ix]
  X,models=features(y,w,page,clock,labels)(b)
  base=b+X@logitfit(X[tr],y[tr],b[tr])
  x=models['cycle']['word7'];beta=logitfit(x[tr],y[tr],base[tr])
  d=loss(y,base)-loss(y,base+x@beta)
  out.append(dict(held=groups[k],n=sum(te),gain=d[te].mean(),gain_total=d[te].sum()))
 write(D/(book+'-seven.tsv'),out)
 print(book,'seven',sum(r['gain_total'] for r in out)/len(y))
 if book!='ZL':continue
 # Controlled choices at fixed locations and frozen covariates, not a rewritten manuscript.
 sim=[];rng=np.random.default_rng(59)
 for label,rule in [('switch','symbol_y'),('cycle','word7'),('counter','ones5'),('decay','half4')]:
  for k in range(4):
   tr=fold!=k;te=~tr;b=data['scores'][k,ix]
   z=np.zeros(len(y));state=0.;num=0
   for i in range(len(y)):
    if i==0 or page[i]!=page[i-1]:state=0.;num=0
    else:state*=2**(-(w[i]-w[i-1])/4)
    signal={'switch':clock[w[i],1+labels.index('symbol_y')],'cycle':np.cos(2*np.pi*clock[w[i],0]/7),'counter':np.cos(2*np.pi*num/5),'decay':state}[label]
    z[i]=rng.random()<sigmoid(b[i]+.85*signal)
    state+=z[i]-sigmoid(b[i]);num+=int(z[i])
   X,models=features(z,w,page,clock,labels)(b)
   base=b+X@logitfit(X[tr],z[tr],b[tr])
   candidates=[]
   for name,x in models[label].items():
    x=np.column_stack([X,x]);beta=logitfit(x[tr],z[tr],b[tr]);v=b+x@beta
    candidates.append((loss(z[tr],v[tr]).sum(),name,(loss(z[te],base[te])-loss(z[te],v[te])).mean()))
   _,best,gain=min(candidates)
   sim.append(dict(held=groups[k],rule=rule,found=best,gain=gain))
 write(D/'joint-synthetic.tsv',sim)
