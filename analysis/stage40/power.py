"""Parametric exercise. Use paired design of the real book, but no true key as input to attack()."""
from four import *
from functools import lru_cache

@lru_cache(None)
def binom(n,k):
    return min(1.,2*sum(math.comb(n,i) for i in range(k+1))/2**n)
def contrasts(x,y,g):
    # Axes: sheet or all, left and right prefix (independent of state coding).
    hist=np.bincount(g*16+x*4+y,minlength=6*16).reshape(6,4,4)
    h=np.concatenate([hist.sum(axis=0,keepdims=True),hist])
    a=h.sum(2)[:,:,None]-h
    b=h.sum(1)[:,None,:]-h
    return a,b

def attack(x,y,g):
    a,b=contrasts(x,y,g)
    tails=np.array([binom(int(m+n),int(min(m,n))) for m,n in zip(a.flatten(),b.flatten())]).reshape(a.shape)
    # permutations give decoded y as a function of its transmitted index
    p=np.minimum(1.,28*tails.min(axis=0)[perms,np.arange(4)].min(axis=1))
    u=((a-b)**2/np.maximum(a+b,1))[1:].sum(axis=0)
    cost=u[perms,np.arange(4)].sum(axis=1)
    return p,cost
def experiment(v,mode,reps=500):
    pairs=make(v,mode);n=len(pairs)
    x,y=np.array([(index(a),index(b)) for a,b in pairs]).T
    g=np.array([int(a.sheet[1:])-1 for a,b in pairs])
    pp,cc=attack(x,y,g)
    details=[dict(mode=mode,n=n,perm=''.join(map(str,k)),bound=p,loss=round(cost,5)) for p,k,cost in zip(pp,perms,cc)]
    hist=np.bincount(g*16+x*4+y,minlength=96).reshape(6,4,4)
    px=hist.sum(2)+1;py=hist.sum(1)+1
    cu=lambda p:(p/p.sum(axis=1,keepdims=True)).cumsum(axis=1)[g]
    rng=np.random.default_rng(40321)
    def draw(p):return (rng.random((n,1))>p).sum(axis=1)
    out=[]
    for kind in ('key','independent','flat','same-margins'):
        count=Counter()
        for i in range(reps):
            key=rng.integers(len(perms))
            prob=cu(px if kind!='flat' else np.ones_like(px))
            l=draw(prob)
            if kind=='same-margins':
                l=x.copy();r=y.copy()
                for j in np.unique(g):
                    r[g==j]=rng.permutation(y[g==j])
            elif kind=='independent':
                r=draw(cu(py))
            else:
                r=np.argsort(perms[key])[draw(prob)]
            p,cost=attack(l,r,g)
            est=np.argmin(cost)
            count['reject_all']+=p.max()<.05
            count['remaining']+=(p>=.05).sum()
            if kind in ('key','flat'):
                count['reject_true']+=p[key]<.05
                count['key_found']+=est==key
                # Recover the withheld symbol stream on an independent draw.
                raw=draw(prob)
                sent=np.argsort(perms[key])[raw]
                count['recovery']+=(perms[est][sent]==raw).mean()
        out.append(dict(mode=mode,n=n,kind=kind,reps=reps,excluded=int(count['reject_all']),admissible=count['remaining']/reps,reject_true=count.get('reject_true',''),key_found=count.get('key_found',''),recovery=round(count['recovery']/reps,5) if 'recovery' in count else ''))
    return out,details

if __name__=='__main__':
    _,a,v=next(data('ZL'));tab=[];details=[]
    for mode in ('one','row','more','loose'):
        y,z=experiment(v,mode)
        tab.extend(y);details.extend(z)
    write(B/'power.tsv',tab);write(B/'exact.tsv',details)
