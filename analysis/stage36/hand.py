from layout import *
from itertools import product
H=B/'gesture'
def sc(w):
 return np.divide(w,np.linalg.norm(w,axis=-1,keepdims=True),out=np.zeros_like(w,dtype=float),where=np.linalg.norm(w,axis=-1,keepdims=True)>0)
def records(book,join,rowsfile='figures.tsv',pilotmode=False,field='event'):
 positions=panels(book,join);g=defaultdict(list);info=[]
 for r in load(H/rowsfile):
  p=r['page']
  if not pilotmode and p in pilot:continue
  rows=positions[p]
  j,d=locate(rows,int(r['y']),r['side'])
  code=r[field]
  good=(j!=None and d<=4 and code in ('F','N'))
  if good:g[p,j].append(r)
  info.append(dict(p=p,id=r['id'],event=code,x=r['x'],y=r['y'],j=j,line=rows[j].key if j!=None else '',
     distance=round(d,2),use=int(good)))
 samples=[]
 for (p,j),rr in g.items():
  classes=set(r[field]for r in rr)
  if len(classes)>1:continue
  rows=positions[p]
  u=rows[j];ws=rows[j:j+3];at=''.join(sorted(set(r['side']for r in rr)))
  words=[w for v in ws for w in v.r.words if w]
  if not words:continue
  a=dict(page=p,bi=rightside(p),j=j,first=u.key,ids=' '.join(r['id']for r in rr),target=int('F'in classes),side=at,
     height=round(u.C/1400,4),left=round(u.xl/1050,4),width=round((u.xr-u.xl)/1050,4),
     size=len(''.join(words)),starts=sum(v.r.start for v in ws),initial=int(u.r.start),words=' '.join(words))
  samples.append(a)
 return samples,info
def design(samples,mode):
 if mode=='layout':
  x=np.array([[r[k]for k in ('height','left','width','size','starts','initial')]+[int(s in r['side'])for s in ('L','C','R')]for r in samples],dtype=float)
  return (x-x.mean(axis=0))/np.maximum(.00001,x.std(axis=0))
 def feat(w):
  if mode=='word':return [w]
  if mode=='short':return [w[:2]]
  if mode=='end':return [w[-2:]]
  if mode=='mid':return [w[1:-1]] if len(w)>2 else []
  y='^'+w+'$'
  return [y[i:i+3]for i in range(len(y)-2)]
 events=[Counter(f for w in r['words'].split()for f in feat(w))for r in samples]
 abc=sorted(set().union(*events))
 x=np.array([[e[t]for t in abc]for e in events],dtype=float)
 return x/np.maximum(1,x.sum(axis=1,keepdims=True))
def transfer(samples,mode,reps=4999):
 rng=np.random.default_rng(362221)
 uid=np.array([r['page'] for r in samples]);bi=np.array([r['bi'] for r in samples]);ix=np.array([r['j']for r in samples])
 y=np.array([r['target']for r in samples])
 x=design(samples,mode)
 perm=np.tile(y,(1+reps,1))
 for p in sorted(set(uid)):
  take=uid==p
  x[take]-=x[take].mean(axis=0)
  perm[1:,take]=rng.permuted(perm[1:,take],axis=1)
 scores=np.full_like(perm,np.nan,dtype=float)
 # Centering in each page makes mean difference of classes parallel to X'Y.
 # Dividing by the norm of the training difference leaves all within-page ranks unchanged.
 for b in sorted(set(bi)):
  a=bi!=b;k=bi==b
  sim=x[a]@sc(x[k]).T
  scores[:,k]=perm[:,a]@sim
 panelscore=[];detail=[]
 for p in sorted(set(uid)):
  a=np.flatnonzero(uid==p)
  i,j=np.where(np.abs(ix[a,None]-ix[None,a])>=3)
  if not len(i) or len(set(y[a]))<2:continue
  u,v=a[i],a[j];diff=scores[:,u]-scores[:,v]
  ok=(perm[:,u]==1)&(perm[:,v]==0)
  numerator=((diff>1.e-11)*ok+.5*ok*(np.abs(diff)<=1.e-11)).sum(axis=1)
  denom=ok.sum(axis=1)
  acc=np.divide(numerator,denom,out=np.full(len(numerator),.5),where=denom>0)
  panelscore.append(acc)
  detail.append(dict(page=p,bi=rightside(p),n=len(a),F=sum(y[a]),pairs=denom[0],wins=numerator[0],accuracy=round(acc[0],4)))
 aggregate=np.array(panelscore).mean(axis=0)
 res=dict(method=mode,n=len(samples),F=sum(y),panels=len(detail),bi=len(set(d['bi']for d in detail)),pairs=sum(d['pairs']for d in detail),
         acc=round(aggregate[0],6),null=round(aggregate[1:].mean(),5),p=round(np.mean(aggregate>=aggregate[0]-1.e-11),6))
 return res,detail
def main():
 table=[];ps=[];outer=[]
 for book,join in [('ZL',False),('IT',False),('ZL',True)]:
  v,info=records(book,join)
  if book=='ZL' and not join:write(H/'map.tsv',info);write(H/'windows.tsv',v)
  for m in ['word','layout','tri','short','end','mid']:
   res,detail=transfer(v,m)
   a,_=transfer([t for t in v if t['bi'] not in ('M2','M5')],m)
   outer.append(dict(book=book,join=int(join),**a))
   table.append(dict(book=book,join=int(join),**res));ps.extend([dict(book=book,join=int(join),method=m,**d)for d in detail])
 write(H/'outer.tsv',outer)
 write(H/'test.tsv',table);write(H/'details.tsv',ps)
if __name__=='__main__':main()
