from pathlib import Path
import numpy as np
from PIL import Image
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'width'))
from power import refperm,Counter,load,write
def level(im):
 # darkness wrt local light parchment, averaged over 2 by 2 pixels
 m=np.asarray(im.convert('RGB'),dtype=float)[:,:,:2]
 delta=np.quantile(m,.75,axis=(0,1))-m
 w=(delta[1:,1:]+delta[:-1,:-1]+delta[:-1,1:]+delta[1:,:-1])*.25
 return (w/[48.,38.]).max(2)
def maximum(grid,left,top,right,bottom):
 rect=grid[max(0,round(top)):round(bottom)-1,max(0,round(left)):round(right)-1]
 if not rect.size:return -1
 return round(float(np.max(rect)),4)
def run():
 rows=load(HERE/'locals.tsv');results=[]
 for r in rows:
  x,y,u,v,a,b,c,d,h=[float(r[k]) for k in ('x','y','u','v','a','b','c','d','h')]
  with Image.open(HERE/'cards'/(r['card']+'.jpg')) as pic:s=level(pic)
  ok=int(y-b+.05*h>=.75*h)
  tt=b-.15*h;bt=y-.10*h
  rect=(x-.25*h,tt,a,bt)
  results.append(dict(id=r['id'],card=r['card'],q=r['q'],gap=int(r['gap']),pair=r['control'],word=r['word'],usable=ok,
   shade=maximum(s,*rect),positive=maximum(s,a,tt,min(a+2*h,c),bt),
   large=maximum(s,x-.5*h,b-.35*h,a,y),inner=maximum(s,x,b,a,y-.1*h),rect=','.join(str(round(t)) for t in rect)))
 return results
def report(results):
 for pilot in (True,False):
  rows=[r for r in results if (r['q']=='A')==pilot]
  eligible=[r for r in rows if r['usable']]
  print('pilot' if pilot else 'test','cases',len(rows),'usable',len(eligible),'positive',sum(r['positive']>=1 for r in eligible))
  sel=[r for r in eligible if r['gap']];m={r['id']:r for r in eligible if not r['gap']}
  pairs=[(r,m[r['pair']]) for r in sel if r['pair'] in m]
  for k,th in [('shade',1.),('shade',.75),('large',.75),('inner',1.)]:
   clean=[r for r in sel if r[k]<th]
   q=sorted(set(r['q'] for r in sel));los=[sum(x['q']!=t for x in clean)/sum(x['q']!=t for x in sel) for t in q] if not pilot else [0]
   table=Counter((int(a[k]>=th),int(b[k]>=th)) for a,b in pairs)
   z=np.array([[int(a[k]>=th)-int(b[k]>=th) for a,b in pairs]])
   prob=refperm(z,[a['q'] for a,b in pairs])[0]
   print(k,th,'clear',len(clean),'of',len(sel),'leave-one',round(min(los),3),round(max(los),3),'pairs',len(pairs),sorted(table.items()),'p',round(float(prob),6))
   if k=='shade' and th==1.:
    print('clean by quire',[(t,sum(r['q']==t for r in clean),sum(r['q']==t for r in sel)) for t in q])
    print('clear by prefix',Counter(r['word'][:2] for r in clean),'all',Counter(r['word'][:2] for r in sel))
if __name__=='__main__':
 results=run()
 write(HERE/'observed.tsv',results)
 report(results)
