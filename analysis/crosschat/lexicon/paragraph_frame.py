from mask_network import *
from itertools import combinations
@lru_cache(None)
def one(a,b):
 if len(a)>len(b):return one(b,a)
 if len(a)==len(b):return sum(x!=y for x,y in zip(a,b))==1
 return len(b)==len(a)+1 and any(b[:i]+b[i+1:]==a for i in range(len(b)))
@lru_cache(None)
def score(a,b):
 e=cls(a)[1]
 if e!=cls(b)[1] or a==b:return (0,0)
 return (1,0) if one(a,b) else (0,1)
def build(ed):
 g=defaultdict(list);freq=Counter();par=Counter()
 for r in read(ed):
  if r.kind!='P0':continue
  par[r.p]+=int(r.start)
  for i,(a,b) in enumerate(zip(r.words,r.words[1:])):
   if a and b and r.cuts[i]=='.':freq[r.p,a,b]+=1
  for i,w in enumerate(r.words[1:-1],1):
   a,b=r.words[i-1],r.words[i+1]
   if not w or not a or not b or w in (a,b) or r.cuts[i-1:i+1]!=['.','.']:continue
   g[r.p,w].append((a,b,r.line,i,par[r.p],r.q))
 out=[]
 for (p,w),v in g.items():
  for (a,b,l,i,h,q),(x,y,m,j,k,_) in combinations(v,2):
   obs=np.add(score(a,b),score(x,y));exp=np.add(score(a,y),score(x,b))
   kind='overlap' if l==m and abs(i-j)<=2 else 'line' if l==m else 'para' if h==k else 'across'
   unique=max(freq[p,a,w],freq[p,w,b],freq[p,x,w],freq[p,w,y])==1
   out.append(dict(q=q,p=p,leaf=re.match('f[0-9]+',p)[0],kind=kind,u=int(unique),n=len(v),w=w,l=l,i=i,m=m,j=j,a=a,b=b,x=x,y=y,short=(obs[0]-exp[0])/len(v),far=(obs[1]-exp[1])/len(v)))
 return out
def report(d):
 rng=np.random.default_rng(42)
 for kind in ['all','overlap','line','para','across','unique','unique_para']:
  data=[r for r in d if kind=='all' or kind==r['kind'] or kind.startswith('unique') and r['u'] and (kind=='unique' or r['kind']=='para')]
  by=defaultdict(lambda:np.zeros(2))
  for r in data:by[r['leaf']]+=[r['short'],r['far']]
  z=np.array(list(by.values()));z=np.c_[z,z.sum(1)]
  sims=rng.multinomial(len(z),np.ones(len(z))/len(z),size=5000)@z
  print(kind,len(data),len(z),z.sum(0).round(2),np.quantile(sims,[.025,.975],axis=0).round(1).tolist())
if __name__=='__main__':
 for ed in ['ZL','IT']:
  d=build(ed);write(D/(ed+'_paragraph_frame.tsv'),d);print(ed);report(d)
