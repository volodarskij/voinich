"""Estimate optional homophonous pairs from adjacent contexts, then read the five scrambled links."""
from pathlib import Path
import math,sys,os,itertools,json,numpy as np
from segment import *
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent))
from data31 import B,ms,strong,FILES
P=list(itertools.permutations(range(5)))
@lru_cache(maxsize=500000)
def odds(a,b):
 # log P(uniform choice) - log P(choice predictable from this context, Jeffreys prior)
 g=math.lgamma
 return -(a+b)*math.log(2)-g(a+.5)-g(b+.5)+g(a+b+1)+2*g(.5)
def neighbours(seq):
 stats=defaultdict(Counter)
 for w in seq:
  for i,t in enumerate(w):
   stats[t][(0,w[i-1] if i>0 else '^')]+=1
   stats[t][(1,w[i+1] if i+1<len(w) else '$')]+=1
 def evidence(a,b):
  f,h=stats[a],stats[b]
  return sum(odds(f.get(k,0),h.get(k,0)) for k in sorted(f.keys()|h.keys()))/2 +.6*odds(sum(f.values())//2,sum(h.values())//2)
 # Greedy nonoverlapping pairs. No advantage for an arbitrary merger.
 pairs=sorted([(round(evidence(a,b),5),a,b) for a,b in itertools.combinations(sorted(stats),2)], reverse=True)
 mates={}
 for gain,a,b in pairs:
  if gain<=.05:break
  if a in mates or b in mates:continue
  mates[a]=b;mates[b]=a
 return mates,pairs
def value(w,a,mates):
 score=0.;which=-1
 for j,t in enumerate(a):
  if abs(len(w)-len(t))>3:continue
  good=0;bad=0;exact=0
  for x,y in zip(w,t):
   if x==y:exact+=1
   if x==y or mates.get(x)==y:good+=1
   else:bad+=1
   if bad>1:break
   tail=max(len(w),len(t))-good-bad
   if good>=3 and tail<=3:
    v=1.35*(good-2.5)+.22*exact-2.35*bad-.63*tail+.65*(j<12)+.85*(bad==tail==0)
    if v>score:score=min(v,8.5);which=j
 return round(score,5),which
def solve(row,s=None):
 L=row['labels'];A=row['articles'];ws=L+sum(A,[])
 if s is None:s=select(ws)[1]
 table={w:parse(w,s) for w in set(ws)}
 labels=[table[w] for w in L];arts=[[table[w] for w in a] for a in A]
 mates,pairs=neighbours([table[t] for a in A for t in a])
 diag=[value(w,a,mates)[0] for w,a in zip(labels[:12],arts[:12])]
 X=[[value(w,a,mates) for a in arts[12:]] for w in labels[12:]]
 z=np.array([sum(X[i][j][0] for i,j in enumerate(p)) for p in P])
 i=int(z.argmax())
 gap=round(float(sorted(z)[-1]-sorted(z)[-2]),4)
 n=sum(t>=2.4 for t in diag)
 hit=sum(X[j][k][0]>=2.4 for j,k in enumerate(P[i]))
 claim=n>=4 and hit>=4 and gap>=1.2
 probs=np.exp(.9*(z-z.max()));probs=.92*probs/probs.sum()+.08/120
 return dict(id=row['id'],answer=P[i],claim=claim,train=n,hits=hit,gap=gap,starts=s,pairs=mates,gains=pairs[:12],X=X,probs=probs.tolist())
def pilot():
 for row,key in zip(*[json.loads((B/'challenge'/f).read_text()) for f in ('trials.json','private/key.json')]):
  if key['family']!='homophones': continue
  r=solve(row)
  print(r['id'],r['starts'],len(r['pairs'])//2,r['train'],r['hits'],r['gap'],r['claim'],r['answer'],key['answer'],r['pairs'],flush=True)
def submit(row):
 return solve(row)
def main():
 from multiprocessing import Pool
 trials=json.loads((B/'hblind/trials.json').read_text())
 with Pool(6) as pool:out=pool.map(submit,trials,chunksize=1)
 (D/'predictions.json').write_text(json.dumps(out,ensure_ascii=False,indent=1)+'\n')
def reality():
 for b in FILES:
  L,A,_=ms(b);idx=[i for i in range(len(L)) if i not in strong]+strong
  right=(0,1,4,2,3);q=idx[:12]+[strong[right.index(i)] for i in range(5)]
  r=solve(dict(labels=[L[i] for i in idx],articles=[A[i] for i in q],id=b))
  r.pop('probs')
  print(b,'true',right,r)
if __name__=='__main__': {'pilot':pilot,'submit':main,'ms':reality}[sys.argv[1]]()
