from arith import *
x=np.load('symbol.npz')
p=x['p'];y=x['y']
def qn(p,y):
    lo=np.take_along_axis(p.cumsum(2)-p,y[...,None],2)[:,:,0]
    w=np.take_along_axis(p,y[...,None],2)[:,:,0]
    return np.sum(np.concatenate([np.ones((len(p),1)),w[:,:-1].cumprod(1)],1)*lo,axis=1)
q=qn(p,y)
clear=(q>.03)&(q<.145)&(q*256%1>.81)&(q*256%1<.84)
def snap(a,N,t,weight=1):
    used=(a>0)
    largest=a.argmax(2)
    if t<3:
        # largest remainder, start at 1 for observed
        pre=(N-weight*used.sum(2,keepdims=True))*a
        f=np.floor(pre) if t!=2 else np.rint(pre)
        out=f+weight*used
        miss=N-out.sum(2)
        if t==0:
            out+=(np.argsort(np.argsort(f-pre,axis=-1),axis=-1)<miss[...,None])
        if t in [1,2]:out[np.arange(len(out))[:,None],np.arange(out.shape[1]),largest]+=miss
    if t in [3,4,5]:
        pre=(N-weight*used.sum(2,keepdims=True))*a
        out=[np.floor,np.rint,np.ceil][t-3](pre.cumsum(2)+1e-8)
        out=np.diff(np.concatenate([out[:,:,:1]*0,out],axis=2),axis=2)+weight*used
    if t in [6,7,8,9]:
        out=np.maximum(used,[np.floor,np.rint][t%2](a*N))
        if t<8:out[np.arange(len(out))[:,None],np.arange(out.shape[1]),largest]+=N-out.sum(2)
        else:return out/out.sum(2,keepdims=True)
    return out/N
def quality(v):
    z=v*256%1*256
    k=z*256%1*256
    score=(np.abs(z-208.62)<.085).sum()
    return np.median(np.abs(z-208.62)),score,np.median(np.abs(k-208.68)),(abs(k-208.68)<1).sum()
if __name__=='__main__':
    print(clear.sum(),np.flatnonzero(clear))
    pa=p[clear,:26];ya=y[clear,:26]
    print(quality(qn(pa,ya)))
    out=[]
    for n in [2**k for k in range(10,22)]+[10000,50000,100000,1000000,65535]:
        for t in range(10):
            for m in ([0,1] if t<6 else [1]):
                vals=qn(snap(pa,n,t,m),ya)
                out.append((quality(vals),n,t,m))
    for k in sorted(out)[:16]:print(k)
