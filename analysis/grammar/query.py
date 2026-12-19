from pathlib import Path
from collections import defaultdict
import csv,random,math,argparse
P=Path(__file__).resolve().parent
def read():
 counts=defaultdict(dict)
 with open(P/'compact.tsv') as f:
  for r in csv.DictReader(f,delimiter='\t'):
   h=tuple(r['state'].split('.')) if r['state']!='∅' else ()
   counts[h][r['next']]=int(r['count'])
 symbols=sorted(set(counts[()])|{'#'})
 model={}
 for h in sorted(counts,key=len):
  row=counts[h];k=4+len(row);n=k+sum(row.values())
  model[h]={s:(row.get(s,0)+k*(model[h[1:]][s] if h else 1/len(symbols)))/n for s in symbols}
 return model
M=read()
def step(w):
 h=tuple(w[-2:])
 while h not in M:h=h[1:]
 return M[h]
def score(w):
 a=['#',*w,'#']
 return math.prod(step(a[:i])[a[i]] for i in range(1,len(a)))
def predict(s):
 w=s.split('.');assert w.count('_')==1
 i=w.index('_');probs={}
 for c in M[()]:
  if c in ('#','?','u','v','z','cfh'):continue
  w[i]=c;probs[c]=score(w)
 return sorted(((p/sum(probs.values()),c) for c,p in probs.items()),reverse=True)
def generate(rng):
 while True:
  a=['#']
  for _ in range(100):
   d=step(a);v=rng.choices(list(d),list(d.values()))[0]
   if v=='#':
    if len(a)>1 and '?' not in a:return '.'.join(a[1:])
    break
   a.append(v)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('mask',nargs='?');p.add_argument('--generate',type=int,default=0);args=p.parse_args()
 if args.mask:
  for prob,c in predict(args.mask)[:5]:print(args.mask.replace('_',c),format(prob,'.2%'))
 rng=random.Random(107)
 for _ in range(args.generate):print(generate(rng))
