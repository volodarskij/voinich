from bank import *
from match import convolve,stats,UNIT,prep,features,cosine
from itertools import permutations
def blocks(all_=False,ed='ZL'):
 r,b,_=prep(ed)
 pos={p:i for i,p in enumerate(sorted(r,key=lambda k:int(k[1:])))}
 if not all_:b={k:[a for a in v if a[0]not in ('T1','T2')]for k,v in b.items()}
 return r,b,pos
def leaves(bl):return [p for _,a,b in bl for p in (a,b)]
def rating(groups,pos,scores,names,details=None):
 out=[]
 for zone in ('main','herb','T','M','all','nonadjacent','joint'):
  dist=Counter({0:1});s=best=top=n=0
  for (q,l,h),bl in groups.items():
   if zone in ['main','nonadjacent'] and q=='M' or zone=='herb'and q not in 'ABCDEFG' or zone in ['T','M']and q!=zone:continue
   near=zone in ('nonadjacent','joint')
   block=tuple(t for t in bl if not near or abs(pos[t[1]]-pos[t[2]])>1)
   if len(block)<2:continue
   d,v,z,topn,detail=stats(bl,block,scores,pos,'nonadjacent'if near else 'free')
   s+=v;dist=convolve(dist,d);best+=z;top+=topn;n+=len(block)*2
   if details is not None and zone in ['all','joint']:
    details.extend(dict(**names,zone=zone,**a)for a in detail)
  if not n:continue
  t=sum(dist.values());upper=sum(c for i,c in dist.items()if i>=s)
  out.append(dict(**names,zone=zone,n=n,score=round(s/n/UNIT,7),null=round(sum(int(i)*int(c) for i,c in dist.items())/t/n/UNIT,7),top=round(best/UNIT,4),topnull=round(top/UNIT,4),upper=upper,ways=t,p=float("%.8g"%(upper/t))))
 return out
def allpairs(b):
 return [(p,q)for bl in b.values()for p,q in permutations(leaves(bl),2)]
def profiles(r,x):
 m=defaultdict(list);m2=defaultdict(list);ms=defaultdict(list);cl=defaultdict(list)
 for i,t in enumerate(r):
  p=t['p'][:-1];g=t['g'];m[p,g].append(i);m2[t['p'],g].append(i)
  if x[i,129]>=.20 and .12<=x[i,125]<=.5:cl[p,g].append(i)
  ms[p,g,t['pre'],t['post']].append(i)
 ctx=defaultdict(set)
 for p,g,a,b in ms:ctx[p].add((g,a,b))
 return m,m2,ms,ctx,cl
def simple(z,m,unbiased=True):
 return {k:fit(z[v],unbiased)for k,v in m.items() if v}
def sim(s,p,q,gs=symbols):
 d=[dist(s[p,g],s[q,g])for g in gs if(p,g)in s and(q,g)in s]
 assert d
 return mean(d)
def compute(extended=False):
 rows,b,pos=blocks(extended)
 rr,x=grp('all');m,m2,ms,ctx,cl=profiles(rr,x)
 pairs=allpairs(b);D0=defaultdict(dict);candidates=[];checks=[]
 for k in groups:
  z=transform(x,k);s=simple(z,m)
  D0[k]={a:sim(s,*a)for a in pairs}
  side=simple(z,m2)
  for tag,group in b.items():
   ps=leaves(group)
   have=[p for p in ps if (p+'v','o')in side]
   for p in have:
    for first,last in [('r','v'),('v','r')]:
     a=p+first;target=p+last
     good=sim(side,a,target)
     votes=[vote(good-sim(side,a,q+last))for q in have if q!=p]
     checks.append(dict(method=k,q=tag[0],p=a,n=len(votes),rate=mean(votes)))
  if k!='hinge':continue
  for g in symbols:
   D0['hinge_'+g]={a:sim(s,*a,[g])for a in pairs}
  for label,ac in [('clean',simple(z,cl)),('raw',simple(z,m,False))]:
   D0[label]={a:sim(ac,*a)for a in pairs}
  rng=np.random.default_rng(38371);K=50
  reduced={k:z[np.array([rng.choice(v,16,replace=False)for _ in range(K)])].mean(axis=1) for k,v in m.items()}
  alt=simple(z,ms,False)
  for a in pairs:
   p,q=a
   D0['balanced'][a]=mean(-np.mean(((reduced[p,g]-reduced[q,g])**2).sum(axis=1))for g in symbols)
   common=sorted(ctx[p]&ctx[q])
   D0['context'][a]=mean(dist(alt[(p,)+h],alt[(q,)+h])for h in common)
   D0['contexts_present'][a]=cosine(ctx[p],ctx[q])
   D0['count'][a]=len(common)
 for n in (3,6,0):
  sets={p:features(v,n)for p,v in rows.items()}
  D0['text'+str(n)]={a:cosine(sets[a[0]],sets[a[1]])for a in pairs}
  if n==6:
   v2={p:features(v,n)for p,v in blocks(extended,'IT')[0].items()}
   D0['IT6']={a:cosine(v2[a[0]],v2[a[1]])for a in pairs}
 # Independent geometry method chosen on A,B,D. Availability only for the strict subset.
 if not extended:
  geom=load(B/'writing/pairs.tsv')
  for col in ['geometry','frequency','annotation']:
   D0[col]={(p,q):float(v[col])for v in geom for p,q in [(v['a'],v['b']),(v['b'],v['a'])]}
 for h,bl in b.items():
  for p,q in combinations(leaves(bl),2):
   sh=fol(p+'r')['bifolio'];sh2=fol(q+'r')['bifolio']
   candidates.append(dict(q=h[0],lang=h[1],hand=h[2],a=p,b=q,sheet=sh,other=sh2,pair=int(sh==sh2),**{k:s[p,q]for k,s in D0.items()}))
 suff='_full'if extended else ''
 write(D/('pairs'+suff+'.tsv'),candidates)
 if not extended:write(D/'turns.tsv',checks)
 out=[];detail=[]
 for k,s in D0.items():
  if k=='count':continue
  out.extend(rating(b,pos,s,dict(method=k),detail))
 write(D/('summary'+suff+'.tsv'),out);write(D/('detail'+suff+'.tsv'),detail)
if __name__=='__main__':compute();compute(True)
