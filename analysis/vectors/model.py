import numpy as np
def softmax(z):
 e=np.exp(z-z.max(1,keepdims=True));return e/e.sum(1,keepdims=True)
def net(x,y,test,n,kind,seed):
 rng=np.random.default_rng(seed);d=x.shape[1];width=128
 def init(i,j):return (rng.standard_normal((i,j))*np.sqrt(2/i)).astype('f')
 deep=kind!='linear'
 params=[np.zeros((d,n),'f'),np.zeros(n,'f')]
 if deep:params=[init(d,width),np.zeros(width,'f'),init(width,n),np.zeros(n,'f')]
 mask=np.ones_like(params[0])
 if kind=='separate':
  mask[:d//2,width//2:]=0;mask[d//2:,:width//2]=0
  params[0]*=mask*np.sqrt(2)
 m=[np.zeros_like(p) for p in params];v=[a.copy() for a in m];t=0
 for epoch in range(16):
  order=rng.permutation(len(y))
  for j in range(0,len(y),256):
   i=order[j:j+256];u=x[i]
   if deep:
    h=np.maximum(u@params[0]+params[1],0)
    h*=((rng.random(h.shape)<.75)/.75).astype('f')
   else:h=u
   err=softmax(h@params[-2]+params[-1]);err[np.arange(len(i)),y[i]]-=1;err/=len(i)
   grad=[h.T@err,err.sum(0)]
   if deep:
    dh=(err@params[2].T)*(h>0)/.75;grad=[(u.T@dh)*mask,dh.sum(0)]+grad
   t+=1;lr=.003*(1 if epoch<12 else .35)*np.sqrt(1-.999**t)/(1-.9**t)
   for a,b,c,g in zip(params,m,v,grad):
    g+=.0002*a;b*=.9;b+=.1*g;c*=.999;c+=.001*g*g
    a-=lr*b/(np.sqrt(c)+1e-8)
 if deep:test=np.maximum(test@params[0]+params[1],0)
 return softmax(test@params[-2]+params[-1])
def neighbors(x,y,test,n,base):
 out=[]
 for j in range(0,len(test),128):
  z=test[j:j+128]
  d=(x*x).sum(1)-2*z@x.T+(z*z).sum(1)[:,None]
  ids=np.argpartition(d,63,axis=1)[:,:64]
  for i in ids:out.append((np.bincount(y[i],minlength=n)+8*base)/72)
 return np.array(out)
def eva(x,y,test,n,base):
 def count(a,b):
  t=np.zeros((max(a.max(),b.max())+1,n))
  np.add.at(t,(a,y),1);return t[b]
 l,r=x.T;u,v=test.T;pair=count(l*256+r,u*256+v)
 sides=count(l,u)+count(r,v)
 a=(sides+12*base)/(sides.sum(1,keepdims=True)+12)
 return (pair+8*a)/(pair.sum(1,keepdims=True)+8)
