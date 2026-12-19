import probe as p
import re
for p.book in ('ZL','IT'):
 E=list(p.events([r for r in p.read(p.book) if r.kind in ('P0','P1')]))
 for mode in ('full','simple'):
  for wrap in (False,True):
   data=[]
   for q,k,a,x,y in E:
    if (k=='wrap')!=wrap or min(len(x),len(y))<2:continue
    if mode=='simple' and (re.search('ch|sh|qo|[cktfp]h|ii|in|ee',x) or y[0] in 'csqiktfpe'):continue
    data.append((q,(x[-1],y[0]),x[-2],y[1]))
   import random
   groups=p.defaultdict(list)
   for i,(q,b,h,t) in enumerate(data):groups[q,b].append(i)
   rng=random.Random(39)
   for p.strength in (10,100,500):
    p.score(f'{mode}_{wrap}_{p.strength}',data)
    if p.strength!=100:continue
    c=p.Counter();n=p.Counter()
    for q,b,h,t in data:
     for k in (q,None):
      for j in ((),(b,),(b,h)):
       c[k,j,t]+=1;n[k,j]+=1
    def value(q,b,h,t):
     prob=1/25
     for j in ((),(b,),(b,h)):
      old=prob;w=100 if len(j)==2 else 10
      prob=(c[None,j,t]-c[q,j,t]+w*old)/(n[None,j]-n[q,j]+w)
     return p.math.log2(prob/old)
    delta=p.defaultdict(lambda:p.np.zeros(2))
    from functools import lru_cache
    value=lru_cache(None)(value)
    for indices in groups.values():
     freq=p.Counter(data[i][2] for i in indices)
     for i in indices:
      q,b,h,t=data[i]
      mean=sum(count*value(q,b,z,t) for z,count in freq.items())/len(indices)
      delta[q]+=[1,value(q,b,h,t)-mean]
    print(p.book,f'net_{mode}_{wrap}_100',p.interval(delta),sep='\t')
