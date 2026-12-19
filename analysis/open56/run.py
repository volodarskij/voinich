import numpy as np,json,csv,math,itertools
from collections import Counter,defaultdict
from functools import lru_cache
R,T=json.load(open('data.json'))
def record(r):
 return [(w if '?' not in w else '',0 if i==0 else 2 if i==len(l)-1 else 1,k,i+1) for k,l in r.items() for i,w in enumerate(l)]
def norm(x):return x/x.sum()
def grams(w):
 s='^'+w+'$';return [s[i:i+2] for i in range(len(s)-1)]
def edits(w,abc):
 for i in range(len(w)+1):
  a,b=w[:i],w[i:]
  for c in abc:
   yield a+c+b,('_',c)
   if b and c!=b[0]:yield a+c+b[1:],(b[0],c)
  if b and len(w)>1:yield a+b[1:],(b[0],'_')
def parts(w):
 # all cuts with at most two letters on either side
 for i in range(min(3,len(w))):
  for j in range(min(3,len(w)-i)):
   yield w[:i],w[i:len(w)-j],w[len(w)-j:]
def engine(train,test):
 seq=list(map(record,train));C=Counter(w for r in seq for w,*_ in r if w)
 abc=sorted(set(''.join(C)));pc=[Counter(w for r in seq for w,p,*_ in r if p==j and w) for j in range(3)]
 def prior(w,p):return (pc[p][w]+20*C[w]/C.total())/(pc[p].total()+20)
 # interpolated suffix model of spelling
 D=defaultdict(Counter);M=[[Counter() for _ in range(3)] for p in range(3)]
 for w,n in C.items():
  h='^^^'
  for c in w+'$':
   for i in range(4):D[h[i:]][c]+=n
   h=(h+c)[-3:]
  cuts=list(parts(w))
  for p in range(3):
   for cut in cuts:
    for j,v in enumerate(cut):M[p][j][v]+=(pc[p][w]+.1*n)/len(cuts)
 @lru_cache(None)
 def step(h,c):
  q=1/(len(abc)+2)
  for i in (3,2,1,0):
   d=D.get(h[i:])
   if d:q=(d[c]+4*q)/(d.total()+4)
  return q
 def spelling(w):
  h='^^^';v=1
  for c in w+'$':v*=step(h,c);h=(h+c)[-3:]
  return v
 beam={'^^^':1};ends={}
 for depth in range(14):
  nxt={}
  for w,v in beam.items():
   if depth:ends[w[3:]]=v*step(w[-3:],'$')
   for c in abc:nxt[w+c]=v*step(w[-3:],c)
  beam=dict(Counter(nxt).most_common(1300))
 pool=set(C)|set(dict(Counter(ends).most_common(2200)))
 totals=[[d.total() for d in m] for m in M]
 for m in M:
  for a,b,c in itertools.product(*[list(dict(d.most_common(n))) for d,n in zip(m,[8,40,8])]):
   if a+b+c not in ends:continue
   pool.add(a+b+c)
 rules=Counter()
 for w in C:
  for y,op in edits(w,abc):
   if y in C:rules[op]+=1
 @lru_cache(None)
 def graph(w):
  d=Counter()
  for y,op in edits(w,abc):d[y]+=rules[op]+1
  return {y:v/d.total() for y,v in d.items()}
 @lru_cache(None)
 def static(w):
  ch=spelling(w);res=[]
  for p,m in enumerate(M):
   morph=sum(math.prod(m[i][v]/totals[p][i] for i,v in enumerate(cut)) for cut in parts(w))
   res.append((prior(w,p),morph,ch))
  return res
 # continuous state, recurrent decay in each direction, target excluded
 vocab={g:i for i,g in enumerate(sorted(set(g for w in C for g in grams(w))))}
 @lru_cache(None)
 def emb(w):
  v=np.zeros(len(vocab))
  if w:
   for g in grams(w):
    if g in vocab:v[vocab[g]]+=1
  return v/max(1,np.linalg.norm(v))
 def states(r):
  e=np.array([emb(w) for w,*_ in r]);a=np.zeros_like(e);b=a.copy()
  for i in range(1,len(r)):
   a[i]=.7*a[i-1]+e[i-1];b[-1-i]=.7*b[-i]+e[-i]
  return np.c_[a,b,np.eye(3)[[p for w,p,*_ in r]]*1.6]
 H=np.vstack([states(r) for r in seq]);words=[w for r in seq for w,*_ in r]
 ok=np.array(list(map(bool,words)));H=H[ok];H/=np.linalg.norm(H,axis=1)[:,None]
 base=sorted(pool);bi={w:i for i,w in enumerate(base)}
 dest=np.array([bi[w] for w in words if w])
 @lru_cache(None)
 def fragments(w):
  x='^'+w+'$'
  return sorted(set(x[i:i+n] for n in (2,3,4) for i in range(len(x)-n+1)))
 bg=Counter(t for w in C for t in fragments(w))
 inv=defaultdict(list)
 for i,w in enumerate(base):
  for t in fragments(w):inv[t].append(i)
 inv={t:np.array(v) for t,v in inv.items()}
 bl=np.array([len(fragments(w)) for w in base])
 fixed=np.array([static(w) for w in base])
 for rec in test:
  r=record(rec);h=states(r);weights=np.exp(9*((h/np.linalg.norm(h,axis=1)[:,None])@H.T))
  for i,(target,p,k,j) in enumerate(r):
   if not target:continue
   ctx=[w if t!=i else '' for t,(w,*_) in enumerate(r)]
   local=Counter(filter(bool,ctx));extra=set(local)-pool
   prev=[(lag,ctx[i-lag]) for lag in range(1,min(i,16)+1) if ctx[i-lag]]
   near=[ctx[t] for t in (i-1,i+1) if 0<=t<len(ctx) and ctx[t]]
   past=set(w for _,w in prev)
   for _,w in prev:past.update(sorted(graph(w),key=graph(w).get,reverse=True)[:12])
   extra.update(past)
   for w in near:extra.update(sorted(graph(w),key=graph(w).get,reverse=True)[:40])
   extra=sorted(extra-pool);V=base+extra;ix=bi.copy();ix.update({w:t for t,w in enumerate(extra,len(base))})
   data=np.vstack([fixed[:,p],np.array([static(w)[p] for w in extra]).reshape(-1,3)])
   pos,morph,ch=data.T;ch=norm(ch);morph=norm(morph)
   cache=20*pos
   for w,n in local.items():cache[ix[w]]+=n
   g=.12*ch;copy=data[:,2].copy()
   for w in extra:
    if w not in past:copy[ix[w]]=0
   copy=.12*norm(copy)
   for w in near:
    for y,v in graph(w).items():
     if y in ix:g[ix[y]]+=v
   for lag,w in prev:
    copy[ix[w]]+=.6/lag
    for y,v in graph(w).items():
     if y in pool or y in past:copy[ix[y]]+=.4*v/lag
   state=np.bincount(dest,weights[i],minlength=len(V))
   Q=np.array([pos,norm(cache),morph,norm(g),norm(copy),norm(state),ch])
   # Local spelling: empirical substring frequencies from visible words only
   sub=Counter(t for w in local for t in fragments(w))
   adapt=np.zeros(len(V))
   for t,n in sub.items():
    if t in inv:adapt[inv[t]]+=np.log1p(n*20/(2+bg[t]))
   for z,w in enumerate(extra,len(base)):
    adapt[z]=sum(np.log1p(sub[t]*20/(2+bg[t])) for t in fragments(w))
   lens=np.r_[bl,[len(fragments(w)) for w in extra]]
   localspell=norm(ch*np.exp(3*adapt/lens))
   yield (k,j,target,target in C,target in local),V,ix,Q,localspell
