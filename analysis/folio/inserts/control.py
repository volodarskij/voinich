from study import *
for book in ['ZL','IT']:
 rows=[]
 for l in read(book):
  if l.kind!='P0':continue
  for j,w in enumerate(l.words):
   a=extract(w,('p','f'));b=extract(w,('k','t'))
   u=a or b
   if not u or u[0]!=3:continue
   rows.append(dict(word=w,page=l.p,q=l.q,first=j==0,initial=w[0] in ('pf' if a else 'kt'),pf=a is not None,ol=u[1]==('o','l')))
 print(book,Counter(r['word'] for r in rows if r['pf'] and r['ol']).most_common(8))
 for data in [rows,list({r['word']:r for r in rows}.values())]:
  print('counts',len(data),Counter((r['pf'],r['ol']) for r in data))
  for keys in [[],['initial'],['q','initial','first'],['page','initial','first']]:
   if data is not rows and len(keys)>1:continue
   g=defaultdict(list)
   for r in data:g[tuple(r[k] for k in keys)].append((r['pf'],r['ol']))
   rng=np.random.default_rng(42);obs=mu=n=0;null=np.zeros(19999)
   for z in g.values():
    a,b=np.sum(z,0);m=len(z)
    if not 0<a<m or not 0<b<m:continue
    obs+=sum(x*y for x,y in z);mu+=a*b/m;n+=m
    null+=rng.hypergeometric(b,m-b,a,len(null))
   print(keys,n,obs,round(mu,2),(1+np.sum(abs(null-mu)>=abs(obs-mu)-1e-10))/20000)
for book in ['ZL','IT']:
 rows=list(csv.DictReader(open(D/(book+'-gaps.tsv')),delimiter='\t'))
 for mode in ['unique','context','unique_context']:
  groups=defaultdict(list);seen=set()
  for r in rows:
   w=r['word'];d=int(r['delta'])
   if abs(d)<3 or ('unique' in mode and w in seen):continue
   seen.add(w);t=token.findall(w)
   g=extract(w,('p','f'))[1]
   groups[d,t[0] in ('p','f','ch','sh') if 'context' in mode else None].append(g)
  rng=np.random.default_rng(42);obs=0;null=np.zeros(4999)
  for v in groups.values():
   if len(v)<2:continue
   a,b=np.triu_indices(len(v),1);z=np.ones((len(null),len(a)),bool)
   for col in zip(*v):
    c=np.array(col)[rng.random((len(null),len(v))).argsort(1)]
    z&=c[:,a]==c[:,b]
   obs+=sum(v[i]==v[j] for i,j in zip(a,b));null+=z.sum(1)
  print(book,mode,obs,null.mean(),(1+np.sum(abs(null-null.mean())>=abs(obs-null.mean())-1e-10))/5000)
