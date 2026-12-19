from tokens import *
def counts(stage):
 a=np.zeros((D,D))
 for i,ws in enumerate(S):
  if pages[i] in Tset and split[i] in stage:
   for w,v in zip(ws,ws[1:]):
    if w and v:a[w[-1],v[0]]+=1
 return a
def entropy(c):
 p=c[c>0]/c.sum();return -(p*np.log2(p)).sum()
def mi(a):return entropy(a.sum(0))+entropy(a.sum(1))-entropy(a)
def coarsen(a):
 # Unobserved labels are assigned to -1 and use marginal fallback.
 ri=np.where(a.sum(1)>0)[0];ci=np.where(a.sum(0)>0)[0]
 r=[[i] for i in ri];c=[[i] for i in ci];b=a[np.ix_(ri,ci)]
 def shrink(b,g):
  def cost(v):return entropy(v)*v.sum()
  old=np.array([cost(x) for x in b])
  _,i,j=min((cost(b[i]+b[j])-old[i]-old[j],i,j) for i in range(len(g)) for j in range(i+1,len(g)))
  g[i]+=g[j];g.pop(j);b[i]+=b[j]
  return np.delete(b,j,axis=0)
 for k in range(max(len(r),len(c)),0,-1):
  while len(r)>k:b=shrink(b,r)
  while len(c)>k:b=shrink(b.T,c).T
  yield k,[v[:] for v in r],[v[:] for v in c],b.copy()
def model(a,r,c,b):
 prior=(a.sum(0)+.5)/(a.sum()+.5*D)
 ratio=np.ones_like(a)
 for i,rs in enumerate(r):
  for j,cs in enumerate(c):
   ratio[np.ix_(rs,cs)]=(b[i,j]/prior[cs].sum()+32)/(b[i].sum()+32)
 q=ratio*prior;q/=q.sum(1,keepdims=True)
 return q,q/prior
def choose():
 a=counts([0]);v=counts([1]);test=counts([2]);out=[]
 for k,r,c,b in coarsen(a):
  q,_=model(a,r,c,b)
  out.append([k,len(r),len(c),mi(b),v[np.arange(D),q.argmax(1)].sum()/v.sum(),-(v*np.log2(q)).sum()/v.sum()])
 best=min(t[-1] for t in out);k0=min(t[0] for t in out if t[-1]<=best+.01)
 save('validation','k ends starts trainMI accuracy bits selected',([*row,int(row[0]==k0)] for row in out))
 a+=v;models={};metrics=[];classes=[]
 for k,r,c,b in coarsen(a):
  tag='full' if not models else 'compact' if k==k0 else 'independent' if k==1 else None
  if tag is None:continue
  q,w=model(a,r,c,b)
  if k==1:w[:]=1;q[:]=q[0]
  models[tag]=w
  metrics.append([tag,len(r),len(c),mi(b),int(test.sum()),int(test[np.arange(D),q.argmax(1)].sum()),-(test*np.log2(q)).sum()/test.sum()])
  if tag=='compact':
   for side,gs in [('end',r),('start',c)]:
    for i,g in enumerate(gs):classes.append([side,i,' '.join(signs[g]),int((a.sum(1) if side=='end' else a.sum(0))[g].sum())])
   save('blocks','endClass startClass n lift',([i,j,int(b[i,j]),w[x[0],z[0]]] for i,x in enumerate(r) for j,z in enumerate(c)))
 save('classes','side id glyphs count',classes)
 save('metrics','model ends starts trainMI n hits bits',metrics)
 save('matrix','end start train test fullLift compactLift',([signs[i],signs[j],int(a[i,j]),int(test[i,j]),models['full'][i,j],models['compact'][i,j]] for i in range(2,D) for j in range(2,D)))
 np.savez(P/'matrix.npz',**models)
if __name__=='__main__':choose()
