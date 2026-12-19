"""Fixed gap hypotheses, exact conditional tests, and power from real words.
Run python3 scribe.py from any path. Only ../iv.py, its two corpora, numpy.
"""
from collections import Counter, defaultdict
from pathlib import Path
import math
import re
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from iv import read
TRAIN='ACEGOSHTJ'
TEST='BDFMQIN'
ALPHA=.025
T=r'(?:qo|[oy]?)t'
FAMILIES=[r'y[kt]',r'[kt]',r'qo[kt]',r'o[kt]',r'(?:qo|y?)[kt]',T,
          r'(?:qo|[oy]?)k',r'(?:qo|[oy]?)[kt]',r'(?:cth|(?:qo|[oylsd]?)t)',
          r'(?:c[kt]h|(?:qo|[oylsd]?)[kt])',r'[dsy]ch',r'so']
def prepare(k,join,qs):
 return [(r,i,w,r.cuts[i-1]=='<->') for r in read(k,join)
         if r.kind=='P0' and r.q in qs for i,w in enumerate(r.words)
         if i and w and r.cuts[i-1] in ('.','<->')]
def row(r,i,w):return (r.name,i==len(r.words)-1)
def page(r,i,w):return (r.p,i==len(r.words)-1,r.words[i-1].endswith('y'))
def lang(r,i,w):return (r.lang,w[1])
def quire(r,i,w):return (r.q,r.lang,w[1])
def by_key(d,key,feature):
 g=defaultdict(lambda:[0,0,0,0])
 for r,i,w,x in d:
  g[key(r,i,w)][2*int(x)+int(bool(feature(w)))]+=1
 return {k:v for k,v in g.items() if v[2]+v[3]}
def hyper(a,b,c,d):
 n=a+b+c+d; k=b+d; m=c+d
 v=np.array([math.comb(k,i)*math.comb(n-k,m-i) for i in range(m+1)],dtype=float)
 return v/v.sum()
def distribution(g,odds=1):
 t=np.ones(1)
 for z in g.values():
  x=hyper(*z)
  x*=odds**np.arange(len(x))
  t=np.convolve(t,x/x.sum())
 return t
def upper(t):
 return np.cumsum(t[::-1])[::-1]
def summarize(g):
 t=distribution(g)
 i=np.arange(len(t));mu=t@i; a,b,c,d=map(sum,zip(*g.values()))
 cutoff=np.where(upper(np.r_[t,0])<=ALPHA)[0][0]
 return f'gap={d}/{c+d} null_mu={mu:.2f} p+={upper(t)[d]:.5g} p-={t[:d+1].sum():.5g} critical={cutoff}',cutoff
def mass(d):
 print('Mass | line x last')
 for pat in FAMILIES:
  g=by_key(d,row,re.compile(pat).match)
  print(f'{pat:34}',summarize(g)[0])
  if pat==T:
   cut=summarize(g)[1]
   print('  conditional power (fixed margins) odds 1.5 / 2 / 2.5',
         *[round(distribution(g,r)[cut:].sum(),3) for r in [1.5,2,2.5]])
   print('  page x last x prev_y',summarize(by_key(d,page,re.compile(pat).match))[0])
def ecs(w):return w[2:3] in ('e','c','s')
def tail(d,show):
 print('Third=e,c,s | y[kt]')
 subset=[t for t in d if re.match('y[kt]',t[2])]
 for key in [lang,quire]:
  g=by_key(subset,key,ecs)
  print(key.__name__,summarize(g)[0])
  if key==lang and show:
   print(' stratum | ordinary- ordinary+ gap- gap+',sorted(g.items()))
 if not show:return
 g=by_key(subset,lang,ecs)
 # Inject real internal k/t words or carry over y[kt], controlling k/t and language.
 # Monte Carlo includes the randomized test margins, not just fixed cutoffs.
 pools=defaultdict(list)
 for r,i,w,x in d:
  if x:continue
  t=re.match(r'(qo|y?)([kt])',w)
  if t:pools[r.lang,t[2],t[1]].append(int(ecs('y'+w[len(t[1]):])))
 print('  real word pools | (e,c,s / total) bare, qo, y')
 for k in sorted(g):
  print(k,[(sum(pools[k+(p,)]),len(pools[k+(p,)])) for p in ['','qo','y']])
 rng=np.random.default_rng(20261212);N=20000
 # exact Monte Carlo probabilities by enumerating each group's possible
 # simulated successes and computing its conditional upper tail by convolution
 # of PMFs in batches.
 for label,weights in [('ready',(0,0,1)),('added y',(1,0,0)),('qo to y',(0,1,0)),('mixture',(0.55,.25,.20)),('strong',(0,0,0))]:
  prob=np.ones((N,1));tot=np.zeros(N,int)
  for k,(a,b,c,h) in sorted(g.items()):
   m=c+h
   if k[0] not in ("A","B"):p=(b+.5)/(a+b+1)
   else:p=sum(v*np.mean(pools[k+(u,)]) for u,v in zip(['','qo','y'],weights) if v) if label!='strong' else .85
   z=rng.binomial(m,p,N)
   tot+=z
   mat=np.array([hyper(a,b,m-j,j) for j in range(m+1)])[z]
   new=np.zeros((N,prob.shape[1]+m))
   for j in range(m+1):new[:,j:j+prob.shape[1]]+=prob*mat[:,j:j+1]
   prob=new
  pvals=np.cumsum(prob[:,::-1],axis=1)[:,::-1][np.arange(N),tot]
  print('  synthetic',label, 'mean ecs',round(tot.mean(),2),'power', round(np.mean(pvals<=ALPHA),4))
def run(qs,k='ZL',join=True,show=True):
 d=prepare(k,join,qs)
 print('\n==',k,qs,'join',join,len(d),sum(t[-1] for t in d))
 if show:mass(d)
 else:print(T,summarize(by_key(d,row,re.compile(T).match))[0])
 tail(d,show)
 if show and qs==TEST:
  for q in qs:
   a=[t for t in d if t[0].q==q]
   print('quire',q,summarize(by_key(a,row,re.compile(T).match))[0])
if __name__=='__main__':
 run(TRAIN)
 if 'dev' not in sys.argv:
  run(TEST)
  run(TEST,'ZL',False,False);run(TEST,'IT',True,False);run(TEST,'IT',False,False)
