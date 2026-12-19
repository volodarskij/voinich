from pathlib import Path
import sys,numpy as np
from collections import defaultdict,Counter
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'four'))
from four import get,load,write,FILES
from source import read
def build(book,prefix):
 rows=[r for r in get(book) if r['prefix']==prefix]
 lines={r.name:r for r in read(book) if r.kind=='P0'}
 words={r['id']:r for r in load(D.parent/('runs/'+book+'-words.tsv'))}
 h=defaultdict(list);features=defaultdict(list)
 for r in rows:
  name,j=r['id'].split('.w');line=lines[name];i=int(j)-1
  t=words[r['id']];l=t['left'];u=t['right']
  a,b=map(int,r['bits']);A,B=h['A'],h['B']
  if not A or page!=r['page']:h.clear();A,B=h['A'],h['B']
  page=r['page']
  def history(v):
   return [str(v[-1:]),str(v[-2:]),str(v[-3:]),str(round(5*(sum(v)+2)/(len(v)+4)))]
  features['ha'].append(history(A));features['hb'].append(history(B))
  features['left'].append([l[-1:],l[-2:],l])
  features['pos'].append([str(min(i,5)),str(i==len(line.words)-1),str(line.start),str(line.end),str(min(len(A),6))])
  features['right'].append([u[:1],u[:2],u])
  features['now'].append([str(a),str(a)+l[-1:],str(a)+str(B[-1:])])
  run=0
  for x in A[::-1]:
   if x!=a:break
   run+=1
  ns=[len(A)-sum(A),sum(A),sum(x!=y for x,y in zip(A,A[1:]))]
  features['lag'].append(history(A)+[str(a)+str(A[-1:]),str(a)+str(A[-2:]),str(min(run,5)),str(a)+str(min(run,5))])
  features['count'].append([str(x%k) for x in ns for k in (2,3,4)]+[str(run%2)])
  r.update(A=a,B=b,n0=ns[0],n1=ns[1],flips=ns[2],run=run,left=l,right=u)
  A.append(a);B.append(b)
 return rows,features
def fit(X,y,train):
 x=X[train];target=y[train];n=x.shape[1];m=X.max()+1
 scale=np.sqrt(np.bincount(x.ravel(),minlength=m)+16)
 w=np.zeros(m);v=w.copy()
 for i in range(110):
  p=1/(1+np.exp(-(v/scale)[x].sum(1)))
  grad=np.bincount(x.ravel(),weights=np.repeat(p-target,n),minlength=m)+4*v/scale
  z=v-grad/scale*(3/n);v=z+i/(i+3)*(z-w);w=z
 return 1/(1+np.exp(-(w/scale)[X[~train]].sum(1)))
models={'A0':'ha','A1':'ha pos left','A2':'ha pos left right','B0':'hb pos left','B1':'hb pos left now','B2':'hb pos left now lag','B3':'hb pos left now lag count'}
def test(book,prefix,rows,f):
 q=np.array([r['q'] for r in rows]);qs=np.unique(q)
 signs=1-2*((np.arange(2**len(qs))[:,None]>>np.arange(len(qs)))&1)
 out=[];loss={};acc={}
 for m,feats in models.items():
  lists=[['bias']+sum([f[k][i] for k in feats.split()],[]) for i in range(len(rows))]
  X=np.column_stack([np.unique(col,return_inverse=True)[1] for col in zip(*lists)])
  X+=np.cumsum(np.r_[0,X.max(0)[:-1]+1])
  y=np.array([r[m[0]] for r in rows]);p=np.zeros(len(y))
  for g in qs:p[q==g]=fit(X,y,q!=g)
  for r,v in zip(rows,p):r[m]=v
  loss[m]=-np.log2(np.where(y,p,1-p));acc[m]=np.mean((p>=.5)==y)
  if m[1]=='0':continue
  base=m[0]+str(int(m[1])-1)
  diff=loss[base]-loss[m];v=np.array([diff[q==g].sum() for g in qs])
  pv=np.mean(signs@v>=v.sum()-1e-10)
  out.append(dict(prefix=prefix,model=m,ref=base,n=len(rows),accuracy=acc[m],base=acc[base],gain_bits=diff.mean(),wins=sum(v>0),quires=len(v),p=pv,p5=min(1,pv*5)))
 return out
def cycles(prefix,rows):
 rng=np.random.default_rng(42);n=10000
 g=defaultdict(list);v=np.array([r['B'] for r in rows],float)
 for i,r in enumerate(rows):g[r['page'],r['A']].append(i)
 for a in g.values():v[a]-=v[a].mean()
 Y=np.tile(v,(n,1))
 for a in g.values():
  if np.ptp(v[a]):Y[1:,a]=rng.permuted(Y[1:,a],axis=1)
 stats=[];out=[]
 for c in ['n0','n1','flips']:
  x=np.array([r[c] for r in rows])
  for k in range(2,13):
   t=2*np.pi*x/k
   score=(Y@np.sin(t))**2+(Y@np.cos(t))**2
   z=(score-score.mean())/score.std()
   stats.append(z);out.append(dict(prefix=prefix,counter=c,period=k,z=z[0],p=np.mean(z>=z[0]-1e-9)))
 peak=np.max(stats,axis=0)
 for r in out:r['pmax']=np.mean(peak>=r['z']-1e-9)
 return out
if __name__=='__main__':
 for book in FILES:
  out=[];res=[];allrows=[]
  for prefix in ['qok','ok','qot','ot']:
   rows,f=build(book,prefix);out+=test(book,prefix,rows,f);res+=cycles(prefix,rows);allrows+=rows
   print(book,prefix,flush=True)
  for key,rs in [('models',out),('cycles',res),('predictions',allrows)]:write(D/(book+'-'+key+'.tsv'),rs)
