from source import *
from math import comb
from fractions import Fraction
def match(book='ZL'):
 idx={r.name:r for r in read(book)}
 seq=load(B/'views/labels.tsv')
 lookup={'f77v':[1,2,3,4,5,45,44],'f80r':list(range(1,11)),'f81v':[28],'f83v':[9,10,34,35]}
 res=[]
 for r in seq:
  p=r['page']
  name=p+'.'+str(lookup[p].pop(0))
  v=idx.get(name)
  start=v.raw[:2] if v else '?'
  tag=str(int(start=='ok')) if re.fullmatch('[a-z]{2}',start) else '-'
  res.append(dict(book=book,id=name,text=v.raw if v else '-',ok=tag,**r))
 assert all(not x for x in lookup.values())
 return res
def test(res):
 out=[]
 for label in ('F','FU'):
  for unit in ('page','band'):
   dist=Counter({0:Fraction(1)})
   groups=defaultdict(list)
   cases=[]
   for r in res:
    if r['ok']=='-':continue
    key=r['page']+(r['band']if unit=='band' else '')
    v=(int(r['ok']),int(r['class'] in label))
    groups[key].append(v);cases.append(v)
   for k,v in groups.items():
    n=len(v);m=sum(x for x,y in v);a=sum(y for x,y in v)
    d=Counter()
    for i in range(max(0,a+m-n),min(a,m)+1):
     for b,f in dist.items():d[b+i]+=f*Fraction(comb(a,i)*comb(n-a,m-i),comb(n,m))
    dist=d
   got=sum(x*y for x,y in cases)
   out.append(dict(book=res[0]['book'],level=unit,F=label,n=len(cases),ok=sum(x for x,y in cases),Ftotal=sum(y for x,y in cases),Fok=got,expected=float(sum(z*f for z,f in dist.items())),p=float(sum(f for z,f in dist.items() if z>=got))))
 return out
if __name__=='__main__':
 a=match();b=match('IT')
 write(B/'views/pairs.tsv',a+b);write(B/'views/stats.tsv',test(a)+test(b))
