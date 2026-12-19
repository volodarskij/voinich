from sequence import *
def fit(X,y,train):
 # Sparse binary logistic regression, L2 penalty. Fit on training rows only.
 A=X[train];target=y[train];d=X.max()+1
 scale=np.sqrt(np.bincount(A.ravel(),minlength=d)+8)
 w=np.zeros(d);u=w.copy()
 for i in range(120):
  p=1/(1+np.exp(-(u/scale)[A].sum(1)))
  grad=np.bincount(A.ravel(),weights=np.repeat(p-target,A.shape[1]),minlength=d)+2*u/scale
  v=u-grad/scale*(3/A.shape[1])
  u=v+(v-w)*(i/(i+3));w=v
 return (w/scale)[X[~train]].sum(1)
def run(book):
 rows=dataset(book);y=np.array([r['actual'] for r in rows]);q=np.array([r['q'] for r in rows])
 columns=[];history=[]
 for i,r in enumerate(rows):
  a=r['last'];b=r['base'];p=r['prev'];history=history if i and rows[i-1]['page']==r['page'] else []
  last=history[-1] if history else None
  gap='start' if not last else 'break' if last['line']!=r['line'] else 'direct' if last['idx']+1==r['idx'] else 'apart'
  match='none' if not last else str(last['base']==b)
  base=['bias',a,b,b[:3],b[-2:],p,p[-2:],a+'|'+b[:3],a+'|'+b,gap,match,str(min(r['idx'],6))]
  def extra(k):
   h=''.join(str(t[k]) for t in history[-4:])
   return [h[-1:],h[-2:],h[-4:],gap+h[-1:],a+h[-1:],match+h[-1:]]
  columns.append((base,extra('bit'),extra('actual')))
  history.append(r)
 pred=[];tests=[];scores=[]
 for name,m in [('base',[0]),('residual',[0,1]),('previous_q',[0,2]),('both',[0,1,2])]:
  data=[sum([r[k] for k in m],[]) for r in columns]
  X=np.column_stack([np.unique(col,return_inverse=True)[1] for col in zip(*data)])
  X+=np.cumsum(np.r_[0,X.max(0)[:-1]+1])
  logits=np.zeros(len(y))
  for g in np.unique(q):logits[q==g]=fit(X,y,q!=g)
  p=1/(1+np.exp(-logits));loss=-np.log2(np.where(y,p,1-p));scores.append(loss)
  for r,v in zip(rows,p):r['prob_'+name]=v
  delta=scores[0]-loss
  dif=np.array([delta[q==g].sum() for g in np.unique(q)])
  signs=1-2*((np.arange(2**len(dif))[:,None]>>np.arange(len(dif)))&1)
  tests.append(dict(model=name,accuracy=np.mean((p>=.5)==y),bits=loss.mean(),gain=delta.mean(),wins=sum(dif>0),p=np.mean(signs@dif>=dif.sum()-1e-10)))
  print(book,tests[-1],flush=True)
 write(D/(book+'-models.tsv'),tests);write(D/(book+'-prob.tsv'),rows)
for b in FILES:run(b)
