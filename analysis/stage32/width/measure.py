"""Look up two boundaries by diplomatic word number. No adjacency through lost signs."""
from pathlib import Path
import sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent))
from iv import *
from functools import lru_cache
import csv,json,zipfile,numpy as np,math,itertools
from collections import Counter,defaultdict
V=zipfile.ZipFile(B.parent/'stage30/refs/explorer.zip')
@lru_cache(120)
def fol(p):
 try:return json.loads(V.read('data/v1/folio/'+p+'.json'))
 except KeyError:return None
def base(b,x):
 a,s,x1,x2,h,cur,xm,hw,c0,c1,c2,note=b
 if not cur:return a+s*x
 u=(x-xm)/hw
 return c0+u*c1+u*u*c2
def write(dest,rows):
 with open(dest,'w') as f:
  w=csv.DictWriter(f,fieldnames=rows[0].keys(),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(rows)
def load(dest):
 with open(dest) as f:return list(csv.DictReader(f,delimiter='\t'))
def merged(r,i,step):
 z=[i]
 while 0<=z[-1]+step<len(r.words) and r.cuts[min(z[-1]+step,z[-1])]==',':z.append(z[-1]+step)
 return ''.join(r.words[k] for k in sorted(z)) if all(r.words[k] for k in z) else ''
def measure():
 prev=None
 for r in read('ZL',False):
  if r.kind!='P0':continue
  if r.p!=prev:
   d=fol(r.p);prev=r.p
   if not d:continue
   words={w[0]:(idx,w) for idx,w in enumerate(d['words'])};gl=defaultdict(list)
   for g in d['glyphs']:gl[g[0]].append(g)
  if not d:continue
  for i,t in enumerate(r.cuts):
   if t not in ('<->','.'):continue
   a=merged(r,i,-1);b=merged(r,i+1,1)
   if not a or not b:continue
   key=f'{r.name}.w{i+2}'
   if key not in words or f'{r.name}.w{i+1}' not in words:continue
   ai,s=words[f'{r.name}.w{i+1}'];bi,u=words[key];ln=d['lines'][s[1]]
   if s[3]!=r.words[i] or u[3]!=r.words[i+1] or not (s[2] and u[2] and ln[4] and ln[4][4]):continue
   x0=s[2][2];x1=u[2][0];px=x1-x0;h=ln[4][4]
   if px<=0 or h<8 or h>65:continue
   right=gl[bi][0] if gl[bi] else None
   if not right or not right[2]:continue
   y=base(ln[4],(x0+x1)/2)
   yield dict(id=key,page=r.p,q=r.q,ill=r.ill,hand=r.hand,lang=r.lang,para=int(r.start),line=r.line,pos=i+2,nword=len(r.words),gap=int(t=='<->'),left=a,right=b,cutR=u[3],cutIT=u[4],px=px,h=h,width=round(px/h,5),x0=x0,x1=x1,y=round(y,1),bx=right[2][0],by=right[2][1],bx1=right[2][2],by1=right[2][3],grade=d['grade'],tier=right[3],both=int(set(s[7]+u[7])<={'T1','TA'}))
if __name__=='__main__':
 rows=list(measure())
 pages={r['page'] for r in rows if r['gap']}
 print('pages',len(pages))
 for both in [0,1]:
  for g in [0,1]:
   sample=[r for r in rows if r['gap']==g and r['page'] in pages and r['both']>=both]
   print(both,g,len(sample),np.quantile([r['width'] for r in sample],[.01,.10,.25,.5,.75,.9,.95,.99]))
   print('hist',np.histogram([r['width'] for r in sample],bins=[0,.5,1,1.5,2,2.5,3,4,5,6,8,12,1000])[0],Counter(r['q'] for r in sample))
 write(D/'sites.tsv',rows)
