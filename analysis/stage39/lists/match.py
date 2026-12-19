from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'history'))
from corpus import *
import numpy as np
out=B/'lists'
rng=np.random.default_rng(3904632)
N=4999
def trial(id,q,rows,left='dain',right='qokaiin',vary=True):
 cfg=dict(id=id,subset=q,a=left,b=right)
 # Keep page, prefix and context, permit qokaiin to exchange with any -aiin on its page.
 groups=defaultdict(list);counter=0;ss=[];omitted=[]
 for p,l,s in rows:
  if any((x,y)==('dy','daiin') for x,y in zip(s,s[1:])):
   omitted.append((p,l));continue
  ss.append((p,l,s))
 parts=[]
 for p,r in segments(ss):
  t=[]
  for w,l,i in r:
   j=-1
   if vary and w.endswith('aiin'):
    j=counter;counter+=1;groups[p].append((j,w==right))
   t.append((w,l,i,j))
  parts.append((p,t))
 v=np.zeros((counter,N+1 if vary else 1),bool)
 for g in groups.values():
  a,b=map(np.array,zip(*g));v[a,0]=b
  v[a,1:]=rng.permuted(np.broadcast_to(b,(N,len(b))),axis=1).T
 result=[];examples=[]
 for length in (3,4):
  data=defaultdict(lambda:[[],[]])
  for p,t in parts:
   for j,(w,l,i,h) in enumerate(t):
    if w not in [left,right] and h<0:continue
    for z in range(max(0,j-length+1),min(j+1,len(t)-length+1)):
     a=t[z:z+length];pat=tuple(x if k!=j else '*'for k,(x,*_)in enumerate(a,z))
     if left in pat:continue
     if not vary and right in pat:continue
     # Match the actual remaining context in each paired randomization.
     other=[k for n,(_,_,_,k)in enumerate(a,z)if k>=0 and n!=j]
     fixed=tuple(('∼' if x.endswith('aiin')and vary else x)for x in pat)
     data[fixed][int(w!=left)].append((p,l,i,h,pat,other,w))
  # Positions in a context containing another -aiin require its identity too.
  # Within-page shuffle of qokaiin is implemented by a permutation of all -aiin
  # identities. Rows with additional -aiin are rechecked in each such permutation.
  both={k:g for k,g in data.items()if min(map(len,g))}
  ids=sorted({k for pair in both.values()for g in pair for (_,_,_,_,_,oth,_)in g for k in oth})
  codes={}
  if ids:
   # Conditional on selected right slots, distribute the remaining words by uniform ranks.
   for p,g in groups.items():
    indices=[k for k,b in g]
    if not set(indices)&set(ids):continue
    wordmap={k:w for pg,t in parts if pg==p for w,_,_,k in t if k>=0}
    pool=[wordmap[k]for k,b in g if not b]
    shuffle=rng.permuted(np.broadcast_to(np.array(pool,dtype=object),(N,len(pool))),axis=1)
    order=np.cumsum(~v[indices,1:],axis=0)-1
    for j,k in enumerate(indices):
     if k in ids:
      codes[k]=[wordmap[k]]+[(right if v[k,r+1]else shuffle[r,order[j,r]])for r in range(N)]
  counts=np.zeros(v.shape[1],int);cross=np.zeros_like(counts)
  for fixed,pair in both.items():
   if '∼'not in fixed:
    pg=set(row[0]for row in pair[0])
    box=np.zeros_like(counts,bool);sep=box.copy()
    for p,l,i,h,pat,oth,w in pair[1]:
     b=v[h]if h>=0 else True
     box|=b
     if pg!={p}:sep|=b
    counts+=box;cross+=sep
    ran=[0]if box[0]else[]
   else:ran=range(len(counts))
   for r in ran:
    cases=defaultdict(lambda:[[],[]])
    for si,group in enumerate(pair):
     for p,l,i,h,pat,oth,w in group:
      if h>=0 and not v[h,r]:continue
      if any(v[k,r]for k in oth):continue
      vals=iter(codes[k][r]for k in oth)
      new=tuple(next(vals) if x=='∼'else x for x in fixed)
      cases[new][si].append((p,l,i,w))
    for new,(a,b) in cases.items():
     if not a or not b:continue
     if '∼'in fixed:
      counts[r]+=1;cross[r]+=int(len(set(t[0]for t in a+b))>1)
     if r==0:
      for p,l,i,w in a+b:examples.append(dict(**cfg,n=length,pattern=' '.join(new),p=p,l=l,i=i,w=w))
  for kind,stat in [('distinct',counts),('across',cross)]:
   result.append(dict(**cfg,n=length,metric=kind,omit=len(omitted),loci_a=sum(w==left for p,t in parts for w,*_ in t),loci_b=sum(w==right for p,t in parts for w,*_ in t),observed=int(stat[0]),expected=round(float(stat[1:].mean()),4) if vary else '',p=float(np.mean(stat>=stat[0])) if vary else ''))
 return result,examples
if __name__=='__main__':
 res=[];ex=[]
 for id in ['ZL','IT']:
  for q in ['M','outside']:
   r,x=trial(id,q,ms(id,**({'only':'M'}if q=='M'else{'exclude':'M'})))
   res+=r;ex+=x
 for key in ['zcwei','zwenn']:
  r,x=trial('K1+So1','known',[(id+'_'+p,l,s)for id in ['k1','so1']for p,l,s in tei(id)],key,'ij',False)
  res+=r;ex+=x
 write(out/'match.tsv',res);write(out/'found.tsv',ex)
