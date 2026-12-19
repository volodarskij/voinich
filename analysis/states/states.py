from hmm import *
from models import score
def posterior(pi,A,B):
 masked=[];seen=[];locations=[]
 for l in np.where(split==2)[0]:
  s=X[l,:lens[l]];left=[pi];right=[np.ones(len(pi))]
  for v in s[:-1]:left.append(norm(left[-1]*B[v])@A)
  for v in s[:0:-1]:right.append(A@norm(right[-1]*B[v]))
  h=norm(np.array(left)*right[::-1])
  for j,v in enumerate(s):
   if v<=1:continue
   masked.append(h[j]);seen.append(norm(h[j]*B[v]))
   locations.append([names[l],j+1,signs[v],int(j==0 or W[l,j-1]!=W[l,j]),int(j==len(s)-1 or W[l,j+1]!=W[l,j])])
 return np.array(masked),np.array(seen),locations
def ari(u,v):
 a=np.bincount(u*64+v,minlength=4096).reshape(64,64)
 def pairs(x):return (x*(x-1)/2).sum()
 b=pairs(a.sum(0));c=pairs(a.sum(1));e=b*c/pairs(np.array([len(u)]))
 return (pairs(a)-e)/((b+c)/2-e)
summary=[];assignments=[];out=[]
for seed in [17,71]:
 M=np.load(P/f'h64_{seed}_2.npz')
 masked,seen,L=posterior(M['pi'],M['A'],M['B'])
 assignments.append([masked.argmax(1),seen.argmax(1)])
 pos=np.array([r[-2:] for r in L])
 for i in range(64):
  b=M['B'][:,i];idx=b.argsort()[::-1][:3]
  summary.append([seed,i,seen[:,i].sum(),*np.average(pos,weights=seen[:,i],axis=0),*sum(([signs[j],b[j]] for j in idx),[]),M['A'][i].argmax()])
 for r,m,s in zip(L,masked,seen):out.append([seed,*r,m.argmax(),m.max(),s.argmax(),s.max()])
print('ARI',*[ari(u,v) for u,v in zip(*assignments)])
save('states','seed id mass wordStart wordEnd first p1 second p2 third p3 next',summary)
save('locations','seed line position sign start end hidden pHidden observed pObserved',out)
# Conditional probabilities must not change after erasing an individual target.
model=tuple(M[t] for t in ('pi','A','B'))
for ix in [0,500,1100]:
 l,j=qpos[split[qpos[:,0]]==2][ix];v=X[l,j];X[l,j]=1
 assert np.allclose(predict(model,2)[ix],M['q'][ix]);X[l,j]=v
Q=dict(np.load(P/'predictions.npz'));ids=split[qpos[:,0]]==2;t=Y[ids];ll=qpos[ids,0]
rng=np.random.default_rng(42);groups=[np.where((split==2)&(pages==p))[0] for p in np.unique(pages[split==2])]
draw=np.hstack([rng.choice(g,(5000,len(g))) for g in groups])
results=[]
for u,v in [('left5','right5'),('left2','right2'),('wordPosition','graph'),('prior','period'),('HMM32','HMM64'),('text','text+HMM64'),('hybrid','hybrid+HMM64'),('hybrid','hybrid+both5'),('text','text+both5')]:
 a,b=Q[u],Q[v];hit=(b.argmax(1)==t).astype(float)-(a.argmax(1)==t);saving=np.log2(b[np.arange(len(t)),t]/a[np.arange(len(t)),t])
 N,H,S=[np.bincount(ll,weights=w,minlength=len(X))[draw].sum(1) for w in [None,hit,saving]]
 results.append([u,v,sum(hit>0),sum(hit<0),hit.mean(),*np.percentile(H/N,[2.5,97.5]),saving.mean(),*np.percentile(S/N,[2.5,97.5])])
save('changes','base candidate gains losses delta lo hi bitSaving loBits hiBits',results)
save('cases','line position actual HMM64 text hybrid hybridHMM64',([names[l],j+1,abc[c],*[abc[Q[k][i].argmax()] for k in ['HMM64','text','hybrid','hybrid+HMM64']]] for i,((l,j),c) in enumerate(zip(qpos[ids],t))))
