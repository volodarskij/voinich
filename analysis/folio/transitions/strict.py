exec(open('test.py').read().split('for mode in')[0])
for book in ['ZL','IT']:
 rows=list(csv.DictReader(open(D.parent/'runs'/(book+'-words.tsv')),delimiter='\t'))
 for mode in ['page','line','stem']:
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
  idx=np.array([i for g in groups.values() for i in g])
  lens=[len(g) for g in groups.values()]
  base=np.repeat(np.cumsum(lens),lens)
  rng=np.random.default_rng(42);v=np.array(v);x=v.copy();null=[]
  for _ in range(4999):
   x[idx]=v[idx[np.argsort(base+rng.random(len(idx)))]]
   null.append(sum((x[a]==x[b]).astype(int).tolist()))
  obs=(v[a]==v[b]).sum()
  print(book,mode,len(a),obs,np.mean(null),(1+np.sum(np.array(null)>=obs))/5000,flush=True)
