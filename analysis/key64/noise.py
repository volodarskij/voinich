"""I.i.d. replacement noise integrates over every clean letter at each position."""
from linguistic import *
def disturb(t,k,n,p):
    x=t.reshape((k,)*n).astype(np.float64)
    for axis in range(n):
        x*=1-p
        x+=x.sum(axis=axis,keepdims=True)*(p/(k*(1-p)))
    assert np.isclose(t.sum(),x.sum(),rtol=1e-8)
    return x.ravel()
def test():
    rng=np.random.default_rng(6014)
    for n in range(1,6):
        k=4;h=rng.integers(0,3351,k**n)
        noisy=disturb(h,k,n,0.15)
        m=np.identity(k)*.85+.15/k;z=m
        for i in range(1,n):z=np.kron(z,m)
        assert np.allclose(z@h,noisy)
    print('Kronecker product checks for orders 1 to 5')
def additional():
    test()
    with (B/'models/noise.bin').open('wb') as f:
        for tag in ORDER:
            abc=ALPH[tag];k=len(abc)
            tr,_=corpora()[tag];x=encode(abc,'|'.join(t for name,t in tr))
            p=np.full(k,1/k)
            for n,alpha in enumerate((2,6,9,12,16),1):
                obs=histogram(x,k,n)
                counts=disturb(obs,k,n,0.15)+alpha*(p if n==1 else np.tile(p,k))
                p=counts/np.repeat(counts.reshape(-1,k).sum(axis=1),k)
            logp=np.log2(p).astype(np.float32)
            logp.tofile(f);np.save(B/f'models/{tag}_15.npy',logp)
if __name__=='__main__':additional()
