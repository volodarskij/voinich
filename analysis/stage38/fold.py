from source import *
from itertools import permutations
import numpy as np,random
D=B/'fold'
def prep(ed):
 rows=defaultdict(list);info={};sheets=defaultdict(set);hits=[]
 for r in read(ed):
  if not r.kind.startswith('P') or r.q not in 'ABCDEFGMT':continue
  key=r.p[:-1];sheet=fol(r.p)['bifolio'];sheets[sheet].add(key)
  tag=(r.q,r.lang,'3'if r.p=='f115r'else r.hand)
  if key in info:assert info[key]==tag,(ed,key,info[key],tag)
  info[key]=tag;rows[key].append(r)
  w=''.join(w or '?'for w in r.words)
  for pattern in ('olchedyqol','olshedyqokedy'):
   if pattern in w:hits.append(dict(book=ed,pattern=pattern,q=r.q,locus=r.name,sheet=sheet,raw=r.raw))
 blocks=defaultdict(list)
 for sheet,t in sheets.items():
  if len(t)!=2:continue
  a,b=sorted(t,key=lambda p:int(p[1:]))
  if info[a]!=info[b]:print('mixed excluded',sheet);continue
  blocks[info[a]].append((sheet,a,b))
 return rows,{q:sorted(v)for q,v in blocks.items()if len(v)>1},hits
def sequences(r,spaces=False):
 s=''
 for j,w in enumerate(r.words):
  if not w or j and r.cuts[j-1]not in ('.',','):
   if s:yield s
   s=''
  s+=(' ' if spaces and s else '')+w
 if s:yield s
def tokens(r,k):
 if k==0:return {w for w in r.words if w}
 return {s[i:i+abs(k)]for s in sequences(r,k<0)for i in range(len(s)-abs(k)+1)}
def get(rows,k,side=''):
 return set().union(*(tokens(r,k)for r in rows if r.p.endswith(side)))
def cosine(x,y):return len(x&y)/math.sqrt(max(1,len(x)*len(y)))
def score(m):
 def win(v):
  d=v[:,:,None]-v[:,None,:]
  return ((d>1.e-10)+.5*(np.abs(d)<=1.e-10)).sum(axis=2)-.5
 return (win(m)+win(m.T).T)/(2*(len(m)-1))
def fixed(v,zone):
 return [(s,a,b)for s,a,b in v if (zone!='minus' or s not in ('C2','T3','M1','M2','M4'))and (zone!='no115'or b!='f115')]
def includes(q,zone):
 return q[0]!='M'if zone in ('main','no115','minus')else q[0]in zone
def test(groups,mats,zone,seed=37679,n=29999):
 rng=np.random.default_rng(seed);parts=[]
 for q,v in groups.items():
  vs=fixed(v,zone)
  if not includes(q,zone)or len(vs)<2:continue
  ii=[v.index(x)for x in vs]
  m=mats[q][np.ix_(ii,ii)];a=score(m)
  sz=len(vs);perm=rng.permuted(np.broadcast_to(np.arange(sz),(n,sz)),axis=1);perm[0]=np.arange(sz)
  parts.append((sz,a[np.arange(sz),perm].sum(axis=1)))
 size=sum(t for t,x in parts);y=sum(x for t,x in parts)/size
 return dict(n=size,score=round(float(y[0]),6),p=round(float(np.mean(y>=y[0]-1.e-10)),6))
def compute(ed):
 rows,blocks,hits=prep(ed);rr=[];detail=[];wins=[]
 for method,k,s1,s2 in [('main',10,'',''),('word',0,'',''),('small',3,'',''),('six',6,'',''),('long',13,'',''),('space',-10,'',''),('outer',10,'r','v'),('inner',10,'v','r'),('size',None,'',''),('adjacent','folio','','')]:
  vals={};ids={}
  for key,rs in rows.items():
   if k is None:vals[key]=sum(sum(map(len,r.words))for r in rs)
   elif k=='folio':vals[key]=int(key[1:])
   else:vals[key]=get(rs,k,s1),get(rs,k,s2)
  mats={}
  for q,v in blocks.items():
   def sim(x,y):
    if k is None:return -abs(math.log(vals[x]/vals[y]))
    if k=='folio':return -abs(vals[x]-vals[y])
    return cosine(vals[x][0],vals[y][1])
   z=np.array([[sim(a,b) for _,_,b in v]for _,a,_ in v]);mats[q]=z
   x=score(z)
   for i,(sh,a,b) in enumerate(v):
    win=v[int(np.argmax(z[i]))][2]
    wins.append(dict(book=ed,method=method,q=q[0],sheet=sh,first=a,second=b,choices=len(v),score=round(x[i,i],6),best=win,actual=round(z[i,i],7),top=round(max(z[i]),7)))
    if method!='main':continue
    for _,_,y in v:
     m=vals[a][0]&vals[y][1]
     for u in sorted(m):
      f=next(r for r in rows[a]if u in tokens(r,k));t=next(r for r in rows[y]if u in tokens(r,k))
      detail.append(dict(book=ed,sheet=sh,true=int(y==b),a=f.name,b=t.name,match=u,left=f.raw,right=t.raw))
  for zone in ['main','ABCDEFG','M','T','minus','no115']:
   rr.append(dict(book=ed,method=method,set=zone,**test(blocks,mats,zone)))
 return rr,detail,wins,hits
def power():
 rows,blocks,_=prep('ZL')
 marks={p:[tokens(r,10)for r in rs]for p,rs in rows.items()}
 rng=random.Random(370810);out=[]
 for n in [1,2]:
  for rep in range(100):
   mat={}
   for q,v in blocks.items():
    if q[0]=='M':continue
    lhs=[];rhs=[]
    for _,a,b in v:
     x=marks[a];y=marks[b].copy()
     for i,j in zip(rng.sample(range(len(x)),n),rng.sample(range(len(y)),n)):y[j]=x[i]
     lhs.append(set().union(*x));rhs.append(set().union(*y))
    mat[q]=np.array([[cosine(x,y)for y in rhs]for x in lhs])
   z=test(blocks,mat,'main',seed=37491+rep,n=1999)
   out.append(dict(lines=n,rep=rep,**z,success=int(z['score']>.6 and z['p']<.01)))
 write(D/'power.tsv',out)
if __name__=='__main__':
 results=[compute(ed)for ed in FILES]
 for name,b in zip(('summary','common','matches','motifs'),zip(*results)):write(D/(name+'.tsv'),sum(b,[]))
 power()
