from scan import *
for book in FILES:
 for target,mode_distance in [('okt',False),('p',False),('p',True)]:
  pairs=[]
  for l in read(book):
   if l.kind!='P0':continue
   for j,w in enumerate(l.words):
    a=next((x for x in token.findall(w) if x in ('ch','sh')),None)
    if a is None:continue
    if target=='okt':
     if j+1>=len(l.words) or l.cuts[j]!='.':continue
     u=l.words[j+1];m=re.match('(q?o)([kt])',u)
     if not m:continue
     b=m[2];tag=(w[-1],m[1],j==0)
    else:
     b=next((x for x in token.findall(w) if x in ('p','f')),None)
     if not b:continue
     tag=(w.index(b)==0,j==0)
     delta=token.findall(w).index(a)-token.findall(w).index(b)
    if target=='p' and mode_distance:tag+=(delta,)
    pairs.append((l.name,l.p,tag,int(a=='sh'),int(b in ('t','f'))))
  print(book,target,mode_distance,len(pairs),np.bincount([2*x+y for *_,x,y in pairs],minlength=4))
  for mode in ['line','page_context','line_context']:
   groups=defaultdict(list)
   for line,page,tag,x,y in pairs:groups[page if mode=='page_context' else line,tag if mode!='line' else ()].append((x,y))
   rng=np.random.default_rng(42);obs=exp=n=0;null=np.zeros(19999)
   for g in groups.values():
    a,b=np.sum(g,axis=0);m=len(g)
    if not 0<a<m or not 0<b<m:continue
    n+=m;obs+=sum(x*y for x,y in g);exp+=a*b/m
    null+=rng.hypergeometric(a,m-a,b,len(null))
   print(mode,n,obs,round(exp,2),(1+sum(abs(null-exp)>=abs(obs-exp)-1e-8))/20000)
