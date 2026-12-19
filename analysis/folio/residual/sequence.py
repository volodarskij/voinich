from pathlib import Path
import numpy as np,sys
from collections import defaultdict,Counter
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parents[1]/'stage39'))
from source import read,write,load,FILES
def dataset(book):
 meta={r.name:r for r in read(book) if r.kind=='P0'}
 rows=load(D.parent/('chain/'+book+'-layer.tsv'))
 for r in rows:
  l,j=r['id'].split('.w')
  a=meta[l]
  r.update(page=a.p,line=l,idx=int(j),q=a.q,last=r['prev'][-1],bit=int(r['residual']),actual=int(r['word'][0]=='q'))
 return rows
def calculate(book):
 rows=dataset(book);n=len(rows)
 groups=defaultdict(list)
 for i,r in enumerate(rows):groups[r['page'],r['last'],r['base']].append(i)
 page,line,idx,bit,actual=[np.array([r[k] for r in rows]) for k in ['page','line','idx','bit','actual']]
 rng=np.random.default_rng(42);N=5000
 B=np.tile(bit.astype('int8'),(N,1));mov=0
 for g in groups.values():
  if np.ptp(bit[g]):
   mov+=len(g);B[1:,g]=rng.permuted(B[1:,g],axis=1)
 print(book,n,mov,bit.sum(),flush=True)
 start=np.array([i for i in range(n) if not i or page[i]!=page[i-1]])
 rel=np.arange(n)-np.maximum.accumulate(np.where(np.isin(np.arange(n),start),np.arange(n),0))
 tests={}
 for name,M in [('error',B),('q',B^(bit^actual).astype('int8'))]:
  for k in range(1,13):
   same=page[k:]==page[:-k]
   tests[name+'_lag'+str(k)]=(M[:,k:]==M[:,:-k]).sum(1,where=same)
  for label,mask in [('direct',(line[1:]==line[:-1])&(np.diff(idx)==1)),('apart',(line[1:]==line[:-1])&(np.diff(idx)>1)),('across',(line[1:]!=line[:-1])&(page[1:]==page[:-1]))]:
   tests[name+'_'+label]=(M[:,1:]==M[:,:-1]).sum(1,where=mask)
  for k in [3,5,8]:
   same=page[k-1:]==page[:1-k]
   eq=M[:,:1-k].copy()
   for j in range(1,k):eq&=M[:,j:j+n-k+1]
   tests[name+'_ones'+str(k)]=eq.sum(1,where=same)
 # count recurring binary motifs and periodicity with phase reset at page start
 motifs=defaultdict(list)
 for j in range(0,N,100):
  C=B[j:j+100]
  for k in [4,8,12]:
   win=np.zeros((len(C),n-k+1),np.int32)
   for i in range(k):win=2*win+C[:,i:i+n-k+1]
   mask=page[k-1:]==page[:1-k]
   counts=np.bincount((win[:,mask]+(2**k)*np.arange(len(C))[:,None]).ravel(),minlength=len(C)*2**k).reshape(len(C),-1)
   motifs['repeat'+str(k)].extend((counts*(counts-1)//2).sum(1))
 for name,x in motifs.items():tests[name]=np.array(x)
 for k in range(2,13):
  ph=rel*2*np.pi/k
  tests['period'+str(k)]=(B@np.cos(ph))**2+(B@np.sin(ph))**2
 T=np.array(list(tests.values()),float)
 z=abs(T-T.mean(1,keepdims=True))/np.maximum(T.std(1,keepdims=True),1e-10)
 out=[dict(test=name,observed=t[0],null=t.mean(),sd=t.std(),p=np.mean(a>=a[0]-1e-9),p_max=np.mean(z.max(0)>=a[0]-1e-9)) for name,t,a in zip(tests,T,z)]
 write(D/(book+'-tests.tsv'),out)
if __name__=='__main__':
 for book in FILES:calculate(book)
