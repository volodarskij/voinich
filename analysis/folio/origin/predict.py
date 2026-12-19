from graph import *
import numpy as np,math,itertools
from collections import defaultdict
from functools import lru_cache
folds=['TAI','MBJ','CFNO','DEGHSQ']
@lru_cache(None)
def parts(w):return tuple(units(w))
@lru_cache(None)
def scripts(a,b):
 x,y=parts(a),parts(b)
 if len(x)==len(y):return [(u,v) for u,v in zip(x,y) if u!=v]
 if len(x)>len(y):return [(u,'') for i,u in enumerate(x) if x[:i]+x[i+1:]==y]
 return [('',v) for v,u in scripts(b,a)]
def features(rows,held):
 first=defaultdict(Counter);counts=Counter();C=defaultdict(Counter);ops=defaultdict(Counter)
 for r in rows:
  if r['q'] in held:continue
  t=r['word'];counts[t]+=1;first[r['left']][t[0]]+=1
  h='^^^'
  for x in t+'$':
   for k in range(4):C[h[3-k:]][x]+=1
   h=h[1:]+x
  if r['distance']=='1':
   for u,v in scripts(r['source'],t):ops[u][v]+=1
 @lru_cache(None)
 def rate(u,v):
  size=25 if u else 25
  return (ops[u][v]+.5)/(ops[u].total()+size*.5)
 @lru_cache(None)
 def channel(a,b):
  if a==b:return 0
  l=len(parts(a))
  return sum(rate(u,v)/((l if u else l+1)*2) for u,v in scripts(a,b))
 out=[];idx=[];N=counts.total()
 for i,r in enumerate(rows):
  if r['q'] not in held:continue
  if not int(r['gap']):start=i;local=defaultdict(Counter)
  t=r['word'];h='^^^';cp=lp=1
  for pos,x in enumerate(t+'$'):
   p=1/20
   for k in range(4):
    a=h[3-k:];d=C[a];p=(d[x]+6*p)/(d.total()+6)
   cp*=p
   for k in range(1,4):
    a=h[3-k:];d=local[a];p=(d[x]+20*p)/(d.total()+20);d[x]+=1
   if pos==0:
    d=first[r['left']]
    ratio=(d[x]+40*p)/(d.total()+40)/p
   lp*=p;h=h[1:]+x
  n=i-start;values=[0.,0.,0.,0.]
  for j in r['near']:
   a=rows[j]['word'];v=channel(a,t);same=int(a==t)
   values[0]+=same/n;values[1]+=v/n
   if i-j<=8:values[2]+=same/min(8,n);values[3]+=v/min(8,n)
  if not n:values=[lp]*4
  out.append([counts[t]/N,cp,lp,*values,lp*ratio]);idx.append(i)
 return np.array(out),idx
def run(book):
 rows=load(D/(book+'-graph.tsv'))
 edges={r.name+'.w'+str(i+1):r.words[i-1][-1] for r in read(book) if r.kind=='P0' for i in range(1,len(r.words)) if r.words[i-1] and r.cuts[i-1]=='.'}
 for r in rows:r['left']=edges.get(r['id'],'#')
 for r in rows:r['near']=list(map(int,filter(None,r['near'].split(','))))
 models={'general':[0,1],'adaptive':[0,1,2],'copy':[0,1,2,3,5],'edit':[0,1,2,3,5,4,6],'context':[0,1,2,3,5,7],'complete':[0,1,2,3,5,4,6,7]}
 pred={m:np.zeros(len(rows)) for m in models};weights=[]
 for k,g in enumerate(folds):
  # Fit mixture on a disjoint calibration block; exclude it from its own dictionary.
  cal=folds[(k+1)%4]
  tr,idx=features(rows,g+cal)
  tr=tr[[rows[i]['q'] in cal for i in idx]]
  test,ix=features(rows,g)
  for m,cols in models.items():
   a=tr[:,cols];w=np.ones(len(cols))/len(cols)
   for _ in range(120):
    p=a*w;w=(p/p.sum(1,keepdims=True)).mean(0)
   pred[m][ix]=-np.log2(test[:,cols]@w)
   weights.append(dict(test=g,calibration=cal,model=m,weights=','.join('%.6f'%x for x in w)))
   if m=='complete':
    for i,x in zip(ix,test[:,cols]*w):
     rows[i]['copy_share']=(x[3]+x[4])/x.sum() if int(rows[i]['gap']) else 0
     rows[i]['edit_share']=x[5:7].sum()/x.sum() if int(rows[i]['gap']) else 0
 for i,r in enumerate(rows):
  del r['near']
  for m in models:r[m]=pred[m][i]
  r['gain']=pred['copy'][i]-pred['edit'][i]
 write(D/(book+'-residual.tsv'),rows);write(D/(book+'-weights.tsv'),weights)
 q=np.array([r['q'] for r in rows]);u=np.unique(q)
 signs=1-2*((np.arange(2**len(u))[:,None]>>np.arange(len(u)))&1)
 for m in models:
  d=pred[{'complete':'context','context':'copy','edit':'copy','copy':'adaptive','adaptive':'general','general':'general'}[m]]-pred[m];v=np.array([d[q==g].sum() for g in u])
  print(book,m,len(q),pred[m].mean(),sum(v>0),np.mean(signs@v>=v.sum()-1e-8),flush=True)
if __name__=='__main__':
 for b in FILES:run(b)
