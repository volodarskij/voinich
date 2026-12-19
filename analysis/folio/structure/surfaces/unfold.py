from pathlib import Path
import numpy as np
import sys
from collections import defaultdict,Counter
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parents[2]/'stage39'))
from source import load,write,read,FILES,fol
def run(book):
 rows=defaultdict(list)
 for r in read(book):
  if r.kind=='P0':rows[r.p].extend(filter(bool,r.words))
 meta={d['page']:tuple(d[k] for k in ('quire','language','hand','illustration')) for d in load(D.parents[1]/(book+'.tsv')) if d['paired']=='1'}
 count=Counter(meta.values())
 sheets=defaultdict(list)
 pages=[];raw=[];w=[]
 for d in load(D.parent/(book+'.tsv')):
  for s in 'rv':
   p='f'+d['n']+s
   assert fol(p)['bifolio']==d['b']
   sheets[d['b']].append((p,int(d['pos'])))
   t=''.join(rows[p]);w.append(rows[p]);pages.append(p)
   raw.append([t.count(k)/len(t) for k in 'mdh']+[sum(x.startswith('o') for x in rows[p])/len(rows[p])])
 X=np.sqrt(raw);X/=X.std(0)
 def hist(grams):
  bins=[]
  for words in w:
   if grams:
    bins.append(Counter(t[i:i+2] for word in words for t in ['^'+word+'$'] for i in range(len(t)-1)))
   else:bins.append(Counter(words))
  keys=sorted(set().union(*bins))
  return np.sqrt([[v[k]/v.total() for k in keys] for v in bins])
 models={'profile':X,'bigrams':hist(True),'words':hist(False)}
 models.update({k:X[:,[i]] for i,k in enumerate('mdho')})
 records=[]
 for b,l in sheets.items():
  if len(l)!=4:continue
  ar,av,br,bv=[p for p,_ in l]
  assert l[2][1]>l[0][1] and meta[ar]==meta[br]
  rec=dict(sheet=b,outer=bv+' '+ar,inner=av+' '+br,central=int(l[2][1]-l[0][1]==1),prior=int(count[meta[ar]]>=6))
  for k,x in models.items():
   a,v,c,u=x[[pages.index(p) for p,_ in l]]
   def dist(i,j):return ((i-j)**2).sum()/(x.shape[1] if k=='profile' else 1)
   outer=dist(a,u);inner=dist(v,c);cross=(dist(a,c)+dist(v,u))/2
   rec[k]=cross-(outer+inner)/2
   if k=='profile':rec.update(outer_d=outer,inner_d=inner,cross_d=cross,leaf_d=(dist(a,v)+dist(c,u))/2)
  records.append(rec)
 write(D/(book+'-sheets.tsv'),records)
 rng=np.random.default_rng(20261213)
 signs=rng.choice([-1.,1.],(50000,len(records)));signs[0]=1
 q=np.array([r['sheet'][0] for r in records]);uq=np.unique(q)
 flips=1-2*((np.arange(2**len(uq))[:,None]>>np.arange(len(uq)))&1)
 cluster=flips[:,np.searchsorted(uq,q)]
 tests=[];ts=[]
 for name in ['all','far','prior','prior_far']:
  mask=np.array([('far' not in name or not r['central']) and ('prior' not in name or r['prior']) for r in records],dtype=bool)
  print(book,name,mask.sum(),len(set(q[mask])),dict(zip(['outer','inner','cross','leaf'],np.mean([[r[k+'_d'] for k in ('outer','inner','cross','leaf')] for r,m in zip(records,mask) if m],0).round(4).tolist())))
  diff=np.array([r["outer_d"]-r["inner_d"] for r in records])*mask
  print("inner closer",sum(diff>0).item(),"p",np.mean(abs(signs@diff)>=abs(diff.sum())-1e-10))
  for k in models:
   y=np.array([r[k] for r in records])*mask
   t=np.abs(signs@y)/np.linalg.norm(y);ts.append(t)
   tests.append(dict(subset=name,feature=k,n=int(mask.sum()),wins=int(sum(y>0)),delta=y.sum()/mask.sum(),p=np.mean(t>=t[0]-1e-10),p_quire=np.mean(abs(cluster@y)>=abs(y.sum())-1e-10)))
 peak=np.max(ts,axis=0)
 for r,t in zip(tests,ts):r['p_max']=np.mean(peak>=t[0]-1e-10)
 write(D/(book+'-tests.tsv'),tests)
for book in FILES:run(book)
