from paragraph_frame import *
def run(ed):
 g=defaultdict(list);pairs=defaultdict(list)
 for r in read(ed):
  if r.kind=='P0':g[r.p].append(r)
 for t in build(ed):
  if t['l']!=t['m']:pairs[t['p']].append(t)
 rng=np.random.default_rng(42);n=5000
 out=np.zeros((n,4,2));details=[]
 for p,rows in g.items():
  starts=np.array([r.start for r in rows[1:]],int)
  if starts.sum()==0 or starts.sum()==len(starts):continue
  k=len(starts);idx={r.line:i for i,r in enumerate(rows)}
  rot=np.array([np.r_[0,np.roll(starts,j)].cumsum() for j in range(k)])
  draw=rng.integers(k,size=n);draw[0]=0
  def compare(x,y,z,wt,j):
   if not len(x):return
   x,y,z,wt=map(np.array,(x,y,z,wt))
   res=np.zeros((k,2))
   for delta in np.unique(y-x):
    sel=(y-x)==delta
    cross=(rot[:,x[sel]]!=rot[:,y[sel]]).astype(float)
    a=cross@wt[sel];b=wt[sel].sum()-a
    val=cross@(z[sel]*wt[sel])-a*np.average(z[sel],weights=wt[sel])
    w=a*b/wt[sel].sum()
    res+=np.c_[val,w]
    if delta==1 and j==2:out[:,3]+=np.c_[val,w][draw]
   out[:,j]+=res[draw]
   details.append(dict(p=p,metric=j,obs=res[0,0],weight=res[0,1],null=res[:,0].mean(),null_weight=res[:,1].mean()))
  for j in (0,1):
   t=[r for r in pairs[p] if not j or r['u']]
   compare([idx[r['l']] for r in t],[idx[r['m']] for r in t],[(r['short']+r['far'])*r['n']/2 for r in t],[2/r['n'] for r in t],j)
  valid=[[w for i,w in enumerate(r.words[1:-1],1) if w and r.cuts[i-1:i+1]==['.','.']] for r in rows]
  x=[];y=[];z=[];wt=[]
  for i in range(len(rows)):
   for l in range(i+1,min(i+6,len(rows))):
    scores=[int(cls(a)[1]==cls(b)[1]) for a in valid[i] for b in valid[l] if a!=b]
    if scores:x.append(i);y.append(l);z.append(-np.mean(scores));wt.append(len(scores))
  compare(x,y,z,wt,2)
 write(D/(ed+'_paragraph_shift.tsv'),details)
 for j in range(4):
  v=out[:,j,0]/out[:,j,1]
  print(ed,j,round(out[0,j,1],2),round(v[0],5),np.quantile(v[1:],[.025,.5,.975]).round(5),np.mean(v>=v[0]))
for ed in ['ZL','IT']:run(ed)
