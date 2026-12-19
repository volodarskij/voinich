from base import *
def logitfit(X,y,b):
 w=np.zeros(X.shape[1])
 for _ in range(6):
  p=1/(1+np.exp(-b-X@w))
  w+=np.linalg.solve((X.T*(p*(1-p)))@X+4*np.eye(len(w)),X.T@(y-p)-4*w)
 return w
def run(book):
 rows=load(D/(book+'-events.tsv'));data=np.load(D/(book+'.npz'))
 fold=data['folds'];n=len(rows)
 y,j,w,para=np.array([[int(r['target']),names.index(r['family']),int(r['wid']),int(r['para'])] for r in rows]).T
 q,page=np.array([[r['q'],r['page']] for r in rows]).T
 first=np.array([r['first'] for r in rows])
 # Indicators computed only for later positions of a paragraph
 F=np.array([[int(t.startswith('q')),int(t.endswith('y')),len(t)/5,int(bool(t))]+[sum((2*z-1) for i,z,l,h in events(t) if i==k) for k in range(7)] for t in first])
 ww=np.searchsorted(w,w)
 def start(a):return np.maximum.accumulate(np.where(np.r_[True,a[1:]!=a[:-1]],np.arange(n),0))
 pg=start(page);pa=start(para);near=np.maximum(pg,np.searchsorted(w,w-16))
 P=defaultdict(lambda:np.zeros(n));weights=[]
 for k,b in enumerate(data['scores']):
  errors=np.eye(7)[j]*(y-1/(1+np.exp(-b)))[:,None]
  def history(a):
   def cum(v):
    c=np.vstack((np.zeros(7),np.cumsum(v,axis=0)))
    return c[ww]-c[a]
   return cum(errors)/np.sqrt(2+cum(np.eye(7)[j]))
  hp,ha,hr=map(history,[pg,pa,near])
  W=np.zeros((7,7));parts=[]
  for t in range(7):
   I=(j==t)&(fold!=k);J=(j==t)&(fold==k)
   def score(label,x,offset):
    beta=logitfit(x[I],y[I],offset[I])
    pred=offset+x@beta;P[label][J]=pred[J]
    return pred,beta
   P['base'][J]=b[J]
   ownpage,_=score('page',np.column_stack([hp[:,t],hr[:,t]]),b)
   own,_=score('own',ha[:,[t]],ownpage)
   mask=np.arange(7)!=t
   noreset,_=score('cross_page',hp[:,mask],own)
   other,coef=score('cross',ha[:,mask],own)
   W[t,mask]=coef
   score('cross_plus',ha[:,mask],noreset)
   score('opening',F,other)
   parts.append((I,J,own))
  # Approximate the off-diagonal coupling by one shared state, ignoring self.
  A=W.copy()
  for _ in range(15):
   u,s,v=np.linalg.svd(A,full_matrices=False)
   np.fill_diagonal(A,np.diag(np.outer(u[:,0]*s[0],v[0])))
  for t,(I,J,own) in enumerate(parts):
   state=v[0].copy();state[t]=0
   X=(ha@state)[:,None]
   beta=logitfit(X[I],y[I],own[I])
   P['shared'][J]=own[J]+X[J,0]*beta[0]
   weights.append(dict(fold=k,target=names[t],**dict(zip(names,W[t]))))
 write(D/(book+'-weights.tsv'),weights)
 out=[]
 for label,ref in [('page','base'),('own','page'),('cross','own'),('shared','own'),('cross_page','own'),('cross_plus','cross_page'),('opening','cross')]:
  def loss(a):return np.logaddexp(0,P[a]*(1-2*y))/np.log(2)
  l0=loss(ref);l=loss(label)
  for t in [-1]+list(range(7)):
   m=(j==t) if t>=0 else np.ones(n,bool)
   if label=='opening':m&=first!=''
   u=np.unique(q[m]);d=np.array([(l0-l)[m&(q==g)].sum() for g in u])
   signs=1-2*((np.arange(2**len(u))[:,None]>>np.arange(len(u)))&1)
   p=np.mean(signs@d>=d.sum()-1e-10)
   out.append(dict(model=label,reference=ref,family='ALL' if t<0 else names[t],n=sum(m),base_bits=l0[m].mean(),gain_bits=(l0-l)[m].mean(),base_acc=np.mean((P[ref][m]>=0)==y[m]),accuracy=np.mean((P[label][m]>=0)==y[m]),wins=sum(d>0),quires=len(u),p=p,p7=min(1,p*7)))
 write(D/(book+'-results.tsv'),out)
 for label in P:
  for r,v in zip(rows,P[label]):r[label+'_prob']=round(1/(1+np.exp(-v)),6)
 write(D/(book+'-predictions.tsv'),rows)
if __name__=='__main__':
 for b in FILES:run(b)
