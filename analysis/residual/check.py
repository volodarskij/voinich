from data import *
from tests import M,col,page,number,L,first,read
def auc(t,y):return np.mean((y[t==1,None]>y[t==0]).astype(float)+.5*(y[t==1,None]==y[t==0]))
def external():
 q,i,j,t=calculate(1)
 pr=.43*q[1]+.57*q[2]
 u=-np.log2(pr[np.arange(len(t)),t])+(pr*np.log2(pr)).sum(1)
 with zipfile.ZipFile(P.parent/'stage30/refs/explorer.zip') as z:
  meta={}
  for p in np.unique(pages[i]):
   f=json.loads(z.read('data/v1/folio/'+p+'.json'));seen=set()
   for l in f['lines']:
    meta[l[0]]=int(l[2] not in seen);seen.add(l[2])
 np.savez_compressed(P/'check.npz',i=i,j=j,u=u,first=np.array([meta.get(n,-1) for n in names]))
if not (P/'check.npz').exists():external()
def lags(i,j,u,group):
 lags=[];dat=[];edges=[]
 for l in np.unique(i):
  sel=i==l;d=dict(zip(j[sel],u[sel]))
  v=[a*d[k+6] for k,a in d.items() if k+6 in d];lags.extend(v)
  dat.append([len(v),sum(v)])
  par=first[np.where(col('id')==l)[0][0]] if group=='focus' else ex['first'][l]
  edges.append([par,u[sel].mean()])
 a,b=np.array(dat).T
 rng=np.random.default_rng(63);idx=rng.integers(len(a),size=(3000,len(a)))
 y,s=np.array(edges).T
 return [group,len(a),len(lags),np.mean(lags),*np.percentile(b[idx].sum(1)/a[idx].sum(1),[2.5,97.5]),sum(y==1),s[y==1].mean(),s[y==0].mean(),auc(y,s) if min(y)<max(y) else '']
ex=dict(np.load(P/'check.npz'));isT=np.isin(pages[ex['i']],['f103v','f108r','f115v'])
w,m=read('');i,j=np.where(m)
v=[lags(col('id')[i],j,w[i,j,0].real,'focus')]
for g,flag in [('T',isT),('other',~isT)]:
 v.append(lags(*(ex[k][flag] for k in ('i','j','u')),g))
save('replication','group lines pairs lag6 low high paragraphStarts meanFirst meanOther auc',v)
def predict():
 out=[];rows=[]
 z=col('star');valid=z>=0
 for name,mask in [('all',m),('interior',m&(np.arange(m.shape[1])>=8)&(np.arange(m.shape[1])<L[:,None]-8))]:
  sel=valid&mask.any(1)
  val=(w[:,:,0].real*mask).sum(1)/np.maximum(mask.sum(1),1)
  flag=np.zeros(len(z),bool)
  for p in range(4):
   tr=(page!=p)&sel;te=(page==p)&sel
   threshold=.5*(val[tr&(z==1)].mean()+val[tr&(z==0)].mean())
   flag[te]=val[te]>threshold
  for p in [-1,0,1,2,3]:
   te=sel if p==-1 else sel&(page==p)
   y=z[te];b=flag[te]
   rows.append([name,'all' if p==-1 else np.unique(pages[split==2])[p],sum(te),sum(y),sum(b),sum(b*y),np.mean(b==y),b[y==1].mean(),1-b[y==0].mean(),auc(y,val[te])])
  for k in np.where(sel)[0]:out.append([name,M[k]['line'],first[k],z[k],col('fill')[k],mask[k].sum(),val[k],int(flag[k])])
 save('detection','part page lines stars predicted correctStars accuracy recall specificity auc',rows)
 save('lineScores','part line first star fill n residual predicted',out)
predict()
