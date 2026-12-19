"""Measure approximate filled spans and ink at the same points, not using the number in each cell."""
from rooms import *
def disk(im,centres,w):
    v=np.arange(-w,w+1)
    xx,yy=np.meshgrid(v,v)
    xs,ys=np.rint(centres).astype(int).T
    a=im[ys[:,None,None]+yy,xs[:,None,None]+xx].astype('f')
    return xx,yy,a
def keep(mask,base):
    src=mask&base
    for j in range(160):
        p=np.pad(src,((0,0),(1,1),(1,1)))
        horiz=p[:,:,:-2]|p[:,:,1:-1]|p[:,:,2:]
        newmask=mask&(horiz[:,:-2]|horiz[:,1:-1]|horiz[:,2:])
        if np.array_equal(src,newmask):return src
        src=newmask
    raise RuntimeError('growth did not finish')
def metrics(img,src,aa,params=None):
    small=src=='small'
    q=np.array([v[4:6] for v in aa])
    w0=23 if small else 45
    ds=np.hypot(*(q[:,None,:]-q[None,:,:]).transpose(2,0,1))
    np.fill_diagonal(ds,1e6)
    for scale in [.92,1,1.12]:
        w=round(w0*scale)
        x,y,a=disk(img,q,w);r=np.hypot(x,y)
        z=np.percentile(a[:,:,:,1][:,r>=w*.72],70,axis=1)
        red,green,blue=a.transpose(3,0,1,2)
        lum=z[:,None,None]-green
        colour=red-blue
        for delta in [0,10,-8]:
            # Remove solid blue. Require both ink contrast and continuity from the centre.
            mask=((lum>29+delta)&(colour>3)) if small else (((lum>32+delta)&(colour>5))|((colour>46+delta*.6)&(lum>12)))
            conn=keep(mask&(r<=w),r<=(7 if small else 15))
            for i,hit in enumerate(conn):
                if hit.sum()<3:
                    yield [src,aa[i][0],aa[i][2],scale,delta,0.,0.,0.,0.,0.,0.,0.,0.,0.]
                    continue
                d=np.c_[x[hit],y[hit]]
                theta=np.arange(12)*np.pi/12.
                proj=d@np.stack([np.cos(theta),np.sin(theta)])
                diameter=np.median(proj.max(0)-proj.min(0))
                robust=np.diff(np.percentile(proj,[3,97],axis=0),axis=0).mean()
                inertia=np.sqrt(np.var(d,axis=0).sum())
                yield [src,aa[i][0],aa[i][2],scale,delta,hit.sum(),diameter,robust,inertia,ds[i].min(),np.median(lum[i][hit]),np.median(colour[i][hit]),np.mean(r[hit]>=w-1),np.linalg.norm(d.mean(0))]
def run():
    img=load(197)
    a=list(anchors())
    measures=[];out=[];ans=[]
    for name,n in [('small',16),('large',8)]:
        keys=[v for v in a if v[1]==name and v[6]=='clear']
        measures+=list(metrics(img,name,keys))
        rows=[q for q in read(HERE/'direct_room.tsv') if q['series']==name][:n]
        count=np.array([sum(r[2]==i for r in keys) for i in range(1,n+1)])
        y=-np.cos(np.deg2rad([float(r['theta']) for r in rows]))
        area=np.array([float(r['room']) for r in rows])
        for (scale,delta) in product([1,.92,1.12],[0,10,-8]):
            entries=[r for r in measures if r[0]==name and r[3:5]==[scale,delta]]
            for j,kind in enumerate(['pixels','diameter','width','inertia','distance','dark','colour','clipped','offset'],5):
                for mode in ['mean','median']:
                    vals=np.array([r[j] for r in entries]);sel=np.array([r[2] for r in entries])
                    f=np.mean if mode=='mean' else np.median
                    sizes=np.array([f(vals[sel==i]) for i in range(1,n+1)])
                    spread=float(np.median(sizes))
                    out.append([name,scale,delta,kind,mode,np.sum(vals<=0),min(sizes),max(sizes),spread,corr(count,sizes),corr(y,sizes),corr(area,sizes)])
                    if scale==1 and delta==0 and mode=='median':
                        if kind in ('width','pixels','diameter','distance'):
                            print(name,kind,round(corr(count,sizes),2),round(corr(y,sizes),2),np.round(sizes,1))
                        for i,v in enumerate(sizes,1):
                            ans.append([name,kind,i,count[i-1],area[i-1],y[i-1],v])
    table('size','series id sector scale cut pixels diameter width inertia distance dark colour clipped offset',measures)
    table('trend','series scale cut metric method zero minimum maximum typical count vertical area',out)
    table('spans','series metric sector n area y median',ans)
if __name__=='__main__':run()
