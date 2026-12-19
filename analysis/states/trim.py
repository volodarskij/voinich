from common import *
def mi(count):
 n=count.sum()
 def h(x):
  p=x[x>0]/n;return -(p*np.log2(p)).sum()
 return h(count.sum(0))+h(count.sum(1))-h(count)
D=len(signs)
def periodic(ix):
 i,j=np.where((X[ix]>1)&(np.arange(X.shape[1])>=8)&(np.arange(X.shape[1])<lens[ix,None]-8));v=X[ix][i,j]
 def calc(k,offset):
  t=(j+offset[i])%k
  return mi(np.bincount(t*D+v,minlength=k*D).reshape(k,D))
 rng=np.random.default_rng(42)
 return np.array([[calc(k, np.zeros(len(ix),int) if not b else rng.integers(k,size=len(ix))) for k in range(2,33)] for b in range(1000)])
def mutual(ix):
 x=X[ix,:max(lens[ix])];valid=x>1
 def calc(a):
  res=[]
  for k in range(1,33):
   l,r=a[:,:-k],a[:,k:];ok=(l>1)&(r>1)
   res.append(mi(np.bincount((l*D+r)[ok],minlength=D*D).reshape(D,D)))
  return res
 # shuffle legible symbols inside each line, fixing unknowns
 rng=np.random.default_rng(88);rows,js=np.where(valid);ans=[calc(x)]
 for _ in range(999):
  z=x.copy();ix2=np.argsort(rows+rng.random(len(js)));z[rows,js]=x[rows[ix2],js[ix2]]
  ans.append(calc(z))
 return np.array(ans)
def summary(a,start):
 null=a[1:];m=null.mean(0);sd=null.std(0)
 maxZ=((null-m)/sd).max(1)
 return [[j+start,v,m[j],v-m[j],(1+sum(null[:,j]>=v))/len(a),(1+sum(maxZ>=(v-m[j])/sd[j]))/len(a)] for j,v in enumerate(a[0])]
for name,fn,start in [('trim',periodic,2)]:
 res=summary(fn(np.where(split==2)[0]),start)
 save(name,'distance rawBits nullBits excess p pMax',res)
 print(name,sorted(res,key=lambda v:v[-1])[:5],flush=True)
