from sequence import *
for book in FILES:
 rows=dataset(book);rng=np.random.default_rng(42)
 para={};num=0
 for r in read(book):
  if r.kind=='P0':
   if r.start:num+=1
   para[r.name]=num
 for r in rows:r['para']=para[r['line']]
 out=[];samples=[]
 for block in ['page','para','shift']:
  if block=='shift':
   pages=defaultdict(list)
   for r in rows:pages[r['page']].append(r)
   for rs in pages.values():
    for r,s in zip(rs,rs[len(rs)//2:]+rs[:len(rs)//2]):r['shift']=s['para']
  groups=defaultdict(list)
  for i,r in enumerate(rows):groups[r['page'],r['last'],r['base'],r[block]].append(i)
  a=np.array([r['actual'] for r in rows],np.int8)
  X=np.tile(a,(5000,1))
  for g in groups.values():
   if np.ptp(a[g]):X[1:,g]=rng.permuted(X[1:,g],axis=1)
  print(book,block,'movable',sum(len(g) for g in groups.values() if np.ptp(a[g])))
  Y=X[:,:-4].copy()
  for k in range(1,5):Y&=X[:,k:k+Y.shape[1]]
  masks=defaultdict(list)
  for i in range(Y.shape[1]):
   s=rows[i:i+5]
   if s[0]['page']!=s[-1]['page']:continue
   masks['all'].append(i);masks['q_'+s[0]['q']].append(i);masks['p_'+s[0]['page']].append(i)
   if s[0]['para']==s[-1]['para']:masks['paragraph'].append(i)
   if len(set(r['base'] for r in s))==5:masks['distinct'].append(i)
   if s[0]['line']==s[-1]['line']:masks['line'].append(i)
   if Y[0,i] and block=='page':
    samples.append(dict(start=s[0]['id'],end=s[-1]['id'],words=' '.join(r['word'] for r in s)))
  for k,ids in masks.items():
   v=Y[:,ids].sum(1)
   rec=dict(shuffle=block,subset=k,n=len(ids),obs=v[0],null=v[1:].mean(),excess=v[0]-v[1:].mean(),p=np.mean(v>=v[0]))
   out.append(rec)
   if '_' not in k:print(book,*rec.values())
  if block=='page':
   for pref in ['p_','q_']:
    r=sorted([r for r in out if r['subset'].startswith(pref)],key=lambda r:-r['excess'])
    print(pref,[(x['subset'],round(float(x['excess']),2)) for x in r[:4]])
 write(D/(book+'-windows.tsv'),samples);write(D/(book+'-local.tsv'),out)
