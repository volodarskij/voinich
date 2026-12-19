"""Upper bound using all responses, not a held-out prediction."""
import csv,re,itertools
def tokens(s,compound):
 return re.findall('c[kptf]h|[cs]h|.',s) if compound else list(s)
def matches(x,y,mapping,minlen):
 if not x:
  if not y:yield mapping
  return
 key=x[0]
 if key in mapping:
  if y.startswith(mapping[key]):yield from matches(x[1:],y[len(mapping[key]):],mapping,minlen)
  return
 lim=len(y)-sum(len(mapping[t]) if t in mapping else minlen for t in x[1:] if t!=key)
 for n in range(minlen,lim//x.count(key)+1):
  yield from matches(x[1:],y[n:],{**mapping,key:y[:n]},minlen)
def solve(data,reverse,tail,compound,minlen,synthetic=False):
 cases=[]
 for r in data:
  src=[tokens(s,compound)[-1 if tail else 0] for s in r['labels'].split()]
  if reverse:src=src[::-1]
  cases.append((src,''.join(src) if synthetic else r['actual'],r['query']))
 # Exhaustive branch-and-bound. Every row may be ignored or matched in any legal way.
 cases.sort(key=lambda t:(len(set(t[0])),len(t[1])))
 best=[]
 def check(i,mapping,path):
  nonlocal best
  if len(path)+len(cases)-i<=len(best):return
  if i==len(cases):best=path;return
  src,word,q=cases[i]
  for d in matches(src,word,mapping,minlen):check(i+1,d,path+[q])
  check(i+1,mapping,path)
 check(0,{},[])
 return best
with open('pred.tsv') as f:tests=[r for r in csv.DictReader(f,delimiter='\t') if r['quire']=='S']
with open('bounds.tsv','w') as f:
 out=csv.writer(f,delimiter='\t');out.writerow('book compound minlen direction end matched one_example'.split())
 for b in ('ZL','IT'):
  data=[r for r in tests if r['book']==b]
  assert len(solve(data,False,False,False,1,True))==len(data)
  for comp,ml in itertools.product([False,True],[1,0]):
   N=[]
   for rev,tail in itertools.product([False,True],repeat=2):
    fits=solve(data,rev,tail,comp,ml)
    N.append(len(fits));out.writerow((b,int(comp),ml,'RL' if rev else 'LR','last' if tail else 'first',len(fits),' '.join(fits)))
   print(b,'compound',int(comp),'minlen',ml,'max',max(N),'/',len(data))
