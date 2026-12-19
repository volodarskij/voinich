from source import *
import random
rng=random.Random(13751)
T=B/'imitate'
P=T/'packet'
R=[r for r in read(join=True) if r.kind in ('P0','P1')]
names=rng.sample(range(10000,99999),len(R));D={r.name:str(n) for r,n in zip(R,names)}
write(P/'pages.tsv',sorted([dict(id=D[r.name],text=' '.join(z or '?' for z in r.words)) for r in R],key=lambda d:d['id']))
F=defaultdict(list)
for r in R:
 for u,w,c in zip(r.words,r.words[1:],r.cuts):
  if c!='.' or not 5<=len(u)<=9:continue
  for e in ('r','in','l','iin'):
   if 1<=len(w)-len(e)<=4 and w.endswith(e) and w[-len(e)-1] in 'aoi':
    F[e].append((r.name,u,w[:-len(e)],e))
def mutate(u):
 j=rng.choice([i for i,c in enumerate(u) if c in 'aoeirlnskty'] or [0])
 return u[:j]+{'a':'o','o':'a','s':'l','r':'s','i':'e','e':'i','l':'s','n':'r','k':'t','t':'k','y':'o'}.get(u[j],'o')+u[j+1:]
Z=[]
for method in ['r','in','mixed','shift','copy']:
 for batch in range(8):
  J=[]
  while len(J)<8:
    if method in F:e=method
    elif method=='mixed':e='in' if len(J)%2==0 else 'l'
    elif method=='shift':e=['in','r'][batch%2]
    else:e=rng.choice(list(F))
    obj=rng.choice(F[e]);name,u,v,e=obj
    if method=='mixed' and ((e=='in')!=v.endswith('i')):continue
    if any(n==name for n,*_ in J):continue
    J.append(obj)
  rng.shuffle(J)
  ZZ=[]
  for j,(n,u,v,e) in enumerate(J):
   V=J[(j+1)%8][2] if method=='shift' else v
   W=mutate(u) if batch>=4 and j%2==0 else u
   ZZ.append((method,batch,W,V+'m',n,u,v,e,D[n] if method in ('r','in','mixed') else '-'))
  rng.shuffle(ZZ);Z.append(ZZ)
probes=['oteeeos aim','oteeeol aim','oteeos aim','oteeol aim','otaiol oim','otcheol aim','oteeeon oim','otchol aim']
rng.shuffle(probes);Z.append([('query',0,*p.split(),'-','-','-','-','-') for p in probes])
rng.shuffle(Z);Q=[];key=[]
for j,J in enumerate(Z):
 for k,(method,batch,X,Y,n,u,v,e,d) in enumerate(J):
    z=dict(book='B%02d'%j,num=k+1,x=X,y=Y)
    Q.append(z)
    key.append(dict(**z,method=method,batch=batch,name=n,u=u,v=v,e=e,id=d))
write(P/'notes.tsv',Q);write(T/'key.tsv',key)
