from layout import *
from math import comb
from fractions import Fraction
from itertools import combinations
E=B/'event'
def local(n,a,m):
 return [comb(m,k)*comb(n-m,a-k) if 0<=a-k<=n-m else 0 for k in range(min(m,a)+1)]
def exact(gs):
 pdf=[1];k=0
 for n,a,m,x in gs:
  k+=x
  pdf=np.convolve(np.array(pdf,dtype=object),np.array(local(n,a,m),dtype=object)).tolist()
 total=sum(pdf)
 assert total==math.prod(comb(n,a)for n,a,m,x in gs)
 assert k<len(pdf)
 mean=sum(i*p for i,p in enumerate(pdf))/total
 tail=sum(pdf[k:])/total
 return k,mean,tail,pdf
def sensitivity(pdf):
 crit=next((k for k in range(len(pdf))if sum(pdf[k:])/sum(pdf)<.025),len(pdf))
 def prob(z):
  a=[v*z**i for i,v in enumerate(pdf)]
  return sum(a[crit:])/sum(a)
 return crit,prob(2),prob(4),prob(10)
def sync(data,mode='main',band=8):
 events=load(B/'form/scenes.tsv')
 gl=defaultdict(list)
 for r in events:
  if r['side'] in ('L','R') and int(r['count'])>0:gl[r['page'],r['side']].append(r)
 zones=defaultdict(set);info=[]
 for (p,s),gs in gl.items():
  gs.sort(key=lambda t:int(t['focus']))
  rows=data[p]
  for i,t in enumerate(gs):
   if i==0 or (mode in ('L','R') and mode!=s):continue
   center=int(t['focus']) if mode!='between' else (int(t['top'])+int(gs[i-1]['bottom']))/2
   j,d=locate(rows,center,s)
   if j is None:continue
   a,b={'before':(-2,1),'one':(0,1),'five':(0,5),'between':(-1,2)}.get(mode,(0,3))
   ids={z for z in range(j+a,j+b)if 0<z<len(rows) and d<=2}
   zones[p].update(ids)
   label=lambda idx:' '.join(rows[z].key for z in sorted(idx))
   info.append(dict(page=p,bi=rightside(p),phase='pilot' if p in pilot else 'test',id=t['id'],side=s,
       focus=center,line=rows[j].key,height=round(rows[j].coord(s),2),distance=round(d,3),
       group=label(ids),match=label([z for z in ids if rows[z].r.start]),first=rows[j].r.words[0]))
 gs=defaultdict(list)
 for p,idx in zones.items():
  rows=data[p]
  blocks=defaultdict(list)
  for j,u in enumerate(rows):
   if j<1:continue
   start=int(u.r.start)
   if mode=='pf': start=int(u.r.words[0].startswith(('p','f')))
   if mode=='initial':start=int(u.r.words[0].startswith(('p','f','k','t')))
   cond=0
   if mode=='geo':cond=int(u.xl>median(v.xl for v in rows))
   if mode=='fit':cond=int(rows[j-1].xr<median(v.xr for v in rows)-50)
   blocks[(j-1)//band,cond].append((start,int(j in idx)))
  for k,v in blocks.items():
   if not sum(b for _,b in v):continue
   gs[p].append((len(v),sum(x for x,y in v),sum(y for x,y in v),sum(x*y for x,y in v)))
 return info,gs
def verify():
 for n in range(1,10):
  for m in range(0,n+1):
   for a in range(0,n+1):
    variants=Counter(sum(j<m for j in c)for c in combinations(range(n),a))
    assert local(n,a,m)==[variants[k]for k in range(min(m,a)+1)]
def score():
 verify();table=[];bt=[];raw=[]
 for mode,band in [('main',8),('L',8),('R',8),('before',8),('one',8),('five',8),('between',8),('geo',8),('fit',8),('pf',8),('initial',8),('main',4),('main',16),('main',100)]:
  for book in FILES:
   info,gs=sync(panels(book),mode,band)
   if mode=='main'and band==8:
    if book=='ZL':write(E/'map.tsv',info)
    for p,v in gs.items():
     for n,a,m,x in v:
      raw.append(dict(book=book,p=p,n=n,starts=a,window=m,overlap=x))
   for split in ['pilot','test','outer','M1','M2','M3','M4','M5']:
    source=[p for p in gs if (p in pilot if split=='pilot' else (p not in pilot and (split=='test' or (rightside(p) in ('M1','M3','M4') if split=='outer' else rightside(p)==split))))]
    g=[x for p in source for x in gs[p]]
    if not g:continue
    k,mean,pv,pdf=exact(g)
    limit,p2,p4,p10=sensitivity(pdf)
    table.append(dict(book=book,mode=mode,band=band,split=split,panels=len(source),transitions=sum(d['page'] in source and bool(d['group']) for d in info),slots=sum(m for n,a,m,x in g),obs=k,exp=round(mean,4),p=round(pv,6),need=limit,pow2=round(p2,4),pow4=round(p4,4),pow10=round(p10,4)))
    if mode=='main' and band==8 and split=='test':
     for i,v in enumerate(pdf):bt.append(dict(book=book,k=i,cases=v,all=sum(pdf),tail=sum(pdf[i:])/sum(pdf)))
 write(E/'jitter.tsv',table);write(E/'blocks.tsv',raw);write(E/'pdf.tsv',bt)
if __name__=='__main__':score()
