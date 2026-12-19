from lengths import *
def soft(x):
 p=np.exp(x-x.max(1,keepdims=True));return p/p.sum(1,keepdims=True)
def fit(base,features,train,y):
 offset=np.log(base)
 # Multinomial offsets, L2 regularisation. Coefficients for each sign, including baseline class.
 n=features.shape[1];m=y.shape[1]
 a=features[train];target=y[train];b=offset[train]
 scale=np.sqrt(np.bincount(a.ravel(),minlength=features.max()+1)+30)[:,None]
 w=np.zeros((len(scale),m));v=w.copy()
 for i in range(60):
  p=soft(b+(v/scale)[a].sum(1))
  diff=p-target
  grad=np.stack([np.bincount(a.ravel(),weights=np.repeat(d,n),minlength=len(w)) for d in diff.T],axis=1)
  z=v-(grad+10*v/scale)/scale*(1.6/n)
  v=z+i/(i+3)*(z-w);w=z
 return soft(offset[~train]+(w/scale)[features[~train]].sum(1))
def run(book):
 data,_=dataset(book);out=[];preds=[]
 for c in 'ei':
  rows=[r for r in data if r[c+'n']==1 and r['left'] and r['right']]
  q=np.array([r['q'] for r in rows]);y=np.eye(4)[[r[c]-1 for r in rows]]
  ids=np.unique([r[c+'mask'] for r in rows],return_inverse=True)[1]
  L=np.unique([r['left'][-1] for r in rows],return_inverse=True)[1]
  R=np.unique([r['right'][0] for r in rows],return_inverse=True)[1]
  scores={k:np.zeros_like(y) for k in ['frame','left','right','both']}
  u=np.unique(q)
  for g in u:
   tr=q!=g;te=~tr
   counts=np.stack([np.bincount(ids[tr],weights=v,minlength=max(ids)+1) for v in y[tr].T],axis=1)
   prior=counts.sum(0)+1;prior/=prior.sum()
   base=counts[ids]+4*prior
   base/=base.sum(1,keepdims=True)
   scores['frame'][te]=base[te]
   for model,X in [('left',L[:,None]),('right',R[:,None]),('both',np.column_stack([L,R+1+L.max()]))]:
    scores[model][te]=fit(base,X,tr,y)
  signs=1-2*((np.arange(2**len(u))[:,None]>>np.arange(len(u)))&1)
  for name,p in scores.items():
   diff=(y*np.log2(p/scores['frame'])).sum(1)
   d=np.array([diff[q==g].sum() for g in u])
   pv=np.mean(signs@d>=d.sum()-1e-10)
   out.append(dict(symbol=c,model=name,n=len(y),accuracy=np.mean(y.argmax(1)==p.argmax(1)),bits=-(y*np.log2(p)).sum(1).mean(),gain=diff.mean(),wins=sum(d>0),quires=len(u),p=pv,p6=min(1,pv*6)))
  for i,r in enumerate(rows):
   preds.append(dict(id=r['id'],symbol=c,frame=r[c+'mask'],preceding=r['left'],following=r['right'],actual=r[c],**{k:int(p[i].argmax()+1) for k,p in scores.items() if k!='frame'},base=int(scores['frame'][i].argmax()+1)))
 write(D/(book+'-models.tsv'),out);write(D/(book+'-predictions.tsv'),preds)
if __name__=='__main__':
 for b in FILES:run(b)
