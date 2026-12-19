from pathlib import Path
import numpy as np,sys,itertools
from collections import Counter,defaultdict
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parents[1]/'stage39'))
from source import read,write,load,FILES
abc='oeaydiklrtnqshcpfmg'
sw=['--']+[''.join(p) for p in itertools.combinations(abc,2)]
def hist(items):
 c=Counter(items)
 return {k:(v/c.total())**.5 for k,v in c.items()}
def features(w):
 return [hist(''.join(w)),hist(t[i:i+2] for a in w for t in ['^'+a+'$'] for i in range(len(t)-1)),hist(x+('S' if len(t)==1 else 'L' if not i else 'R' if i==len(t)-1 else 'M') for t in w for i,x in enumerate(t)),hist(t[-2:] for t in w),hist(w)]
def score(f,r,s):
 tr=str.maketrans(s,s[::-1])
 return sum(v*r.get(k.translate(tr),0) for k,v in f.items())
def run(book,reverse=False):
 words=defaultdict(list)
 for r in read(book):
  if r.kind=='P0':words[r.p].extend(filter(bool,r.words))
 meta={d['page']:tuple(d[k] for k in ('language','hand','illustration')) for d in load(D.parent/(book+'.tsv'))}
 data={};groups=defaultdict(list)
 for d in load(D.parent/('structure/surfaces/'+book+'-sheets.tsv')):
  b=d['sheet'];u,a=d['outer'].split();v,c=d['inner'].split()
  assert len({meta[p] for p in [a,v,c,u]})==1
  data[b]=[words[a]+words[v],words[c]+words[u]]
  groups[meta[a]].append(b)
 if reverse:
  for pair in data.values():pair.reverse()
 tag=book+("-reverse" if reverse else "")
 leaves=load(D.parent/("structure/"+book+".tsv"))
 if reverse:leaves.reverse()
 out=[];corr=[];controls=[]
 for g in groups.values():
  if len(g)<2:continue
  for b in g:
   ref=features([t for h in g if h!=b for w in data[h] for t in w])
   f,z=map(features,data[b])
   def optimize(k,injected='--'):
    m=str.maketrans(injected,injected[::-1])
    a={t.translate(m):v for t,v in f[k].items()}
    scores=[score(a,ref[k],s) for s in sw]
    j=int(np.argmax(scores))
    return sw[j],scores[j]-scores[0]
   for model,k in [('frequency',0),('context',1)]:
    s,gain=optimize(k)
    rec=dict(sheet=b,train='f'+next(d['n'] for d in leaves if d['b']==b),model=model,swap=s,train_gain=gain)
    for i,name in enumerate(['frequency','context','position','ending','word']):
     base=score(z[i],ref[i],'--')
     rec[name]=score(z[i],ref[i],s)-base
    out.append(rec)
   if b=="G3":
    trans=str.maketrans("kt","tk")
    effects=[dict(word=t,after=t.translate(trans),gain=v*(ref[4].get(t.translate(trans),0)-ref[4].get(t,0))) for t,v in z[4].items() if t!=t.translate(trans)]
    write(D/(tag+"-G3.tsv"),sorted(effects,key=lambda r:-r["gain"]))
   for injected in ['dy','kt','pf']:
    s,_=optimize(1,injected)
    controls.append(dict(sheet=b,injected=injected,found=s))
  corr.extend([(g, np.array([[[features(w)[0].get(x,0)**2 for x in abc] for w in data[b]] for b in g]))])
 write(D/(tag+'-swaps.tsv'),out);write(D/(tag+'-controls.tsv'),controls)
 for injected in ['dy','kt','pf']:print(book,injected,sum(set(r['found'])==set(injected) for r in controls if r['injected']==injected))
 tests=[];stats=[]
 for model in ['frequency','context']:
  o=[r for r in out if r['model']==model]
  q=np.array([r['sheet'][0] for r in o]);uq=np.unique(q)
  signs=(1-2*((np.arange(2**len(uq))[:,None]>>np.arange(len(uq)))&1))[:,np.searchsorted(uq,q)]
  print(model,len(o),Counter(r['swap'] for r in o),np.mean([r['train_gain'] for r in o]))
  for k in ['frequency','context','position','ending','word']:
   y=np.array([r[k] for r in o])
   t=abs(signs@y)/max(np.linalg.norm(y),1e-10)
   stats.append(t)
   tests.append(dict(model=model,test=k,delta_pp=round(100*y.mean(),5),better=int(sum(y>1e-10)),worse=int(sum(y< -1e-10)),p=np.mean(t>=t[0]-1e-9)))
 for r,t in zip(tests,stats):r['p_max']=np.mean(np.max(stats,0)>=t[0]-1e-9)
 write(D/(tag+'-tests.tsv'),tests)
 # Cross-half association of d on first leaf with each character on second.
 rng=np.random.default_rng(42);val=0
 for g,x in corr:
  x=x-x.mean(0)
  p=rng.random((20000,len(g))).argsort(1);p[0]=np.arange(len(g))
  val+=np.einsum('i,kij->kj',x[:,0,abc.index('d')],x[p,1,:])
 t=val/np.maximum(val.std(0),1e-12)
 write(D/(tag+'-d.tsv'),[dict(symbol=abc[j],z=t[0,j],p_max=np.mean(t.min(1)<=t[0,j]+1e-10)) for j in np.argsort(t[0])])
for book in FILES:
 for rev in [False,True]:
  print(book,rev);run(book,rev)
