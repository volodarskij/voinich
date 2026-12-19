exec(open('test.py').read().split('for mode in')[0])
for book in ['ZL','IT']:
 rows=list(csv.DictReader(open(D.parent/'runs'/(book+'-words.tsv')),delimiter='\t'))
 for mode in ['page']:
  groups=defaultdict(list);edges=[];v=[];frames=[]
  for i,r in enumerate(rows):
   w=r['word'];f=family(w);v.append(f%2)
   frame=re.sub('^(q?o)[kt]',r'\1_',w);frames.append(frame)
   if f>=4:continue
   key=(r['page'],w[0],w[-1])
   if mode=='line':key+=(r['id'].split('.w')[0],)
   if mode=='stem':key+=(frame,)
   groups[key].append(i)
   if r['left'] and family(r['left'])<4 and rows[i-1]['right']==w and rows[i-1]['word']==r['left'] and frames[i-1]!=frame:
    edges.append((i-1,i))
  a,b=np.array(edges).T
  odd=np.array([int(re.search(r"\d+",rows[i]["page"])[0])%2 for i in a]); side=np.array([int("v" in rows[i]["page"]) for i in a])
  def stat(x):
   y=x[a]==x[b];return np.array([y[g==1].mean()-y[g==0].mean() for g in (odd,side)])
  idx=np.array([i for g in groups.values() for i in g])
  lens=[len(g) for g in groups.values()]
  base=np.repeat(np.cumsum(lens),lens)
  rng=np.random.default_rng(42);v=np.array(v);x=v.copy();null=[]
  for _ in range(4999):
   x[idx]=v[idx[np.argsort(base+rng.random(len(idx)))]]
   null.append(stat(x))
  obs=stat(v);mu=np.mean(null,0)
  print(book,obs,mu,(1+(abs(null-mu)>=abs(obs-mu)-1e-10).sum(0))/5000)
