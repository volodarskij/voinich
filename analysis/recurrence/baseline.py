from pathlib import Path
import numpy as np,csv
from collections import Counter
D=Path(__file__).resolve().parent
def read(file):
    with (D.parent/file).open() as f:return list(csv.DictReader(f,delimiter='\t'))
def save(file,cols,rows):
    with (D/file).open('w') as f:
        out=csv.writer(f,delimiter='\t');out.writerow(cols.split());out.writerows(rows)
def fold(q):return (ord(q)-65)%4
def features(rows):
    past={}
    for r in rows:
        k=r['kind'];x=r['left'];w=r['base'];l=r['lang'];a=x[-1];s=r['segment']
        h=past.get(s,[])
        prev=tuple(h[-1:]);last3=tuple(h[-3:])
        base=[k,l,(k,l),(k,a),(k,l,a),(k,x[-2:]),(k,x),(k,r['word']=='2'),
              w,(l,w),w[:2],w[:3],(k,w[-2:]),(k,len(w)),(k,len(x))]
        for i in range(1,4):base.append((k,i,tuple(h[-i:-i+1] if i>1 else h[-1:])))
        cross=[(a,w[:2]),(a,w[:3]),(a,w),(k,a,w[-2:]),(k,a,len(w)),(x[-2:],w[:2]),(x,w)]
        hist=[(k,last3),(k,a,prev),(k,l,prev),(w[:2],prev),(k,a,last3)]
        yield base,cross,hist
        past[s]=h[-2:]+[(k,r['bit'])]
def logistic(features,cols,qs,y):
    ids={};idx=np.array([[ids.setdefault((j,i,x),len(ids)) for j in cols for i,x in enumerate(f[j])] for f in features])
    flat=idx.ravel();n=idx.shape[1];out=np.zeros(len(y))
    for f in range(4):
        test=np.array([fold(q)==f for q in qs]);tr=~test
        scale=4+.25*np.bincount(flat,np.repeat(tr,n))
        w=v=np.zeros(len(ids))
        for it in range(100):
            err=(1/(1+np.exp(-v[idx].sum(1)))-y)*tr
            g=np.bincount(flat,np.repeat(err,n))+4*v
            new=v-g/(scale*n)
            v=new+it/(it+3)*(new-w);w=new
        out[test]=w[idx[test]].sum(1)
    return out
