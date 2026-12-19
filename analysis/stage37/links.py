from source import *
from itertools import combinations
import numpy as np,random
D=B/'link'
def texts(book,join):
 pages=defaultdict(list)
 for r in read(book,join):
  if r.kind!='P0':continue
  if not pages[r.p] or r.start:pages[r.p].append([])
  pages[r.p][-1]+=[(w,r.name+'.w'+str(i))for i,w in enumerate(r.words,1)]
 return pages
def flatten(ls):return [w for row in ls for w,a in row if w]
def features(pages):
 df=Counter(k for rows in pages.values()for k in set(flatten(rows)))
 n=len(pages)
 def weight(k):return 1+math.log((n+1)/(df[k]+1))
 def vectors(rows):
  a=flatten(rows)
  x=Counter(a);z=Counter()
  for w in a:
   v='^'+w+'$';z.update(v[i:i+3]for i in range(len(v)-2))
  for k in x:x[k]*=weight(k)
  def norm(t):
   d=math.sqrt(sum(v*v for v in t.values()))or 1
   return {k:v/d for k,v in t.items()}
  return norm(x),norm(z)
 return vectors
def index(rows):
 a={}
 for ls in rows:
  for i,(w,at) in enumerate(ls):
   if len(w)<3:continue
   for j in range(i+1,min(i+8,len(ls))):
    v,bt=ls[j]
    if v==w or len(v)<3:continue
    k=w,v
    if k not in a or a[k][0]>j-i:a[k]=(j-i,at,bt)
 return a
def cos(x,y):return sum(u*y.get(k,0)for k,u in x.items())
def evaluate(src,tar,freq):
 a,x,y=src;b,m,n=tar
 best=same=0;direct=opposite=0;detail=['']*6
 for w,v in sorted(a):
  d,u,t=a[w,v]
  for order,key in enumerate(((w,v),(v,w))):
   if key not in b:continue
   e,s,q=b[key]
   point=(1/freq[w]+1/freq[v])/(d+e)
   if order==0:same=max(same,point);direct+=1
   else:opposite+=1
   if point>best:
    best=point;detail=[w,v,u,t,*( (s,q)if order==0 else(q,s))]
 return [best,cos(x,m),cos(y,n),same,len(x),direct+opposite],detail
def ranks(z):
 return ((z[:,:,None,:]>z[:,None,:,:]+1e-10)+.5*(np.abs(z[:,:,None,:]-z[:,None,:,:])<1e-10)).sum(axis=2)
def contrast(z):
 n=z.shape[1];return (ranks(z)-.5)/(n-1)
def sg(g,metrics,plist,mode,seed=3741,nperm=19999):
 rng=np.random.default_rng(seed)
 keys=sorted(set(t['pharma']for t in g))
 res={};measures=['rare','word','tri','direct','size','pairs']
 for q in ['O','S']:
  ps=[p for p in keys if fol(p)['quire']==q]
  if len(ps)<2:continue
  vals=[]
  for p in ps:
   targets=[t for t in g if t['pharma']==p]
   mat=np.array([[metrics[u,t['herbal']][0]for u in ps] for t in targets])
   vals.append(contrast(mat).mean(axis=0))
  n=len(ps);scores=np.array(vals);perm=rng.permuted(np.broadcast_to(np.arange(n),(nperm,n)),axis=1)
  perm[0]=np.arange(n)
  res[q]=(n,scores[np.arange(n),perm].mean(axis=1))
 if not res:return []
 out=[]
 grand=sum(t*x for t,x in res.values())/sum(n for n,v in res.values())
 res['all']=sum(n for n,v in res.values()),grand
 for q,(n,v) in res.items():
  for j,name in enumerate(measures[:v.shape[1]]):
   out.append(dict(set=mode,q=q,pages=n,method=name,score=round(v[0,j],6),p=round(np.mean(v[:,j]>=v[0,j]-1e-10),6)))
 return out
def process(book='ZL',join=False):
 title=book if not join else 'join'
 pages=texts(book,join);g=load(B/'refs/image_pairs.tsv');extra=load(B/'refs/holdout_pairs.tsv')
 src=sorted({r['pharma']for r in g+extra});tar=sorted({r['herbal']for r in g+extra})
 freq=Counter(w for rows in pages.values()for w in flatten(rows))
 vec=features(pages)
 def ft(rows):return index(rows),*vec(rows)
 lists={p:ft(pages[p]) for p in src+tar}
 metrics={(p,h):evaluate(lists[p],lists[h],freq)for p in src for h in tar}
 individual=[];local=[];runs=[]
 for subset,group in [('primary',g),('minus102', [t for t in g if t['pharma']!='f102r2']),('strong',[t for t in g if t['visual']=='strong']),('extra',extra)]:
  for t in sg(group,metrics,src,subset):runs.append(dict(book=title,**t))
 for t in g+extra:
  p=t['pharma'];h=t['herbal']
  source=[u for u in src if fol(u)['quire']==fol(p)['quire']]
  row=int(t['row'])-1
  for scope,zz,ps,k in [('page',[metrics[u,h] for u in source],source,source.index(p)),('para',[evaluate(ft([a]),lists[h],freq)for a in pages[p]],list(range(1,1+len(pages[p]))),row)]:
   if len(ps)<2 or k>=len(ps):continue
   mat=np.array([v[0]for v in zz]);v=contrast(mat[None])[0,k]
   add=individual if scope=='page' else local
   for i in [0,1,2,3]:
    top=int(np.argmax(mat[:,i]))
    add.append(dict(book=title,frag=t['fragment'],group='main'if t in g else 'extra',pharma=p,row=row+1,q=fol(p)['quire'],herb=h,visual=t['visual'],method=['rare','word','tri','direct'][i],n=len(ps),score=round(v[i],6),raw=round(mat[k,i],7),best=ps[top],best_raw=round(mat[top,i],7),locus=' '.join(zz[k][1]),example=' '.join(zz[top][1])))
 return runs,individual,local
if __name__=='__main__':
 rr=[process(z,j)for z,j in [('ZL',False),('IT',False),('ZL',True)]]
 for name,v in zip(['results','pages','paragraphs'],zip(*rr)):write(D/(name+'.tsv'),sum(v,[]))
