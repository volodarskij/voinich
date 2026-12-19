from common import *
rng=np.random.default_rng(1408);B=4999
def units():
 # Sort line numbers numerically. Across-line results only for contiguous numbered lines.
 for p in focus:
  prev=None;seq=[]
  for i in sorted(np.where(pages==p)[0],key=lambda i:int(names[i].split('.')[1])):
   n=int(names[i].split('.')[1])
   if prev is not None and n!=prev+1:
    yield seq;seq=[]
   seq.extend((i,w) for w in words[i]);prev=n
  if seq:yield seq
seq=[];pairs=defaultdict(list);groups=defaultdict(list)
for block in units():
 start=len(seq);seq.extend(block)
 for j,(i,w) in enumerate(block):
  if min(w)<=1:continue
  groups[pages[i],len(w)].append(start+j)
  for d in range(1,min(16,j)+1):
   l,v=block[j-d]
   if min(v)<=1:continue
   pairs['line' if i==l else 'cross',d].append((start+j-d,start+j))
F=np.array([w[0] for i,w in seq]);E=np.array([w[-1] for i,w in seq]);S=np.tile(np.arange(len(seq),dtype='int16'),(B+1,1))
for g in groups.values():S[1:,g]=np.array(g)[rng.random((B,len(g))).argsort(1)]
def mi(idx):
 u,v=idx.T;out=[]
 for j in range(0,len(S),100):
  perm=S[j:j+100];z=E[perm[:,u]]*D+F[perm[:,v]]+np.arange(len(perm))[:,None]*D*D
  joint=np.bincount(z.ravel(),minlength=len(perm)*D*D).reshape(-1,D,D)/len(idx)
  def h(x):return -(x*np.log2(np.maximum(x,1e-20))).reshape(len(x),-1).sum(1)
  out.extend(h(joint.sum(1))+h(joint.sum(2))-h(joint))
 return np.array(out)
raw=[];stats=[];keys=[]
for kind in ['line','cross']:
 for d in range(1,17):
  ix=np.array(pairs[kind,d]);keys.append((kind,d,len(ix)))
  if len(ix)<2:
   raw.append(['']*3);stats.append(None);continue
  a=mi(ix);null=a[1:];raw.append([a[0],null.mean(),a[0]-null.mean()])
  stats.append((a-null.mean())/null.std() if null.std()>1e-9 else None)
mx=np.max([z[1:] for z in stats if z is not None],axis=0)
mx2=np.max([abs(z[1:]) for z in stats if z is not None],axis=0)
save('lags','type lag n bits expectation excess pMax pTwoSided',([*k,*r,(1+sum(mx>=z[0]))/(B+1) if z is not None else '',(1+sum(mx2>=abs(z[0])))/(B+1) if z is not None else ''] for k,r,z in zip(keys,raw,stats)))
