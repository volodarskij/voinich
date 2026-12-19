from counts import *
import re
def runs(book,j=False):
 result=defaultdict(list);samples=[];dist=Counter()
 for r in read(book,j):
  for i,w in enumerate(r.words):
   for cls,pat in [('da',r'da(i*)n'),('end',r'.*a(i*)n'),('single',r'(i+)'),('any',r'(i+)')]:
    matches=list(re.finditer(pat,w))if cls=='any' else [re.fullmatch(pat,w)]
    for m in matches:
     if m is None:continue
     k=len(m[1]);dist['P' if r.kind.startswith('P')else 'other',cls,k]+=1
     if r.p not in ids or not r.kind.startswith('P'):continue
     result[r.p,cls].append(k)
     samples.append(dict(p=r.p,line=r.name,i=i+1,word=w,family=cls,length=k))
 return result,samples,dist
def values():
 g=load(U/'exact.tsv')
 for sel in ('exact','strong','binary'):
  vk={t['id']:int(t['count'])for t in g if sel=='exact'or t['weak']=='0'}
  y=labels('heads',2)if sel=='binary'else np.array([vk.get(r['id'],-1) for r in items])
  yield sel,y
 if (U/"judge/labels.tsv").exists():
  vk={t["id"]:int(t["count"])for t in load(U/"judge/labels.tsv")if t["count"]!="?"}
  yield "fresh",np.array([vk.get(r["id"],-1)for r in items])
def randomize(y,N,seed):
 rng=np.random.default_rng(seed);Y=np.tile(y,(N,1));by=defaultdict(list)
 for i,v in enumerate(y):
  if v>=0:by[sheets[i]].append(i)
 for a in by.values():Y[1:,a]=rng.permuted(Y[1:,a],axis=1)
 return Y
def analyze():
 out=[];scores=[];summary=[];places=[];spans=[]
 for tag,ed,j in [('ZL','ZL',False),('join','ZL',True),('IT','IT',False)]:
  r,t,d=runs(ed,j);places.extend(dict(book=tag,**s)for s in t)
  spans.extend(dict(book=tag,part=p,group=g,k=k,n=c)for (p,g,k),c in sorted(d.items()))
  for cat,y in values():
   clip=cat=='binary';N=20000
   Y=randomize(y,N,380721)
   for kind in ('da','end','any'):
    ii=np.array([i for i,p in enumerate(ids)if y[i]>=0 and r[p,kind]])
    src=[r[ids[i],kind]for i in ii]
    if cat in ('exact','fresh'):
     for i,v in zip(ii,src):out.append(dict(book=tag,sample=cat,kind=kind,id=items[i]['id'],page=ids[i],sheet=sheets[i],actual=y[i],lengths=' '.join(map(str,v)),first=v[0],last=v[-1],with_n=v[0]+1))
    sh=defaultdict(list)
    for k,i in enumerate(ii):sh[sheets[i]].append(k)
    for method in ('first','last','avg','max','oracle'):
     seq=[v if method in ('avg','oracle')else [dict(first=v[0],last=v[-1],max=max(v))[method]]for v in src]
     points=np.array(list(map(mean,seq)));pairs=0;ordr=[]
     for s,indices in sh.items():
      c=[vote((points[a]-points[b])*(y[ii[a]]-y[ii[b]]))for a,b in combinations(indices,2)if y[ii[a]]!=y[ii[b]]]
      if c:ordr.append(mean(c));pairs+=len(c)
     z=[]
     for plus in (0,1):
      table=np.zeros((len(ii),max(y)+1))
      for m,vs in enumerate(seq):
       for k in vs:
        l=min(2,k+plus)if clip else k+plus
        if l<=max(y):table[m,l]+=1/len(vs)if method=='avg'else 1
      z.append(np.minimum(table[np.arange(len(ii))[None,:],Y[:,ii]],1).sum(axis=1))
     z=np.array(z);null=z.mean(axis=1)
     diff=z-null[:,None];mx=diff.max(axis=0)
     for b in (0,1):
      summary.append(dict(book=tag,classes=cat,kind=kind,method=method,plus=b,total=int(sum(y>=0)),covered=len(ii),hit=round(z[b,0],4),mean_hit=round(null[b],4),gain=round(diff[b,0]/len(ii),6),p_raw=round(np.mean(z[b]>=z[b,0]-1.e-10),6),p_two=round(np.mean(mx>=diff[b,0]-1.e-10),6),sheets=len(ordr),pairs=pairs,order=round(mean(ordr),6)if method!='oracle'else ''))
 write(U/'locations.tsv',places);write(U/'range.tsv',spans);write(U/'points.tsv',out);write(U/'results.tsv',summary)
def power():
 y=next(values())[1];r=runs('ZL')[0]
 ii=np.array([i for i,p in enumerate(ids)if y[i]>=0 and r[p,'da']])
 x=np.array([r[ids[i],'da'][0]for i in ii]);rng=np.random.default_rng(3113824);out=[]
 for b in [0,1]:
  for prob in (0,.25,.5,.75,1):
   wins=0;total=[]
   for count in range(250):
    truth=randomize(y,2,int(rng.integers(10**8)))[1]
    Y=randomize(truth,1000,int(rng.integers(10**8)))[:,ii]
    mask=(rng.random(len(ii))<prob)&(Y[0]>=b)&(Y[0]-b<=3)
    v=np.where(mask,Y[0]-b,x)
    z=np.array([(Y==v+k).sum(axis=1)for k in (0,1)])
    diff=z-z.mean(axis=1,keepdims=True)
    p=np.mean(diff.max(axis=0)>=diff[b,0]-1.e-10)
    wins+=int(p<.01 and diff[b,0]/len(ii)>=.20)
    total.append(mask.sum())
   out.append(dict(extra=b,rate=prob,attempts=250,pages=len(ii),changed_target=round(mean(map(int,total)),4),passes=wins))
 write(U/'power.tsv',out)
if __name__=='__main__':analyze();power()
