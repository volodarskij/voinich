from run import *
for book in FILES:
 rows=load(S/(book+'-events.tsv'));data=np.load(S/(book+'.npz'))
 clock,labels=clocks(book);out=[]
 for fam in ['ch/sh']:
  ix=np.array([i for i,r in enumerate(rows) if r['family']==fam])
  sel=[rows[i] for i in ix];y=np.array([int(r['target']) for r in sel])
  q,p=np.array([(r['q'],r['page']) for r in sel]).T
  w=np.array([int(r['wid'])-1 for r in sel])
  updated=features(y,w,p,clock,labels)
  fold=data['folds'][ix];d=np.zeros(len(y));rules=[]
  for k in range(4):
   tr=fold!=k;te=~tr;b=data['scores'][k,ix]
   X,models=updated(b)
   baseline=b+X@logitfit(X[tr],y[tr],b[tr])
   best=None
   for name,x in models['decay'].items():
    h=int(name[4:]);e=y-sigmoid(b)
    x=x.copy();prev={}
    for i,r in enumerate(sel):
     key=p[i],r['mask']
     a,last=prev.get(key,(0,w[i]))
     a*=2**(-(w[i]-last)/h)
     x[i,0]-=a
     prev[key]=(a+e[i],w[i])
    x=np.column_stack([X,x])
    beta=logitfit(x[tr],y[tr],b[tr]);v=b+x@beta
    score=loss(y[tr],v[tr]).sum()
    if best is None or score<best[0]:best=score,name,v
   _,name,v=best;rules.append(name)
   d[te]=loss(y[te],baseline[te])-loss(y[te],v[te])
  u=np.unique(q);signs=1-2*((np.arange(2**len(u))[:,None]>>np.arange(len(u)))&1)
  a=np.array([d[q==g].sum() for g in u])
  out.append(dict(family=fam,rules=','.join(rules),gain=d.mean(),wins=sum(a>0),p7=min(1,7*np.mean(signs@a>=a.sum()-1e-10))))
 write(D/(book+'-different.tsv'),out)
