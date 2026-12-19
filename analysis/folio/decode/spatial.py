from pathlib import Path
import numpy as np,sys,re
from collections import defaultdict,Counter
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parents[1]/'stage39'))
from source import read,write,load,fol
def logistic(x,y):
 b=np.zeros(x.shape[1])
 for _ in range(12):
  p=1/(1+np.exp(-x@b))
  step=np.linalg.solve((x.T*(p*(1-p)))@x+np.eye(len(b))*2,x.T@(y-p)-2*b)
  b+=step
  if abs(step).max()<1e-6:break
 return b
def evaluate(name,data):
 q=np.array([r[0] for r in data]);y=np.array([r[1] for r in data]);u=np.unique(q)
 cats=[r[2] for r in data];top=[k for k,n in Counter(cats).most_common(60) if n>=10]
 X=np.array([r[3] for r in data]);M=np.array([r[4] for r in data])
 pred=[]
 for x in [np.ones((len(y),1)),X,np.column_stack([X,M])]:
  p=np.zeros(len(y))
  for g in u:
   a=q!=g
   features=x
   if x.shape[1]>1:
    vocab=[t for t,n in Counter(np.array(cats)[a]).most_common(60) if n>=10]
    features=np.column_stack([x]+[np.array(cats)==t for t in vocab])
   p[~a]=1/(1+np.exp(-features[~a]@logistic(features[a],y[a])))
  pred.append(p)
 def loss(p):return -np.log2(np.where(y,p,1-p))
 d=loss(pred[1])-loss(pred[2])
 z=np.array([sum(d[q==g]) for g in u])
 s=1-2*((np.arange(2**len(u))[:,None]>>np.arange(len(u)))&1)
 out=dict(family=name,n=len(y),quires=len(u),majority=np.mean((pred[0]>=.5)==y),base=np.mean((pred[1]>=.5)==y),fold=np.mean((pred[2]>=.5)==y),base_bits=loss(pred[1]).mean(),gain_bits=d.mean(),p=np.mean(s@z>=z.sum()-1e-9))
 for r,a,b in zip(data,pred[1],pred[2]):r[5].update(base=a,fold=b)
 return out
obs=defaultdict(list);pages=set()
valid={r.name:r for r in read() if r.kind=='P0' and re.fullmatch('f[0-9]+[rv]',r.p)}
for p in sorted({r.p for r in valid.values()}):
 f=fol(p)
 if not f:continue
 lines=defaultdict(list)
 for w in f['words']:
  key=w[0].split('.w')[0]
  if key in valid:lines[key].append(w)
 for l,ws in lines.items():
  r=valid[l]
  for j,w in enumerate(ws):
   if not w[2] or not w[3] or w[3]!=w[4] or not re.fullmatch('[oeaydiklrtnqshcpfmg]+',w[3]):continue
   a,b,c,d=w[2];x=(a+c)/2/f['width'];y=(b+d)/2/f['height']
   if not (0<x<1 and 0<y<1):continue
   side=1 if p.endswith('r') else -1
   t=w[3];pages.add(p)
   for label,pat in [('ckh/cth','ckh|cth'),('ch/sh','ch|sh'),('k/t','(?<!c)[kt]|(?<=c)[kt](?!h)'),('ain/aiin','aiin|ain'),('p/f','(?<!c)[pf]|(?<=c)[pf](?!h)')]:
    hits=list(re.finditer(pat,t))
    if len(hits)!=1:continue
    h=hits[0];target=int(h.group()==label.split('/')[1])
    start=t[:h.start()];end=t[h.end():];masked=start+'_'+end
    base=[1,side,x,y,x*x,y*y,j/max(1,len(ws)-1),j==0,j==len(ws)-1,len(masked)/5,not start,not end,r.start,r.end,r.lang=='A',r.lang=='B']
    fold=[side*(x-.5),side*(j/max(1,len(ws)-1)-.5),side*(j==0),side*(j==len(ws)-1),side*(x<.25),side*(x>.75),side*(x-.5)*(y-.5)]
    rec=dict(id=w[0],q=r.q,word=t,mask=masked,family=label,target=target,x=x,y=y,from_fold=x if side==1 else 1-x)
    obs[label].append((r.q,target,masked,base,fold,rec))
print('pages',len(pages))
res=[evaluate(k,v) for k,v in obs.items()]
write(D/'spatial.tsv',res);write(D/'predictions.tsv',[r[5] for v in obs.values() for r in v])
