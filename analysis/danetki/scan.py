"""Measure native pixel percentiles of T1 glyphs. No image output."""
from common import *
from concurrent.futures import ProcessPoolExecutor
from PIL import Image

def collect(p):
    d=data(p)
    with Image.open(SCANS/(p+'.jpg')) as im:
        im=np.asarray(im.convert('RGB'))
    assert im.shape[:2]==(d['height'],d['width'])
    rows=[]
    for ix,(wi,g,box,tier,*_) in enumerate(d['glyphs']):
        if tier!='T1' or not box or not good(g):continue
        w=d['words'][wi]; i=w[1]
        if d['lines'][i][1]!='P':continue
        x,y,X,Y=box
        if min(x,y)<0 or min(X-x,Y-y)<8 or Y>d['height'] or X>d['width']: continue
        a=im[y:Y,x:X].reshape(-1,3)
        idx=[int(t*(len(a)-1)) for t in [.05,.85]]
        low,high=np.partition(a,idx,axis=0)[idx].astype(int)
        if high[1]-low[1]<28:continue
        rows.append((ix,*low,*high))
    return p,np.array(rows,dtype='int32').reshape(-1,7)
if __name__=='__main__':
    pp=[p for p in docs() if (SCANS/(p+'.jpg')).exists() and valid(data(p))]
    with ProcessPoolExecutor(4) as pool:
        out=dict(pool.map(collect,pp))
    print(len(out),sum(map(len,out.values())))
    np.savez_compressed(B/'ink.npz',**out)
