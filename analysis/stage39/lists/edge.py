from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'history'))
from corpus import *
import numpy as np
from math import comb
out=B/'lists'
def prob(tabs):
 null=np.array([1.]);cnt=n=u=nr=ur=0;info=0
 for g in tabs.values():
  m=len(g);k=sum(y for v,y in g);r=sum(v for v,y in g)
  n+=r;nr+=m-r
  obs=sum(t*y for t,y in g);cnt+=obs;ur+=k-obs
  if not r or not k:continue
  pmf=[comb(k,j)*comb(m-k,r-j)/comb(m,r)for j in range(min(r,k)+1)]
  if 0<k<m and 0<r<m:info+=1
  null=np.convolve(null,pmf)
 assert abs(null.sum()-1)<1e-7
 ex=float(null@np.arange(len(null)))
 return dict(n1=n,hit1=cnt,n2=nr,hit2=ur,informative=info,expected=round(ex,4),diff=round(cnt-ex,3),upper='%.7g'%sum(null[cnt:]),lower='%.7g'%sum(null[:cnt+1]))
def run(id,join,alltables):
 rows=[r for r in read(id,join)if r.kind.startswith('P')]
 omit={'f83r','f105r','f108r'}|{r.p for r in rows if any((x,y)==('dy','daiin')for x,y in zip(r.words,r.words[1:]))}
 for part in ['M','T','MT','rest','all']:
  data=[r for r in rows if r.p not in omit and (part=='all'or (r.q not in 'MT'if part=='rest'else r.q in part))]
  for a,b in [('dain','qokaiin'),('daiin','qokain'),('dain','qokain'),('daiin','qokaiin'),('d*','q*'),('dain','daiin'),('qokain','qokaiin')]:
   for cond in [0,1]:
    g=defaultdict(list)
    for r in data:
     for j,w in enumerate(r.words):
      t=w[0]+'*' if a=='d*'and w and w not in ('dain','qokaiin')else w
      if t not in (a,b):continue
      follow=(j+1<len(r.words)and r.cuts[j]in ['.',','] and r.words[j+1].startswith('ch'))
      g[r.p,cond and follow].append((int(t==a),int(j==0)))
    alltables.append(dict(id=id,join=int(join),part=part,a=a,b=b,cond=cond,**prob(g)))
def onset(id,join,results):
 rows=[r for r in read(id,join)if r.kind.startswith('P')]
 for part in ['T','M','rest','all']:
  for mode in ['all','da','other']:
   g=defaultdict(list)
   for r in rows:
    if not(part=='all'or (r.q not in 'MT' if part=='rest'else r.q==part)):continue
    for j,(w,x) in enumerate(zip(r.words,r.words[1:])):
     m=re.fullmatch('(.*)a(ii?)n',w)
     if not m or not x or r.cuts[j]not in ['.',',']:continue
     if mode!='all'and (m[1]=='d')!=(mode=='da'):continue
     g[r.p,m[1],j==0,j==len(r.words)-2].append((int(m[2]=='i'),int(x.startswith('ch'))))
   results.append(dict(id=id,join=int(join),part=part,mode=mode,**prob(g)))
if __name__=='__main__':
 a=[];b=[]
 for id in ['ZL','IT']:
  for join in [False,True]:
   run(id,join,a);onset(id,join,b)
 write(out/'edge.tsv',a);write(out/'onset.tsv',b)
