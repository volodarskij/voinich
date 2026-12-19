from vertical import *
rng=np.random.default_rng(413)
rows=list(load(D/'vertical.tsv'))
def fit(X,y,i,j):
 u=X[i];m=u.mean(0);sd=u.std(0).clip(.0001)
 def scale(x):return np.c_[np.ones(len(x)),((x-m)/sd).clip(-6,6)]
 u=scale(u);v=y[i]
 def loss(b):
  l=u@b
  return (np.logaddexp(0,l)-v*l).sum()+2*b[1:]@b[1:],u.T@(expit(l)-v)+4*np.r_[0,b[1:]]
 res=minimize(loss,np.zeros(u.shape[1]),method='L-BFGS-B',jac=True)
 assert res.success
 return scale(X[j])@res.x
for pair in pairs:
 d=[r for r in rows if r['z'] in pair and r['t'] in pair]
 X=np.array([r['features'].split() for r in d],float)
 h=np.array([r['shift'] for r in d],float);sh=h.copy()
 groups=defaultdict(list)
 for i,r in enumerate(d):groups[r['p'],r['a']].append(i)
 for g in groups.values():sh[g]=rng.permutation(h[g])
 q=np.array([r['q'] for r in d]);a=np.array([r['z']==r['t'] for r in d])
 y=np.array([int((r['z'] if r['z']==r['t'] else r['rf'])==pair[1]) for r in d])
 pred=np.zeros((len(d),3))
 for k in sorted(set(q)):
  j=q==k
  for n,x in enumerate([X,np.c_[X,h],np.c_[X,sh]]):pred[j,n]=fit(x,y,a&~j,j)
 print(pair,'disputed',sum(~a))
 for mask in [a,~a&np.array([r['rf'] in list(pair) for r in d])]:
  if not mask.any():continue
  loss=np.logaddexp(0,pred)-y[:,None]*pred
  delta=loss[:,0]-loss[:,1]
  print(mask.sum(),y[mask].sum(),'loss',loss[mask].mean(0).round(5),'correct',((pred[mask]>0)==y[mask,None]).sum(0),'quires+',sum(delta[mask&(q==k)].sum()>0 for k in set(q[mask])),len(set(q[mask])))
