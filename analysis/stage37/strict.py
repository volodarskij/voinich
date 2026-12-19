from missing import *
from dataclasses import replace
def control(bank,rows):
 by=defaultdict(list);out=[]
 for r in rows:by[r.q].append(r)
 rng=random.Random(37894)
 for q,ls in by.items():
  prop=[rng.random()for a in ls]
  for ratio in [0,.10,.30]:
   artificial=[replace(a,q='@')for a,prob in zip(ls,prop)if prob<ratio]
   added=Bank(artificial)
   bank.c.update(added.c)
   pages=defaultdict(list)
   for a in ls:pages[a.p].append(a)
   for p,v in pages.items():
    pairs=[(x,y)for x,y in combinations(v,2)if x.w!=y.w and x.w[-2:]==y.w[-2:]]
    if not pairs:continue
    scores=[]
    def s(a,b):return bank.score(a.w,b)[0]
    for x,y in pairs:
     m=s(x,x)+s(y,y)-s(x,y)-s(y,x)
     scores.append(1 if m>1.e-10 else 0 if m< -1.e-10 else .5)
    out.append(dict(q=q,ratio=ratio,page=p,n=len(scores),score=mean(scores)))
   bank.c.subtract(added.c)
 write(D/'injection.tsv',out)
 result=[]
 for ratio in [0,.1,.3]:
  by=Counter();acc=[]
  for t in out:
   if t['ratio']==ratio:by[t['q']]+=t['score']-.5;acc.append(t['score'])
  result.append(dict(rate=ratio,score=round(mean(acc),7),p=round(sign(by.values()),7)))
 write(D/'power.tsv',result)
if __name__=='__main__':
 rr=[];data=[]
 for name,book,j in [('ZL','ZL',False),('IT','IT',False),('join','ZL',True)]:
  v=slots(book,j);bank=Bank(v)
  for n in (2,5):
   a,b=options(name,bank,v,n);rr+=a;data.extend(dict(minimum=n,**x) for x in b)
  if name=='ZL':control(bank,pick(v))
 write(D/'strict.tsv',rr);write(D/'strict_rows.tsv',data)
