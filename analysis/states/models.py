from common import *
def norm(x):return x/x.sum(-1,keepdims=True)
def score(q,y):
 return (q.argmax(1)==y).mean(),-np.log2(q[np.arange(len(y)),y]).mean()
D=len(signs)
def freq(keys,labels,d):
 return np.bincount(keys*D+labels,minlength=d*D).reshape(d,D)[:,cols]
def counts(stage):
 ids=np.where(split[qpos[:,0]]==stage)[0];r,j=qpos[ids].T
 tr=np.where(split<stage)[0];t,k=np.where(X[tr]>1);v=X[tr[t],k]
 prior=norm(np.bincount(v,minlength=D)[cols]+.5)
 per=[]
 for m in range(2,33):
  p=norm(freq(k%m,v,m)+100*prior)
  per.append(p[j%m])
 return np.stack(per)
def calc():
 ix=np.where(split==2)[0];tr=np.where(split<2)[0]
 ids=np.where(split[qpos[:,0]]==2)[0];r,j=qpos[ids].T
 t,k=np.where(X[tr]>1);t=tr[t];v=X[t,k]
 prior=norm(np.bincount(v,minlength=D)[cols]+.5)
 res={'prior':np.tile(prior,(len(j),1))}
 def ctx(r,j,dist):
  z=j+dist
  return np.where((z>=0)&(z<lens[r]),X[r,z.clip(0,X.shape[1]-1)],0)
 for sign,name in [(-1,'left'),(1,'right')]:
  a=np.zeros(len(k),int);b=np.zeros(len(j),int);q=res['prior']
  for d in range(1,6):
   a=a*D+ctx(t,k,sign*d);b=b*D+ctx(r,j,sign*d)
   keys,h=np.unique(a,return_inverse=True)
   ct=freq(h,v,len(keys));i=np.searchsorted(keys,b).clip(max=len(keys)-1)
   q=norm(ct[i]*(keys[i]==b)[:,None]+8*q)
   res[name+str(d)]=q
 res['both5']=norm(res['left5']*res['right5']/prior)
 for lo,hi in [(1,2),(3,8),(9,32)]:
  log=np.zeros_like(res['prior'])
  for distance in range(lo,hi+1):
   for s in [-distance,distance]:
    p=norm(freq(ctx(t,k,s),v,D)+40*prior)
    log+=np.log(p[ctx(r,j,s)]/prior)
  res[f'lag{lo}_{hi}']=norm(prior*np.exp(log/np.sqrt(hi-lo+1)))
 # Word classes encode first and last groups and a length bin
 def group(v):
  c=signs[v]
  return next((i for i,g in enumerate([('a','o'),('d','q'),('ch','sh'),('e','i'),('k','t'),('y','n'),('l','r','s')]) if c in g),7)
 G=np.array([group(i) for i in range(D)])
 def cls(w):return (min(2,(len(w)-1)//3)*8+G[w[0]])*8+G[w[-1]]
 N=193;edges=np.zeros((N,N));qmap={};Ppos=defaultdict(lambda:np.zeros(D))
 for l in range(len(X)):
  cuts=np.r_[0,np.flatnonzero(np.diff(W[l,:lens[l]]))+1,lens[l]]
  seq=[X[l,a:b] for a,b in zip(cuts,cuts[1:])]
  cs=[192]+[cls(w) for w in seq]+[192]
  if split[l]<2:
   for a,b in zip(cs,cs[1:]):edges[a,b]+=1
  for pos,w in enumerate(seq):
   for z,c in enumerate(w):
    key=(min(z,6),min(len(w)-1-z,6))
    if split[l]<2:Ppos[key][c]+=1
    else:qmap[l,cuts[pos]+z]=(key,w,z,cs[pos],cs[pos+2])
 save('edges','source destination count',([i,j,int(edges[i,j])] for i,j in zip(*np.where(edges))))
 ref=norm(edges.sum(0)+1);trans=norm(edges+20*ref)
 probs=[];withgraph=[]
 for l,o in zip(r,j):
  key,w,z,before,after=qmap[l,o];p=norm(Ppos[key][cols]+10*prior)
  w=w.copy();w[z]=0
  candidates=np.array([cls(np.where(np.arange(len(w))==z,c,w)) for c in cols])
  factor=trans[before,candidates]/ref[candidates]*trans[candidates,after]/ref[after]
  probs.append(p);withgraph.append(norm(p*np.sqrt(factor)))
 res['wordPosition']=np.array(probs);res['graph']=np.array(withgraph)
 return res
def hq(k,stage):return np.mean([np.load(P/f'h{k}_{s}_{stage}.npz')['q'] for s in (17,71)],0)
if __name__=='__main__':
 R=calc();val=Y[split[qpos[:,0]]==1];t=Y[split[qpos[:,0]]==2]
 ks=[2,4,8,16,32,64]
 h=min(ks,key=lambda k:score(hq(k,1),val)[1])
 for k in ks:R['HMM'+str(k)]=hq(k,2)
 ps=counts(1);pt=counts(2);best=min(range(31),key=lambda j:score(ps[j],val)[1])
 R['period']=pt[best];print('chosen',h,best+2)
 save('validation','model accuracy bits',[[f'HMM{k}',*score(hq(k,1),val)] for k in ks]+[[f'period{i+2}',*score(q,val)] for i,q in enumerate(ps)])
 for key,name in [('rlong','text'),('opt1','image')]:
  R[name]=np.load(P.parent/'masked114'/(key+'.npy'))
 R['hybrid']=.8*R['text']+.2*R['image']
 for name in ['text','hybrid']:
  for k in ['HMM'+str(h),'period','graph','wordPosition','lag1_2','lag3_8','lag9_32','left5','right5','both5']:
   R[name+'+'+k]=.9*R[name]+.1*R[k]
 np.savez_compressed(P/'predictions.npz',**R)
 out=[]
 for key,q in R.items():
  assert np.allclose(q.sum(1),1)
  for p in ['all',*np.unique(pages[split==2])]:
   mask=np.ones(len(t),bool) if p=='all' else pages[qpos[split[qpos[:,0]]==2,0]]==p
   u,v=score(q[mask],t[mask]);out.append([key,p,mask.sum(),round(u*mask.sum()),u,v])
   if p=='all':print(key,round(u*mask.sum()),round(u,5),round(v,5))
 save('scores','model page n hits accuracy bits',out)
