from pathlib import Path
import numpy as np,re,sys
from collections import Counter,defaultdict
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parents[1]/'stage39'))
from source import read,write,load,FILES
def dataset(book):
 data=[];edges=[]
 for r in read(book):
  if r.kind!='P0':continue
  for j,w in enumerate(r.words):
   if not w:continue
   left=r.words[j-1] if j and r.cuts[j-1]=='.' else ''
   right=r.words[j+1] if j+1<len(r.words) and r.cuts[j]=='.' else ''
   if left:edges.append((len(data)-1,len(data)))
   z=dict(id=r.name+'.w'+str(j+1),q=r.q,page=r.p,word=w,left=left,right=right,frame=re.sub('e+|i+',lambda m:m[0][0].upper(),w))
   for c in 'ei':
    a=re.findall(c+'+',w)
    z[c]=max(map(len,a),default=0);z[c+'n']=len(a);z[c+'mask']=re.sub(c+'+',c.upper(),w)
   data.append(z)
 return data,np.array(edges)
def run(book):
 data,edges=dataset(book);write(D/(book+'-words.tsv'),data)
 rng=np.random.default_rng(42);N=5000
 C=Counter((d['e'],d['i']) for d in data)
 write(D/(book+'-matrix.tsv'),[{'e':e,**{'i'+str(i):C[e,i] for i in range(1+max(x[1] for x in C))}} for e in range(1+max(x[0] for x in C))])
 print(book,len(data),flush=True)
 tests=[]
 def test(name,n,score,side='two',usable=''):
  if side=='two':v=abs(score-score.mean())
  else:v=score if side=='high' else -score
  tests.append(dict(test=name,n=n,variable=usable,obs=score[0],null=score[1:].mean(),lo=np.quantile(score[1:],.025),hi=np.quantile(score[1:],.975),p=np.mean(v>=v[0]-1e-10)))
 def perm(x,g):
  y=np.tile(x.astype('int8'),(N,1))
  for ix in g.values():
   if len(ix)>1 and np.ptp(x[ix]):y[1:,ix]=rng.permuted(y[1:,ix],axis=1)
  return y
 both=[d for d in data if d['en']==d['in']==1]
 e,i=np.array([(r['e'],r['i']) for r in both]).T
 frames=defaultdict(list)
 for j,d in enumerate(both):frames[d['frame']].append(j)
 write(D/(book+'-frames.tsv'),[dict(frame=f,n=len(g),variants=' '.join(k+'×'+str(v) for k,v in Counter(both[j]['word'] for j in g).most_common())) for f,g in sorted(frames.items(),key=lambda z:-len(z[1]))])
 for mode in ['frame','quire']:
  g=defaultdict(list)
  for j,d in enumerate(both):g[d['frame'],d['q'] if mode=='quire' else ''].append(j)
  X=e.astype(float);Y=i.astype(float);v=0;ok=[]
  for a in g.values():
   X[a]-=X[a].mean();Y[a]-=Y[a].mean()
   if np.ptp(e[a]) and np.ptp(i[a]):v+=len(a);ok.extend(a)
  I=perm(i,g)
  corr=I@X/np.linalg.norm(X)/np.linalg.norm(Y)
  test(mode+'_correlation',len(e),corr,'low',v)
  # Count positions in frames where all sums agree despite variable lengths
  same=np.zeros(N)
  for a in g.values():
   if np.ptp(e[a]) and np.ptp(i[a]):same+=len(a)*(np.ptp(I[:,a]+e[a],axis=1)==0)
  test(mode+'_constant_sum',len(e),same,'high',v)
 for mode in ['q','page']:
  R={};V={}
  for c in 'ei':
   g=defaultdict(list);x=np.array([r[c] for r in data])
   for j,d in enumerate(data):
    if d[c+'n']==1:g[d[mode],d[c+'mask']].append(j)
   mu=x.astype(float);V[c]=np.zeros(len(x),bool)
   for a in g.values():
    mu[a]=x[a].mean()
    if np.ptp(x[a]):V[c][a]=True
   use=np.where(V[c])[0];ix=np.zeros(len(x),int);ix[use]=np.arange(len(use))
   R[c]=(perm(x[use],{k:ix[a] for k,a in g.items() if V[c][a[0]]}),mu[use],ix)
  for a in 'ei':
   for b in 'ei':
    valid=V[a][edges[:,0]]&V[b][edges[:,1]]
    l,r=edges[valid].T
    A,M,J=R[a];B,U,K=R[b]
    x=J[l];y=K[r];res=[]
    for j in range(0,N,100):
     f=A[j:j+100,x]-M[x];h=B[j:j+100,y]-U[y]
     res.extend((f*h).sum(1)/np.sqrt((f*f).sum(1)*(h*h).sum(1)))
    test(mode+'_'+a+b,len(l),np.array(res))
 # Bifolios
 leaves=load(D.parent/('structure/'+book+'.tsv'))
 meta={r['page']:tuple(r[k] for k in ('quire','language','hand','illustration')) for r in load(D.parent/(book+'.tsv'))}
 groups=defaultdict(list);pairs=[]
 for j,r in enumerate(leaves):groups[meta['f'+r['n']+'r']].append(j)
 P=np.tile(np.arange(len(leaves)),(N,1))
 for g in groups.values():
  if len(g)<3:continue
  P[1:,g]=np.array(g)[rng.random((N-1,len(g))).argsort(1)]
  pairs.extend((a,b) for a in g for b in g if a<b and leaves[a]['b']==leaves[b]['b'])
 for c in 'ei':
  g=defaultdict(list);by=defaultdict(list)
  for r in data:
   if r[c+'n']==1:g[r[c+'mask']].append(r[c])
  avg={k:np.mean(v) for k,v in g.items()}
  for r in data:
   if r[c+'n']==1:by[r['page']].append(r[c]-avg[r[c+'mask']])
  for r in leaves:
   v=by['f'+r['n']+'r']+by['f'+r['n']+'v']
   r[c+'N']=len(v);r[c]=np.mean(v) if v else np.nan
 write(D/(book+'-leaves.tsv'),leaves)
 X=np.array([[r['e'],r['i']] for r in leaves]);X/=np.nanstd(X,0)
 for far in [False,True]:
  l,r=np.array([(a,b) for a,b in pairs if not far or int(leaves[b]['pos'])-int(leaves[a]['pos'])>1]).T
  d=np.nanmean((X[P[:,l]]-X[P[:,r]])**2,axis=1)
  for label,s in zip(['e','i','joint'],[d[:,0],d[:,1],d.mean(1)]):test(('far_' if far else 'sheet_')+label,len(l),s,'low')
 for t in tests:t['p_adj']=min(1,t['p']*len(tests))
 write(D/(book+'-tests.tsv'),tests)
if __name__=='__main__':
 for b in FILES:run(b)
