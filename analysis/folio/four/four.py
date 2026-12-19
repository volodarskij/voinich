from pathlib import Path
import numpy as np,sys,itertools,re
from collections import Counter,defaultdict
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parents[1]/'stage39'))
from source import write,load,FILES
suffix=['edy','eedy','ain','aiin']
codes=np.array(list(itertools.permutations(range(4))))
def get(book):
 out=[]
 for r in load(D.parent/('runs/'+book+'-words.tsv')):
  m=re.fullmatch('(.*?)(eedy|edy|aiin|ain)',r['word'])
  if m:out.append(dict(id=r['id'],page=r['page'],q=r['q'],prefix=m[1],word=r['word'],state=suffix.index(m[2]),bits=format(suffix.index(m[2]),'02b')))
 return out
def sets():
 counts=[Counter((r['prefix'],r['state']) for r in get(b)) for b in FILES]
 main=['qok','ok','qot','ot']
 other=sorted({w for w,s in counts[0] if w not in main and min(c[w,i] for c in counts for i in range(4))>=10})
 return {**{k:[k] for k in main},'merged_k':main[:2],'merged_t':main[2:],'other':other}
def entropy(count):
 p=count/np.maximum(count.sum(-1,keepdims=True),1)
 return -(p*np.log2(np.maximum(p,1e-20))).sum(-1)
def hist(X,k):
 return np.bincount((X+k*np.arange(len(X))[:,None]).ravel(),minlength=len(X)*k).reshape(len(X),k)
def run(book,groups):
 rng=np.random.default_rng(411);N=3000
 data=get(book);write(D/(book+'-stream.tsv'),data)
 out=[];summary=[];codescores=[];trans=[]
 for name,prefix in groups.items():
  rows=[r for r in data if r['prefix'] in prefix]
  page=np.array([r['page'] for r in rows])
  X=np.tile(np.array([r['state'] for r in rows],np.int16),(N,1))
  g=defaultdict(list)
  for i,r in enumerate(rows):g[r['page'],r['prefix']].append(i)
  for ix in g.values():
   if len(ix)>1:X[1:,ix]=rng.permuted(X[1:,ix],axis=1)
  H=np.bincount(X[0]);summary.append(dict(group=name,prefixes=','.join(prefix),n=len(rows),pages=len(set(page)),**dict(zip(suffix,H)),entropy=entropy(H)))
  def report(metric,v,n):
   null=v[1:];delta=abs(v-v.mean())
   out.append(dict(group=name,test=metric,n=n,obs=v[0],null=null.mean(),lo=np.quantile(null,.025),hi=np.quantile(null,.975),p=np.mean(delta>=delta[0]-1e-10)))
  binary=[];C=codes[:,:,None]>>np.array([1,0])&1
  for k in range(5):
   if k==0:
    binary.append(np.broadcast_to((C[:,:,0]==C[:,:,1])@H,(N,len(codes))))
    continue
   ix=np.where(page[k:]==page[:-k])[0]
   M=hist(4*X[:,ix]+X[:,ix+k],16)
   if k==1:
    T=M.reshape(N,4,4)
    report('MI',entropy(T.sum(1))+entropy(T.sum(2))-entropy(M),len(ix))
    for j,key in [(2,'same_family'),(1,'same_length')]:
     report(key,T[:,((np.arange(4)[:,None]^np.arange(4))&j)==0].sum(1)/len(ix),len(ix))
    for i,j in itertools.product(range(4),repeat=2):trans.append(dict(group=name,left=suffix[i],right=suffix[j],obs=T[0,i,j],null=T[1:,i,j].mean()))
   for a,b in [(0,0),(1,1),(1,0),(0,1)]:
    binary.append(M@(C[:,:,a,None]==C[:,None,:,b]).reshape(24,-1).T)
  vals=[]
  for lag in range(1,9):
   k=lag//2
   if lag%2: z=binary[0 if not k else 4*k]+binary[4*(k+1)-1]
   else:z=binary[4*k-3]+binary[4*k-2]
   n=sum(max(0,2*v-lag) for v in Counter(page).values())
   a=z/n;std=a.std(0)
   vals.append(abs(a-a.mean(0))/np.maximum(std,1e-10))
   for j,code in enumerate(codes):
    codescores.append(dict(group=name,encoding=' '.join(format(v,'02b') for v in code),lag=lag,agreement=a[0,j],null=a[1:,j].mean(),z=vals[-1][0,j]))
  peak=np.stack(vals).max((0,2))
  out.append(dict(group=name,test='bits_max',n=len(rows),obs=peak[0],null=peak[1:].mean(),lo=np.quantile(peak[1:],.025),hi=np.quantile(peak[1:],.975),p=np.mean(peak>=peak[0]-1e-9)))
  for k in [3,4]:
   ix=np.where(page[k-1:]==page[:1-k])[0]
   z=sum(X[:,ix+j]*4**j for j in range(k))
   counts=hist(z,4**k)
   report('blocks'+str(k),(counts*(counts-1)//2).sum(1),len(ix))
  print(book,name,len(rows),flush=True)
 for r in out:r['p42']=min(1,r['p']*len(out))
 for key,rows in [('summary',summary),('tests',out),('codes',codescores),('transitions',trans)]:write(D/(book+'-'+key+'.tsv'),rows)
if __name__=='__main__':
 groups=sets()
 for b in FILES:run(b,groups)
