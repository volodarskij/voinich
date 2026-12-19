from paragraph_frame import *
for ed in ['ZL','IT']:
 for clean in [False,True]:
  z=defaultdict(lambda:np.zeros(7))
  for r in read(ed):
   if r.kind!='P0' or len(r.words)<8:continue
   for i,w in enumerate(r.words[:-6]):
    v=r.words[i+1:i+7]
    if i==0 or i+7>=len(r.words) or not w or not all(v) or r.cuts[i:i+6]!=['.']*6 or w in v or clean and any(one(w,b) for b in v):continue
    z[re.match('f[0-9]+',r.p)[0]]+=np.r_[1,[cls(w)[1]==cls(b)[1] for b in v]]
  a=np.array(list(z.values()));rng=np.random.default_rng(42)
  sim=rng.multinomial(len(a),np.ones(len(a))/len(a),size=5000)@a
  v=sim[:,1:]/sim[:,:1]
  print(ed,clean,len(a),a[:,0].sum(),(a[:,1:].sum(0)/a[:,0].sum()).round(4),np.quantile(np.c_[v[:,1]-v[:,2:].mean(1),v[:,3]-v[:,[2,4]].mean(1)],[.025,.5,.975],axis=0).round(4).tolist())
