"""Exact angular tests for f57v in degrees. No assumption of the zero or first ray."""
from borders import *
def observations(p,c,m):
    left,right=at_points(p,c,m).T
    l=np.rad2deg(np.unwrap(np.deg2rad(left)))
    return l,l+(right-left)%360
def samples():
    p,_,_,_=endpoints()
    for k,c,m in models():
        yield k,*observations(p,c,m)
        yield k+'_round',*observations(p,c,np.eye(2))
    yield 'old_centre',*observations(p,C0,np.eye(2))
    a,w=start()
    mid=np.rad2deg(np.unwrap(np.deg2rad(a)))
    yield 'old_mask',mid-w/2,mid+w/2
    _,c,m=next(models())
    l,h=observations(p,c,m)
    yield 'more_05',l-.5,h+.5
    yield 'more_10',l-1,h+1

def overlaps(a,b,epsilon):
    # With closed intervals a count need only be evaluated at a left endpoint.
    return int(np.max(np.sum((a[:,None]-epsilon<=a[None,:]-epsilon+1.e-10)&(a[None,:]-epsilon<=b[:,None]+epsilon+1.e-10),axis=0)))
def assignment(l,r,idx,m):
    step=360/m
    a=l-step*idx;b=r-step*idx
    need=max(0,(max(a)-min(b))/2)
    phi=(max(a)+min(b))/2
    center=(a+b)/2
    k=(min(center)+max(center))/2
    dist=np.maximum(0,np.maximum(a-phi,phi-b))
    assert abs(max(dist)-need)<1.e-7
    return [step,phi%360,need,need/step,overlaps(a,b,0),overlaps(a,b,step/4),len(a),
            max(abs(center-k)),np.median(abs(center-k)),np.sqrt(np.mean((center-center.mean())**2))],dist
def fixed(l,r):
    n=len(l);base=np.arange(n)
    yield 'equal',0,l,r,base,n
    for j in range(17):
        inc=(base%17==j).astype(int)
        idx=np.arange(72)
        yield 'double',j+1,np.repeat(l,1+inc),np.repeat(r,1+inc),idx,72
        yield 'skip_after',j+1,l,r,base+np.r_[0,np.cumsum(inc)[:-1]],72

def free(l,r,m,doubled):
    """Minimax increasing assignment. At most two ticks per group for doubled.

    Each assignment has A = max(left[i]-step*first_tick[i]). Try each
    candidate for A. For this cap, earlier allowable ticks have larger upper
    bounds. The componentwise earliest assignment thus maximizes min(upper).
    Offset s[i] = first_tick[i]-i never decreases, starts at 0. For doubled
    it increases by at most one with s[n]=m-n. These inequalities are closed
    under componentwise minimum. Their least solution is the forward running
    maximum followed by the backward envelope if doubling.
    """
    step=360/m;n=len(l);extra=m-n
    a=l-step*np.arange(n);b=r-step*np.arange(n)
    caps=(a[:,None]-step*np.arange(extra+1)).reshape(-1)
    need=np.ceil((a[None,:]-caps[:,None])/step-1e-10).astype(int)
    s=np.maximum.accumulate(np.maximum(0,need),axis=1)
    # Check before appending the fixed endpoint. A last group's offset
    # larger than extra would otherwise allocate zero ticks to that group.
    s=s[s[:,-1]<=extra]
    if doubled:
        s=np.column_stack([s,np.full(len(s),extra)])
        for k in range(n-1,-1,-1):s[:,k]=np.maximum(s[:,k],s[:,k+1]-1)
    s=s[s[:,0]==0]
    assert np.all(np.diff(s,axis=1)>=0)
    upper=b-step*(s[:,1:] if doubled else s)
    lower=a-step*s[:,:n]
    loss=np.maximum(0,(lower.max(axis=1)-upper.min(axis=1))/2)
    best=int(np.argmin(loss))
    z=s[best]
    if doubled:
        assert np.all(np.diff(z)<=1)
        q=np.repeat(np.arange(n),1+np.diff(z))
        L,R,I=l[q],r[q],np.arange(m)
    else:
        L,R,I=l,r,np.arange(n)+z
    vals,dist=assignment(L,R,I,m)
    assert abs(vals[2]-loss[best])<1e-7
    ticks=z if doubled else np.r_[z,extra]
    return vals,dist,','.join(str(k+1) for k,v in enumerate(np.diff(ticks)) for _ in range(v))

def main():
    report=[];records=[]
    for src,l,r in samples():
        assert len(l)==68 and np.all(r>l) and np.all(l[1:]>l[:-1])
        for method,i,L,R,I,m in fixed(l,r):
            vals,dist=assignment(L,R,I,m)
            report.append([src,method,i,*vals])
            if src=='pair' and i in (0,10,14):
                slot=(np.repeat(np.arange(68),1+(np.arange(68)%17==i-1).astype(int)) if method=='double' else np.arange(68))
                for q,k in enumerate(I):
                    records.append([method,i,1+slot[q],k+1,L[q],R[q],(vals[1]+vals[0]*k)%360,dist[q]])
        for doubled in (False,True):
            vals,dist,repeat=free(l,r,72,doubled)
            report.append([src,'free_double' if doubled else 'free_skip',repeat,*vals])
    table('scale','measure method position step phase minimax in_steps exact quarter N middle_max middle_med middle_rms',report)
    table('rays57','method position number tick start end ray error',records)
if __name__=='__main__':main()
