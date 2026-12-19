from side import *
from locate import pages,keys,resemblance
from itertools import chain
def main():
 out=[];extra=[];verified=[]
 for ed in FILES:
  rs,blocks,_=prep(ed);lines=pages(ed)
  for n in (3,6,10):
   for u,v in rs.items():
    for s in 'rv':assert get(v,n,s)==keys(lines[u+s],n)
   for q,v in blocks.items():
    for sh,a,b in v:
     x=keys(lines[a+'r']+lines[a+'v'],n)
     choices=sorted([(resemblance(x,keys(lines[y+'r']+lines[y+'v'],n)),y)for _,_,y in v],reverse=True)
     verified.append(dict(book=ed,n=n,sheet=sh,expected=b,best=choices[0][1],grade=int(choices[0][1]==b),list=' '.join(k+'='+str(round(z,5))for z,k in choices)))
  sets=defaultdict(set);w=defaultdict(list)
  for r in read(ed):
   if r.q in 'OQS'and r.kind.startswith('P'):
    side=re.match(r'f\d+[rv]',r.p)[0]
    sets[fol(r.p)['bifolio']].add(side[:-1]);w[side].extend(x for x in r.words if x)
  for n in [6,3,0]:
   def g(p):return keys(lines[p],n)if n else set(w[p])
   def sim(a,b,c,d):return resemblance(g(a+c),g(b+d))
   for sh,t in sorted(sets.items()):
    a,b=sorted(t,key=lambda p:int(p[1:]))
    truth=sim(a,b,'r','v')+sim(a,b,'v','r')
    wrong=sim(a,b,'r','r')+sim(a,b,'v','v')
    out.append(dict(book=ed,n=n,sheet=sh,a=a,b=b,actual=round(truth,6),other=round(wrong,6),vote=decision(truth,wrong)))
   def both(x):return g(x+'r')|g(x+'v')
   def bothsim(x,y):return resemblance(both(x),both(y))
   truth=bothsim('f99','f102')+bothsim('f100','f101')
   wrong=bothsim('f99','f101')+bothsim('f100','f102')
   extra.append(dict(book=ed,n=n,actual=round(truth,6),other=round(wrong,6),vote=decision(truth,wrong)))
 write(D/'extra.tsv',out);write(D/'S.tsv',extra);write(D/'cli.tsv',verified)
if __name__=='__main__':main()