names=['position','cache','morph','graph','copy16','state','char','mix','adapt']
rows=[]
for i in range(4):
 for meta,V,ix,Q,adapt in engine([r for j,r in enumerate(R) if j%4!=i],R[i::4]):
  if meta[2] in ix:rows.append(Q[:,ix[meta[2]]])
 print('fold',i,len(rows),flush=True)
X=np.array(rows);weights=np.ones(7)/7
for _ in range(100):
 w=X*weights;weights=norm((w/w.sum(1,keepdims=True)).sum(0)+1)
print('weights',weights,flush=True)
with open('pred.tsv','w') as f:
 out=csv.writer(f,delimiter='\t');out.writerow(['line','index','target','known','local','available']+[n+s for n in names for s in ('','Rank','New','NewRank')])
 for meta,V,ix,Q,adapt in engine(R,T):
  ans=ix.get(meta[2]);row=[*meta,int(ans!=None)]
  for q in [*Q,weights@Q,adapt]:
   for v in [q,q*(Q[0]==0)]:
    best=v.argmax();rank=0
    if ans!=None and v[ans]>0:rank=1+int((v>v[ans]).sum())+int((v[:ans]==v[ans]).sum())
    row.extend([V[best] if v[best]>0 else '-',rank])
  out.writerow(row)
