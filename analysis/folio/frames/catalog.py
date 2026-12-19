from pathlib import Path
import numpy as np,sys,itertools,re
from collections import Counter,defaultdict
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parents[1]/'stage39'))
from source import read,write,load,FILES
def windows(book,limit=5):
 for r in read(book):
  if r.kind!='P0':continue
  for i,l in enumerate(r.words):
   if not l:continue
   for j in range(i+1,min(len(r.words),i+limit+2)):
    if not r.words[j] or r.cuts[j-1]!='.':break
    if j>i+1:yield (l,r.words[j],' '.join(r.words[i+1:j]),r.q,r.ill,r.name+'.w'+str(i+1)+'-'+str(j+1))
def change(a,b):
 x,y=a.split(),b.split()
 if len(x)!=len(y):
  if len(x)>len(y):x,y=y,x
  if len(y)==len(x)+1 and any(x==y[:i]+y[i+1:] for i in range(len(y))):return 'insert_word'
  return 'length'
 if len(x)>1:
  return 'single_slot' if sum(u!=v for u,v in zip(x,y))==1 else 'several_slots'
 if a=='q'+b or b=='q'+a:return 'q'
 for f in ['ckh|cth','cph|cfh','ch|sh','k|t','p|f','ai*n','e+']:
  if re.sub(f,'_',a)==re.sub(f,'_',b):return f
 if len(a)==len(b) and sum(u!=v for u,v in zip(a,b))==1:return 'substitute'
 if len(a)>len(b):a,b=b,a
 if any(a==b[:i]+b[i+1:] for i in range(len(b))):return 'insert_sign'
 return 'other'
def run(book):
 G=defaultdict(list);counts=Counter()
 for l,r,x,q,s,i in windows(book):
  G[l,r].append((x,q,s,i));counts[len(x.split())]+=1
 print(book,counts)
 out=[];types=Counter();examples=[];same=Counter()
 for (l,r),v in G.items():
  if len(set(q for x,q,s,i in v))<2 or len(set(x for x,q,s,i in v))<2:continue
  d=Counter()
  for (x,q,s,i),(y,t,u,j) in itertools.combinations(v,2):
   if q==t or x==y:continue
   c=change(x,y);d[c]+=1;types[c]+=1
   examples.append(dict(left=l,right=r,a=x,b=y,loc_a=i,loc_b=j,kind=c))
  for k in range(1,6):
   z=[a for a in v if len(a[0].split())==k]
   if len(set(a[0] for a in z))>1 and len(set(a[1] for a in z))>1:same[k]+=1
  out.append(dict(left=l,right=r,n=len(v),distinct=len(set(a[0] for a in v)),quires=''.join(sorted(set(a[1] for a in v))),sections=''.join(sorted(set(a[2] for a in v))),types=' '.join(d),variants=' | '.join(x+' @'+i for x,q,s,i in v)))
 write(D/(book+'-catalog.tsv'),sorted(out,key=lambda a:-len(a['quires'])))
 write(D/(book+'-changes.tsv'),examples)
 print(len(G),len(out),same,types)
if __name__=='__main__':
 for b in FILES:run(b)
