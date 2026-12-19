"""Refit each hand seed to the boundaries of the painted fields.

No star count or text length enters the boundary fit. The first edge is a
scalloped ink contour. The two long sides have dark paint on their outside.
"""
from points import *
from dark import corr
def unit(x):
    return x/np.linalg.norm(x)
def samples(v,q,a,b,h,top,channel):
    p1=np.linspace(.055,.945,122)
    p2=np.arange(-52,53)
    d=unit(b-a)
    n=unit(np.array([-d[1],d[0]]))
    assert n@(q-a)>0
    pos=a[:,None,None]+(b-a)[:,None,None]*p1[:,None]+n[:,None,None]*p2
    g=sample(channel,*physical(v,*pos))
    if top:
        w=3
        mid=np.mean([np.roll(g,j,1) for j in range(-w,w+1)],0)
        val=(np.roll(mid,14,1)+np.roll(mid,-14,1))/2-mid
        val=np.clip(val,-10,28)
    else:
        meanin=np.mean([np.roll(g,-j,1) for j in range(2,h)],0)
        meanout=np.mean([np.roll(g,j,1) for j in range(2,h)],0)
        val=np.clip(meanin-meanout,-30,98)
    return p1,p2,pos,val,n
def adjust(v,pts,images):
    vals=[];verts=[];qa=[]
    for idx in range(3):
        p,q,r=pts[idx],pts[(idx+1)%3],pts[(idx+2)%3]
        imgs=images if idx else images[:1]
        for mode,t,channel in imgs:
            a,d,xy,val,n=samples(v,r,p,q,t,idx==0,channel)
            # Candidate line through two normal offsets. Penalty per pixel
            # prevents choosing the neighbouring wedge.
            bound=29 if idx==0 else 39
            first,last=np.meshgrid(np.arange(-bound,bound+1,2),np.arange(-bound,bound+1,2))
            y=first.ravel()[:,None]*(1-a)+last.ravel()[:,None]*a
            ix=np.rint(y).astype(int)+52
            z=val[np.arange(len(a)),ix]
            score=np.mean(z,1)
            loss=(first.ravel()**2+last.ravel()**2)/(2*bound**2)
            best=(score-loss*(4 if idx==0 else 10)).argmax()
            delta=np.array([first.ravel()[best],last.ravel()[best]])
            start=p+n*delta[0];end=q+n*delta[1]
            m=unit(end-start);nu=np.array([-m[1],m[0]])
            # Then move independently in windows and robustly fit a cubic.
            ix0=ix[best]
            dev=np.arange(-10,11)
            strong=val[np.arange(len(ix0))[:,None],np.clip(ix0[:,None]+dev,12,len(d)-13)]
            noise=np.argmax(strong-(.08 if idx==0 else .26)*dev**2,axis=1)
            dist=dev[noise];w=strong[np.arange(len(ix0)),noise].clip(0,35)
            X=np.stack([np.ones(len(a)),a,a*a,a*a*a],1)
            coef=np.zeros(4)
            for b in [10,6,4,3]:
                weight=(w+.01)/(1+((X@coef-dist)/b)**2)
                coef=np.linalg.lstsq(X*weight[:,None],dist*weight,rcond=None)[0]
            aa=np.linspace(0,1,301)
            points=start[:,None]+(end-start)[:,None]*aa
            curve=points+n[:,None]*np.polynomial.polynomial.polyval(aa,coef)[None,:]
            vals.append((idx,mode,nu,nu@start,curve.T))
            qa.append([idx,mode,*delta,score[best],np.median(w),np.median(abs(dist-X@coef))])
    return vals,qa
def assemble(v,params,mode):
    chosen=[item for item in params if item[1]==mode or item[0]==0]
    M=np.stack([t[2] for t in chosen]);y=np.array([t[3] for t in chosen])
    points=[];poly=[]
    for j in range(3):
        idx=[j-1,j]
        cross=np.linalg.solve(M[idx],y[idx])
        points.append(cross)
        poly.extend([cross,*chosen[j][-1][10:-10:5]])
    def area(points):
        a=np.asarray(points)
        return abs(np.linalg.det(a[1:]-a[0]))/2/v[4]**2 if len(a)==3 else abs(np.sum(a[:,0]*np.roll(a[:,1],1)-a[:,1]*np.roll(a[:,0],1)))*.5/v[4]**2
    return np.array(points),np.array(poly),area(points),area(poly)
def make():
    im=photo()[:2840,:2340,:].astype(float)
    images=[('green',9,im[:,:,1]),('narrow',6,im[:,:,1]),('wide',13,im[:,:,1]),('RGB',9,im.mean(2))]
    areas=[];joints=[];checks=[];full=[]
    for i,v,pts,c,a0 in stars():
        params,qa=adjust(v,c,images)
        for row in qa:checks.append([i,*row])
        for k,t,_ in images:
            z,poly,base,flex=assemble(v,params,k)
            tol=[]
            for (p,W) in zip(z,np.roll(z,-1,axis=0)):
                n=unit(W-p);n=np.array([-n[1],n[0]])
                tol.append((pts-p)@n)
            inc=np.min(tol,0)
            areas.append([i,k,a0,base,flex,len(pts),min(inc),sum(inc<0),np.max(np.linalg.norm(z-c,axis=1))])
            for l,(u,w) in enumerate(z):
                x,y=physical(v,u,w)
                joints.append([i,k,l,u,w,x,y])
            if k=='green':
                for j,(u,w) in enumerate(poly):
                    full.append([i,j,*physical(v,u,w)])
    tbl('trace_area','wedge method seed measured smooth stars minimum outside change',areas)
    tbl('trace_vertices','wedge method n u v x y',joints)
    tbl('trace_quality','wedge side method delta0 delta1 score contrast residual',checks)
    tbl('contours','wedge n x y',full)
def evaluate():
    out=[];w=rr('wedges')
    lengths=np.array([[len(flat(data(ed)[q['locus']][2])) for q in w] for ed in ('ZL','IT')])
    g=np.random.default_rng(7429)
    ix=np.argsort(g.random((49999,12)),1)
    I=np.arange(12)
    norm=lambda x:(x-x.mean())/np.linalg.norm(x-x.mean())
    def project(x,a):return x-x.mean()-(x@norm(a))*norm(a)
    for method in ['green','wide','narrow','RGB']:
        r=[q for q in rr('trace_area') if q['method']==method]
        for name in ['measured','smooth']:
            a=np.array([float(q[name]) for q in r])
            for extra in [0,1,-1]:
                y=np.array([float(q['stars']) for q in r])+extra*(I==4)
                fit=corr(a,y)
                rots=[corr(a,y[(j+d*I)%12]) for d,j in itertools.product([1,-1],I)]
                rank=(norm(y)[ix]*norm(a)[None,:]).sum(1)
                part=[corr(project(y,a),project(v,a)) for v in lengths]
                loo=[corr(a[I!=j],y[I!=j]) for j in I]
                if name=='measured' and extra==0:
                    print(method,round(fit,4),np.round(part,3),np.round(a/1000,1))
                out.append([method,name,extra,fit,min(loo),max(loo),sum(q>=fit-1e-9 for q in rots),24,
                            sum(rank>=fit-1e-9)+1,len(rank)+1,*part])
    tbl('trace_fit','method area extra r min_loo max_loo ge_rot n_rot ge_perm n_perm partial_zl partial_it',out)
if __name__=='__main__':make();evaluate()

