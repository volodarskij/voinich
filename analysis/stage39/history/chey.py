from corpus import *
import numpy as np
from math import comb
# Under the randomization hypothesis, match page, position of anchor AND of neighbor.
def check(id='ZL',q='noM',join=False,scope='da',word='chey',side=1):
 a=defaultdict(list);hits=[]
 for p,s in segments(ms(id,join=join,exclude='M'if q=='noM'else'',only=''if q=='noM'else q)):
  for j,(w,l,i) in enumerate(s):
   if not 0<=j+side<len(s):continue
   x=s[j+side][0]
   m=re.fullmatch(r'(.*)a(i{0,3})n',w)
   v=0
   if m and ((m[1]=='d')==(scope=='da')):v=1+len(m[2])
   if v in (1,4):continue
   u=min(j,j+side)
   a[p,u==0,u==len(s)-2].append((v,int(x==word)))
   if x==word and v:hits.append(dict(id=id,part=q,join=int(join),family=scope,word=word,side=side,p=p,l=l,i=i,w=w,v=v))
 rows=[]
 for g in (2,3,23):
  null=np.array([1.]);cnt=n=possible=contexts=0;pages=set()
  for (p,*_),group in a.items():
   # Permute four labels {two, three, other} conditionally on stratum totals.
   m=len(group);k=sum(y for v,y in group);r=sum(str(v)in str(g)for v,y in group)
   if not r:continue
   n+=r;cnt+=sum(y for v,y in group if str(v)in str(g))
   if not k:continue
   possible+=min(k,r);contexts+=1;pages.add(p)
   pmf=[comb(k,j)*comb(m-k,r-j)/comb(m,r)for j in range(min(r,k)+1)]
   null=np.convolve(null,pmf)
  assert abs(null.sum()-1)<1e-8
  rows.append(dict(id=id,part=q,join=int(join),family=scope,word=word,side=side,level=g,n=n,hits=cnt,expected=round(float(null@np.arange(len(null))),4),p=round(float(sum(null[cnt:])),8),max=possible,pages=len(pages),strata=contexts))
 return rows,hits
def run():
 rows=[];locs=[]
 for id in ['ZL','IT']:
  for q in ['noM','M']:
   for join in [False,True]:
    for sc in ['da','other']:
     for w,d in [('chey',1),('chol',-1)]:
      r,h=check(id,q,join,sc,w,d)
      rows+=r;locs+=h
 write(D/'conditional.tsv',rows);write(D/'locations.tsv',locs)
if __name__=='__main__':run()
