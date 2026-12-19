"""Read the seven RIT measurements. No edited or composite photographs are produced."""
from register import *
def patchcorr(ref,target,center,rad=54,pad=14):
    x,y=np.rint(center).astype(int);r=rad
    t=ref[y-r:y+r,x-r:x+r]
    f=target[y-r-pad:y+r+pad,x-r-pad:x+r+pad]
    if t.size!=4*r*r or f.size!=(2*r+2*pad)**2:return -1,np.zeros(2)
    a=cv.matchTemplate(f,t,cv.TM_CCOEFF_NORMED)
    _,val,_,(x,y)=cv.minMaxLoc(a)
    s=np.array([x,y],float)-pad
    if 0<x<2*pad and 0<y<2*pad:
        for i,u in enumerate([a[y,x-1:x+2],a[y-1:y+2,x]]):
            s[i]+=.5*(u[0]-u[2])/(u[0]-2*u[1]+u[2]+1e-10)
    return val,s
def y2r(globalonly=False):
    init=[k for k in read(OUT/'msi_registration.tsv') if int(k['used'])]
    a=np.array([[float(r[k]) for k in ('x','y','Y','X')] for r in init])
    a[:,2]=6131-a[:,2]
    h,_=cv.findHomography(a[:,:2],a[:,2:],method=0)
    def proj(xy):
        return cv.perspectiveTransform(np.asarray(xy,dtype='float64').reshape(1,-1,2),h)[0]
    return h,proj
def rectified(b):
    return np.ascontiguousarray(np.rot90(sensor(b),-1))
def ctr(b):
    return np.mean(np.reshape(b,(2,2)),axis=0)
def target(x,y):
    return 504<x<1005 and 1720<y<1985
def pick(p):
    for j,g in enumerate(p['glyphs']):
        wi,letter,b,tier=g[:4];w=p['words'][wi]
        if not b:continue
        if letter in ('n','sh') or w[0].startswith('f1r.15.'):
            yield j,letter,b,w[0],w[3],tier
def hp(z):
    w=z.astype('float32')
    return cv.GaussianBlur(w,(3,3),.65)-cv.blur(w,(33,33))
def summary(arr):
    xy=np.array([v[1] for v in arr]);med=np.median(xy,axis=0)
    return np.median([v[0] for v in arr]),med,np.percentile(np.linalg.norm(xy-med,axis=1),90)
def get():
    p=fol('f1r')
    cal=[(w[0],ctr(w[2])) for w in p['words'] if w[2]]
    ids=[identifier for identifier,_ in cal]
    vis_coords=np.array([xy for _,xy in cal])
    h,project=y2r()
    sensor_coords=project(vis_coords)
    excluded=np.array([target(*xy) for xy in vis_coords])
    # Projection used for numerical correlation only. No signal in the disputed pair drives the fit.
    yale=cv.imread(str(scan('f1r')),1)[:,:,1]
    ref4=rectified(4)
    reference=hp(ref4)
    a=hp(cv.warpPerspective(yale,h,(6132,8176)))
    reg=[patchcorr(a,reference,z,75,14) for z in sensor_coords]
    good=np.array([r>.46 and np.linalg.norm(d)<7 for r,d in reg])&(~excluded)
    def adjust(xy):
        dd=np.linalg.norm(vis_coords[good]-xy,axis=1)
        w=np.exp(-.5*(dd/305)**2)
        return w@np.asarray([s for c,s in reg])[good]/w.sum()
    prediction=sensor_coords+np.asarray([adjust(xy) for xy in vis_coords])
    valid=[];dat={};table=[];spectral=[];metrics=[]
    for name in ['yale_535']+BANDS:
        if name=='yale_535':
            raw=ref4;matches=reg
            avg_shift=np.array([0.,0.])
            err=np.linalg.norm(np.array([d for c,d in reg])+sensor_coords-prediction,axis=1)
        else:
            raw=ref4 if name==4 else rectified(name)
            other=reference if name==4 else hp(raw)
            matches=[patchcorr(reference,other,s,63,12) for s in prediction]
        subset=[m for i,m in enumerate(matches) if not excluded[i]]
        corr,shift,jit=summary(subset)
        if name!='yale_535':
            avg_shift=shift
            err=np.linalg.norm(np.array([d for c,d in matches])-shift,axis=1)
        ok=int(corr>=.5 and jit<=2 and isinstance(name,int))
        print(name,len(subset),round(corr,3),shift.round(2),round(jit,2),'at target',[(round(c,3),d.round(2).tolist(),round(float(err[i]),2)) for i,(c,d) in enumerate(matches) if ids[i] in ('f1r.15.w1','f1r.15.w2')],flush=True)
        for k,((c,d),error) in enumerate(zip(matches,err)):
            valid.append(dict(name=name,word=ids[k],withheld=int(excluded[k]),x=round(float(vis_coords[k,0]),2),y=round(float(vis_coords[k,1]),2),cc=round(c,5),du=round(d[0],4),dv=round(d[1],4),error=round(error,4)))
        metrics.append(dict(name=name,n=len(subset),cc=round(float(corr),4),du=round(shift[0],4),dv=round(shift[1],4),p90=round(jit,4),main=ok))
        if not isinstance(name,int):continue
        for j,g,b,wordid,eva,tier in pick(p):
            x,y,X,Y=b
            corners=project([[x,y],[X,y],[x,Y],[X,Y]])+adjust(ctr(b))
            l,t=np.floor(corners.min(axis=0)).astype(int)
            r,bm=np.ceil(corners.max(axis=0)).astype(int)
            u,v=np.rint(avg_shift).astype(int)
            pad=32
            s=raw[t+v-pad:bm+v+pad,l+u-pad:r+u+pad]
            assert s.shape==(bm-t+2*pad,r-l+2*pad)
            if j not in dat:
                dat[j]=[]
                table.append(dict(j=j,g=g,word=wordid,eva=eva,tier=tier,x=x,y=y,X=X,Y=Y,u=l,v=t,U=r,V=bm,pad=pad))
            dat[j].append(s.copy())
        if name!=4:del raw,other
    write(OUT/'msi_alignment.tsv',valid)
    write(OUT/'msi_precision.tsv',metrics)
    write(OUT/'msi_samples.tsv',table)
    # Numeric subsets, raw 16-bit values in sensor scan order transposed by 90°, not visual enhancements.
    np.savez_compressed(IN/'spectral_samples.npz',**{'j'+str(k):np.asarray(s) for k,s in dat.items()})
if __name__=='__main__':get()
