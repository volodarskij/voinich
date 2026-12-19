from grammar import *
for book in FILES:
 rng=np.random.default_rng(42)
 R=list(triples([r for r in read(book) if r.kind=='P0']))
 groups=defaultdict(lambda:defaultdict(list))
 for q,i,p,loc,l,w,h in R:
  if i in 'HSBP':groups[w][i].append((l,h))
 hits=np.zeros(5000,int);cand=[]
 for w,g in groups.items():
  if len(g)<2:continue
  options=Counter()
  for a in g.values():
   left,right=map(set,zip(*a));options.update((l,h) for l in left for h in right)
  pairs={k for k,v in options.items() if v>=2}
  if not pairs:continue
  pairs=sorted(pairs)
  total=np.zeros((len(hits),len(pairs)),np.int8)
  for a in g.values():
   left,right=zip(*a)
   if not any(l in left and h in right for l,h in pairs):continue
   ix={x:j for j,x in enumerate(sorted(set(left)))};iy={x:j for j,x in enumerate(sorted(set(right)))}
   lookup=np.full((len(ix),len(iy)),-1)
   for j,(l,h) in enumerate(pairs):
    if l in ix and h in iy:lookup[ix[l],iy[h]]=j
   x=np.array([ix[l] for l in left]);y=np.array([iy[h] for h in right])
   v=np.zeros((len(hits),len(pairs)+1),np.int8)
   for i in range(0,len(hits),250):
    Y=rng.permuted(np.broadcast_to(y,(250,len(y))),axis=1)
    if i==0:Y[0]=y
    v[i+np.arange(250)[:,None],lookup[x,Y]]=1
   total+=v[:,:-1]
  hits+=(total>=2).sum(1)
 print(book,hits[0],hits[1:].mean(),np.quantile(hits[1:],[.025,.975]),np.mean(hits>=hits[0]))
