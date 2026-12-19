from chain import *
from source import read
for book in FILES:
 data=[]
 for r in read(book):
  if r.kind!='P0':continue
  for i,t in enumerate(r.words[1:-1],1):
   l,a=r.words[i-1],r.words[i+1]
   if not l or not a or not t or r.cuts[i-1:i+1]!=['.','.']:continue
   h,b=split(t,'unit')
   if h in ['o','qo'] and b:data.append((r.p,b,l[-1],int(h=='qo'),split(a,'unit')[0],r.ill))
 rng=np.random.default_rng(42)
 def test(k):
  g=defaultdict(list)
  for p,b,l,z,a,i in data:g[p,b,l if k else ''].append((z,a))
  vals=np.zeros(10000);n=0;groups=0
  for a in g.values():
   t=np.array([v for v,x in a]);m=t.sum()
   if not 0<m<len(a) or len(set(x for v,x in a))<2:continue
   n+=len(a);groups+=1
   cats=sorted(set(x for v,x in a))
   counts=np.array([sum(x==c for v,x in a) for c in cats])
   sim=rng.multivariate_hypergeometric(counts,m,size=len(vals))
   sim[0]=[sum(v for v,x in a if x==c) for c in cats]
   vals+=((sim-counts*m/len(a))**2/counts).sum(1)*len(a)**2/(m*(len(a)-m))
  print(book,k,groups,n,vals[0],vals.mean(),np.mean(vals>=vals[0]-1e-8))
 test(False);test(True)
 for sec in 'HSBP':
  a=[r for r in data if r[-1]==sec]
  print(book,sec,[(sum(z for p,b,l,z,h,i in a if (l=='y')==f),sum((l=='y')==f for p,b,l,z,h,i in a)) for f in [True,False]])
