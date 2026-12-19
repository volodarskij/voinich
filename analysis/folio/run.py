from pathlib import Path
import sys,re,collections as c
import numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'stage39'))
import iv
N=9999
def freq(items):
 a=c.Counter(items)
 return {k:(v/a.total())**.5 for k,v in a.items()}
def features(lines):
 w=[x for l in lines for x in l if x]
 edges=[s+x for l in lines for s,x in [('L',l[0][:2]),('R',l[-1][-2:])] if x]
 return [freq(x[i:i+2] for t in w for x in ['^'+t+'$'] for i in range(len(x)-1)),freq(w),freq(edges),
 freq(s+x for s,t in [('L',lines[0][0]),('R',lines[-1][-1])] if t for x in [t[:2],t[-2:],t]),
 dict(lines=len(lines),words=len(w),length=np.mean(list(map(len,w))),perline=len(w)/len(lines),legs=sum(t.count('i') for t in w)/len(w),odd=sum(t.count('i')%2 for t in w)/len(w))]
def run(book):
 rng=np.random.default_rng(42)
 rows=c.defaultdict(list); meta={}
 for r in iv.read(book):
  if re.fullmatch('f[0-9]+[rv]',r.p) and r.kind=='P0':
   k=int(r.p[1:-1]),r.p[-1]
   rows[k].append(r.words);meta[k]=(r.q,r.lang,r.hand,r.ill)
 keys=sorted(k for k,l in rows.items() if sum(bool(t) for a in l for t in a)>=25)
 f={k:features(rows[k]) for k in keys}
 leaves=[n for n,s in keys if s=='r' and (n,'v') in f and meta[n,'r']==meta[n,'v']]
 print(book,len(keys),len(leaves))
 with (D/(book+'.tsv')).open('w') as out:
  print('page','quire','language','hand','illustration','paired',*f[keys[0]][4],sep='\t',file=out)
  for n,s in keys:print(f'f{n}{s}',*meta[n,s],int(n in leaves),*f[n,s][4].values(),sep='\t',file=out)
 X=[]
 for j in range(5):
  cols=sorted(set().union(*(f[k][j] for k in keys)))
  a=np.array([[f[k][j].get(x,0) for x in cols] for k in keys])
  if j==4:a=(a-a.mean(0))/a.std(0)
  X.append(a)
 def side(n,s):return np.eye(len(keys))[keys.index((n,s))]
 def leaf(n):return (side(n,'r')+side(n,'v'))/2
 def match(n,m):return m in leaves and meta[n,'r']==meta[m,'r']
 def test(name,pairs):
  q=np.array([meta[n,'r'][0] for n,d in pairs])
  A=np.stack([d for n,d in pairs])
  S=rng.choice([-1.,1.],(N+1,len(q)));S[0]=1
  print(name,len(q),len(set(q)),[n for n,d in pairs])
  for x in X:
   z=A@x
   K=(z@z.T)*(q[:,None]!=q)
   scores=(S*(S@K)).sum(1)
   pred=K.sum(1)
   margin=S*(S@K)
   acc=((margin>1e-10)+.5*(abs(margin)<=1e-10)).mean(1)
   print('acc_p=%.4f'%np.mean(acc>=acc[0]),end=' ')
   print('%.1f %.4f'%(100*acc[0],(1+sum(scores[1:]>=scores[0]-1e-9))/(N+1)))
 test('r-v',[(n,side(n,'r')-side(n,'v')) for n in leaves])
 test('odd-even',[(n,leaf(n)-leaf(n+1)) for n in leaves if n%2 and match(n,n+1)])
 test('interaction',[(n,side(n,'r')-side(n,'v')-side(n+1,'r')+side(n+1,'v')) for n in leaves if n%2 and match(n,n+1)])
 pos={int(n):(ord(p)-65)//2+1 for n,p in re.findall(r'^<f(\d+)r>.*?\$P=([A-Z])',iv.FILES[book].read_text(),re.M)}
 test('quire',[(n,leaf(n)-leaf(n+1)) for n in leaves if match(n,n+1) and pos[n]%2 and pos[n+1]==pos[n]+1])
 # Compare both possible orientations of adjacent leaves
 adj=[n for n in leaves if match(n,n+1)]
 print('spread',len(adj))
 S=rng.choice([-1.,1.],(N+1,len(leaves))); S[0]=1
 for x in X[:4]:
  a=np.array([[side(n,s)@x for s in 'rv'] for n in leaves])
  ii=np.array([leaves.index(n) for n in adj])
  same=(a[ii,0]*a[ii,1]).sum(1).mean()
  sim=a[ii]@a[ii+1].transpose(0,2,1)
  y=sim[np.arange(len(ii)),(S[:,ii]>0).astype(int),(S[:,ii+1]<0).astype(int)].mean(1)
  print('same %.5f facing %.5f random %.5f p %.4f'%(same,y[0],y.mean(),np.mean(y>=y[0]-1e-10)))
 rng=np.random.default_rng(42)
 pairs=[n for n in leaves if n%2 and match(n,n+1)]
 signs=rng.choice([-1.,1.],(N+1,len(pairs))); signs[0]=1
 for x in X[:4]:
  delta=np.array([((side(n,"r")-side(n+1,"r"))@x)@((side(n,"v")-side(n+1,"v"))@x)/2 for n in pairs])
  print("binding",delta.mean(),sum(delta>0),np.mean(signs@delta>=delta.sum()-1e-10))
  near=np.array([(side(n,"v")@x)@((side(n,"r")-side(n+1,"r"))@x) for n in pairs])
  print("equal distance",near.mean(),sum(near>0),np.mean(signs@near>=near.sum()-1e-10))
  if x is X[1]:print("errors",[n for n,d in zip(pairs,delta) if d<=0])
 rng=np.random.default_rng(42)
 # Periodic alignment of leaf profiles, conditional on metadata
 groups=c.defaultdict(list)
 for n in leaves:groups[meta[n,'r']].append(n)
 ns=np.array([n for g in groups.values() if len(g)>=3 for n in g])
 A=np.stack([leaf(n) for n in ns])
 P=np.tile(np.arange(len(ns)),(N+1,1))
 for g in groups.values():
  if len(g)<3:continue
  ix=np.where(np.isin(ns,g))[0]
  A[ix]-=A[ix].mean(0)
  P[1:,ix]=ix[rng.random((N,len(ix))).argsort(1)]
 K=sum((A@x)@(A@x).T/np.linalg.norm(A@x)**2 for x in X)
 ids=sorted(set(int(x) for x in re.findall(r'^<f(\d+)[rv]\d?>',iv.FILES[book].read_text(),re.M)))
 print('periods',len(ns))
 results=[]
 for nums in [ns,np.array([ids.index(n)+1 for n in ns])]:
  for p in range(2,13):
   t=nums[P]*2*np.pi/p
   y=sum(((a@K)*a).sum(1) for a in [np.sin(t),np.cos(t)])
   results.append((y-y.mean())/y.std())
 R=np.array(results)
 print('z',R[:,0].round(2),'max p',np.mean(R.max(0)>=R[:,0].max()-1e-9))
for book in iv.FILES:run(book)
