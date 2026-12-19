from scan import *
def run(book):
 corpus=list(chunks(book));qs=sorted(set(q for q,w in corpus))
 folds=[];samples=[];res=[]
 for m in modes:
  counts=defaultdict(Counter);full=Counter()
  for q,w in corpus:
   a=transform(w,m);counts[q].update(a);full.update(a)
  for q in qs:
   cost=model(full-counts[q])
   freq=Counter(t for g,w in corpus if g!=q for t in w[1:-1])
   vs=[v for v,n in freq.most_common(100)]
   ix={w:i for i,w in enumerate(vs)}
   @lru_cache(None)
   def score(l,h):
    return np.array([sum(map(cost,transform([*l,v,*h],m))) for v in vs])
   total=hits=0;loss=0
   for g,w in corpus:
    if g!=q:continue
    for j,t in enumerate(w[1:-1],1):
     if t not in ix:continue
     l=tuple(w[max(0,j-2):j]);h=tuple(w[j+1:j+3])
     scores=score(l,h);k=scores.argmin()
     if total==0:
      def whole(v):return sum(map(cost,transform(w[:j]+[v]+w[j+1:],m)))
      assert abs(whole(t)-whole(vs[k])-scores[ix[t]]+scores[k])<1e-7
     total+=1;hits+=int(vs[k]==t)
     loss+=scores[ix[t]]-scores[k]+math.log2(np.exp2(scores[k]-scores).sum())
     if w[j-1:j+2]==['cheedy','qokeedy','otedy']:samples.append(dict(mode=m,q=q,guess=vs[k],rank=1+int(sum(scores<scores[ix[t]]-1e-9))))
   folds.append(dict(mode=m,q=q,total=total,hits=hits,loss=loss))
   score.cache_clear();cost.cache_clear()
  f=folds[-len(qs):];n=sum(t['total'] for t in f)
  r=dict(mode=m,n=n,hits=sum(t['hits'] for t in f),bits=sum(t['loss'] for t in f)/n)
  print(book,r,flush=True);res.append(r)
 write(D/(book+'-gap.tsv'),res);write(D/(book+'-example.tsv'),samples);write(D/(book+'-gap-folds.tsv'),folds)
for book in FILES:run(book)
