from four import *
def verify(book):
 data=get(book);groups=sets();out=[];streams=[]
 lookup={(r['group'],r['encoding'],int(r['lag'])):float(r['agreement']) for r in load(D/(book+'-codes.tsv'))}
 for name,pre in groups.items():
  g=defaultdict(list)
  for r in data:
   if r['prefix'] in pre:g[r['page']].append(r)
  for a in codes:
   label=' '.join(format(v,'02b') for v in a)
   series=[''.join(format(a[r['state']],'02b') for r in rows) for rows in g.values()]
   if name=='qok':streams.extend(dict(encoding=label,page=p,bits=s) for p,s in zip(g,series))
   for k in range(1,9):
    matches=sum(sum(x==y for x,y in zip(s,s[k:])) for s in series)
    size=sum(max(0,len(s)-k) for s in series)
    assert abs(matches/size-lookup[name,label,k])<1e-10
  for feature in ['family','length']:
   cases=[]
   for rows in g.values():
    z=np.array([r['state']//2 if feature=='family' else r['state']%2 for r in rows])
    for i in range(1,len(z)):
     cases.append((rows[0]['q'],z[i],z[i-1],z[:i].sum(),i))
   q=np.array([r[0] for r in cases]);y,x,s,n=np.array([r[1:] for r in cases],float).T
   u=np.unique(q);p=np.zeros((len(y),2))
   for tag in u:
    tr=q!=tag
    # adaptive baseline uses only earlier events on the page
    prior=np.mean(y[tr]);base=(s+4*prior)/(n+4);b=np.log(base/(1-base))
    F=np.array([np.ones(len(y)),2*x-1]).T
    for j in [0,1]:
     A=F[:,:j+1];w=np.zeros(j+1)
     for _ in range(8):
      t=1/(1+np.exp(-b[tr]-A[tr]@w))
      w+=np.linalg.solve((A[tr].T*(t*(1-t)))@A[tr]+2*np.eye(j+1),A[tr].T@(y[tr]-t)-2*w)
     p[~tr,j]=1/(1+np.exp(-b[~tr]-A[~tr]@w))
   loss=-np.log2(np.where(y[:,None],p,1-p))
   d=loss[:,0]-loss[:,1];v=np.array([d[q==tag].sum() for tag in u])
   signs=1-2*((np.arange(2**len(u))[:,None]>>np.arange(len(u)))&1)
   out.append(dict(group=name,feature=feature,n=len(y),base=np.mean((p[:,0]>=.5)==y),recent=np.mean((p[:,1]>=.5)==y),gain=d.mean(),wins=sum(v>0),quires=len(v),p14=min(1,14*np.mean(signs@v>=v.sum()-1e-10))))
 write(D/(book+'-forecast.tsv'),out);write(D/(book+'-bits.tsv'),streams)
 print(book,len(lookup),'verified')
for book in FILES:verify(book)
