"""Exploratory tests on merged [kt] families."""
from scribe import (TRAIN, TEST, prepare, by_key, distribution, summarize, row, page, FAMILIES, Counter, defaultdict, np, re, math)
def canonical(w):
 m=re.match(r'(?:qo|[oy]?)([kt].*)',w)
 return m[1] if m else None
def condci(g):
 pmf=distribution(g)
 i=np.arange(len(pmf));obs=sum(z[3] for z in g.values())
 def dist(t):
  ix=pmf>0; weights=np.log(pmf[ix])+t*i[ix]
  p=np.zeros_like(pmf);p[ix]=np.exp(weights-weights.max());return p/p.sum()
 def solve(f,goal):
  lo=-20;hi=20
  for _ in range(50):
   m=(lo+hi)/2
   if f(dist(m))<goal:lo=m
   else:hi=m
  return round(math.exp(m),3)
 return [solve(lambda p:p[obs:].sum(),.025),solve(lambda p:p@i,obs),solve(lambda p:p[obs+1:].sum(),.975)]
def inspect(qs,k='ZL'):
 print(qs,k)
 d=prepare(k,True,qs)
 for pat in FAMILIES[:10]:
  g=by_key(d,row,re.compile(pat).match)
  print(f'{pat:33}',condci(g))
 train=prepare(k,True,TRAIN if qs==TEST else TEST)
 c=Counter((r.lang,canonical(w)) for r,i,w,x in train if not x)
 print("all words, starts after k/t")
 for key in [row,page]:
  for pattern in [r"(?:qo|[oy]?)[kt]a",r"(?:qo|[oy]?)[kt][ecs]"]:
   g=by_key(d,key,re.compile(pattern).match)
   print(key.__name__,pattern,summarize(g)[0],condci(g))
 kept=[(r,i,canonical(w),x) for r,i,w,x in d if canonical(w)]
 print('conditional on merged class: body markers')
 for key in [row,page]:
  print('  matching',key.__name__)
  for pattern in [r't',r'.[ecs]',r'.a',r'.{5}',r'.*y$',r'.*n$']:
   g=by_key(kept,key,re.compile(pattern).match)
   print(f'{pattern:15}',summarize(g)[0])
  freq=[(r,i,str(c[r.lang,w]),x) for r,i,w,x in kept]
  for count in [0,2,10]:
   g=by_key(freq,key,lambda w:int(w)<=count)
   print('  freq <=',count,summarize(g)[0])
if __name__=='__main__':
 inspect(TRAIN);inspect(TEST);inspect(TEST,'IT')

def extras(qs,k):
 d=prepare(k,True,qs)
 print('Other exploratory mergers',qs,k)
 for pattern in [r'ch',r'[dsy]ch',r'[dsy]?ch',r's?o[rl]',r'c[kt]h',r'([dsy]?ch|[ds]?o[lr]|c[kt]h|[ysdlo]?[kt]|qo[kt])']:
  print(pattern,summarize(by_key(d,row,re.compile(pattern).match))[0])
 for pattern in ['o','e','y','[oy]']:
  y=[t for t in d if re.match(r'[dsy]?ch',t[2])]
  print('conditional on [dsy]?ch, then',pattern,summarize(by_key(y,row,re.compile(r'[dsy]?ch'+pattern).match))[0])
 kept=[(r,i,canonical(w),x) for r,i,w,x in d if canonical(w)]
 print('Page residuals, row x last, sign test, leave-one-quire-out')
 for pattern in ['.a','.[ecs]']:
  g=by_key(kept,row,re.compile(pattern).match)
  residual=defaultdict(float)
  for key,(a,b,c,h) in g.items():
   residual[key[0].split('.')[0]]+=h-(h+c)*(b+h)/(a+b+c+h)
  positive=sum(x>1e-8 for x in residual.values())
  negative=sum(x< -1e-8 for x in residual.values())
  n=positive+negative
  pv=2*sum(math.comb(n,j) for j in range(1+min(positive,negative)))*2**(-n)
  print(pattern,'pages positive',positive,'negative',negative,'two-sided sign p',round(min(1,pv),5))
  for q in qs:
   g=by_key([t for t in kept if t[0].q!=q],row,re.compile(pattern).match)
   print('  omit',q,summarize(g)[0])
if __name__=='__main__':
 for qs in [TRAIN,TEST]:
  for bk in ['ZL','IT']:extras(qs,bk)
