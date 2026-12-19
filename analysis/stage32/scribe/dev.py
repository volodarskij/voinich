from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from iv import *
from collections import Counter
import math
TRAIN='ACEGOSHTJ'
TEST='BDFMQIN'
def prepare(k='ZL',join=False,qs=TRAIN):
 table=[r for r in read(k,join) if r.kind=='P0' and r.q in qs]
 return [(r,i,w,r.cuts[i-1]=='<->') for r in table for i,w in enumerate(r.words) if i>0 and w and r.cuts[i-1] in ('.','<->')]
def report(f,d,lim=15):
 a,b=[Counter(f(w) for r,i,w,x in d if j==x) for j in (1,0)]; n,m=map(lambda c:sum(c.values()),[a,b]); print(n,m)
 l=sorted([((a[k]-b[k]*n/m)/math.sqrt((a[k]+b[k]+.1)*n/m),k,a[k],round(b[k]*n/m,2)) for k in a|b])
 for z,k,A,B in l[-lim:][::-1]+l[:lim]: print('%10s %d vs %.2f z %.2f'%(str(k),A,B,z))
if __name__=='__main__':
 d=prepare()
 print(' '.join(w for r,i,w,x in d if x))
 for j in [1,2,3]:
  report(lambda w:w[:j],d)
 report(lambda w:w,d)
 report(lambda w:w[-2:],d)
 report(len,d,7)
 for r,i,w,x in [t for t in d if t[-1]][:10]:print(r.raw)
