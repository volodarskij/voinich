"""Use only sample-internal information. Key fitting on the 12 given links exclusively."""
from pathlib import Path
import sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent))
from clique import *
import math
P=list(itertools.permutations(range(5)))
@lru_cache(maxsize=90000)
def prefix(w,t):
 if len(w)<4 or len(t)<4 or abs(len(w)-len(t))>3:return []
 low=max(4,max(len(w),len(t))-3);out=[]
 for n in range(min(len(w),len(t)),low-1,-1):
  rel=fit(w[:n],t[:n])
  if rel:out.append((n,rel))
 return out
def models(lab,arts,rev):
 L=[w[::-1] if rev else w for w in lab];A=arts[:12]
 # Identity key even for unseen letters.
 yield 'same',{c:c for w in L for c in w},L,0
 for mode in ('simple','suffix'):
  cand=list(candidates(L[:12],A,mode))
  sol=clique(cand,mode)
  if len(sol)>=3:
   key={a:b for *_,m in sol for a,b in m}
   yield mode,key,L,len(sol)
def value(w,art,key,inv):
 # Require a stem with an internally consistent key. Reward known characters and penalize short matches.
 v=0.;best=''
 for j,t in enumerate(art):
  if abs(len(w)-len(t))>3:continue
  if len(w)<4 or len(t)<4:
   eq=(len(t)==len(w) and all(key.get(a)==b for a,b in zip(w,t)))
   if eq and len(w)>=2 and v<1:v=1.;best=t
   continue
  for n,m in prefix(w,t):
   if any(key.get(a,b)!=b or inv.get(b,a)!=a for a,b in m):continue
   known=sum(a in key for a in w[:n])
   if known<2:continue
   i=known+.22*(n-known)+.12*(n-len(m))
   val=max(0.,min(7.,(i-2)*1.3)+(.9 if n==len(t)==len(w) else -.28*(max(len(w),len(t))-n)) + (.6 if j<12 else 0))
   if val>v:v=val;best=t
   break
 return v,best
def analyse(lab,arts):
 options=[]
 for rev in (False,True):
  for mode,key,L,k in models(lab,arts,rev):
   inv={b:a for a,b in key.items()}
   d=np.array([value(w,a,key,inv)[0] for w,a in zip(L[:12],arts[:12])])
   rank=float(d.sum()-.84*len(key)*(mode!='same'))
   options.append((rank,mode,rev,key,k,d))
 rank,mode,rev,key,k,d=max(options,key=lambda o:o[0])
 inv={b:a for a,b in key.items()}
 tab=[[value(w[::-1] if rev else w,a,key,inv) for a in arts[12:]] for w in lab[12:]]
 vals=np.array([[x[0] for x in row] for row in tab])
 scores=np.array([sum(vals[i,j] for i,j in enumerate(p)) for p in P])
 best=int(np.argmax(scores));gap=round(float(sorted(scores)[-1]-sorted(scores)[-2]),5)
 # Smooth uncalibrated scores with a uniform safety component. Score all messages, also when silent.
 probs=np.exp(.95*(scores-scores.max()));probs=.92*probs/probs.sum()+.08/120
 n=int((d>=2).sum());support=int((vals[np.arange(5),list(P[best])]>=2).sum())
 report=(rank>=15. and n>=4 and support>=4 and gap>=1.0)
 return dict(answer=P[best],claim=report,mode=mode,reverse=rev,train_hits=n,train_value=round(rank,4),coverage=k,test_hits=support,gap=gap,key=key,table=tab,probs=probs.tolist())
def pilot():
 rng=Random(31121)
 for lang in ['de','la','en']:
  corpus0=list(corpus(lang))
  for signal in [True,False]:
   stats=Counter()
   for _ in range(24):
    sample=rng.sample(corpus0,17)
    caps=rng.sample(list(map(len,ms()[1])),17)
    l=[w for ix,w,a in sample]
    alphabet=sorted(set(''.join(l)))
    tab=str.maketrans(''.join(alphabet),''.join(rng.sample(alphabet,len(alphabet))))
    l=[w.translate(tab) for w in l]
    art=[a[:n] for (_,w,a),n in zip(sample,caps)]
    target=rng.choice(P)
    if not signal:rng.shuffle(art)
    art=art[:12]+[art[12+target.index(i)] for i in range(5)]
    t=analyse(l,art)
    stats['exact']+=int(t['answer']==target);stats['read']+=int(t['claim']);stats['right_read']+=int(t['claim'] and t['answer']==target)
    stats['bits']+=round(math.log2(120*t['probs'][P.index(target)]),4)
   print(lang,signal,stats,flush=True)
def submit():
 trials=json.loads((B/'challenge/trials.json').read_text())
 assert len(trials)==60
 out=[]
 for r in trials:
  assert len(r['labels'])==len(r['articles'])==17
  out.append(dict(id=r['id'],**analyse(r['labels'],r['articles'])))
 (D/'predictions.json').write_text(json.dumps(out,ensure_ascii=False,indent=1)+'\n')
def voynich():
 for b in FILES:
  L,A,_=ms(b)
  order=[i for i in range(17) if i not in strong]+strong
  rng=Random(3113);target=rng.choice(P)
  perm=order[:12]+[strong[target.index(i)] for i in range(5)]
  r=analyse([L[i] for i in order],[A[i] for i in perm])
  r.pop('probs')
  print(b,'target',target,'answer',r)
if __name__=='__main__':{'pilot':pilot,'submit':submit,'ms':voynich}[sys.argv[1]]()
