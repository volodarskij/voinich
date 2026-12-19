from pathlib import Path
import numpy as np,sys,re,itertools
from collections import defaultdict,Counter
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parents[1]/'stage39'))
from source import read,write,load,FILES
def run(book):
 angles={p:((int(h)*60+int(m))%720)/720 for p,h,m in re.findall(r'^<(f\w+\.\d+),.Lz>\s*<!(\d+):(\d+)>',FILES['ZL'].read_text(),re.M)}
 rings=defaultdict(list);index=Counter();out=[]
 for r in read(book):
  if r.kind!='Lz':continue
  if r.marker=='@':index[r.p]+=1
  if r.name not in angles or not all(r.words):continue
  t=''.join(r.words);v=re.sub('ckh|cth|cph|cfh|ch|sh|ai{1,3}n|[kt]|[pf]',lambda m:dict(ckh='K',cth='K',cph='P',cfh='P',ch='C',sh='C',k='T',t='T',p='F',f='F').get(m[0],'N'),t)
  rings[r.p,index[r.p]].append(len(out))
  out.append(dict(id=r.name,page=r.p,ring=index[r.p],angle=angles[r.name],text=t,reduced=v))
 write(D/(book+'-labels.tsv'),out)
 rng=np.random.default_rng(42);n=len(out)
 vals=[]
 for key in ['text','reduced']:
  ts=[r[key] for r in out]
  for j in [0,1,2]:
   if j==0:a=np.equal.outer(ts,ts).astype(float)
   if j==1:a=np.equal.outer([t[:2] for t in ts],[t[:2] for t in ts]).astype(float)
   if j==2:a=np.equal.outer([t[-2:] for t in ts],[t[-2:] for t in ts]).astype(float)
   vals.append(a)
 groups=[g for g in rings.values() if len(g)>=5]
 pairs=[];offset=[]
 for g,h in itertools.combinations(groups,2):
  if out[g[0]]['page']==out[h[0]]['page']:continue
  for i in g:
   j=min(h,key=lambda j:abs((out[i]['angle']-out[j]['angle']+.5)%1-.5))
   if abs((out[i]['angle']-out[j]['angle']+.5)%1-.5)<=1/24:pairs.append((i,j))
 print(book,n,len(groups),len(pairs))
 I,J=np.array(pairs).T
 P=np.tile(np.arange(n),(5000,1))
 for g in groups:
  P[1:,g]=np.array(g)[(np.arange(len(g))+rng.integers(len(g),size=(4999,1)))%len(g)]
 for a in vals:
  y=a[P[:,I],P[:,J]].mean(1)
  print(round(y[0],6),round(y.mean(),6),np.mean(y>=y[0]))
for b in FILES:run(b)
