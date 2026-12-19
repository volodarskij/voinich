from theme import *
def similarity(sets0):
 names=sorted(set().union(*sets0));A=np.array([[w in a for w in names]for a in sets0],dtype=float)
 return names,A,A/np.linalg.norm(A,axis=1,keepdims=True)
def choose4(C):
 hi=np.argpartition(-C,1,axis=1)[:,:2]
 lo=np.argpartition(C,1,axis=1)[:,:2]
 return np.concatenate([hi,lo],axis=1)
def selected():
 t=Trial(labels('heads',0),'sheet',19999);out=[];detail=[]
 for book,ed,j in [('ZL','ZL',False),('join','ZL',True),('IT','IT',False)]:
  names,A,B0=similarity(sets(ed,j))
  k=len(t.Y);W=np.zeros((k,n));ids0=np.arange(k)
  def score(x):
   d=x[:,t.i]-x[:,t.j]
   return .5+.5*(np.sign(d)*t.goal)@t.w
  def rec(name,values):
   out.append(dict(book=book,stat=name,value=round(values[0],8),p=round(np.mean(values>=values[0]-1.e-10),7),size=k,mean=round(np.mean(values),7)))
  # Fixed table, reselect the conspicuous words after each permutation.
  for q in ['all']+sorted(set(qs)):
   mask=(np.array(qs)==q)
   eligible=np.where(~mask)[0]
   N=32 if q=='all' else n
   # Only forms present on at least one active page can have a nonzero weight.
   freq=t.train[:,eligible]@B0[eligible]
   sel=choose4(freq)
   w=sel[0];keys=[names[i]for i in w];v=freq[0,w]
   detail.append(dict(book=book,held=q,positive=' '.join(keys[:2]),negative=' '.join(keys[2:]),weights=' '.join(f'{u:.5f}'for u in v)))
   if q=='all':
    rec('positive_max',np.max(freq,axis=1));rec('negative_max',-np.min(freq,axis=1))
    rec('four_weights',(np.take_along_axis(freq,sel,axis=1)*[1,1,-1,-1]).sum(axis=1))
    pred=A.T[sel[:,0]]+A.T[sel[:,1]]-A.T[sel[:,2]]-A.T[sel[:,3]]
    rec('selected_in_sample',score(pred))
   else:
    a=A[mask].T
    W[:,mask]=a[sel[:,0]]+a[sel[:,1]]-a[sel[:,2]]-a[sel[:,3]]
  rec('selected_out',score(W))
 write(T/'maximum.tsv',out);write(T/'selection.tsv',detail)
def controls2():
 info,z=grp('all')
 d=defaultdict(list)
 for i,t in enumerate(info):d[t['p'],t['g']].append(i)
 Y=labels('heads',0);t=Trial(Y,'sheet',9999);result=[]
 for tag,ed,join in [('ZL','ZL',False),('join','ZL',True),('IT','IT',False)]:
  _,_,A=similarity(sets(ed,join));m=A@A.T
  for cols in [('hinge',),('hinge','grid','box'),('background',)]:
   kernels=[]
   for col in cols:
    x=transform(z,col)
    X=np.stack([np.concatenate([x[d[p,g]].mean(axis=0)for g in symbols])for p in ids])
    X-=X.mean(axis=0)
    X=X/np.sqrt((X*X).sum()/len(X))
    kernels.append(X@X.T)
   G=np.mean(kernels,axis=0)
   # Subtract predictions for every vector under a model fit only on other quires.
   residual=np.zeros_like(G)
   for q in sorted(set(qs)):
    test=np.array(qs)==q;tr=~test
    yc=A[tr].mean(axis=0);X=A-yc
    center=np.eye(n)-np.ones((n,1))@(tr.astype(float)[None,:]/sum(tr))
    K=center@G@center.T
    weights=np.linalg.solve(K[np.ix_(tr,tr)]+np.eye(sum(tr)),X[tr])
    delta=X-K[:,tr]@weights
    residual[test]=delta[test]@delta.T
   a,_=t.test(residual.T,book=tag,removed='+'.join(cols))
   result.append(a)
 write(T/'partial.tsv',result)
def power():
 v=labels('heads',0);r=np.random.default_rng(38330)
 t=Trial(v,'sheet',101)
 # Conditional alternative. One assignment per replicate, 999 shuffled assignments for calibration.
 out=[]
 for model in ('exact','changed'):
  s=sets('ZL',False)
  if model=='changed':s=triples(s)
  base=np.array([[len(x&y)for y in s]for x in s]);length=np.array(list(map(len,s)))
  for prob in [0,.5,1.]:
   result=[]
   for trial in range(100):
    y=t.Y[trial+1]
    index=np.where((y>0)&(r.random(n)<prob),y,0)
    bonus=(index[:,None]==index[None,:])&(index[:,None]>0)
    new=base+bonus*(1 if model=='exact'else 2)
    scale=np.sqrt(length+(index>0)*(1 if model=='exact'else 4))
    z=Trial(y,'sheet',1000).test(new/(scale[:,None]*scale[None,:]))[0]
    result.append(z)
   out.append(dict(model=model,rate=prob,n=100,mean=round(mean(z['score']for z in result),6),wins=sum(z['score']>=.65 and z['p']<.01 for z in result)))
 write(T/'random_power.tsv',out)
if __name__=='__main__':selected();controls2();power()
