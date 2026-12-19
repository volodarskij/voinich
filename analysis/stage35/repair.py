from cross import *
def repair(book,role):
 data=list(stream(book));vv,t=train(data);groups=defaultdict(list)
 for q,p,n,r,x,y,z in data:
  if r==role:groups[q,p].append((vv[x[-1]],vv[y[0]]))
 rng=np.random.default_rng(907)
 out=[]; opts='mnrl';v=np.array([vv[a]for a in opts])
 for truth in opts:
  res=np.zeros((4,5000));n=0;pages=0
  for (q,p),g in groups.items():
   left,right=np.array(g).T
   k=int(np.sum(left==vv[truth]))
   if k==0 or k==len(g):continue
   n+=k;pages+=1
   val=t[q][np.ix_(v,right)]
   val-=val.mean(axis=1,keepdims=True)
   res[:,0]+=val[:,left==vv[truth]].sum(axis=1)
   ix=rng.permuted(np.broadcast_to(np.arange(len(g)),(4999,len(g))),axis=1)[:,:k]
   res[:,1:]+=val[:,ix].sum(axis=2)
  dif=res-res[0]
  best=opts[np.argmax(res[:,0])]
  for i,s in enumerate(opts):
   out.append(dict(book=book,role=role,actual=truth,candidate=s,n=n,pages=pages,bits=round(res[i,0]/n,5),gain=round(dif[i,0]/n,5),p=np.mean(dif[i]>=dif[i,0]-1.e-10),best=best))
 return out
if __name__=='__main__':write(W/'repair.tsv',sum((repair(book,r)for book in FILES for r in ['wrap','in']),[]))
