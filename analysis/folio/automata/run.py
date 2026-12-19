from pathlib import Path
import numpy as np,sys
D=Path(__file__).resolve().parent
S=D.parent/'states'
sys.path.insert(0,str(S))
from state import logitfit,names,write,load,read,FILES,groups
def sigmoid(x):return 1/(1+np.exp(-x))
def loss(y,b):return np.logaddexp(0,b*(1-2*y))/np.log(2)
def clocks(book):
 a='oeaydiklrtnqshcpfmg';z=[];last=None
 for r in read(book):
  if r.kind!='P0':continue
  if last!=r.p:state=np.ones(2*len(a));pos=0;last=r.p
  for t in r.words:
   z.append([pos,*state]);pos+=1
   for x in t:state[a.index(x)]*=-1
   if t:state[len(a)+a.index(t[-1])]*=-1
 return np.array(z),['symbol_'+x for x in a]+['final_'+x for x in a]
def features(y,w,p,clock,labels):
 n=len(y);idx=np.arange(n)
 start=np.maximum.accumulate(np.where(np.r_[True,p[1:]!=p[:-1]],idx,0))
 near=np.maximum(start,np.searchsorted(w,w-16))
 def prior(v):return np.r_[0,np.cumsum(v)][:-1]
 count=prior(y);count-=count[start]
 def cycles(v):
  out={}
  for k in range(2,13):
   angle=2*np.pi*v/k
   out[k]=np.cos(angle)[:,None] if k==2 else np.column_stack((np.cos(angle),np.sin(angle)))
  return out
 fixed={'switch':{key:clock[w,j+1,None] for j,key in enumerate(labels)},'cycle':{},'counter':{}}
 for label,v in [('word',clock[w,0]),('event',idx-start),('ones',count)]:
  fixed['counter' if label=='ones' else 'cycle'].update({label+str(k):x for k,x in cycles(v).items()})
 for cap in [1,2,4,8,16]:
  z=0;v=[]
  for i,t in enumerate(y):
   if start[i]==i:z=0
   v.append(z/cap);z=min(cap,max(-cap,z+2*t-1))
  fixed['counter']['balance'+str(cap)]=np.array(v)[:,None]
 gap=np.where(idx==start,0,np.diff(w,prepend=w[0]))
 def updated(b):
  e=y-sigmoid(b);c=prior(e)
  X=np.column_stack([(c-c[a])/np.sqrt(2+idx-a) for a in (start,near)])
  decay={}
  for h in [1,2,4,8,16,32,64,128]:
   factor=np.where(gap==0,0,np.exp2(-gap/h))
   v=np.zeros(n);z=0
   for i in range(n):
    v[i]=z*factor[i];z=v[i]+e[i]
   decay['half'+str(h)]=v[:,None]
  return X,dict(fixed,decay=decay)
 return updated
def run(book):
 rows=load(S/(book+'-events.tsv'));data=np.load(S/(book+'.npz'))
 clock,labels=clocks(book);results=[];choices=[];preds=[]
 for fam in names:
  ix=np.array([i for i,r in enumerate(rows) if r['family']==fam])
  sel=[rows[i] for i in ix];y=np.array([int(r['target']) for r in sel])
  q,p=np.array([(r['q'],r['page']) for r in sel]).T
  w=np.array([int(r['wid'])-1 for r in sel])
  updated=features(y,w,p,clock,labels)
  fold=data['folds'][ix];P={'page':np.zeros(len(y))}
  for k in range(4):
   tr=fold!=k;te=~tr;b=data['scores'][k,ix]
   X,models=updated(b)
   baseline=b+X@logitfit(X[tr],y[tr],b[tr]);P['page'][te]=baseline[te]
   for model,variants in models.items():
    best=None
    for name,x in variants.items():
     beta=logitfit(x[tr],y[tr],baseline[tr])
     v=baseline+x@beta
     score=loss(y[tr],v[tr]).sum()
     if best is None or score<best[0]:best=score,name,beta,v
    _,name,beta,v=best
    P.setdefault(model,np.zeros(len(y)))[te]=v[te]
    choices.append(dict(family=fam,model=model,held=groups[k],rule=name,coef=','.join('%.5f'%a for a in beta),gain=np.mean(loss(y[te],baseline[te])-loss(y[te],v[te]))))
  u=np.unique(q);signs=1-2*((np.arange(2**len(u))[:,None]>>np.arange(len(u)))&1)
  for model,v in P.items():
   d=loss(y,P['page'])-loss(y,v)
   a=np.array([d[q==g].sum() for g in u])
   pv=np.mean(signs@a>=a.sum()-1e-10)
   results.append(dict(family=fam,model=model,n=len(y),bits=loss(y,v).mean(),gain=d.mean(),accuracy=np.mean((v>=0)==y),wins=sum(a>0),quires=len(u),p=pv,p28=min(1,pv*28)))
  for i,r in enumerate(sel):
   preds.append(dict(id=r['id'],family=fam,y=y[i],**{m:round(sigmoid(v[i]),7) for m,v in P.items()}))
 write(D/(book+'-results.tsv'),results);write(D/(book+'-choices.tsv'),choices);write(D/(book+'-predictions.tsv'),preds)
 print(book,flush=True)
if __name__=='__main__':
 for b in FILES:run(b)
