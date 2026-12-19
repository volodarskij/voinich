"""Approximate free space on f68v1, ignoring the short ink strokes themselves.
The polygon vertices below are direct readings of two CSS windows on 1006197.
"""
from chart import *
# Upper left to top to right etc. Outer tip of blue blade and clockwise notch
# of the serrated line; point on bisector within the blue at an intermediate radius.
SMALL=[
 (44,304,189,260,272,397),(140,128,309,169,340,282+35),(305,6,446,128,375,260),
 (526,-55,616,109,493,233),(755,5,766,172,666,240),(929,119,925,256,775,283),
 (1070,287,995,418,874,345),(1133,511,1017,606,904,464),(1119,747,948,793,919,643),
 (1013,956,840,936,834,745),(812,1074,636,933,712,840),(565,1119,447,941,605,886),
 (307,1070,275,866,430,860),(84,921,163,721,272,801),(-19,693,121,570,244,651),
 (-11,491,134,423,213,539)]
# Clockwise outer edge sampled at beginning, middle and end. Then follow the inner edge backwards.
LARGE=[
 [(209,219),(265,182),(329,151),(384,258),(379,332),(316,322)],
 [(469,117),(535,119),(606,134),(578,258),(514,302),(469,233)],
 [(743,215),(788,267),(831,322),(712,380),(650,370),(651,305)],
 [(873,470),(867,550),(853,629),(733,581),(690,522),(739,471)],
 [(782,758),(718,818),(644,861),(602,721),(614,660),(690,669)],
 [(504,889),(412,887),(327,871),(382,722),(441,668),(493,741)],
 [(174,754),(135,682),(106,594),(265,550),(322,571),(288,656)],
 [(97,467),(103,378),(140,310),(270,387),(304,441),(239,476)]]
def polygon(ray):
    return .5*abs(np.sum(np.cross(np.c_[ray,np.zeros(len(ray))],np.c_[np.roll(ray,1,axis=0),np.zeros(len(ray))])[:,2]))
def polar(seq):
    s=np.array(seq)
    return np.linalg.norm(s-C,axis=1),np.deg2rad(where(s-C))
def sectors():
    ps=np.array([[tophoto(x,y),tophoto(a,b)] for x,y,a,b,*_ in SMALL])
    mids=np.array([tophoto(p,q) for *_,p,q in SMALL]);th=where(mids-C)
    lv=np.array([[tobig(x,y) for x,y in r] for r in LARGE])
    return ps,mids,th,lv
def midlines(blue):
    # 25 radial samples per half degree. Use the median blue-red difference.
    angles=np.arange(720)*.5;u=np.deg2rad(angles)
    rows=[];radiuses=np.array([235.,310.,370.,410.])
    def blue_arc(radius):
        xy=C[None,None,:]+np.c_[np.sin(u),-np.cos(u)][:,None,:]*np.arange(radius-12,radius+13)[None,:,None]
        x,y=xy.round().astype(int).transpose(2,0,1)
        return (blue[y-1050,x-6200]>0).sum(1)>12
    q=blue_arc(310)
    start=angles[q&~np.roll(q,1)];end=angles[q&~np.roll(q,-1)]
    assert len(start)==len(end)==16
    targets=np.roll(.5*(start+end),4)
    for radius in radiuses:
        ok=blue_arc(radius)
        for j,t in enumerate(targets,1):
            a=angles[ok&(abs(angles-t)<=9)]
            assert len(a)>=3 and np.max(np.diff(a))<=2
            rows.append([j,radius,min(a),max(a),(min(a)+max(a))/2])
    table('arcs','sector radius start end mid',rows)
    return radiuses,np.array(rows)[:,-1].reshape(-1,16)
