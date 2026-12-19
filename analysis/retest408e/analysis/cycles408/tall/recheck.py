"""Repeat after resolving a duplicated placement, with a second ink-centre estimate."""
from measure import *
def offsets(w,shift):
    n=np.arange(28)
    h=(n-13.5)*1.4/28
    m=h[None,:]**2+h[:,None]**2<=.63**2
    low,base=np.quantile(w[m],[.10,.82])
    a=((base-w.astype(float))/max(4,base-low)).clip(0,1)*m
    v=a/max(1,a.sum())
    dx=(v*h[None,:]).sum();dy=(v*h[:,None]).sum()
    return np.clip([dx,dy],-shift,shift)
def points2():
    im={int(r['image'])-1006000:B/r['path'] for r in read('images.tsv')}
    locations=list(points('corrected'));initial=list(points('manual'))
    assert [a[0] for a,b in zip(locations,initial) if a!=b]==[50]
    frames=[]
    for pic in sorted(set(g[1][0] for g in locations)):
        p=[g for g in locations if g[1][0]==pic]
        ref=np.asarray(Image.open(im[pic]))
        val=[(x,y,d,a) for n,(i,x,y,a,d),q in p]
        sam=sample(ref,*zip(*val))
        sr=[];ids=[]
        for (n,(i,x,y,a,d),q),w in zip(p,sam):
            cs=cos(radians(a));sn=sin(radians(a))
            u,v=offsets(w,.12)
            for tag,dx,dy in [('fixed',0,0),('centre',float(u),float(v))]:
                z=product([0,-.08,.08],[0,-.08,.08],[1,.9,1.1],[0,-6,6])
                for j,(sx,sy,k,turn) in enumerate(z):
                    sx+=dx;sy+=dy
                    cx=x+(sx*cs+sy*sn)*d;cy=y+(sy*cs-sx*sn)*d
                    if j==0:frames.append([tag,n,pic,dx,dy,cx,cy,d,a])
                    sr.append((cx,cy,d*k,a+turn));ids.append((tag,n,j))
        for key,pixels in zip(ids,sample(ref,*zip(*sr))):
            yield key,pixels
        del ref
    tbl('places','kind number file dx dy x y size theta',frames)
def run():
    full=dict(points2())
    pix=np.stack([full[t,n,j] for t in ('fixed','centre') for n in range(1,151) for j in range(81)])
    old=np.load(T/'private.npz')['samples'][:12300]
    assert len(old)==12300
    ids=np.array([i//81!=49 for i in range(12150)])
    assert np.array_equal(old[:12150][ids],pix[:12150][ids])
    np.savez(T/'private.npz',samples=old,repeat=pix)
    tr=read('strokes.tsv');use=np.array([r['used']=='1' and r['hand']!='4' for r in tr])
    X=features(np.load(cache)['x'][use]);y=np.array([1 if r['label']=='a' else -1 for r in tr])[use]
    Y=features(pix)
    tbl('repeat_simple','linear near',zip(train(X,y,.0001)(Y),nearest(X,y,Y)))
if __name__=='__main__':run()
