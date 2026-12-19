from paragraph_frame import *
from scipy.optimize import minimize
from scipy.special import softmax,logsumexp
labels='dy y ey aiin ol ar or al ain o s m r d n l other'.split()
def label(w):
 x=cls(w)[1];return labels.index(x) if x in labels else len(labels)-1
def build(ed):
 hist=defaultdict(list);counts=defaultdict(Counter);d=[]
 for r in read(ed):
  if r.kind!='P0':continue
  prev=hist[r.p];pc=counts[r.p]
  for i in range(4,len(r.words)):
   w=r.words[i];a=r.words[i-4:i]
   if not w or not all(a) or r.cuts[i-4:i]!=['.']*4 or len(prev)<3:continue
   d.append((r.q,r.p,r.name,i,r.start,w,a,prev[-3:],pc.copy()))
  for w in r.words:
   if w:prev.append(w);pc[label(w)]+=1
 return d
def run(ed):
 d=build(ed);n=len(d);k=len(labels)
 y=np.array([label(r[5]) for r in d]);Y=np.eye(k)[y];q=np.array([r[0] for r in d])
 prior=np.array([[r[-1][j] for j in range(k)] for r in d])
 local=np.array([np.bincount([label(w) for w in r[6][:-1]],minlength=k) for r in d])
 far=np.array([np.bincount([label(w) for w in r[7]],minlength=k) for r in d])
 preds={s:np.zeros_like(Y) for s in ['pos','page','last','control','local','both']}
 out=[dict(q=r[0],p=r[1],line=r[2],i=r[3],w=r[5],context=' '.join(r[6]),clean=int(all(w!=r[5] and not one(w,r[5]) for w in r[6])),target=labels[y[i]]) for i,r in enumerate(d)]
 for hold in sorted(set(q)):
  te=q==hold;tr=~te
  cnt=defaultdict(lambda:np.zeros(k))
  def keys(r):
   w=r[6][-1];a,b=cls(w)
   return ['all',('pos',min(10,r[3]),r[4]),('a',a),('b',b),('w',w)]
  for i in np.where(tr)[0]:
   for key in keys(d[i]):cnt[key][y[i]]+=1
  base=cnt['all']+.5;base/=base.sum()
  # Fit weights for page and local counts on training data with leave-one-out frequency features.
  mat=np.array([[cnt[t] for t in keys(r)[1:]] for r in d])-tr[:,None,None]*Y[:,None,:]
  logs=np.log((mat+np.array([100,100,100,30])[None,:,None]*base)/base)
  logs-=logs.mean(2,keepdims=True)
  page=np.log((prior+60*base)/base);page-=page.mean(1,keepdims=True)
  X=np.stack([logs[:,0],page,*[logs[:,j] for j in [1,2,3]],far,local],axis=2)
  lb=np.log(base)
  for mode,cols in zip(preds,[[0],[0,1],list(range(5)),list(range(6)),[0,1,2,3,4,6],list(range(7))]):
   A=X[tr][:,:,cols];B=Y[tr]
   def obj(b):
    h=lb+np.einsum('ijk,k->ij',A,b)
    return logsumexp(h,axis=1).sum()-(B*h).sum()+2*b@b,np.einsum('ij,ijk->k',softmax(h,axis=1)-B,A)+4*b
   fit=minimize(obj,np.zeros(len(cols)),method='L-BFGS-B',jac=True)
   assert fit.success
   preds[mode][te]=softmax(lb+np.einsum('ijk,k->ij',X[te][:,:,cols],fit.x),axis=1)
   if mode=='both':print(hold,fit.x.round(3))
 for mode,z in preds.items():
  for i,r in enumerate(out):
   r[mode]=labels[z[i].argmax()];r[mode+'_loss']=-np.log2(z[i,y[i]])
 write(D/(ed+'_forward.tsv'),out)
 np.savez_compressed(D/(ed+'_forward.npz'),**preds)
 for tag,sel in [('all',np.ones(n,bool)),('clean',np.array([bool(r['clean']) for r in out])),('other',~np.isin(q,['M','T']))]:
  print(ed,tag,sum(sel))
  for mode,z in preds.items():print(mode,round(-np.log2((Y*z).sum(1)[sel]).mean(),6),sum(z[sel].argmax(1)==y[sel]))
if __name__=='__main__':
 for ed in ['ZL','IT']:run(ed)
