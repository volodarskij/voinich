from trial import *
from math import comb
import numpy as np
def check(id,q,scope):
 data=defaultdict(list)
 pageq={r.p:r.q for r in read(id)}
 for p,s in segments(ms(id,exclude='M'if q=='noM'else'',only=''if q=='noM'else q)):
  for j,((w,l,i),(x,*_)) in enumerate(zip(s,s[1:])):
   m=re.fullmatch(r'(.*)a(i{0,3})n',w)
   v=0
   if m and ((m[1]=='d')==(scope=='da')):v=1+len(m[2])
   if v in (1,4):continue
   data[p,j==0,j==len(s)-2].append((v,x))
 results=[];byq=[]
 for mode in ('any','ch','chy','ch4','any_ch'):
  for g in (2,3,23):
   null=np.array([1.]);cnt=n=maximum=0;observed=Counter();expected=Counter()
   for (p,*_),group in data.items():
    pairs=[(int(str(v)in str(g)),int(x.startswith('ch') if mode=='any_ch'else x=='chey')) for v,x in group if mode.startswith('any')or (x.startswith('ch')and (mode=='ch'or mode=='chy'and x.endswith('y')or mode=='ch4'and len(x)==4))]
    m=len(pairs);k=sum(y for t,y in pairs);r=sum(t for t,y in pairs)
    if not r:continue
    act=sum(t*y for t,y in pairs);n+=r;cnt+=act
    if not k:continue
    observed[pageq[p]]+=act;expected[pageq[p]]+=k*r/m
    maximum+=min(k,r)
    pmf=[comb(k,j)*comb(m-k,r-j)/comb(m,r)for j in range(min(r,k)+1)]
    null=np.convolve(null,pmf)
   assert abs(null.sum()-1)<1e-8
   attr=dict(id=id,part=q,family=scope,pool=mode,level=g)
   results.append(dict(**attr,n=n,hits=cnt,expected=round(float(null@np.arange(len(null))),4),p=round(float(sum(null[cnt:])),9),max=maximum))
   for z in sorted(expected):byq.append(dict(**attr,quire=z,hits=observed[z],expected=round(expected[z],4)))
 return results,byq

def controls(ids):
 results=[]
 for id in ids:
  rows=list(tei(id))
  c=Counter(w for p,l,s in rows for w in s if w)
  pool={w for w in c if w.isalpha()and not re.fullmatch(r'[ixvjcldm]+',w)}
  d=Counter()
  for w,v in NUM.items():d[v]+=c[w]
  alternative={}
  for v in sorted([2,3],key=lambda v:-d[v]):
   w=min(pool,key=lambda w:(abs(c[w]-d[v]),w));pool.remove(w);alternative[w]=v
  ranking,hits,t=peak(rows,alternative)
  results.append(dict(id=id,pair=','.join(alternative),n=','.join(str(c[x])for x in alternative),top=' '.join(tag(r)for r in ranking[:3]),strong=' '.join(tag(r)for r in ranking if strong(r))))
 write(D/'correction.tsv',results)
def link():
 results=[];loci=[]
 for id in [*PILOT,'k1','so1','wo11','ka3','n1','ZL','IT']:
  voy=id in ['ZL','IT']
  for level in (['da','other_same','different'] if voy else ['Roman','Roman+words']):
   words=set(['dy']if voy else (['oder','ader'] if id!=CAM else ['or']))
   key=NUM.copy()
   if level=='Roman+words':
    key.update(dict(zcwei=2,zwenn=2,fier=4,zwei=2,drei=3,vier=4,iiij=4,zwo=2,zwen=2,drey=3))
   def fn(t):
    if not voy:return ('',key.get(t,0))
    m=re.fullmatch('(.*)a(i{0,3})n',t)
    return (m[1],1+len(m[2]))if m else(None,0)
   g=Counter()
   for p,s in segments(ms(id) if voy else tei(id)):
    for i,((a,l,j),(b,_,_),(c,_,_)) in enumerate(zip(s,s[1:],s[2:])):
     f,x=fn(a);h,z=fn(c)
     if not x or not z or fn(b)[1]:continue
     if voy and level!=('da'if f==h=='d'else 'other_same'if f==h else 'different'):continue
     g['total']+=1;g['all23']+=int((x,z)==(2,3))
     if b not in words:continue
     g['yes']+=1
     g['23']+=int((x,z)==(2,3));g['up']+=int(z>x);g['same']+=int(x==z)
     loci.append(dict(book=id,level=level,p=p,l=l,i=j,x=x,z=z,phrase=' '.join([a,b,c])))
   results.append(dict(book=id,level=level,total=g['total'],link=g['yes'],total23=g['all23'],link23=g['23'],up=g['up'],same=g['same'],down=g['yes']-g['up']-g['same']))
 write(D/'link.tsv',results);write(D/'link-loci.tsv',loci)
if __name__=='__main__':
 results=[];byq=[]
 for id in ['ZL','IT']:
  for q in ['noM','M']:
   for sc in ['da','other']:
    r,t=check(id,q,sc);results+=r;byq+=t
 write(D/'suffix.tsv',results);write(D/'byquire.tsv',byq)
 controls([*PILOT,'k1','so1','wo11','ka3','n1'])
 link()
