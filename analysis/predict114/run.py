from pathlib import Path
import numpy as np,csv,math
from collections import Counter,defaultdict
P=Path(__file__).resolve().parent
def read(n):
 with (P.parent/(n+'.tsv')).open() as f:return list(csv.DictReader(f,delimiter='\t'))
def save(n,h,rows):
 with (P/(n+'.tsv')).open('w') as f:
  w=csv.writer(f,delimiter='\t');w.writerow(h.split());w.writerows(rows)
focus=['f113r','f113v','f114r','f114v']
def fit(X,y):
 # Shared log-linear weights, fitted on out-of-page predictions
 w=np.zeros(X.shape[2]);m=0;v=0;g=np.random.default_rng(42)
 for t in range(1,501):
  i=g.integers(len(y),size=min(512,len(y)));a=X[i];p=prob(a,w)
  p[np.arange(len(i)),y[i]]-=1
  d=np.einsum('ij,ijk->k',p,a)/len(i)+.004*w
  m=.9*m+.1*d;v=.999*v+.001*d*d
  w-=.025*m/(1-.9**t)/(np.sqrt(v/(1-.999**t))+1e-8)
 return w
def prob(X,w):
 s=np.einsum('ijk,k->ij',X,w);s=np.exp(s-s.max(1,keepdims=True));return s/s.sum(1,keepdims=True)
summary=[];cases=[];weights=[]
def run(book,task):
 mod=read('modifiers/'+book);T={r['page'] for r in mod if r['quire']=='T'}
 grid=read('grid16/'+book)
 vocab=Counter(w for r in grid if r['page'] not in focus for w in r['words'].split())
 def gen():
  if task=='D':
   for r in mod:
    if r['kind']=='D':
     yield r['page'],int(r['line']),int(r['word']),0,r['left'],r['next'], '',r['base'],r['bit']
  else:
   for r in grid:
    a=['^']+r['words'].split()+['$']
    for j,w in enumerate(a[1:-1],1):
     if '?' in w:continue
     for i,c in enumerate(w):yield r['page'],int(r['line']),j,i+1,a[j-1],a[j+1],w[:i],w[i+1:],c
 def keys(row):
  p,n,j,i,l,r,u,v,c=row
  a='^'+u;b=v+'$';x=l[-1:];z=r[:1]
  pos=(min(4,len(u)),min(4,len(v)))
  if task=='D':return [0,b,b[:2],b[-3:],len(b),x,l[-2:],l,z,(x,b[:2]),(x,b),(x,z),j==2,n//10]
  return [0,pos,a[-1],b[0],a[-2:],b[:2],a[-3:],b[:3],(a[-1],b[0]),(a[-2:],b[:2]),(a[-3:],b[:3]),(a,b),(a[-3:],b[0]),(a[-1],b[:3]),(pos,a[-1],b[0]),(x,a[-1],b[0]),(z,a[-1],b[0]),(x,len(u)==0),(z,len(v)==0),(l,a[-1],b[0]),(r,a[-1],b[0]),(j==1,pos)]
 abc=sorted({t[-1] for t in gen() if t[0] not in focus})
 enc={c:i for i,c in enumerate(abc)};k=len(abc)
 def counts():return defaultdict(lambda:np.zeros(k,dtype=np.int32))
 total=counts();local=counts();pages=defaultdict(list)
 for row in gen():
  p=row[0]
  if p in T:pages[p].append(row)
  if p in focus:continue
  for h,val in enumerate(keys(row)):
   total[h,val][enc[row[-1]]]+=1
   if p in T:local[h,val][enc[row[-1]]]+=1
 N=sum(map(len,pages.values()));m=len(keys(row));cut=5 if task=='D' else 15
 X=np.empty((N,k,m+10),np.float32);meta=[];Y=[]
 for p,rows in pages.items():
  own=counts();near=defaultdict(list)
  for row in rows:
   for h,val in enumerate(keys(row)):own[h,val][enc[row[-1]]]+=1
   near[row[6:8]].append(row)
  for row in rows:
   _,n,j,i,l,r,u,v,c=row;y=enc[c];ks=list(enumerate(keys(row)))
   C=np.array([total.get(t,np.zeros(k)) for t in ks],float)
   O=np.array([own[t] for t in ks]);L=np.array([local.get(t,np.zeros(k)) for t in ks],float)
   if p not in focus:C-=O;L-=O
   O[:,y]-=1
   h=1 if task=='D' else 11
   same=np.zeros(k)
   for other in (rows if task=='D' else near[u,v]):
    if other is not row:same[enc[other[-1]]]+=math.exp(-abs(other[1]-n)/4)
   if task=='D':
    extras=[O[5],O[2],O[9],L[9],L[5]]
   else:
    extras=[O[2],O[3],O[9],L[15] if not u else np.zeros(k),L[16] if not v else np.zeros(k)]
   F=np.vstack((C,L[h],L[0 if task=='D' else 9],O[h],O[0 if task=='D' else 8],same,*extras))
   X[len(meta)]=np.log(F.T+.35)
   meta.append(row);Y.append(y)
 Y=np.array(Y);test=np.array([r[0] in focus for r in meta]);train=~test
 A=X[test];y=Y[test];rows=[r for r,t in zip(meta,test) if t]
 models={}
 for name,d in [('frequency',1),('word',cut),('external',m+2),('context',m+5),('extra',m+10)]:
  w=fit(X[train,:,:d],Y[train]);models[name]=prob(A[:,:,:d],w)
  weights.append([book,task,name,*w])
 for name,pr in models.items():
  rank=np.argsort(-pr,axis=1);hit=rank[:,0]==y;loss=-np.log2(pr[np.arange(len(y)),y])
  for group in ['all',*focus,'new','seen','high']:
   mask=np.array([group=='all' or group==p or group==('seen' if vocab[u+(c if task!='D' else 'd' if c=='1' else '')+v] else 'new') or group=='high' and pr[b].max()>=.9 for b,(p,n,j,i,l,r,u,v,c) in enumerate(rows)])
   if mask.any():summary.append([book,task,name,group,mask.sum(),hit[mask].sum(),round(hit[mask].mean(),5),round((rank[mask,:3]==y[mask,None]).any(1).mean(),5),round(loss[mask].mean(),5)])
 for t,(p,n,j,i,l,r,u,v,c) in enumerate(rows):
  pr=models['context'][t];best=np.argsort(-pr)[:3]
  cases.append([book,task,p,n,j,i,l,u+'_'+v,r,c,abc[models['word'][t].argmax()],abc[best[0]],round(pr.max(),5),abc[models['extra'][t].argmax()],abc[models['external'][t].argmax()],' '.join(f'{abc[b]}={pr[b]:.4f}' for b in best)])
 print(book,task,N,abc,flush=True)
for book in ['ZL','IT']:
 for task in ['D','char']:run(book,task)
save('scores','book task model group n hits accuracy top3 bits',summary)
save('cases','book task page line word index left mask right actual wordOnly prediction confidence extra external alternatives',cases)
save('weights','book task model '+' '.join('w'+str(i) for i in range(32)),weights)
