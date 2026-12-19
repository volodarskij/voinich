from pathlib import Path
import numpy as np,sys,re,itertools
from collections import Counter,defaultdict
from functools import lru_cache
D=Path(__file__).resolve().parent
A=D.parents[1]
sys.path.insert(0,str(A/'stage39'))
from source import read,write,load,FILES
T=A/'stage38/theme'
@lru_cache(None)
def units(w):return tuple(re.findall('ckh|cth|cph|cfh|ch|sh|.',w))
def splits(w):
 u=units(w)
 for i in range(min(3,len(u)-2)+1):
  yield ''.join(u[:len(u)-i]),''.join(u[len(u)-i:])
def train(rows):
 paradigms=defaultdict(set)
 for w in set(w for r in rows for w in r.words if w):
  for root,end in splits(w):paradigms[root].add(end)
 supports=Counter(e for ends in paradigms.values() if len(ends)>=3 for e in ends)
 good={e for e,n in supports.items() if n>=25}
 def stem(w):
  opts=[s for s,e in splits(w) if e in good and len(paradigms.get(s,set())&good)>=3]
  return opts[-1] if opts else w
 return stem,supports,good
def triples(rows):
 for r in rows:
  for i in range(1,len(r.words)-1):
   l,w,h=r.words[i-1:i+2]
   if l and w and h and r.cuts[i-1:i+1]==['.','.']:
    yield (r.q,r.ill,r.p,r.name+'.w'+str(i+1),l,w,h)
def classes(tr):
 counts=Counter(w for *_,l,w,h in tr)
 vocab=sorted(counts,key=lambda w:(-counts[w],w))[:160]
 ids={w:i for i,w in enumerate(vocab)};n=len(ids)
 X=np.zeros((n,122))
 for *_,l,w,h in tr:
  if w in ids:
   for j,x in enumerate([l,h]):X[ids[w],61*j+min(ids.get(x,60),60)]+=1
 X=np.sqrt(X/X.sum(1,keepdims=True))
 # Spherical clustering of left/right distributions
 centers=X[:1]
 for _ in range(11):centers=np.vstack((centers,X[(X@centers.T).max(1).argmin()]))
 for _ in range(30):
  labels=(X@centers.T).argmax(1)
  centers=np.stack([X[labels==j].sum(0) for j in range(12)])
  centers/=np.maximum(np.linalg.norm(centers,axis=1,keepdims=True),1e-10)
 return {w:int(i) for w,i in zip(vocab,labels)}
def features(l,h,cl):
 a=cl.get(l,-1);b=cl.get(h,-1)
 return [l[-1],h[0],a,b,l,h]
def run(book):
 rows=[r for r in read(book) if r.kind=='P0']
 triples_all=list(triples(rows))
 out=[];preds=[]
 for unit in ['quire','section']:
  index=int(unit=='section')
  for group in sorted({z[index] for z in triples_all}):
   te=[z for z in triples_all if z[index]==group]
   tr=[z for z in triples_all if z[index]!=group and (not index or z[0] not in {a[0] for a in te})]
   if len(te)<100:continue
   qs={z[0] for z in tr}
   trainrows=[r for r in rows if r.q in qs and (not index or r.ill!=group)]
   stem=lru_cache(None)(train(trainrows)[0])
   cl=classes(tr)
   if unit=='section' and group=='S':
    write(D/(book+'-classes.tsv'),[dict(group=i,forms=' '.join(k for k in cl if cl[k]==i)) for i in range(12)])
   counts=Counter();ctx=[defaultdict(Counter) for _ in range(6)]
   for *_,l,w,h in tr:
    counts[w]+=1
    for d,k in zip(ctx,features(l,h,cl)):d[k][w]+=1
   top=[k for k,_ in counts.most_common(100)]
   options=defaultdict(list)
   for w,n in counts.items():
    if n>=3:options[stem(w)].append(w)
   for task in ['word','ending']:
    cache={}
    for q,ill,p,loc,l,w,h in te:
     key=stem(w) if task=='ending' else '*'
     vs=options[key] if task=='ending' else top
     if len(vs)<2 or w not in vs:continue
     if key not in cache:
      prior=np.array([counts[v] for v in vs],float);prior/=prior.sum()
      cache[key]=(prior,{})
     prior,lookup=cache[key]
     ratios=[]
     for j,k in enumerate(features(l,h,cl)):
      if (j,k) not in lookup:
       d=ctx[j].get(k,{})
       a=np.array([d.get(v,0) for v in vs])
       lookup[j,k]=np.log((a+30*prior)/(a.sum()+30)/prior)
      ratios.append(lookup[j,k])
     # Same smoothed likelihood ratios for every fold.
     e,f,a,b,x,y=ratios
     logs=np.log(prior)+np.stack([0*e,e,f,e+f,a+b,x+y,(e+f+a+b+x+y)/3])
     prob=np.exp(logs);prob/=prob.sum(1,keepdims=True)
     ix=vs.index(w);ins=prob.argmax(1)
     out.append((unit,task,q,ill,p,key,w,ins==ix,-np.log2(prob[:,ix])))
     if unit=='quire':
      preds.append(dict(id=loc,section=ill,task=task,left=l,stem=key,right=h,actual=w,base=vs[ins[0]],guess=vs[ins[-1]],p=prob[-1,ix]))
 write(D/(book+'-predictions.tsv'),preds)
 records=[]
 for unit in ['quire','section']:
  for task in ['word','ending']:
   subset=[r for r in out if r[:2]==(unit,task)]
   for sec in ['all','H','S','B','P']:
    sel=[r for r in subset if sec=='all' or r[3]==sec]
    if not sel:continue
    acc=np.mean([r[-2] for r in sel],0)
    loss=np.mean([r[-1] for r in sel],0)
    records.append(dict(split=unit,task=task,section=sec,n=len(sel),**{k:round(v,5) for k,v in zip(['base','left','right','edges','classes','exact','blend'],acc)},gain_bits=round(loss[0]-loss[-1],5)))
 write(D/(book+'-scores.tsv'),records)
 print(book,len(triples_all))
if __name__=="__main__":
 for book in FILES:run(book)
