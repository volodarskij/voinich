from lengths import *
for book in FILES:
 rows,edges=dataset(book);res=[]
 for c in 'ei':
  data=[r for r in rows if r[c+'n']==1]
  g=defaultdict(list)
  for r in data:g[r[c+'mask']].append(r)
  examples=[]
  for mask,a in sorted(g.items(),key=lambda z:-len(z[1])):
   forms=Counter(r['word'] for r in a)
   if len(forms)>1:examples.append(dict(frame=mask,n=len(a),variants=' '.join(k+'×'+str(v) for k,v in forms.most_common())))
  write(D/(book+'-'+c+'-variants.tsv'),examples)
  for field in ['q','page']:
   gs=defaultdict(list)
   for i,r in enumerate(rows):
    if r[c+'n']==1:gs[r[field],r[c+'mask']].append(i)
   dev=np.full(len(rows),np.nan)
   for ix in gs.values():
    x=np.array([rows[i][c] for i in ix])
    if np.ptp(x):dev[ix]=x-x.mean()
   for different in [False,True]:
    pairs=[(l,r) for l,r in edges if np.isfinite(dev[l]+dev[r]) and (not different or rows[l][c+'mask']!=rows[r][c+'mask'])]
    l,r=np.array(pairs).T
    res.append(dict(symbol=c,field=field,different=different,n=len(l),cosine=dev[l]@dev[r]/np.linalg.norm(dev[l])/np.linalg.norm(dev[r])))
 write(D/(book+'-local.tsv'),res)
