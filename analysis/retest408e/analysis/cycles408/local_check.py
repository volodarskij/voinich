"""Small changes of the frame on two further disputed letters, plus initial five."""
from optical import *
from local_points import local

def analyze():
    if not cache.is_file():prepare()
    z=np.load(cache)
    rows=read('strokes.tsv')
    X=features(z['x']);y=np.array([1 if r['label']=='a' else -1 for r in rows])
    h=np.array([int(r['hand']) for r in rows])
    eligible=np.array([int(r['used']) for r in rows])>0
    use=(h!=4)&eligible
    same=(h==4)&eligible
    path={r['image']:B/r['path'] for r in read('images.tsv')}
    im=np.asarray(Image.open(path['1006199']))
    lc=[(a,x,y,t,s) for a,l,x,y,t,s in local() if l=='?']+list(centers())
    points2=[]
    for a,x0,y0,theta,size in lc:
        for dx,dy,k,da in product([0,-.08,.08],[0,-.08,.08],[1,.9,1.1],[0,-6,6]):
            cs=cos(radians(theta));sn=sin(radians(theta))
            cx=x0+(dx*cs+dy*sn)*size
            cy=y0+(dy*cs-dx*sn)*size
            points2.append((a,dx,dy,k,da,cx,cy,size*k,theta+da))
    val=sample(im,*zip(*(x[-4:] for x in points2)))
    assert np.array_equal(val[162:],z['t'])
    Y=features(val)
    vals={'ridge':train(X[use],y[use],.0001)(Y),
          'knn':nearest(X[use],y[use],Y),
          'notch':np.array([outline(v) for v in val]),
          'ridge4':train(X[same],y[same],.02)(Y),
          'knn4':nearest(X[same],y[same],Y,n=11)}
    out=[]
    for j,(loc,*rest) in enumerate(lc):
        for name,v in vals.items():
            w=v[j*81:j*81+81]
            out.append((loc,name,'a' if w[0]>0 else 'o',int((w>0).sum()),int((w<0).sum()),w[0],np.median(w)))
    write('local_sensitivity.tsv','locus model center n_a n_o score median',out)
    write('local_all.tsv','locus dx dy scale turn x y size angle '+' '.join(vals),((*a,*(v[i] for v in vals.values())) for i,a in enumerate(points2)))
if __name__=='__main__':analyze()
