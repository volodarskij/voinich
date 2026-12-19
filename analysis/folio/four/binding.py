from four import *
def run(book,groups):
 data=get(book);out=[]
 leaves=load(D.parent/('structure/'+book+'.tsv'))
 meta={d['page']:tuple(d[k] for k in ('quire','language','hand','illustration')) for d in load(D.parent/(book+'.tsv'))}
 N=5000;rng=np.random.default_rng(42)
 for name,pref in groups.items():
  F=defaultdict(lambda:np.zeros(4))
  for d in data:
   if d['prefix'] in pref:F[d['page']][d['state']]+=1
  L=[];G=defaultdict(list)
  for d in leaves:
   p='f'+d['n']
   if min(F[p+s].sum() for s in 'rv')>0:
    G[meta[p+'r']].append(len(L));L.append(d)
  G=[g for g in G.values() if len(g)>=3]
  if not G:continue
  X=np.array([[F['f'+r['n']+s] for s in 'rv'] for r in L])
  X=np.sqrt(X/X.sum(2,keepdims=True))
  P=np.tile(np.arange(len(L)),(N,1));pairs=[]
  ids=np.concatenate(G)
  for g in G:
   P[1:,g]=np.array(g)[rng.random((N-1,len(g))).argsort(1)]
   pairs.extend((i,j) for i,j in itertools.combinations(g,2) if L[i]['b']==L[j]['b'])
  A=X.mean(1);B=A.copy()
  for g in G:B[g]-=B[g].mean(0)
  def save(label,y,n):
   out.append(dict(group=name,test=label,n=n,obs=y[0],null=y[1:].mean(),p=np.mean(y>=y[0]-1e-10)))
  save('leaf',(X[ids,0]*X[P[:,ids],1]).sum(2).mean(1),len(ids))
  if pairs:
   i,j=np.array(pairs).T
   save('sheet',(A[P[:,i]]*A[P[:,j]]).sum(2).mean(1),len(i))
  sign=np.array([(-1)**int(L[i]['n']) for i in ids])
  save('parity',np.linalg.norm(sign@B[P[:,ids]],axis=1),len(ids))
  flip=rng.choice([-1,1],(N,len(ids)));flip[0]=1
  save('side',np.linalg.norm(flip@(X[ids,0]-X[ids,1]),axis=1),len(ids))
 for r in out:r['p_adj']=min(1,r['p']*len(out))
 write(D/(book+'-binding.tsv'),out)
if __name__=='__main__':
 groups=sets()
 for b in FILES:run(b,groups)
