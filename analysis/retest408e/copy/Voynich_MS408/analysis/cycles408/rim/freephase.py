"""Relax the origin or one of the seven identifications. Rigid rotations."""
from fine import *
from skycheck import other
from itertools import combinations
IQ=np.array(list(combinations(range(7),2)))
def arc(z,ideal):
    # Length and midpoint of the shortest covering arc on the circle.
    r=np.sort((z-ideal)%360.,axis=1)
    gaps=np.diff(np.column_stack((r,r[:,0]+360.)),axis=1)
    i=np.argmax(gaps,1);j=np.arange(len(i))
    half=180-gaps[j,i]*.5
    central=(r[j,i]-half)%360.
    return half-15,central
def bounds(z,ideal,span):
    # Every pair fits in an arc of length w iff there is no pair forcing
    # larger (necessary, not sufficient for wide arcs). Include the
    # Lipschitz bound separately, valid even beyond a semicircle.
    val,phase=arc(z,ideal)
    lo=val-max(SPEED)*span
    for i,j in IQ:
        d=abs(angle(z[:,i]-ideal[i]-z[:,j]+ideal[j]))
        lo=np.maximum(lo,(d-(SPEED[i]+SPEED[j])*span)*.5-15)
    return val,phase,lo
def scan(z,t,ideal,depth=16):
    span=.5;best=181.;discard=181.;audit=[]
    for k in range(depth+1):
        val,phase,lo=bounds(z,ideal,span)
        i=val.argmin()
        if val[i]<best:
            best=val[i];jd0=t[i];q0=phase[i];where=z[i]
        active=lo<=best+1.e-8
        lower=min(lo.min(),discard)
        audit.append([k,len(z),span,active.sum(),lower,best])
        if k==depth:break
        if (~active).any():discard=min(discard,lo[~active].min())
        span/=2
        t=(t[active,None]+np.array([-span,span])).ravel()
        z=sample_dates(t)[0]
    delta=abs(angle(where-ideal-q0))-15
    assert abs(max(delta)-best)<1.e-8
    assert best-lower<=20*.5/(2**depth)+1.e-6
    y=other(jd0)
    return [format(jd0,'.10f'),date(jd0),lower,best,q0,arc(y[None,:],ideal)[0][0],*delta],audit
def directions():
    ph=rows('orientation')
    disk=[float(q['angle']) for q in rows('faces')]
    points={}
    for k,f in enumerate(rows('fit')[::-1]):
        key='Cologne' if k==0 else 'other'
        # Clockwise theta and true astronomical longitude have opposite
        # signs in the Cologne order, same in the reflected placement.
        sign=int(f['direction']);s=f['selected']
        points[(key,'sign')]=(target(k)+.5)*30.
        points[(key,'disk')]=np.array([sign*disk[s.index(i)] for i in PLANETS])
    points['Cologne','print']=-np.array([float(q['theta']) for q in rows('print_planets') if q['year']=='1500'])
    return points
def main():
    z,v=grid()
    logs=[];audit=[];partial=[];close=[];checks=[];bodies=[]
    for (label,cat),ideal in directions().items():
        dist=angle(ideal-ideal[3])
        for i in (4,5):
            d=abs(angle(z[:,i]-z[:,3]))
            # independent of where the longitude zero falls
            upper=d.max()+(SPEED[i]+SPEED[3])*.5
            bodies.append([label,cat,PLANETS[i],dist[i],d.max(),upper,max(0,(abs(dist[i])-upper)*.5)])
        for a,b in YEARS:
            live=(GRID>=jd(a))&(GRID<jd(b+1))
            goal=np.arange(7)
            row,detail=scan(z[live],GRID[live],ideal)
            item=[a,b,label,cat,*row];logs.append(item)
            print(a,label,cat,row[1],round(float(row[3]),4),round(row[4],2),flush=True)
            audit.extend([a,b,label,cat,*s] for s in detail)
        if cat!='sign':continue
        # Check exact or at least six colours/names under a non-rotated
        # zodiac and every integer rotation. Slice the daily grid if needed.
        for h in range(12):
            aim=ideal+h*30
            diff=abs(angle(z-aim))-15
            for drop in ['-']+(list(PLANETS) if h==0 else []):
                ids=[n for n,p in enumerate(PLANETS) if p!=drop]
                lower,upper=diff[:,ids]-SPEED[ids]*.5,diff[:,ids]
                ix=np.arange(len(z));span=.5
                t=GRID
                truncated=False
                for level in range(17):
                    lower=(upper-SPEED[ids]*span).max(1)
                    active=(lower<=0)
                    checks.append([label,h,drop,level,len(t),active.sum(),lower.min(),upper.max(1).min()])
                    if not active.any():break
                    exact=upper.max(1)<=0
                    if exact.any():
                        close.append([label,h,drop,date(t[exact][0]),level]);break
                    span/=2
                    t=(t[active,None]+np.array([-span,span])).ravel()
                    upper=abs(angle(sample_dates(t)[0][:,ids]-aim[ids]))-15
                else:truncated=True
                partial.append([label,h,drop,level,int(truncated),int(active.any() and exact.any()),lower.min(),upper.max(1).min()])
    table('free_phase','start stop model origin jd date lower_minus15 upper_minus15 rotation engine_minus15 '+' '.join(PLANETS),logs)
    table('free_search','start stop model origin level cells span kept lower upper',audit)
    table('partial_sky','model rotation drop level unresolved present lower sample',partial)
    table('partial_search','model rotation drop level cells kept lower sample',checks)
    table('other_sky','model rotation drop witness level',close)
    table('elongation','model basis planet separation daily_max loose_upper required_degrees_each',bodies)
if __name__=='__main__':main()
