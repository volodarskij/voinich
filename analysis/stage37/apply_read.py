from grade import *
import numpy as np
from functools import lru_cache

@lru_cache(maxsize=600000)
def delta(u,v):return rd.score(u,v)
def run(name,ed,join,other):
 source=real(ed,join)
 meta={r.name:(r.q,r.lang)for r in read(ed,join)}
 def info(a):return meta[a[0].rsplit('.',1)[0]]
 def clean(ls,a):return [z for z in ls if not other or info(z)[0]!=info(a)[0]]
 out=[]
 for a,u,v in source:
  u,v=clean(u,a),clean(v,a)
  if not u or not v:continue
  q,lang=info(a);cand=u+v
  def calc(b):
   allv=np.array([delta(tuple(b[2]),tuple(t[2]))for t in cand])
   x,y=allv[:len(u)],allv[len(u):]
   d=x[:,None]-y[None,:]
   return np.array([np.maximum(x[:,None],y[None,:]).mean(),((d>1.e-10)+.5*(np.abs(d)<=1.e-10)).mean(),x.max(),y.max(),x.argmax(),y.argmax()])
  s,prob,lo,hi,i,j=calc(a)
  ctrl=[(b,calc(b)[0])for b,_,_ in source if info(b)[1]==lang and b[0]!=a[0]]
  base=[z for _,z in ctrl];close=[z for b,z in ctrl if a[1][-2:]==b[1][-2:]]
  diff=lambda ls:round(float(s-mean(ls)),7)if ls else ''
  desc=lambda x:x[0]+' '+x[1]+' '+' '.join(x[2])
  out.append(dict(book=name,exclude=int(other),q=q,lang=lang,loc=a[0],word=a[1],ctx=' '.join(a[2]),plain=len(u),extended=len(v),prob=float(prob),score=round(float(s),7),control=len(base),gain=diff(base),near=len(close),gain_near=diff(close),best0=desc(u[int(i)]),best1=desc(v[int(j)]),high0=round(float(lo),7),high1=round(float(hi),7)))
 stats=[]
 for k in ('gain','gain_near'):
  vals=[r for r in out if r[k]!='']
  stats.append(dict(book=name,exclude=int(other),comparison=k,n=len(vals),words=len({r['word']for r in vals}),quires=len({r['q']for r in vals}),trials=sum(r['plain']*r['extended']for r in vals),prob_plain=round(mean(r['prob']for r in vals),6),score=round(mean(r['score']for r in vals),6),diff=round(mean(r[k]for r in vals),6),positive=sum(r[k]>0 for r in vals)))
 return stats,out
if __name__=='__main__':
 assert not rd.trained().maps['K19'] and not rd.trained().tests['K19']['valid']
 rr=[run(name,ed,join,other)for name,ed,join in [('ZL','ZL',False),('IT','IT',False),('join','ZL',True)]for other in (False,True)]
 for dest,part in zip(('real','positions'),zip(*rr)):write(C/(dest+'.tsv'),sum(part,[]))
