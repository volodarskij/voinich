from probe import *
for book in ('ZL','IT'):
 rows=[r for r in read(book) if r.kind in ('P0','P1')]
 E=list(events(rows))
 for wrap in (True,False):
  u=[(q,a,x,y) for q,k,a,x,y in E if (k=='wrap')==wrap]
  for strength in [10,100,500]:
   import probe
   probe.book=book
   probe.strength=strength
   for name,f in [('edge',lambda a,x,y:(None,x[-1],y[0])),('lag',lambda a,x,y:(x[-1],a[-1],y[0])),('suffix',lambda a,x,y:(x[-1],x[-2:],y[0])),('compound',lambda a,x,y:(y[0],x[-1],int(y.startswith(('ch','sh','qo')))))]:
    score(f'{wrap}_{name}_{strength}',[(q,*f(a,x,y)) for q,a,x,y in u if (name!='lag' or a) and (name!='compound' or y[0] in 'csq')])
 g=defaultdict(list)
 for r in rows:
  for i,cut in enumerate(r.cuts):
   x,y=r.words[i:i+2]
   if cut=='.' and re.fullmatch('dai{0,3}n',x) and y:
    g[r.q,r.p,i==0,i+1==len(r.cuts)].append((x,y[0]))
 for x in ('dan','dain','daiin','daiiin'):
  print(book,x,Counter(y for v in g.values() for w,y in v if w==x))
 for subset in (False,True):
  z=[(k,[t for t in v if not subset or t[0] in ('dain','daiin')]) for k,v in g.items()]
  c=Counter();n=Counter()
  for (q,*_),v in z:
   for x,y in v:
    for k in (q,None):c[k,x,y]+=1;n[k,x]+=1
  d=defaultdict(lambda:np.zeros(2))
  for (q,*_),v in z:
   if len(set(x for x,y in v))<2:continue
   def s(x,y):return math.log2(c[None,x,y]-c[q,x,y]+.5)
   for x,y in v:
    d[q]+=[1,s(x,y)-np.mean([s(x,b) for a,b in v])]
  print(book,'matched',subset,interval(d))
