from lex import *
from scipy.stats import binomtest
patterns=[r'a(i{1,2})n$',r'(?<!e)(e{1,2})(?!e)',r'([kt])',r'([cs])h']
def run(ed,q):
 data=defaultdict(list);freq=Counter()
 for r in read(ed):
  if r.kind!='P0' or r.q!=q or not re.fullmatch('f[0-9]+[rv]',r.p):continue
  for w in r.words:
   if not w:continue
   for j,pat in enumerate(patterns):
    if j==0 and re.search(patterns[3],w) or j==3 and re.search(patterns[0],w):continue
    m=list(re.finditer(pat,w))
    if len(m)!=1:continue
    a,b=m[0].span(1);k=(j,w[:a],w[b:]);y=int(w[a:b] in ['ii','ee','t','s'])
    data[r.p,j].append((k,y))
    for l in [None,r.p[:-1]]:
     for z in [k,j]:freq[l,z,y]+=1
 def residual(p,j):
  def prior(k,base):
   counts=[freq[None,k,t]-freq[p[:-1],k,t] for t in (0,1)]
   return (counts[1]+2*base)/(sum(counts)+2)
  return [y-prior(k,prior(j,.5)) for k,y in data[p,j]]
 leaves=sorted({p[:-1] for p,j in data if p.endswith('v') and (p[:-1]+'r',0) in data})
 x=np.array([[[np.mean(residual(l+c,j)) for j in range(4)] for c in 'rv'] for l in leaves])
 write(D/f'{ed}_{q}_disjoint.tsv',[dict(p=l+c,**{f'v{j}':x[i,h,j] for j in range(4)}) for i,l in enumerate(leaves) for h,c in enumerate('rv')])
 rng=np.random.default_rng(42)
 def norm(a):return (a-a.mean())/a.std()
 a,b,c,d=map(norm,[x[:,0,0],x[:,1,0],x[:,0,3],x[:,1,3]])
 observed=(a@d+b@c)/(2*len(a))
 idx=rng.random((99999,len(a))).argsort(1)
 null=(d[idx]@a+c[idx]@b)/(2*len(a))
 loo=[]
 for i in range(len(a)):
  keep=np.arange(len(a))!=i
  loo.append(np.mean([np.corrcoef(u[keep],v[keep])[0,1] for u,v in [(a,d),(b,c)]]))
 print(ed,q,round(observed,3),round((1+sum(abs(null)>=abs(observed)))/100000,4),np.round([min(loo),max(loo)],3))
for ed in ['ZL','IT']:
 for q in 'MT':run(ed,q)
