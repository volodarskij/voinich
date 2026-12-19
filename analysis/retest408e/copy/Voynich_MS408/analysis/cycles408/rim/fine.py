"""Bounds on the nearest simultaneous placement in the prescribed seven signs."""
from ephem import *
def displacement(z,goal):
    return abs(angle(z-(goal+.5)*30))-15
def refine(z,t,goal,speed=SPEED,depth=18):
    span=.5
    cell=displacement(z,goal)
    exact=cell.max(1)
    cand=exact.argmin()
    opt=float(exact[cand]);at=float(t[cand])
    bounds=[];discard=np.inf
    for k in range(depth+1):
        # For every continuous time within this interval, the distance
        # to a fixed arc can fall only by omega * radius of time window.
        v=cell.max(1)
        ix=v.argmin()
        if v[ix]<opt:opt=float(v[ix]);at=float(t[ix])
        lo=(cell-speed[None,:]*span).max(1)
        live=(lo<=opt+1.e-8)
        if (~live).any():discard=min(discard,lo[~live].min())
        bounds.append([k,2*span,len(t),live.sum(),min(discard,lo.min()),opt,format(at,'.10f')])
        if k==depth:break
        span/=2
        t=(t[live,None]+np.array([-span,span])).ravel()
        cell=displacement(sample_dates(t)[0],goal)
    return at,opt,min(discard,lo.min()),bounds
def verify_inside(z,t,goal,depth=18):
    # Split only intervals touching any boundary, conservatively.
    intervals=[];records=[]
    span=.5
    for k in range(depth+1):
        d=displacement(z,goal);lo=(d-SPEED[None,:]*span).max(1);hi=(d+SPEED[None,:]*span).max(1)
        inner=hi<0;uncertain=(lo<=0)&(~inner)
        records.append([k,span*2,len(t),inner.sum(),uncertain.sum()])
        intervals.extend((q-span,q+span,1) for q in t[inner])
        if not uncertain.any():break
        if k==depth:
            intervals.extend((q-span,q+span,0) for q in t[uncertain])
            break
        span/=2
        t=(t[uncertain,None]+np.array([-span,span])).ravel()
        z=sample_dates(t)[0]
    out=[]
    for a,b,j in sorted(intervals):
        if out and out[-1][1]==a and out[-1][2]==j:out[-1][1]=b
        else:out.append([a,b,j])
    return records,out
def run():
    z,v=grid()
    allbest=[];solutions=[];history=[];stats=[];full=[]
    for a,b in YEARS:
        mask=(GRID>=jd(a))&(GRID<jd(b+1))
        for k,tag in enumerate(('Cologne','other')):
            goal=target(k)
            t,s,m,r=refine(z[mask],GRID[mask],goal)
            assert m<=s+1.e-8 and s-m<=20/2**19+1.e-7
            w,ra=states(t)
            d=displacement(np.array(w),goal)
            assert abs(max(d)-s)<1.e-8
            print(a,tag,date(t),m,s,'errs',np.round(d,2),flush=True)
            allbest.append([a,b,tag,date(t),format(t,'.10f'),m,s,PLANETS[int(d.argmax())],*w,*d])
            history.extend([[a,b,tag,*row] for row in r])
            records,hits=verify_inside(z[mask],GRID[mask],goal)
            stats.extend([[a,b,tag,*line] for line in records])
            solutions.extend([[a,b,tag,date(x),date(y),format(x,'.10f'),format(y,'.10f'),inside,24*(y-x)] for x,y,inside in hits])
            assert (m>0)==(not hits)
            if (a,b)==YEARS[0]:
                for i,p in enumerate(PLANETS):
                    subset=displacement(z,goal)
                    subset[:,i]=-np.inf
                    idx=subset.max(1)
                    full.append([tag,p,idx.min(),date(GRID[idx.argmin()]),sum(idx<=0)])
    table('best_date','start stop model time jd lower upper planet '+' '.join(PLANETS)+' '+' '.join('d'+c for c in PLANETS),allbest)
    table('minimization','start stop model depth duration n kept lower upper jd',history)
    table('checks_sky','start stop model depth duration n inside uncertain',stats)
    table('solutions','start stop model first last begin_jd end_jd proven hours',solutions)
    table('omission','model ignored lowest time days',full)
if __name__=='__main__':run()
