"""Approximate recto-verso registration in the native Yale coordinate system.
Never assign an ink source solely from this search. No altered scan is saved.
"""
from shapes import *
def both():
    for t in REVIEW:
        p=t['word'].split('.')[0]
        if (t['kind'] in ('support','spot') or t['id'] in ('23','39','41')) and p[-1] in 'rv':
            x,y=map(int,t['focus_xy'].split(','))
            if t['id']=='07':x,y=2688,860
            yield t['id'],p,x,y
    for t in read(OUT/'above_review.tsv'):
        if t['seq'] in ('441','442','417'):
            yield 'U'+t['seq'],t['p'],round(float(t['cx'])),round(float(t['cy']))
    for t in read(OUT/'plumes_image.tsv'):
        if t['seq']in ('90','105'):
            yield 'P'+t['seq'],t['p'],round(float(t['cx'])),round(float(t['cy']))
    yield 'A','f82v',1602,612
    yield 'B','f65v',2259,2666
    yield 'C','f111r',1239,2332
    yield 'D','f22v',2445,498
def prep(p,flip=False):
    a=cv.imread(str(scan(p)),1)[:,:,1].copy()
    if flip:a=cv.flip(a,1)
    g=cv.GaussianBlur(a,(5,5),1.25)
    b=cv.blur(g,(19,19))
    return np.clip(b.astype('float32')-g,-6.,8.)
def estimate(q,r,center,rw,rh,radius,guess=None):
    x,y=map(round,center)
    xx,yy=map(round,guess if guess is not None else (x+(r.shape[1]-q.shape[1])*.5,y+(r.shape[0]-q.shape[0])*.5))
    a,b=q.shape
    if not rw<=x<b-rw or not rh<=y<a-rh:return
    pat=q[y-rh:y+rh,x-rw:x+rw]
    l=max(0,xx-rw-radius);t=max(0,yy-rh-radius)
    region=r[t:yy+rh+radius,l:xx+rw+radius]
    if min(np.subtract(region.shape,pat.shape))<=0:return
    match=cv.matchTemplate(region,pat,cv.TM_CCOEFF_NORMED)
    _,best,_,(u,v)=cv.minMaxLoc(match)
    win=max(4,rw//10)
    match[max(0,v-win):v+win+1,max(0,u-win):u+win+1]=0
    return (x,y,l+u+rw,t+v+rh,best,best-cv.minMaxLoc(match)[1])
def fit(p,targets):
    q=p[:-1]+('r' if p.endswith('v') else 'v')
    f=prep(p);r=prep(q,True)
    h,w=f.shape;scale=3
    F,R=[cv.resize(a,None,fx=1/scale,fy=1/scale,interpolation=cv.INTER_AREA)for a in (f,r)]
    sample=[];summary=[]
    # Hide the candidate and a buffer on this side throughout fitting.
    for name,x,y in targets:
        F[max(0,(y-75)//scale):(y+75)//scale,max(0,(x-75)//scale):(x+75)//scale]=0.
        f[max(0,y-75):y+75,max(0,x-75):x+75]=0.
    for Y in np.linspace(320,h-320,10):
        for X in np.linspace(335,w-335,8):
            est=estimate(F,R,(X/scale,Y/scale),90,90,132)
            if est is None:continue
            u,v,U,V,conf,gap=est
            sample.append([u*scale,v*scale,U*scale,V*scale,conf,gap])
    data=np.array(sample)
    cv.setRNGSeed(307)
    A,ok=cv.estimateAffinePartial2D(data[:,:2].copy(),data[:,2:4].copy(),method=cv.RANSAC,ransacReprojThreshold=17,maxIters=10000,confidence=.999,refineIters=15)
    if A is None:return [],[]
    first=ok.ravel().astype(bool)
    local=[]
    for x,y,*_ in data[first]:
        u,v=A@np.array([x,y,1])
        elem=estimate(f,r,(x,y),148,148,34,(u,v))
        if elem is not None:local.append(elem)
    local=np.array(local)
    if len(local)<3:return [],[]
    B,valid=cv.estimateAffine2D(local[:,:2].copy(),local[:,2:4].copy(),method=cv.RANSAC,ransacReprojThreshold=10,maxIters=20000,refineIters=12,confidence=.999)
    if B is None:return [],[]
    errs=local[:,2:4]-np.column_stack([local[:,:2],np.ones(len(local))])@B.T
    valid=valid.ravel().astype(bool)
    residual=np.linalg.norm(errs,axis=1)
    rows=[dict(p=p,q=q,x=round(a[0]),y=round(a[1]),X=round(r.shape[1]-1-a[2]),Y=round(a[3]),score=round(a[4],5),gap=round(a[5],5),err=round(e,2),used=int(k))for a,e,k in zip(local,residual,valid)]
    for name,x,y in targets:
        pred=B@np.array([x,y,1])
        dist=np.hypot(local[:,0]-x,local[:,1]-y)
        near=valid&(dist<680)
        size=int(sum(near));shifts=errs[near]
        offset=np.median(shifts,axis=0) if size else np.zeros(2)
        pred+=offset
        around=[]
        for dx,dy in [(0,0),(-118,0),(118,0),(0,128),(0,-128)]:
            pos=np.array([x+dx,y+dy])
            loc=estimate(f,r,pos,139,139,38,B@np.r_[pos,1]+offset)
            if loc is not None:
                residual0=np.linalg.norm(np.array(loc[2:4])-B@np.r_[pos,1]-offset)
                around.append((loc[4],loc[5],residual0))
        good=[a for a in around if a[2]<=13 and a[1]>.005]
        ratio=np.linalg.svd(B[:,:2],compute_uv=False)
        usable=int(sum(valid)>=12 and size>=2 and len(good)>=2 and max(np.abs(ratio-1))<.055)
        summary.append(dict(id=name,p=p,x=x,y=y,q=q,X=round(r.shape[1]-1-pred[0]),Y=round(pred[1]),coarse=sum(first),inliers=sum(valid),near=size,
            err=round(float(np.median(residual[near])),2) if size else '',local=len(good),tested=len(around),stretch=round(float(max(np.abs(ratio-1))),5),use=usable))
    return rows,summary
def work(args):return fit(*args)
def run():
    by=defaultdict(list)
    for name,p,x,y in both():by[p].append((name,x,y))
    with Pool(3) as pool:
        out=pool.map(work,sorted(by.items()))
    rows=[r for rr,u in out for r in rr];sub=[r for rr,u in out for r in u]
    write(OUT/'reverse_grid.tsv',rows)
    write(OUT/'reverse.tsv',sub)
    print(len(sub),sum(r['use']for r in sub))
if __name__=='__main__':run()
