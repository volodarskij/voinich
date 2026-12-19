from fold import *
from missing import sign
from statistics import mean
def decision(x,y):return .5 if abs(x-y)<1.e-10 else int(x>y)
def statistic(t):
 q=Counter()
 for z in t:q[z['sheet'][0]]+=z['vote']-.5
 return dict(n=len(t),right=sum(x['vote']==1 for x in t),ties=sum(x['vote']==.5 for x in t),acc=round(mean(x['vote']for x in t),6),blocks=len(q),p=round(float(sign(q.values())),6))
def run(ed):
 rows,blocks,_=prep(ed);sheets=defaultdict(set);sides=defaultdict(list)
 for p,ls in rows.items():
  for r in ls:
   sheets[fol(r.p)['bifolio']].add(p)
   sides[r.p].append(r)
 rng=random.Random(37914);out=[];summary=[]
 for name,k in [('six',6),('small',3),('word',0),('size',None)]:
  rep=range(101)if k==6 and ed=='ZL'else [0]
  for rnd in rep:
   stats=[]
   for sh,t in sorted(sheets.items()):
    if len(t)<2:continue
    a,b=sorted(t,key=lambda p:int(p[1:]))
    seq=[sides[u]for u in (a+'r',a+'v',b+'r',b+'v')]
    if not all(seq):continue
    if rnd:
     for first,last in [(0,3),(1,2)]:
      z=seq[last].copy();z[rng.randrange(len(z))]=rng.choice(seq[first]);seq[last]=z
    vals=[get(ls,k) if k!=None else sum(sum(map(len,r.words))for r in ls)for ls in seq]
    def comp(i,j):return cosine(vals[i],vals[j])if k!=None else -abs(math.log(vals[i]/vals[j]))
    good=comp(0,3)+comp(1,2);bad=comp(0,2)+comp(1,3)
    stats.append(dict(book=ed,method=name,sheet=sh,left=a,right=b,actual=round(good,7),other=round(bad,7),vote=decision(good,bad)))
   if not rnd:out.extend(stats)
   for zone in (['all','ABCDEFG','M','T']if rnd==0 else ['all']):
    subset=[s for s in stats if zone=='all'or s['sheet'][0]in zone]
    summary.append(dict(book=ed,method=name,rep=rnd,zone=zone,**statistic(subset)))
 return out,summary
def across(words,cuts):
 for i in range(len(words)-1):
  a,b=words[i:i+2]
  if not a or not b or cuts[i]not in ('.',','):continue
  for n in range(1,6):
   if len(a)>=n and len(b)>=6-n:yield a[-n:]+b[:6-n]
def order():
 rows,groups,_=prep('ZL');rng=random.Random(37882)
 obs={};sim=defaultdict(list);out=[]
 for r in range(-4,101):
  d={}
  for p,ls in rows.items():
   feats=set()
   for t in ls:
    w=t.words.copy()
    if r<0:
     if r==-4:feats.add(w[0])
     if r==-3:feats.add(w[-1])
     if r==-2:feats.update(w[1:-1])
     if r==-1:feats.update(s[i:i+6]for s in w for i in range(len(s)-5))
    else:
     if r>0:
      pos=[i for i,x in enumerate(w)if x];changes=[w[j]for j in pos];rng.shuffle(changes)
      for j,x in zip(pos,changes):w[j]=x
     feats.update(across(w,t.cuts))
   feats.discard('');d[p]=feats
  mats={q:np.array([[cosine(d[a],d[b])for _,_,b in v]for _,a,_ in v])for q,v in groups.items()}
  for zone in ('main','M'):
   z=test(groups,mats,zone,n=999 if r>0 else 29999)
   out.append(dict(feature={-4:'first',-3:'last',-2:'middle',-1:'within',0:'join'}.get(r,'shuffle'),rep=r,set=zone,**z))
  if r==0:obs=mats
  if r>0:
   for q,v in mats.items():sim[q].append(v)
 change={q:v-np.mean(sim[q],axis=0)for q,v in obs.items()}
 for zone in ('main','M'):out.append(dict(feature='join_minus_shuffle',rep=0,set=zone,**test(groups,change,zone)))
 write(D/'order.tsv',out)
if __name__=='__main__':
 rr=[run(ed)for ed in FILES]
 for name,v in zip(('face','side'),zip(*rr)):write(D/(name+'.tsv'),sum(v,[]))
 order()
