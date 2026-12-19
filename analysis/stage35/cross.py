from pairs import *
import numpy as np
W=B/'cross';W.mkdir(exist_ok=True)
def stream(book):
 rows=[x for x in read(book) if x.kind in ('P0','P1')]
 idx={(r.p,r.line):r for r in rows}
 for x in rows:
  for i,w in enumerate(x.words):
   if not w:continue
   if i<len(x.cuts):
    role={'.':'in','<->':'gap',',':'comma'}.get(x.cuts[i])
    if not role: continue
    y=x;j=i+1
   else:
    y=idx.get((x.p,x.line+1))
    if not y:continue
    if y.start or x.end:role='reset'
    else:role='wrap'
    j=0
   if not y.words[j]:continue
   z=y.words[j+1] if j<len(y.cuts) and y.cuts[j]=='.' else ''
   yield x.q,x.p,x.name+'.w'+str(i+1),role,w,y.words[j],z
def train(data):
 abc=sorted(set(''.join(v for _,_,_,_,x,y,z in data for v in (x[-1],y[0],z[:1]))))
 vocab={k:i for i,k in enumerate(abc)}
 stats=defaultdict(lambda:np.zeros((len(abc),len(abc))))
 for q,p,name,r,x,y,z in data:
  if r=='in':
   for k in (q,None):stats[k][vocab[x[-1]],vocab[y[0]]]+=1
 tables={}
 for q in stats:
  t=stats[None]-stats[q]
  # Relative to the prior. Smoothing at the margin also handles rare letters absent from the other quires.
  prior=(t.sum(axis=0)+.5)/(t.sum()+.5*len(abc))
  tables[q]=np.log2((t+10*prior)/(t.sum(axis=1,keepdims=True)+10)/prior)
 return vocab,tables
def process(book):
 rng=np.random.default_rng(4334)
 data=list(stream(book))
 vv,models=train(data)
 summary=[];pages=[];detail=[]
 for role in ['in','gap','wrap','reset','comma']:
  for shift in range(2):
   by=defaultdict(list)
   for q,p,name,r,x,y,z in data:
    if role!=r or (shift and not z):continue
    right=z if shift else y
    by[q,p].append((vv[x[-1]],vv[right[0]],int(bool(re.search('ai?r$',x))),int(right[0]=='a'),int(bool(re.search('a(m|r|ir|in|iin|l)$',x)))))
    if not shift:detail.append(dict(site=name,role=role,x=x,y=y,z=z,score=round(models[q][vv[x[-1]],vv[y[0]]],6)))
   G=1999 if role=='in' else 4999
   null=np.zeros(G); obs=0;total=0
   stats=defaultdict(lambda:np.zeros(2));ar=0;na=0;other=0;no=0
   groups=[]
   for (q,p),rows in by.items():
    n=len(rows)
    if n<2:continue
    i,j,a,b,c=np.array(rows).T
    mat=models[q][np.ix_(i,j)]
    actual=np.trace(mat)
    base=mat.sum()/n
    vals=mat[np.arange(n),rng.permuted(np.broadcast_to(np.arange(n),(G,n)),axis=1)].sum(axis=1)
    null+=vals-base
    total+=n;obs+=actual-base;stats[q]+=[n,actual-base]
    ar+=sum(a*b);na+=sum(a)
    other+=sum((c-a)*b);no+=sum(c-a)
    groups.append((mat,base))
    pages.append(dict(book=book,role=role,shift=shift,q=q,p=p,n=n,actual=round(actual,6),expected=round(base,6),gain=round((actual-base)/n,6)))
   if not groups:continue
   pval=(1+np.sum(null>=obs-1.e-9))/(1+G)
   k=len(stats);tmp=np.array(list(stats.values()))[rng.integers(k,size=(9999,k))].sum(axis=1)
   lo,hi=np.quantile(tmp[:,1]/tmp[:,0],[.025,.975])
   power=''
   if role in ('gap','wrap') and not shift:
    # Paired swaps weighted by the trained odds, conditional on both margins.
    # Start uniformly and use 30 sweeps of Metropolis moves over random disjoint pairs.
    sim=np.zeros(500)
    for mat,base in groups:
     n=len(mat);order=rng.permuted(np.broadcast_to(np.arange(n),(len(sim),n)),axis=1)
     for _ in range(30):
      u=rng.permuted(np.broadcast_to(np.arange(n),(len(sim),n)),axis=1)[:,:2*(n//2)]
      a,b=u[:,0::2],u[:,1::2]
      r=np.arange(len(sim))[:,None]
      x=order[r,a];y=order[r,b]
      delta=mat[a,y]+mat[b,x]-mat[a,x]-mat[b,y]
      ok=np.log2(rng.random(delta.shape))<delta
      order[r,a]=np.where(ok,y,x);order[r,b]=np.where(ok,x,y)
     sim+=mat[np.arange(n),order].sum(axis=1)-base
    power=float(np.mean(sim>np.quantile(null,.975)))
   summary.append(dict(book=book,role=role,shift=shift,n=total,pages=len(groups),q=k,bits=round(obs/total,6),lo=round(lo,6),hi=round(hi,6),p=round(pval,6),power=power,ar=ar,nar=na,alt=other,nalt=no))
 write(W/(book+'-cases.tsv'),detail);write(W/(book+'-pages.tsv'),pages)
 return summary
if __name__=='__main__':write(W/'stats.tsv',process('ZL')+process('IT'))
