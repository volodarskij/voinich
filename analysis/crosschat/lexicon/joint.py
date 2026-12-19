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
 print(ed,q,len(leaves),'cross side r vs v')
 print(np.corrcoef(x.reshape(len(x),8).T)[:4,4:].round(2))
 write(D/f'{ed}_{q}_joint.tsv',[dict(p=l+c,**{f'v{j}':x[i,h,j] for j in range(4)}) for i,l in enumerate(leaves) for h,c in enumerate('rv')])
 d=[]
 for l in leaves:
  nxt='f'+str(int(l[1:])+1)+'r'
  if (nxt,0) not in data:continue
  a,b,c=[residual(p,0) for p in (l+'r',l+'v',nxt)]
  if min(map(len,[a,b,c]))<8:continue
  d.append([abs(np.mean(a[-8:])-np.mean(b[:8])),abs(np.mean(b[-8:])-np.mean(c[:8]))])
 u,v=np.array(d).T
 print('adjusted',np.mean(d,0).round(3),sum(v>u),len(u),round(binomtest(sum(v>u),len(u)).pvalue,4))
for ed in ['ZL','IT']:
 for q in 'MT':run(ed,q)
