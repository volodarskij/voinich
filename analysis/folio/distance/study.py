from pathlib import Path
import sys,math
from collections import Counter
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'sync'))
from scan import read,FILES,write,token,re,np,defaultdict
def extract(book):
 lines=[l for l in read(book) if l.kind=='P0']
 size=Counter(l.p for l in lines);rank=Counter();rows=[]
 for l in lines:
  rank[l.p]+=1
  for j,w in enumerate(l.words):
   t=token.findall(w)
   i=next((k for k,x in enumerate(t) if x in ('p','f')),None)
   h=next((k for k,x in enumerate(t) if x in ('ch','sh')),None)
   if i is None or h is None:continue
   r=dict(page=l.p,q=l.q,line=l.name,word=w,index=j+1,delta=h-i,pf=t[i],cs=t[h],initial=int(i==0),first=int(j==0),start=int(l.start),row=(rank[l.p]-.5)/size[l.p],row_odd=rank[l.p]%2)
   for name,k in [('left',j-1),('right',j+1)]:
    u=l.words[k] if 0<=k<len(l.words) and l.cuts[min(k,j)]=='.' else ''
    r[name]=u
    for f,group in [('kt',('k','t')),('cs',('ch','sh')),('pf',('p','f')),('ain',('ain','aiin','aiiin'))]:
     r[name+f]=next((int(x!=group[0]) for x in token.findall(u) if x in group),None)
    r[name+'y']=int(u.endswith('y')) if u else None
    r[name+'q']=int(u.startswith('q')) if u else None
    r[name+'len']=len(token.findall(u)) if u else None
   rows.append(r)
 return rows
def exact(rows,keys):
 groups=defaultdict(list)
 for r in rows:groups[tuple(r[k] for k in keys)].append(r)
 dist=np.ones(1);obs=n=0
 for g in groups.values():
  m=len(g);a=sum(r['pf']=='f' for r in g);b=sum(r['cs']=='sh' for r in g)
  if not 0<a<m or not 0<b<m:continue
  n+=m;obs+=sum(r['pf']=='f' and r['cs']=='sh' for r in g)
  p=[math.comb(a,x)*math.comb(m-a,b-x)/math.comb(m,b) for x in range(min(a,b)+1)]
  dist=np.convolve(dist,p)
 x=np.arange(len(dist));mu=x@dist
 def tilt(o):
  v=dist*o**(x.astype(float)-mu);return v/v.sum()
 def solve(fn,z):
  lo,hi=.01,100.
  for _ in range(60):
   mid=(lo*hi)**.5
   if fn(tilt(mid))<z:lo=mid
   else:hi=mid
  return mid
 print(keys,n,obs,round(mu,2),'OR,CI',*[round(v,3) for v in (solve(lambda p:x@p,obs),solve(lambda p:p[obs:].sum(),.025),solve(lambda p:p[obs+1:].sum(),.975))])
def run(book):
 rows=extract(book);write(D/(book+'-words.tsv'),rows)
 print(book,Counter(r['delta'] for r in rows))
 for tail in [[],['delta']]:exact(rows,['page','initial','first']+tail)
 rng=np.random.default_rng(128);N=4999;out=[]
 def outcome(d):return np.array([abs(d),abs(d)>1,d<0],float)
 def test(name,groups):
  groups=[g for g in groups if len(g)>1 and np.ptp([r[0] for r in g])>0]
  if not groups:return
  x=[];y=[];ids=[]
  for j,g in enumerate(groups):
   a,b=zip(*g);x.extend(a-np.mean(a));y.extend(b-np.mean(b,axis=0));ids.extend([j]*len(a))
  x=np.array(x);y=np.array(y);obs=x@y/(x@x);null=[]
  for _ in range(0,N,100):
   p=np.argsort(np.array(ids)+rng.random((min(100,N-len(null)),len(x))),axis=1)
   null.extend((x[p]@y)/(x@x))
  for k,key in enumerate(['absolute','separated','reverse']):
   if np.std(np.array(null)[:,k])<1e-10:continue
   p=(1+sum(abs(np.array(null)[:,k])>=abs(obs[k])-1e-12))/(N+1)
   out.append(dict(feature=name,outcome=key,n=len(x),slope=obs[k],p=p))
 for key in ['row','row_odd','start','first','pf','cs','leftlen','lefty','rightq']+[s+f for s in ('left','right') for f in ('kt','cs','pf','ain')]:
  g=defaultdict(list)
  for r in rows:
   x=r[key]
   if x is None:continue
   if key in ['pf','cs']:x=int(x in ('f','sh'))
   g[r['page']].append((x,outcome(r['delta'])))
  test(key,g.values())
 leaves=defaultdict(lambda:defaultdict(list))
 for r in rows:
  m=re.fullmatch(r'f(\d+)([rv])',r['page'])
  if m:leaves[r['q'],int(m[1])][m[2]].append(outcome(r['delta']))
 for key in ['odd','number','verso']:
  g=defaultdict(list)
  for (q,n),s in leaves.items():
   if key=='verso':
    if len(s)==2:g[q,n]=[(int(k=='v'),np.mean(v,0)) for k,v in s.items()]
   else:g[q].append((n%2 if key=='odd' else n,np.mean(sum(s.values(),[]),0)))
  test(key,g.values())
 for t in out:t['adjusted']=min(1,t['p']*len(out))
 write(D/(book+'-tests.tsv'),sorted(out,key=lambda t:t['p']))
for b in FILES:run(b)
