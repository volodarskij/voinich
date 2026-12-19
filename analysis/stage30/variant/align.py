from pathlib import Path
import sys,csv,numpy as np,itertools,random
D=Path(__file__).resolve().parent;sys.path.insert(0,str(D.parent))
from iv import read
from collections import defaultdict
from functools import lru_cache
def chunks(r):
 u=''
 for i,w in enumerate(r.words):
  if not w or (i and r.cuts[i-1]!='.'):
   if u:yield u
   u=''
  u+=w
 if u:yield u
@lru_cache(50000)
def sw(a,b):
 # scores in units of two, retaining a trace endpoint
 prev=[0]*(len(b)+1);best=0;end=0
 for u in a:
  now=[0]
  for j,v in enumerate(b,1):
   s=max(0,prev[j-1]+(1 if u==v else -1),prev[j]-1,now[-1]-1)
   now.append(s)
   if s>best:best,end=s,j
  prev=now
 return best,end
assert sw('otoldy','xxotoldyy')[0]==6 and sw('ol','ar')[0]==0
data=list(csv.DictReader((D/'links.tsv').open(),delimiter='\t'))
words=[r['word'] for r in data];pages=[r['picture'] for r in data];m=len(words)
def ranks(X):return 1+(X[:,None,:]>X[:,:,None]).sum(2)+.5*((X[:,None,:]==X[:,:,None]).sum(2)-1)
def test(book):
 lines=defaultdict(list);hands={}
 for r in read(book,True):
  if r.p in pages and r.kind=='P0':
   hands[r.p]=r.hand
   for t in chunks(r):lines[r.p].append((r.name,t))
 assert len(hands)==len(set(pages))
 def nearest(w,p):
  score,(name,s)=max((sw(w,s)[0],(name,s)) for name,s in lines[p])
  j=sw(w,s)[1]
  return score,name,s[max(0,j-len(w)-2):j]
 matches=[[nearest(w,p) for p in pages] for w in words]
 X=np.array([[v[0] for v in row] for row in matches]);R=ranks(X)
 h=np.array([hands[p] for p in pages]);rng=np.random.default_rng(1981)
 perm=np.tile(np.arange(m),(10000,1))
 for val in sorted(set(h)):
  idx=np.where(h==val)[0];perm[1:,idx]=idx[rng.random((9999,len(idx))).argsort(1)]
 q=np.arange(m)
 def assess(Y):
  s=ranks(Y)[q,perm].mean(1)
  return s[0],s[1:].mean(),np.mean(s<=s[0]+1e-10)
 print(book,'hands',h,'mean/null/p',*(round(float(t),4) for t in assess(X)))
 strong=np.array([r['visual']=='strong' or r['word']=='sarol' for r in data])
 print('5 checked',R.diagonal()[strong],R.diagonal()[strong].mean(),'best rank 1',sum(R.diagonal()==1))
 with (D/f'near_{book}.tsv').open('w') as f:
  print('label','query','page','hand','best_score','locus','context_end','rank','best_other',sep='\t',file=f)
  for i,w in enumerate(words):
   s,name,t=matches[i][i]
   print(data[i]['label_position'],w,pages[i],h[i],2*s,name,t,R[i,i],','.join(dict.fromkeys(pages[k] for k in q if k!=i and X[i,k]==X[i].max())),sep='\t',file=f)
 # A separate replacement line, max with real text, same for all queries. Includes repeated target pages.
 ran=random.Random(111)
 for rate,changes in [(1,False),(1,True),(.5,True)]:
  out=[]
  for it in range(100):
   Y=X.copy()
   for j,w in enumerate(words):
    if ran.random()>rate:continue
    if changes:
     c=ran.randrange(1,len(w)-1);w=w[:c]+ran.choice(sorted(set('oktaedschiylrqn')-{w[c]}))+w[c+1:]
    cols=[k for k,p in enumerate(pages) if p==pages[j]]
    Y[:,cols]=np.maximum(Y[:,cols],np.array([sw(a,w)[0] for a in words])[:,None])
   out.append(assess(Y))
  print('add rate',rate,'mutate',changes,'mean rank %.3f'%np.mean(np.array(out)[:,0]),'p<=.01',sum(t[2]<=.01 for t in out))
for b in ['ZL','IT']:test(b)
