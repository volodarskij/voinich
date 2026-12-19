from cross import *
from extract import readrows
from histwrap.run import events
import random

def test(data,book):
 vocab,mat=train(data)
 groups=defaultdict(list)
 extra=book=='DE'
 rr=random.Random(35080)
 suffix=[x[-1] for q,p,n,r,x,y,z in data if r=='in']
 for q,p,n,r,x,y,z in data:
  if r!='wrap':continue
  if extra:
   x+=rr.choice(suffix)
   groups['raw',q,p].append((vocab[x[-1]],vocab[y[0]]))
   groups['dropLeft',q,p].append((vocab[x[-2]],vocab[y[0]]))
   continue
  groups['learn',q,p].append((vocab[x[-1]],vocab[y[0]]))
  if len(x)>=2 and len(y)>=2:
   for label,i,j in [('raw',-1,0),('dropLeft',-2,0),('dropRight',-1,1),('dropBoth',-2,1)]:
    groups[label,q,p].append((vocab[x[i]],vocab[y[j]]))
  if x[-1]=='m':
   for k,a in [('m',x[-1]),('mAsN','n')]:
    groups[k,q,p].append((vocab[a],vocab[y[0]]))
 out=[];res={}
 for option in sorted(set(k for k,q,p in groups)):
  rng=np.random.default_rng(35807)
  rep=1999
  obs=0.;quantity=0;ws=defaultdict(lambda:np.zeros(2));null=np.zeros(rep)
  cts=defaultdict(list)
  for (label,q,p),pairs in groups.items():
   if label!=option:continue
   n=len(pairs)
   a,b=np.array(pairs).T
   if option=='learn':cts[q].append((a,b))
   elif n>1:
    z=mat[q][np.ix_(a,b)]
    base=z.sum()/n
    score=np.trace(z)-base
    obs+=score;ws[q]+=[n,score];quantity+=n
    if not extra:
     rand=rng.permuted(np.broadcast_to(np.arange(n),(rep,n)),axis=1)
     null+=z[np.arange(n),rand].sum(axis=1)-base
  if option=='learn':
   # Sufficient statistics: counts for each quire and each permutation, including original row 0.
   d=len(vocab)
   by=[];expected=[]
   for q,v in cts.items():
    u=np.zeros((rep+1,d*d),dtype=np.int32);e=np.zeros(d*d);cnt=0
    for a,b in v:
     n=len(a)
     if n==1:continue
     rp=rng.permuted(np.broadcast_to(b,(rep+1,n)),axis=1)
     rp[0]=b
     ix=a*d+rp
     np.add.at(u,(np.arange(rep+1)[:,None],ix),1)
     e+=np.bincount((a*d+b[:,None]).ravel(),minlength=d*d)/n
     cnt+=n
    by.append(u);expected.append(e);ws[q][0]=cnt
   full=np.sum(by,axis=0,dtype=np.int32);outcome=np.zeros(rep+1)
   for q,u,e in zip(cts,by,expected):
    t=(full-u).reshape(rep+1,d,d)
    prior=(t[0].sum(axis=0)+.5)/(t[0].sum()+.5*d)
    w=np.log2((t+10*prior)/(t.sum(axis=2,keepdims=True)+10)/prior).reshape(rep+1,d*d)
    delta=np.sum((u-e)*w,axis=1)
    ws[q][1]=delta[0];outcome+=delta
   quantity=int(sum(a[0]for a in ws.values()));obs=outcome[0];null=outcome[1:]
  res[option]=ws
  def boot(ws):
   a=np.array(list(ws.values()))
   r=np.random.default_rng(145).integers(len(ws),size=(9999,len(ws)))
   return [round(x,6)for x in np.quantile(a[r,1].sum(axis=1)/a[r,0].sum(axis=1),[.025,.975])]
  pv=round((1+(null>=obs-1.e-9).sum())/(rep+1),6) if not extra else '-'
  baseline='raw' if option.startswith('drop') else 'm' if option=='mAsN' else None
  lo,hi=boot(ws)
  out.append(dict(book=book,setting=option,n=quantity,bits=round(obs/quantity,6),lo=lo,hi=hi,p=pv,base=baseline or '',delta='',difflo='',diffhi=''))
 for v in out:
  if v['base']:
   s=res[v['setting']];b=res[v['base']]
   w={q:np.array([n,t-b[q][1]]) for q,(n,t) in s.items()}
   v['delta']=round(sum(t for n,t in w.values())/v['n'],6)
   v['difflo'],v['diffhi']=boot(w)
 return out
if __name__=='__main__':
 results=test(list(stream('ZL')),'ZL')+test(list(stream('IT')),'IT')
 records=[(list(rows),{}) for key,rows in groupby(readrows(),key=lambda x:x[0])]
 results+=test(list(events(records,0)),'DE')
 write(W/'inner.tsv',results)
