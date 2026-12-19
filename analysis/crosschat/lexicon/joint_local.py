from joint_transfer import *
def test(ed):
 raw,meta=run(ed,True);rng=np.random.default_rng(77)
 for q in ['M','T','outside']:
  valid=lambda v:v==q or q=='outside' and v not in ('M','T')
  sims=np.zeros((10000,3));n=np.zeros(3);var=np.zeros((2,3))
  for p,j in raw:
   if j or not valid(meta[p][0]):continue
   a,b=raw[p,0],raw[p,1]
   x,y=[np.array([t[-2]-t[-1] for t in seq]) for seq in [a,b]]
   x-=x.mean();y-=y.mean()
   weights=np.zeros((len(a),3))
   for k,(line,i,*_) in enumerate(b):
    dist,h=min([(abs(i-u),h) for h,(s,u,*_) in enumerate(a) if line==s],default=(0,0))
    if not dist:continue
    z=int(dist>1)+int(dist>3)
    weights[h,z]+=y[k];n[z]+=1;var[:,z]+=[x[h]**2,y[k]**2]
   idx=rng.random((len(sims),len(x))).argsort(1);idx[0]=np.arange(len(x))
   sims+=x[idx]@weights
  print(ed,q,n,'r',np.round(sims[0]/np.sqrt(var.prod(0)),3),'p',np.mean(sims<=sims[0]+1e-10,0))
  pairs=defaultdict(list)
  for r in read(ed):
   if r.kind!='P0' or not valid(r.q) or not re.fullmatch('f[0-9]+[rv]',r.p):continue
   for w in r.words:
    if not w:continue
    m=list(re.finditer('([cs])h',w));a=re.search('a(i{1,2})n$',w)
    if len(m)!=1 or not a:continue
    s=re.sub('[cs]h','_h',w[:a.start()])
    pairs[r.p[:-1],s].append((int(a[1]=='ii'),int(m[0][1]=='s')))
  scores=np.zeros(10000);cnt=0
  for d in pairs.values():
   x,y=np.array(d).T
   if x.std()*y.std()==0:continue
   cnt+=len(d);idx=rng.random((len(scores),len(x))).argsort(1);idx[0]=np.arange(len(x))
   scores+=x[idx]@(y-y.mean())
  print('same word',sum(map(len,pairs.values())),cnt,round(scores[0],3),np.mean(scores<=scores[0]+1e-10))
for ed in ['ZL','IT']:test(ed)
