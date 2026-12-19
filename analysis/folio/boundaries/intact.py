from scan import *
for book in FILES:
 data=list(chunks(book));out=[]
 for q in sorted({q for q,w in data}):
  tr=[(x,y,z) for a,w in data if a!=q for x,y,z in zip(w,w[1:],w[2:])]
  freq=Counter(y for x,y,z in tr);vs=[v for v,n in freq.most_common(100)]
  base=np.array([freq[v] for v in vs],float);base/=base.sum()
  contexts=[defaultdict(Counter) for _ in range(4)]
  def feats(x,z):return x[-1],z[0],x,z
  for x,y,z in tr:
   for c,k in zip(contexts,feats(x,z)):c[k][y]+=1
  @lru_cache(None)
  def gain(j,k):
   t=contexts[j][k]
   a=np.array([t[v] for v in vs])
   return np.log2((a+30*base)/(a.sum()+30)/base)
  for g,w in data:
   if q!=g:continue
   for x,y,z in zip(w,w[1:],w[2:]):
    if y not in vs:continue
    a,b,c,d=[gain(j,k) for j,k in enumerate(feats(x,z))]
    for m,h in [('prior',0),('edge',a+b),('word',c+d),('both',(a+b+c+d)/2)]:
     p=base*np.exp2(h);p/=p.sum()
     out.append((q,m,vs[p.argmax()]==y,-math.log2(p[vs.index(y)])))
     if (x,y,z)==('cheedy','qokeedy','otedy'):print(book,q,m,vs[p.argmax()],1+sum(p>p[vs.index(y)]))
 rows=[]
 for m in ['prior','edge','word','both']:
  s=[r for r in out if r[1]==m]
  rows.append(dict(mode=m,n=len(s),hits=sum(r[2] for r in s),bits=np.mean([r[-1] for r in s])))
 write(D/(book+'-intact.tsv'),rows)
