"""Independent exact checks and matched positive controls for the angle criterion."""
from scale import *
import itertools
def brute(l,r,m,dbl):
    n=len(l);h=m-n
    if dbl:
        which=itertools.combinations(range(n),h)
    else:
        which=itertools.combinations_with_replacement(range(n),h)
    best=np.inf
    for chosen in which:
        reps=np.bincount(chosen,minlength=n)
        if dbl:
            k=np.repeat(np.arange(n),1+reps)
            a=l[k];b=r[k];idx=np.arange(m)
        else:
            a=l;b=r;idx=np.arange(n)+np.r_[0,np.cumsum(reps)[:-1]]
        u=a-idx*360/m;v=b-idx*360/m
        best=min(best,max(0,(u.max()-v.min())/2))
    return best
def sanity():
    rng=np.random.default_rng(81407)
    runs=0
    for n in (3,5,8,11):
        for h in range(1,4):
            for _ in range(12):
                mid=np.sort(rng.uniform(0,360,n))
                w=rng.uniform(1,35,n)
                for dbl in (False,True):
                    est=free(mid-w,mid+w,n+h,dbl)[0][2]
                    ref=brute(mid-w,mid+w,n+h,dbl)
                    assert abs(est-ref)<1.e-8,(n,h,ref,est)
                    runs+=1
    return runs
def controls():
    k=0;bad=0;results=[];rng=np.random.default_rng(1772)
    src,l,r=next(samples())
    w=(r-l)/2
    idx=np.arange(len(w))
    inc=(idx%17==13).astype(int)
    # Fixed angular widths measured on the photos. Defining the 14th group
    # to be centred over two ticks is possible: half-width is always > 2.5.
    assert w[inc==1].min()>2.5
    for n in (68,72):
        step=360/n
        center=idx*step if n==68 else (idx+np.r_[0,np.cumsum(inc)[:-1]]+inc*.5)*step
        for amplitude in (0.,.125,.25,.5,1.):
            for t in range(100):
                expected=center+rng.uniform(-amplitude,amplitude,len(w))*step+rng.uniform(0,360)
                a,b=expected-w,expected+w
                k+=1
                if n==68:val=assignment(a,b,idx,n)[0][2]
                else:
                    I=np.repeat(idx,1+inc)
                    val=assignment(a[I],b[I],np.arange(n),n)[0][2]
                z=free(a,b,72,False)[0][2] if n==72 else val
                assert z<=val+1e-8
                if amplitude<=.25 and val>step/4+1e-8:bad+=1
                results.append([n,amplitude,t,val,z,int(val<=step/4+1.e-8),int(z<=step/4+1.e-8)])
    table('scale_controls','n amplitude run fixed_minimax free_minimax fixed_accept free_accept',results)
    assert bad==0
    return k
def bounds():
    report=[]
    for src,l,r in samples():
        for i,j,H,group in ((49,59,50,'free72'),(18,59,215,'double14'),(18,59,360*41/68,'equal68')):
            separation=r[j-1]-l[i-1]
            need=(H-separation)/2
            report.append([src,group,i,j,H,l[i-1]%360,r[j-1]%360,separation,need])
            if src=='pair':
                vals=free(l,r,72,False)[0] if group=='free72' else next(assignment(L,R,I,m)[0] for method,k,L,R,I,m in fixed(l,r) if (method,k)==(('double',14) if group=='double14' else ('equal',0)))
                assert abs(need-vals[2])<1e-7
            assert need>1.33
    table('bounds57','measure grid start end required left right available slack_one_end',report)
if __name__=='__main__':
    print(sanity(),'brute-force comparisons')
    print(controls(),'positive controls and perturbed cases')
    bounds()
