"""Which pair of radial strokes joins? Use coordinates, not the letter p."""
from space import *
# One identifiable location on each physical stroke of 18, near its end.
# For the joined pair use the narrowing of the filled area before connection.
TIPS=[(92,403),(200,221),(313,135),(461,79),(634,72),(810,151),(905,283),(922,449),
      (990,485),(984,706),(931,870),(785,959),(650,1023),(447,1029),(294,949),
      (186,849),(129,706),(90,590)]
I=np.arange(17)
def schemes():
    yield '17',0,360*I/17
    for j in I:
        yield 'merge',j+13,20*(I+(I>j)+.5*(I==j))
        yield 'skip',j+13,20*(I+(I>j))
def evaluate(t,order=0,weighted=False):
    a=wrap(t-290)
    # Residuals stay together when initially set near the first stroke.
    assert 265<t[0]<310
    out=[]
    for mode,j,u in schemes():
        b=np.deg2rad(u)
        X=np.stack([np.ones_like(t)]+([] if not order else [np.cos(b),np.sin(b)]),1)
        if weighted:
            w=np.sqrt(np.ones_like(t)+(I==6))
            X=X*w[:,None]
        else:w=np.ones_like(t)
        y=wrap(a-u)*w
        assert np.ptp(y)<55.
        beta=np.linalg.lstsq(X,y,rcond=None)[0]
        res=(y-X@beta)/w
        hat=np.diagonal(X@np.linalg.pinv(X))
        cv=res/(1-hat)
        out.append([mode,j,290+beta[0],np.sqrt((res**2).mean()),np.mean(abs(res)),np.max(abs(res)),
                    np.mean(abs(cv)),np.max(abs(cv)),float(np.linalg.norm(beta[1:])),*res])
    return out
def data_all():
    stats=[];long=[];deletion=[];orig=[]
    for k,(r,geo) in enumerate(shapes()):
        for at,order in itertools.product(('outer','middle','inner'),(0,1)):
            t=angles(geo,at)
            out=evaluate(t,order)
            for q in out:long.append([k,at,order,*q])
            baseline=out[0]
            m=sorted([u for u in out if u[0]=='merge'],key=lambda x:x[3])
            s=sorted([u for u in out if u[0]=='skip'],key=lambda x:x[3])
            g=next(u for u in m if u[1]==19)
            stats.append([k,at,order,baseline[3],g[3],g[6],m.index(g)+1,m[0][1],m[0][3],m[1][1],m[1][3],s[0][1],s[0][3],g[8]])
            if k==0 and order==0:
                print(at,'17',round(baseline[3],2),'two',round(g[3],2),'rank',m.index(g)+1,m[0][1],m[1][1],s[0][1],round(s[0][3],2))
                for i in I:
                    orig.append([at,i+13,t[i],baseline[9+i],g[9+i],m[0][9+i]])
                for i in I:
                    # Re-evaluate the optimal phase after deletion.
                    a=np.delete(t,i)
                    dd=[]
                    for mode,j,u in schemes():
                        err=wrap(a-290-np.delete(u,i))
                        rms=np.std(err)
                        pred=wrap(t[i]-290-u[i]-err.mean())
                        dd.append((rms,mode,j,pred))
                    best=min(z for z in dd if z[1]=='merge')
                    obs=next(z for z in dd if z[1]=='merge' and z[2]==19)
                    rank=sum(z[0]<obs[0]-1e-8 for z in dd if z[1]=='merge')+1
                    deletion.append([at,i+13,rank,best[2],best[0],best[3],obs[0],obs[3],dd[0][3]])
    tbl('merge','geometry point harmonics scheme at phase rmse mae worst leave_mae leave_worst amplitude '+' '.join('e'+str(i+13) for i in I),long)
    tbl('identify','geometry point harmonics equal pair19 leave19 rank winner rmse second next skip_after skip_error amplitude',stats)
    tbl('errors','point line theta regular merge19 best',orig)
    tbl('leave','point omitted rank winner rmse err pair_rmse pair_err regular_err',deletion)
def inventory():
    r,g=next(shapes())
    q=[]
    for j,(u,v) in enumerate(TIPS):
        x,y=physical([195,3701,1540,0,1.08,1128,1098],u,v)
        t,a=degrees(x,y,g)
        q.append([j+1,j+13-int(j>6),u,v,x,y,t,a,wrap(t-(290+j*20))])
    tbl('sun','n line u v x y theta radius residual',q)
def control():
    k=25000
    rand=np.random.default_rng(180017)
    out=[]
    U=np.stack([r[2] for r in schemes()])
    starts=np.array([v[1] for v in schemes()])
    mrg=np.array([j for j,v in enumerate(schemes()) if v[0]=='merge'])
    skp=np.array([j for j,v in enumerate(schemes()) if v[0]=='skip'])
    raw=next(v[2] for v in schemes() if v[0]=='merge' and v[1]==19)
    t=angles(next(shapes())[1],'middle')
    y0=wrap(t-290-raw)
    ratio=np.std(y0)/np.std(wrap(t-290-U[0]))
    for std in (0.,2.,3.,5.,8.):
        for style in ('regular','skip','joined'):
            ans=rand.integers(0,17,k)
            val=(U[skp[ans]] if style=='skip' else U[mrg[ans]] if style=='joined' else U[0][None,:])
            vals=val+std*rand.normal(size=(k,17))
            se=np.stack([np.std(a-vals,1) for a in U],1)
            best=mrg[se[:,mrg].argmin(1)]
            win=se.argmin(1)
            truth=skp[ans] if style=='skip' else mrg[ans] if style=='joined' else np.zeros(k,int)
            out.append([std,style,k,np.sum(starts[best]==ans+13),sum(win==truth),np.sum(np.isin(win,mrg)),
                        np.sum(se[np.arange(k),best]<=ratio*se[:,0]+1e-9),ratio])
    tbl('merge_control','sigma truth n forced correct joined at_least ratio',out)
if __name__=='__main__':inventory();data_all();control()

