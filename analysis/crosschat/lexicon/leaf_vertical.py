# Prediction before run: different target and different anchor on opposite sides
# of one leaf have positively correlated offsets within quire, hand and language.
from vertical import *
from itertools import combinations
pages=defaultdict(lambda:defaultdict(list))
for r in load(D/'vertical.tsv'):
 if r['z']==r['t'] and re.fullmatch('f[0-9]+[rv]',r['p']):
  pages[r['p']][r['a']+r['z']].append(float(r['shift']))
blocks=defaultdict(list)
for p in pages:
 if not p.endswith('r') or p[:-1]+'v' not in pages:continue
 a,b=[fol(p[:-1]+s) for s in 'rv']
 key=lambda f:tuple(f[k] for k in ('quire','hand','language','section'))
 if key(a)==key(b):blocks[key(a)].append(p[:-1])
rng=np.random.default_rng(411)
keys='ok ey ot eo ar or'.split()
for mode in ['cross','same','page']:
 results=[];qs=[]
 for k,l in combinations(keys,2) if mode!='same' else [(k,k) for k in keys]:
  if mode!='same' and (k[0]==l[0] or k[1]==l[1]):continue
  for block,leaves in blocks.items():
   for s,t in ('rv','vr') if mode!='page' else ('rr','vv'):
    vals=[(np.median(x),np.median(y)) for p in leaves if len(x:=pages[p+s][k])>=3 and len(y:=pages[p+t][l])>=3]
    if len(vals)<3:continue
    x,y=np.array(vals).T
    if x.std()*y.std()>0:qs.append(block[0]);results.append((len(x),np.corrcoef(x,y)[0,1]))
 print(mode,len(results),sum(n for n,v in results),round(np.average([v for n,v in results],weights=[n-1 for n,v in results]),3) if results else '-',sum(v>0 for n,v in results))
 totals=np.array([sum((n-1)*v for (n,v),q in zip(results,qs) if q==j) for j in sorted(set(qs))])
 signs=1-2*((np.arange(2**len(totals))[:,None]>>np.arange(len(totals)))%2)
 print('quire sums',totals.round(2),'two-sided sign flip',np.mean(abs(signs@totals)>=abs(totals.sum())-1e-8))
