from pathlib import Path
import numpy as np,re,sys,math
from collections import Counter,defaultdict
D=Path(__file__).resolve().parent
sys.path[:0]=[str(D.parent/'boundaries'),str(D.parent/'blind')]
from scan import chunks,write,FILES
from assemble import assign
states='ynrlsodm'
def split(t,kind):
 if kind=='char':return t[:1],t[1:]
 m=re.match('ckh|cth|cph|cfh|ch|sh|qo|.',t)
 return m[0],t[m.end():]
def collect(book,kind):
 rows=[]
 for q,w in chunks(book):
  for i,t in enumerate(w[1:],1):
   h,b=split(t,kind);l=w[i-1][-1]
   a=split(w[i+1],kind)[0] if i+1<len(w) else '#'
   rows.append((q,l,h,b,a))
 return rows
def fit(tr,mode,alphabet):
 table=defaultdict(Counter)
 for q,l,h,b,a in tr:table[l][h,b]+=1
 idx={x:j for j,x in enumerate(alphabet)};n=len(idx);result={}
 if mode=='raw':return result
 total=sum(table.values(),Counter())
 for l in states:
  c=table[l];other=total-c
  def profile(d):
   p=defaultdict(Counter)
   for (h,b),v in d.items():p[b][idx[h]]=v
   return p
  x,y=profile(c),profile(other)
  if mode=='rank':
   f=np.array([sum(r[i] for r in x.values()) for i in range(n)])
   g=np.array([sum(r[i] for r in y.values()) for i in range(n)])
   score=np.sqrt(np.outer(f,g))
  else:
   score=np.zeros((n,n))
   for b in x.keys()&y.keys():
    for i,v in x[b].items():
     for j,u in y[b].items():score[i,j]+=math.sqrt(v*u)
  perm=assign(score+1e-6*np.eye(n))
  assert len(set(perm))==n
  for i,j in enumerate(perm):
   if i!=j:result[l,alphabet[i]]=alphabet[j]
 return result
def mi(count):
 l=Counter();h=Counter();N=count.total()
 for (i,j),n in count.items():l[i]+=n;h[j]+=n
 return sum(n/N*math.log2(n*N/l[i]/h[j]) for (i,j),n in count.items())
def evaluate(tr,te,key,K):
 c=Counter();tail=defaultdict(Counter);right=defaultdict(Counter);both=defaultdict(Counter)
 for q,l,h,b,a in tr:
  z=key.get((l,h),h);c[z]+=1;tail[b][z]+=1;right[a][z]+=1;both[b,a][z]+=1
 m=Counter();unique=set();seen=changed=0;loss=np.zeros(4)
 for q,l,h,b,a in te:
  z=key.get((l,h),h);changed+=z!=h;m[l,z]+=1;unique.add((z,b))
  seen+=tail[b][z]>0
  p=(c[z]+.5)/(len(tr)+.5*K)
  t=(tail[b][z]+5*p)/(tail[b].total()+5)
  r=(right[a][z]+20*p)/(right[a].total()+20)
  u=(both[b,a][z]+4*(.8*t+.2*r))/(both[b,a].total()+4)
  loss-=np.log2([p,t,r,u])
 return dict(n=len(te),changed=changed,mi=mi(m),types=len(unique),known=seen,**dict(zip(['head','tail','right','combined'],loss/len(te))))
def run(book):
 results=[];maps=[];trans=[];controls=[]
 for kind in ['char','unit']:
  data=collect(book,kind);alpha=sorted(set(h for q,l,h,b,a in data))
  F=Counter((l,h) for q,l,h,b,a in data);L=Counter(l for l,h in F.elements());H=Counter(h for l,h in F.elements())
  for (l,h),v in F.most_common():trans.append(dict(kind=kind,last=l,first=h,n=v,prob=v/L[l],expected=L[l]*H[h]/len(data),lift=v*len(data)/L[l]/H[h]))
  for g in sorted(set(r[0] for r in data)):
   tr=[r for r in data if r[0]!=g];te=[r for r in data if r[0]==g]
   for mode in ['raw','rank','tail']:
    key=fit(tr,mode,alpha)
    results.append(dict(kind=kind,fold=g,mode=mode,**evaluate(tr,te,key,len(alpha))))
    for (l,x),y in key.items():maps.append(dict(kind=kind,fold=g,mode=mode,last=l,source=x,target=y))
   if kind=='unit':
    for l,x,y in [('n','ch','sh'),('r','o','a'),('y','qo','o')]:
     swap={x:y,y:x}
     fake=[(q,i,swap.get(h,h) if i==l else h,b,a) for q,i,h,b,a in tr]
     k=fit(fake,'tail',alpha)
     controls.append(dict(fold=g,last=l,pair=x+'/'+y,recovered=int(k.get((l,y))==x and k.get((l,x))==y)))
 write(D/(book+'-transitions.tsv'),trans);write(D/(book+'-keys.tsv'),maps);write(D/(book+'-folds.tsv'),results);write(D/(book+'-controls.tsv'),controls)
 for kind in ['char','unit']:
  for mode in ['raw','rank','tail']:
   s=[r for r in results if r['kind']==kind and r['mode']==mode];N=sum(r['n'] for r in s)
   print(book,kind,mode,N,sum(r['changed'] for r in s),sum(r['known'] for r in s),*[round(sum(r[k]*r['n'] for r in s)/N,5) for k in ['mi','head','tail','right','combined']])
 print(Counter(r['pair'] for r in controls if r['recovered']))
 print(Counter((r['last'],r['source'],r['target']) for r in maps if r['kind']=='unit' and r['mode']=='tail').most_common(15))
if __name__=='__main__':
 for book in FILES:run(book)
