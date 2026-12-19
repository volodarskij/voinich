"""Can a single physical displacement account for the variation in angles?"""
from merge import *
from star_groups import cluster
def get(geo):
    c,m=geo
    def series(v,x='x',y='y'):return (np.array([[float(z[x]),float(z[y])] for z in v])-c)@m.T
    r=rr('rays');tr=[z for z in rr('loci') if z['kind']=='ray']
    S=[z for z in rr('large') if z['image']=='195']
    groups,_=cluster(geo,8)
    dots=series(S)
    star=np.stack([dots[g].mean(0) for g in groups])
    return {'inner':series(r,'x1','y1'),'middle':series(tr),'outer':series(r,'x2','y2'),'star':star}
def center_of_axes(data):
    u,v=data['inner'],data['outer']
    s=(u+v)/2
    delta=v-u
    normal=delta[:,::-1]*[1,-1]
    normal/=np.linalg.norm(normal,axis=1)[:,None]
    proj=np.sum(normal*s,1)
    def fit(ix):
        return np.linalg.lstsq(normal[ix],proj[ix],rcond=None)[0]
    g=fit(np.ones(len(u),bool))
    loo=np.stack([fit(I!=j) for j in I])
    err=normal@g-proj
    return (g,loo,err)
def eval_(arr0,ref,center,split):
    q=arr0-center
    r=np.sum(q**2,axis=-1)
    t=np.rad2deg(np.arctan2(q[:,:,0],-q[:,:,1]))
    z=wrap(t-290-ref)
    F=q[:,:,::-1]*[1.,-1.]/r[:,:,None]*(180/math.pi)
    axes=(1,) if split else (0,1)
    return z-z.mean(axes,keepdims=True),F-F.mean(axes,keepdims=True),z.mean()
def fit(arr,ref,limit,split):
    c=np.zeros(2)
    for k in range(10):
        y,J,m=eval_(arr,ref,c,split)
        X=J.reshape(-1,2)
        p=np.linalg.lstsq(X,-y.ravel(),rcond=None)[0]+c
        # Exact solution of the two-dimensional trust-region linearized
        # subproblem by bisection on its Lagrange multiplier.
        if np.linalg.norm(p)>limit:
            if not limit:break
            G=X.T@X;rhs=G@p
            a,b=0.,100.
            for j in range(36):
                h=(a+b)/2
                p=np.linalg.solve(G+h*np.eye(2),rhs)
                if np.linalg.norm(p)>limit:a=h
                else:b=h
        if np.linalg.norm(p-c)<1e-6:
            c=p;break
        c=p
    y,J,m=eval_(arr,ref,c,split)
    return [*c,np.linalg.norm(c),290+m,np.sqrt(np.mean(y*y)),np.max(abs(y))]
def main():
    out=[];ctr=[];mixed=[];check=[]
    for k,(r,g) in enumerate(shapes()):
        points=get(g)
        c,loo,e=center_of_axes(points)
        raw=g[0]+np.linalg.inv(g[1])@c
        ctr.append([k,*raw,*c,np.linalg.norm(c),np.max(np.linalg.norm(loo-c[None,:],axis=1)),
                    np.median(abs(e)),np.sqrt(np.mean(e*e))])
        for sel in ('inner','middle','outer','star','all','all_star'):
            z=['inner','middle','outer']+(['star'] if sel=='all_star' else []) if sel in ('all','all_star') else [sel]
            data=np.stack([points[t] for t in z])
            for name,j,u in schemes():
                if name=='skip':continue
                ref=np.stack([u if t!='star' else u+np.diff(u,append=u[0]+360)*.5 for t in z])
                for limit in ((0,20,40,300) if (name=='17' or j==19) else (0,300)):
                    for split in ([0,1] if len(z)>1 else [0]):
                        if k>0 and (sel not in ('all','all_star') or (name=='merge' and j!=19)):continue
                        fitrow=fit(data,ref,limit,split)
                        record=[k,sel,name,j,limit,split,*fitrow]
                        out.append(record)
                        if k==0 and sel=='all' and split==0 and (j in (0,19)) and limit in (0,300):
                            print(sel,name,j,limit,np.round(fitrow,3))
                error=eval_(data,ref,c,False)[0]
                mixed.append([k,sel,name,j,np.sqrt(np.mean(error**2)),np.mean(np.abs(error))])
    tbl('intersect','geometry x y dx dy distance max_loo median rms',ctr)
    tbl('origin','geometry sample model line limit split dx dy distance phase rmse max',out)
    tbl('origin_fixed','geometry sample model line rmse mae',mixed)
if __name__=='__main__':main()

