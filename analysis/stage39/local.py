from probe import *
for book in ('ZL','IT'):
 rows=[r for r in read(book) if r.kind in ('P0','P1')]
 for mode in ('suffix','body','inside','lag','lagword','lagclean','copy','compound'):
  g=defaultdict(list)
  for r in rows:
   for i,cut in enumerate(r.cuts):
    x,y=r.words[i:i+2]
    if cut!='.' or not x or not y:continue
    a=r.words[i-1] if i and r.cuts[i-1]=='.' else ''
    b,h,t=x[-1],x[-2:-1],y[0]
    if mode=='body':b,h=(x[0],x[-2:],len(x)),x[1:-2]
    if mode=='inside':b,t=(x[-1],y[0]),y[1:2]
    if mode.startswith('lag'):
     if not a:continue
     h=a[-1]
     if mode!='lag':b=x
     if mode=='lagclean' and len({a,x,y})<3:continue
    if mode=='compound':
     if y[0] not in 'csq':continue
     b,h,t=y[0],x[-1],y[1:2]
    if mode=='copy':b,h,t=(x[-1],y[0]),x,y
    g[r.q,r.p,i==0,i+1==len(r.cuts),b].append((h,t,r.line))
  c=Counter()
  for (q,*_,b),v in g.items():
   for h,t,line in v:
    for k in (q,None):c[k,b,h,t]+=1
  d=defaultdict(lambda:np.zeros(2)); parts=Counter()
  for (q,*_,b),v in g.items():
   if len(set(h for h,t,line in v))<2:continue
   for h,t,line in v:
    def f(z):
     if mode=='copy':return int(h==z)
     return math.log2(c[None,b,h,z]-c[q,b,h,z]+.5)
    other=[f(z) for _,z,j in v if j!=line]
    if not other:continue
    delta=f(t)-np.mean(other)
    d[q]+=[1,delta];parts[b,h,t]+=float(delta)
  print(book,mode,interval(d),round(sum(parts.values()),4),sep='\t')
