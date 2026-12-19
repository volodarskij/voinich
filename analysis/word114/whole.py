from tokens import *
def make(train):
 freq=Counter(t[0] for t in train);V=sorted(freq);index={w:i for i,w in enumerate(V)}
 base=np.array([freq[w] for w in V],float);base/=base.sum()
 edge=[np.zeros((D,D)) for _ in range(2)];big=[defaultdict(Counter) for _ in range(2)]
 cats=[np.array([w[j] for w in V]) for j in (0,-1)]
 for w,l,r,*_ in train:
  for k,n in enumerate([l,r]):
   if n:
    edge[k][n[k-1],w[-k]]+=1;big[k][n][index[w]]+=1
 ratios=[]
 for e in edge:
  prior=e.sum(0)+.5;prior/=prior.sum()
  ratios.append((e+32*prior)/(e.sum(1,keepdims=True)+32)/prior)
 lengths=np.array(list(map(len,V)))
 def score(l,r):
  weight=ratios[0][l[-1],cats[0]]*ratios[1][r[0],cats[1]]
  boost=base*weight;boost/=boost.sum()
  for k,nb in enumerate([l,r]):
   c=big[k].get(nb,{})
   q=boost.copy()*24
   for j,n in c.items():q[j]+=n
   boost=q/q.sum()
  return [base,base*weight,boost]
 return V,index,lengths,score
def run(stage,region):
 tr,te=data(stage,region)
 if stage==1:te=[t for t in te if pages[t[3]] in Tset]
 V,index,lensV,score=make(tr)
 out=[];details=[];Y0=np.array([index.get(w,-1) for w,*_ in te])
 Q=np.zeros((2,3,len(te),5),int)-2
 for i,(w,l,r,line,j) in enumerate(te):
  for k,v in enumerate(score(l,r)):
   for h in (0,1):
    ix=np.arange(len(V)) if not h else np.where(lensV==len(w))[0]
    if len(ix):
     # stable lexical tie break
     best=ix[np.argsort(-v[ix],kind='stable')[:5]];Q[h,k,i,:len(best)]=best
    if stage==2:details.append(['T' if region else 'all',h,['frequency','edges','neighbors'][k],names[line],j+1,show(l),show(w),show(r),int(w in index),*[show(V[b]) if b>=0 else '-' for b in Q[h,k,i]]])
 for h in (0,1):
  for k,key in enumerate(['frequency','edges','neighbors']):
   hit=Q[h,k]==Y0[:,None]
   out.append([stage,'T' if region else 'all',h,key,len(te),sum(Y0>=0),hit[:,0].sum(),hit[:,0].mean(),hit.any(1).sum(),hit.any(1).mean()])
 return out,details
if __name__=='__main__':
 out=[];d=[]
 for stage in (1,2):
  for region in (False,True):
   a,b=run(stage,region);out+=a;d+=b
 save('whole','stage corpus lengthKnown model n inVocab hits accuracy hits5 top5',out)
 save('predictions','corpus lengthKnown model line ordinal left actual right seen first second third fourth fifth',d)