def fields(mode):
    ps,mids,th,lv=sectors()
    shape=ps.reshape(-1,2)
    # polygon membership by crossing count in original pixel coordinates
    x=np.arange(6200,7515,dtype=float)
    y=np.arange(1050,2350,dtype=float)
    im=load(197)[1050:2350,6200:7515].astype('f')
    c=im[:,:,2]+0.-im[:,:,0]
    rs,tracks=midlines(c)
    seed=np.deg2rad(tracks[1])
    if mode!='pilot':mids=C+310*np.c_[np.sin(seed),-np.cos(seed)]
    inside=np.zeros(c.shape,bool)
    for (x0,y0),(x1,y1) in zip(shape,np.roll(shape,1,axis=0)):
        r=(y<y0)!=(y<y1)
        if r.any():inside[r]^=(x[None,:]<(x0+(x1-x0)/(y1-y0)*(y[r]-y0))[:,None])
    xx,yy=np.meshgrid(x,y)
    pts=np.stack([xx[inside],yy[inside]],axis=-1)
    u=pts-C
    blue=c[inside]
    # Direct coordinates of the measurement polygons are emitted separately.
    rows=[['small',j+1,*p.ravel(),*q,'','', '', '', '', ''] for j,(p,q) in enumerate(zip(ps,mids))]
    rows += [['large',j+1,*p.ravel()] for j,p in enumerate(lv)]
    table(mode+'_outline','series sector x1 y1 x2 y2 x3 y3 x4 y4 x5 y5 x6 y6',rows)
    vertices=[r[0] for r in ps]
    coords=np.array([a[4:6] for a in anchors() if a[1]=='small' and a[6]=='clear'])
    g=np.array([a[2] for a in anchors() if a[1]=='small' and a[6]=='clear'])
    out=[]
    for dr in [(0,0),(12,0),(-12,0),(0,12),(0,-12)]:
        t=where(mids-C-np.array(dr));starts=(t-t[0])%360
        assert np.all(np.diff(starts)>0)
        lengths=np.linalg.norm(u-np.array(dr),axis=1)
        a=where(u-np.array(dr))
        # Let the boundary follow the observed blue tip at several fixed radii.
        # Interpolate its change from the direction at r=310. Cyclic indices.
        drift=np.stack([np.interp(np.arange(1000),rs,z) for z in (tracks-tracks[1]).T])
        def groups(angle,radius):
            b=(angle-t[0]-delta)%360
            j=np.searchsorted(starts,b,'right')-1
            if mode=='curve':
                r=radius.round().astype(int)
                left=b-starts[j]
                right=(starts[(j+1)%16]-b)%360
                j=(j-(left<drift[j,r])+(right< -drift[(j+1)%16,r]))%16
            return j
        for delta in (0,-2,2):
            group=groups(a,lengths)
            truth=groups(where(coords-C-np.array(dr)),np.linalg.norm(coords-C-dr,axis=1))+1
            for d,cut in product([225,195,255],[0,10,-8]):
                k=lengths>=d
                area=np.bincount(group[k&(blue<cut)],minlength=16)
                full=np.bincount(group[k],minlength=16)
                for i,z in enumerate(area):
                    v=(ps[i].mean(0)+ps[(i+1)%16,0])/2-C
                    theta=(t[i]+(t[(i+1)%16]-t[i])%360/2+delta)%360
                    out.append(['small',*dr,delta,d,cut,i+1,theta,z,full[i],((truth!=g)&(g==i+1)).sum()])
    for i,p in enumerate(lv):
        out.append(['large',0,0,0,225,0,i+1,where(p.mean(0)-C),polygon(p),polygon(p),0])
    table(mode+'_room','series dx dy turn r cut sector theta room full lost',out)
    return out
def fit(c,X,hskip):
    n=len(c);r=np.arange(n)
    out=[]
    for j in range(n):
        keep=np.minimum((r-j)%n,(j-r)%n)>hskip
        s=np.linalg.lstsq(X[keep],c[keep],rcond=None)[0]
        out.append(X[j]@s)
    return np.sqrt(np.mean((np.array(out)-c)**2))
def corr(x,y):
    if np.std(x)*np.std(y)==0:return 0
    return np.corrcoef(x,y)[0,1]
def models(q,mode):
    group=defaultdict(list);result=[];sectors=[];cor=[]
    for a in q: group[tuple(a[:6])].append(a[6:])
    for k,vals in group.items():
        src=k[0]
        counts=[r for r in read(HERE/'star_count.tsv') if r['series']==src]
        arr=lambda z:np.array([int(r[z]) for r in counts])
        n=len(counts);base=arr('separate');tip=base+arr('tip')
        y={'strict':base,'tips':tip,'extended':tip+arr('small_spot'),'listed':arr('published_row')} if src=='small' else {'strict':base}
        mid,nr,area,total,skip=np.array(vals).T
        xx=np.sin(np.deg2rad(nr));yy=-np.cos(np.deg2rad(nr))
        x=(area-area.mean())/area.std()
        predictors={'fixed':np.ones((n,1)),'area':np.c_[np.ones(n),x],
        'vertical':np.c_[np.ones(n),yy],'smooth':np.c_[np.ones(n),xx,yy],
        'both':np.c_[np.ones(n),xx,yy,x]}
        for key,c in y.items():
            v=corr(c,area)
            rmse=[fit(c,X,i) for i in (0,1) for X in predictors.values()]
            result.append([*k,key,v,corr(c,total),corr(c,yy),*rmse])
            if k[1:]!=(0,0,0,225,0):continue
            print(k[0],key,'corr area/full/Y',*[round(x,3) for x in result[-1][7:10]],'error',np.round(rmse,2))
            for h in range(n):
                cu=np.roll(c,h)
                cor.append([src,key,h,corr(c,cu),np.std(c+cu),corr(c,np.roll(area,h)),corr(c,np.roll(yy,h))])
    table(mode+'_capacity','series dx dy turn radius cut variant area full vertical rm0 rm_area rm_y rm_xy rm_both block0 block_area block_y block_xy block_both',result)
    table(mode+'_shift','series variant shift rho sum_sd rho_area rho_y',cor)
def run():
    for mode in ['pilot','direct','curve']:
        print(mode,flush=True)
        models(fields(mode),mode)
if __name__=='__main__':run()
