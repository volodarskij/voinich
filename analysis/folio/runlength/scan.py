from pathlib import Path
import numpy as np,sys,re,itertools
from collections import Counter,defaultdict
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parents[1]/'stage39'))
from source import FILES,read,write
families=[('ckh','cth'),('cph','cfh'),('ch','sh'),('k','t'),('p','f'),('ain','aiin','aiiin')]
which={t:(a[0],a.index(t)) for a in families for t in a}
token=re.compile('|'.join(sorted(which,key=len,reverse=True))+r'|.')
N=5000
def run(book):
 rng=np.random.default_rng(612)
 pos={p:(ord(x)-65)//2+1 for p,x in re.findall(r'^<(f\d+r)>.*?\$P=([A-Z])',FILES[book].read_text(),re.M)}
 seq=defaultdict(lambda:defaultdict(list));q={}
 for l in read(book):
  if l.kind!='P0' or not re.fullmatch('f[0-9]+[rv]',l.p):continue
  q[l.p]=l.q
  for w in l.words:
   if re.match('q?o[kt]',w):seq['okt'][l.p].append(int(w.lstrip('q')[1]=='t'))
   for t in token.findall(w):
    if t in which:
     f,x=which[t];seq[f][l.p].append(x)
 raw=[];tests=[];values=[]
 for f,pages in seq.items():
  R={}
  for p,s in pages.items():
   r=[len(list(g)) for _,g in itertools.groupby(s)]
   R[p]=r
   raw.append(dict(family=f,page=p,quire=q[p],position=pos.get(p[:-1]+'r',''),symbols=''.join(map(str,s)),runs=' '.join(map(str,r))))
  leaves=[p[:-1] for p in R if p.endswith('r') and p in pos and len(R[p])>=5 and len(R.get(p[:-1]+'v',[]))>=5]
  groups=defaultdict(list)
  for i,l in enumerate(leaves):groups[q[l+'r']].append(i)
  leaves=[leaves[i] for g in groups.values() if len(g)>=2 for i in g]
  print(book,f,len(leaves),flush=True)
  if len(leaves)<8:continue
  Q=np.array([q[l+'r'] for l in leaves]);P=np.array([pos[l+'r'] for l in leaves]);num=np.array([int(l[1:]) for l in leaves])
  perm=np.tile(np.arange(len(Q)),(N,1));flip=rng.choice([-1,1],perm.shape);flip[0]=1
  X=np.array([[np.mean(R[l+s]) for l in leaves] for s in 'rv'])
  Y=X.mean(0);odd=(num%2).astype(float);number=num.astype(float)
  for h in sorted(set(Q)):
   g=np.where(Q==h)[0]
   perm[1:,g]=g[rng.random((N-1,len(g))).argsort(1)]
   for x in (odd,number,Y):x[g]-=x[g].mean()
  def add(name,v,n):
   if v.std()<1e-10:return
   tests.append(dict(family=f,test=name,leaves=len(Q),units=n,obs=v[0],null=v[1:].mean()))
   values.append(v)
  for name,x in [('odd',odd),('number',number)]:
   if x@x:add(name,Y[perm]@x/(x@x),len(Q))
  add('verso',flip@(X[1]-X[0])/len(Q),len(Q))
  a,b=np.where(np.triu((Q[:,None]!=Q)&(P[:,None]==P),1))
  if not len(a):continue
  for k in (2,3):
   sim=0
   for side in 'rv':
    counts=[]
    for l in leaves:
     r=R[l+side];counts.append(Counter(zip(*(r[j:] for j in range(k)))))
    vocab=sorted(set().union(*counts))
    M=np.array([[c[t] for t in vocab] for c in counts],float)
    M/=np.linalg.norm(M,axis=1)[:,None]
    sim+=M@M.T/2
   add('position'+str(k),sim[perm[:,a],perm[:,b]].mean(1),len(a))
 V=np.array(values);Z=abs(V-V.mean(1,keepdims=True))/V.std(1,keepdims=True)
 for t,z in zip(tests,Z):
  t.update(p=np.mean(z>=z[0]-1e-9),pmax=np.mean(Z.max(0)>=z[0]-1e-9))
 write(D/(book+'-runs.tsv'),raw);write(D/(book+'-tests.tsv'),tests)
for book in FILES:run(book)
