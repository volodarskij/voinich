from pathlib import Path
import sys,re,numpy as np
from collections import defaultdict
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parents[1]/'stage39'))
from source import read,write,FILES,load
groups=['TAI','MBJ','CFNO','DEGHSQ']
names=['o/qo','ch/sh','k/t','ckh/cth','ain/aiin','p/f','cph/cfh']
def events(w):
 if w.startswith(('qo','o')) and len(w)>1+int(w.startswith('q')):
  yield 0,int(w.startswith('q')),0,1+int(w.startswith('q'))
 matches=defaultdict(list)
 for m in re.finditer('ckh|cth|cph|cfh|ch|sh|aiiin|aiin|ain|[ktpf]',w):
  for j,f in enumerate(names[1:],1):
   if m[0] in f.split('/'):matches[j].append(m)
 for j,ms in matches.items():
  if len(ms)==1:
   m=ms[0];yield j,int(m[0]==names[j].split('/')[1]),m.start(),m.end()
def records(book):
 rows=[];features=[];wid=0;para=0;page=None;reset=True
 for r in read(book):
  if r.kind!='P0':continue
  if page!=r.p or reset or r.start:
   para+=1;first=r.words[0] if r.start else '';start=wid
  page=r.p;reset=r.end
  for i,w in enumerate(r.words):
   wid+=1
   if not w:continue
   prev=r.words[i-1] if i and r.cuts[i-1]=='.' else ''
   for j,z,l,h in events(w):
    mask=w[:l]+'_'+w[h:]
    f=first if wid>start+1 else ''
    rows.append(dict(q=r.q,page=r.p,para=para,id=r.name+'.w'+str(i+1),wid=wid,family=names[j],target=z,word=w,mask=mask,first=f,offset=wid-start-1))
    features.append(['bias',r.lang,r.hand,r.ill,mask,w[:l],w[h:],w[:l][-2:]+'_'+w[h:h+2],prev[-1:],prev[-2:],prev,prev[-1:]+mask,str(min(i,5)),str(i==len(r.words)-1),str(r.start),str(r.end),str(min(wid-start,5))])
 return rows,features
def fit(X,y,train):
 A=X[train];target=y[train];d=X.max()+1
 scale=np.sqrt(np.bincount(A.ravel(),minlength=d)+12)
 w=np.zeros(d);u=w.copy()
 for i in range(90):
  p=1/(1+np.exp(-(u/scale)[A].sum(1)))
  grad=np.bincount(A.ravel(),weights=np.repeat(p-target,A.shape[1]),minlength=d)+3*u/scale
  v=u-grad/scale*(3/A.shape[1])
  u=v+(v-w)*(i/(i+3));w=v
 return (w/scale)[X].sum(1)
def run(book):
 rows,features=records(book)
 y=np.array([r['target'] for r in rows]);family=np.array([r['family'] for r in rows])
 folds=np.array([next(i for i,g in enumerate(groups) if r['q'] in g) for r in rows])
 scores=np.zeros((4,len(rows)))
 for name in names:
  ix=np.where(family==name)[0]
  X=np.column_stack([np.unique(c,return_inverse=True)[1] for c in zip(*(features[i] for i in ix))])
  X+=np.cumsum(np.r_[0,X.max(0)[:-1]+1])
  for a in range(4):
   for b in range(a,4):
    v=fit(X,y[ix],(folds[ix]!=a)&(folds[ix]!=b))
    for k,j in [(a,b),(b,a)]:
     ids=folds[ix]==j;scores[k,ix[ids]]=v[ids]
  print(book,name,len(ix),flush=True)
 write(D/(book+'-events.tsv'),rows)
 np.savez(D/(book+'.npz'),scores=scores,folds=folds)
if __name__=='__main__':
 for b in FILES:run(b)
