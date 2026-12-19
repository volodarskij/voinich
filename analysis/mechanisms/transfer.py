from sim import *
def pairs():
 a=dict(np.load(P.parent/'states/lines.npz'))
 for i,l in enumerate(a['lens']):
  prev=None
  for v in np.split(a['X'][i,:l],np.flatnonzero(np.diff(a['W'][i,:l]))+1):
   if min(v)>1:
    if prev is not None:yield a['split'][i]==2,a['pages'][i],a['names'][i],prev[-1],v[0],min(7,len(v)),v[1] if len(v)>1 else 0
    prev=v
   else:prev=None
freq=defaultdict(lambda:np.zeros(D))
def keys(l,n,s):return [(),('n',n),('end',l),('nend',n,l),('second',n,s),('both',n,s,l)]
for test,p,r,l,t,n,s in pairs():
 if not test:
  for k in keys(l,n,s):freq[k][t]+=1
def sm(b,x):return (x+12*b)/(x.sum()+12)
out=[];example=[];changes=[]
for test,p,r,l,t,n,s in pairs():
 if not test:continue
 b,k,e,f,h,g=[freq[v] for v in keys(l,n,s)]
 prior=(b+.5)/(b.sum()+D*.5);base=sm(prior,k);last=sm(prior,e)
 qs=[base,sm((base+last)/2,f),sm(base,h),sm((sm(base,h)+sm((base+last)/2,f))/2,g)]
 out.append([p,r,*sum(([int(q.argmax()==t),-math.log2(q[t])] for q in qs),[])])
 example.append([p,r,signs[l],signs[t],n,signs[s],*[signs[q.argmax()] for q in qs]])
for page in ['all',*sorted(set(v[0] for v in out))]:
 a=np.array([v[2:] for v in out if page=='all' or v[0]==page]);changes.append([page,len(a),*a.mean(0)])
save('transfer','page n length bitsL lengthEnd bitsLE second bitsS secondEnd bitsSE',changes)
save('first','page line previousEnd actual lengthBin second length lengthEnd secondOnly secondEnd',example)
def top(data):
 rows=[]
 for l,v in Counter((r[2],r[3]) for r in data).most_common(14):
  n=sum(r[2]==l[0] for r in data);m=sum(r[3]==l[1] for r in data);rows.append([*l,v,n,v/n,m/len(data)])
 return rows
save('transitions','end start count n conditional marginal',top(example))
