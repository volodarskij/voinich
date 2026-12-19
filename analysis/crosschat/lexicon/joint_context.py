from joint_transfer import *
from scipy.optimize import minimize
from scipy.sparse import csr_matrix
def fit(X,y,leaves):
 pred=np.zeros(len(y))
 for l in sorted(set(leaves)):
  i=leaves!=l;u=X[i];v=y[i]
  def loss(b):
   z=u@b
   return (np.logaddexp(0,z)-z*v).sum()+2*b@b,u.T@(expit(z)-v)+4*b
  res=minimize(loss,np.zeros(X.shape[1]),method='L-BFGS-B',jac=True)
  assert res.success
  pred[~i]=X[~i]@res.x
 return (np.logaddexp(0,pred)-y*pred)/np.log(2)
def experiment(ed):
 raw,meta=run(ed,True);rng=np.random.default_rng(42)
 lines={r.name:r for r in read(ed) if r.kind=='P0'}
 for q in ['M','T','outside']:
  for j in [0,1]:
   f=[];ctx=[];labels=[];leaves=[];pages=[]
   for (p,t),rows in raw.items():
    if t!=j or (meta[p][0] not in ('M','T') if q=='outside' else meta[p][0]==q)==False:continue
    other=p[:-1]+('r' if p.endswith('v') else 'v')
    src=raw[other,j]
    # raw prevalence uses no estimates from excluded leaf in other training examples
    h=(sum(z[-2] for z in src)+2)/(len(src)+4)
    for name,i,s,y,_ in rows:
     r=lines[name];a=r.words
     if not i or i+1==len(a) or not a[i-1] or not a[i+1]:continue
     labels.append(y);leaves.append(p[:-1]);pages.append(p)
     f.append({'bias':1,'share':logit(h),'q'+r.q:1,'h'+r.hand:1,'l'+r.lang:1,'s'+s:1,'z'+s.split('_')[0][-2:]:1,'u'+s.split('_')[1][:2]:1,'start':int(r.start),'end':int(r.end),'pos':i/len(a)})
     ctx.append({side+w[:n]:1 for side,w in [('L',a[i-1][::-1]),('R',a[i+1])] for n in (1,2)})
   idx=np.arange(len(f));pages=np.array(pages)
   for p in sorted(set(pages)):
    a=pages==p;idx[a]=rng.permutation(idx[a])
   losses=[];leaves=np.array(leaves)
   for mode in range(3):
    keys={};rr=[];cc=[];vv=[]
    for i,b in enumerate(f):
     d=b if not mode else {**b,**ctx[i if mode==1 else idx[i]]}
     for k,v in d.items():rr.append(i);cc.append(keys.setdefault(k,len(keys)));vv.append(v)
    losses.append(fit(csr_matrix((vv,(rr,cc))),np.array(labels),leaves))
   gain=losses[0]-losses[1]
   print(ed,q,j,len(f),np.mean(losses,1).round(5),sum(gain[leaves==l].sum()>0 for l in set(leaves)),len(set(leaves)))
for e in ['ZL','IT']:experiment(e)
