from pathlib import Path
import sys,csv,itertools,numpy as np
from collections import Counter,defaultdict
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'sync'))
from scan import token,read,write
def extract(w,letters):
 t=token.findall(w)
 a=next((i for i,x in enumerate(t) if x in letters),None)
 b=next((i for i,x in enumerate(t) if x in ('ch','sh')),None)
 if a is None or b is None:return
 i,j=sorted((a,b))
 return b-a,tuple(t[i+1:j])
def run(book):
 rows=[];gaps=[];ctrl=Counter()
 for l in read(book):
  if l.kind!='P0':continue
  for j,w in enumerate(l.words):
   for fam in [('k','t'),('p','f')]:
    v=extract(w,fam)
    if not v:continue
    d,g=v
    if not g:continue
    if fam[0]=='k':
     if not extract(w,('p','f')):ctrl[d,''.join(g)]+=1
     continue
    gaps.append(g);rows.append(dict(page=l.p,q=l.q,line=l.name,index=j+1,word=w,delta=d,gap=''.join(g)))
 assert [(r['line'],r['index'],r['delta']) for r in rows]==[(r['line'],int(r['index']),int(r['delta'])) for r in csv.DictReader(open(D.parent/'distance'/(book+'-words.tsv')),delimiter='\t') if abs(int(r['delta']))>1]
 write(D/(book+'-gaps.tsv'),rows)
 c=Counter((r['delta'],r['gap']) for r in rows)
 write(D/(book+'-vocab.tsv'),[dict(delta=d,gap=g,n=n,kt=ctrl[d,g],kt_total=sum(z for (k,_),z in ctrl.items() if k==d)) for (d,g),n in c.most_common()])
 print(book,len(rows),len(set(gaps)),len(c),sum(n==1 for n in c.values()),sum(n for _,n in c.most_common(4)))
 rng=np.random.default_rng(42);N=4999;tests=[]
 def test(name,obs,null):
  mu=np.mean(null);tests.append(dict(test=name,obs=obs,expected=mu,p=(1+np.sum(abs(null-mu)>=abs(obs-mu)-1e-10))/(N+1)))
 def shuffle(keys):
  ids=np.unique(keys,return_inverse=True)[1]
  return (ids+rng.random((N,len(ids)))).argsort(1)[:,ids.argsort().argsort()]
 d=np.array([r['delta'] for r in rows]);x=np.unique([r['gap'] for r in rows],return_inverse=True)[1]
 def pairs(mask):return np.where(np.triu(mask,1))
 def evaluate(name,a,b,v):
  test(name,(x[a]==x[b]).sum(),(v[:,a]==v[:,b]).sum(1))
 for name,key in [('direction',abs(d)),('page',[str(k)+r['q'] for k,r in zip(d,rows)])]:
  v=x[shuffle(key)]
  if name=='direction':
   a,b=pairs(d[:,None]==-d)
   evaluate(name,a,b,v)
  else:
   p=np.array([r['page'] for r in rows])
   a,b=pairs(p[:,None]==p)
   evaluate(name,a,b,v)
   evaluate('next',a[b==a+1],b[b==a+1],v)
 # Recombine columns separately within signed distance
 obs=0;null=np.zeros(N,int)
 for k in sorted(set(d)):
  if abs(k)<3:continue
  ids=np.where(d==k)[0];a,b=np.triu_indices(len(ids),1)
  if not len(a):continue
  z=np.ones((N,len(a)),bool)
  for col in zip(*(gaps[i] for i in ids)):
   u=np.array(col)[shuffle(np.zeros(len(ids)))]
   z&=u[:,a]==u[:,b]
  obs+=sum(x[ids[a]]==x[ids[b]]);null+=z.sum(1)
 test('columns',obs,null)
 for t in tests:t['adjusted']=min(1,len(tests)*t['p'])
 write(D/(book+'-tests.tsv'),tests)
if __name__=='__main__':
 for book in ['ZL','IT']:run(book)
