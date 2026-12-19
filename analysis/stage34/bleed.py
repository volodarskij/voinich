from optics import *
from back import measure as bm
import cv2 as cv
T=B/'tip'
def getmap(x,y):
 r=bm.read('f116r')
 rf=bm.band(r,1)
 dark=bm.dark(r)
 local={n:bm.read(n)[bm.Y0:2300,bm.X0:3700] for n in ('PSC','PCA')}
 tests={n:bm.field(m) for n,m in local.items()}
 # All tabular results for these steps are already saved by back/measure.py.
 func=bm.registration(tests,rf)
 pred,e=bm.local_validate(tests,rf,dark,local['PSC'],func)
 return bm.sample(dark,pred(x,y))>=.5
def main():
 x0,y0=2510,1300
 ys,xs=np.mgrid[y0:1450,x0:2705].astype('float32')
 yy,xx=np.mgrid[:150,:195]
 box=(x0,y0,2705,1450)
 D=getmap(xs,ys)
 P=clip(jpeg('116v'),box)
 F=np.array([band('116v',b,box) for b in bands])
 # Reference intensity in each channel. Only the local, unwritten lower part.
 plain=(ys>=1385)&(P>=134)
 base=np.median(F[:,plain&~D],axis=1)
 darkness=1-np.array([low(z,1) for z in F])/base[:,None,None]
 masks={'reverse':plain&D,'below_no_filter':(ys>=1385)&D,'below_late':(ys>=1400)&D,'blank':plain&~D,'front':(ys<1385)&(ys>=1335)&(P<118)&(~D)&(xs>2582),'stroke2':(ys<1385)&(ys>=1335)&(P<118)&(xs>=2628)&(xs<=2664)}
 loc=[(2555,1376),(2565,1378),(2570,1376)]
 rows=[]
 for dx in range(-2,3):
  for dy in range(-2,3):
   for j,b in enumerate(bands):
    l,c,r=[darkness[j,y+dy-y0,x+dx-x0] for x,y in loc]
    rows.append(dict(dx=dx,dy=dy,channel=b,left=round(l,6),middle=round(c,6),right=round(r,6),valley=int(min(l,r)>c),above99=int(r>np.percentile(darkness[j,masks['reverse']],99))))
 write(T/'shift.tsv',rows)
 z=darkness[:,1376-y0,2570-x0]
 rows=[]
 for k,m in masks.items():
  values=darkness[:,m]
  for n,V in [('median',np.median(values,axis=1)),('p99',np.percentile(values,99,axis=1)),('max',np.max(values,axis=1)),('above_median',np.median(values[:,values.mean(0)>=np.median(values.mean(0))],axis=1))]:
    rows.append(dict(control=k,agg=n,N=int(m.sum()),angle=round(angle(z,V),4),**{'b%d'%b:round(float(c),5) for b,c in zip(bands,V)}))
 write(T/'separate.tsv',rows)
 print('reference',base,'test',z)
if __name__=='__main__':main()
