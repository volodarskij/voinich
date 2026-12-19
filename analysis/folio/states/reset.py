from state import *
def run(book):
 rows=load(D/(book+'-events.tsv'));data=np.load(D/(book+'.npz'))
 fold=data['folds'];n=len(rows)
 y,j,w,para=np.array([[int(r['target']),names.index(r['family']),int(r['wid']),int(r['para'])] for r in rows]).T
 q,page=np.array([[r['q'],r['page']] for r in rows]).T
 ww=np.searchsorted(w,w)
 def start(a):return np.maximum.accumulate(np.where(np.r_[True,a[1:]!=a[:-1]],np.arange(n),0))
 pg=start(page);pa=start(para);near=np.maximum(pg,np.searchsorted(w,w-16))
 P=defaultdict(lambda:np.zeros(n))
 for k,b in enumerate(data['scores']):
  errors=np.eye(7)[j]*(y-1/(1+np.exp(-b)))[:,None]
  def history(a):
   def cum(v):
    c=np.vstack((np.zeros(7),np.cumsum(v,axis=0)))
    return c[ww]-c[a]
   return cum(errors)/np.sqrt(2+cum(np.eye(7)[j]))
  hp,ha,hr,hra=map(history,[pg,pa,near,np.maximum(pa,near)])
  for t in range(7):
   I=(j==t)&(fold!=k);J=(j==t)&(fold==k)
   def score(label,x,offset):
    beta=logitfit(x[I],y[I],offset[I])
    pred=offset+x@beta;P[label][J]=pred[J]
    return pred
   own=score('continuous',np.column_stack([hp[:,t],hr[:,t]]),b)
   score('reset',np.column_stack([ha[:,t],hra[:,t]]),b)
   score('recent_other',hr[:,np.arange(7)!=t],own)
 out=[]
 for label in ['reset','recent_other']:
  for subset,m in [('all',np.ones(n,bool)),('early',(pa!=pg)&(w-w[pa]<8))]:
   def loss(key):return np.logaddexp(0,P[key]*(1-2*y))/np.log(2)
   d=loss('continuous')-loss(label)
   u=np.unique(q[m]);v=np.array([sum(d[m&(q==g)]) for g in u])
   signs=1-2*((np.arange(2**len(v))[:,None]>>np.arange(len(v)))&1)
   out.append(dict(model=label,scope=subset,n=int(sum(m)),gain=d[m].mean(),wins=sum(v>0),p=np.mean(signs@v>=v.sum()-1e-10)))
 write(D/(book+'-reset.tsv'),out)
for b in FILES:run(b)
