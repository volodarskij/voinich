from lengths import *
for book in FILES:
 data,edges=dataset(book);res=[]
 for c in 'ei':
  g=defaultdict(list);x=np.array([r[c] for r in data])
  for j,d in enumerate(data):
   if d[c+'n']==1:g[d['page'],d[c+'mask']].append(j)
  ok=np.zeros(len(data),bool)
  for a in g.values():
   if np.ptp(x[a]):ok[a]=True
  l,r=edges[ok[edges].all(1)].T
  for field in ['q','page']:
   gs=defaultdict(list)
   for j,d in enumerate(data):
    if d[c+'n']==1:gs[d[field],d[c+'mask']].append(j)
   v=x.astype(float)
   for a in gs.values():v[a]-=v[a].mean()
   res.append(dict(symbol=c,field=field,n=len(l),sim=v[l]@v[r]/np.linalg.norm(v[l])/np.linalg.norm(v[r])))
 write(D/(book+'-subset.tsv'),res)
