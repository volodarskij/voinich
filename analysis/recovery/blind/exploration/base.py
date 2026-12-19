import json,numpy as np
from collections import Counter,defaultdict
from itertools import chain
tr,de=([json.loads(l) for l in open('../public/'+p+'.jsonl')] for p in ('train','dev'))
allp=tr+de
wt=[sum(p['lines'],[]) for p in allp]
lang=np.array([p['lang'] for p in allp]);D=np.arange(len(allp))>=len(tr)
def view(x,y=lang):
 for L in ['A','B']:
  for M in (~D,D):
   v=x[(y==L)&M]
   print(L, 'tr' if M[0] else 'de',np.round(np.percentile(v,[0,10,50,90,100],axis=0).T,2))
def overlap(wt=wt):
 ix={w:i for i,w in enumerate(set(chain(*wt)))}
 m=np.zeros((len(wt),len(ix)),dtype='f')
 for i,s in enumerate(wt):
  for w in s:m[i,ix[w]]+=1
 m/=np.linalg.norm(m,axis=1)[:,None]
 return m@m.T-np.eye(len(wt))
if __name__=='__main__':
 print(Counter(lang[D]),Counter(lang[~D]))
 for x in (wt[:96],wt[96:]):
  print(Counter(''.join(chain(*x))))
 f=overlap()
 view(np.stack([f.max(1),np.sort(f)[:,-2],f.mean(1)],1))
 print(np.sort(f[96:,96:])[:10,-8:])
 g=np.array([[sum(a==b for a,b in zip(x,y))for x in wt]for y in wt])-300*np.eye(len(wt))
 print(np.sort(g[96:,96:])[:10,-8:])
 view(g.max(1))
