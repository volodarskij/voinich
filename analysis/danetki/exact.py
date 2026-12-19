"""Count sign flips via sorted sums of two sets. Re-evaluate the borderline I2."""
from pen import *
def signed_sums(v):
    x=np.array([0.])
    for a in v:x=np.r_[x+a,x-a]
    x.sort()
    return x
def count(v):
    v=np.asarray(v)
    n=len(v);a=signed_sums(v[:n//2]);b=signed_sums(v[n//2:])
    # All + signs must be included despite numerical precision.
    thresh=v.sum()-1.e-10
    k=len(a)*len(b)-int(np.searchsorted(b,thresh-a[::-1]).sum())
    return k,2**n
if __name__=='__main__':
    rows=bytag(read(B/'pen_details.tsv'))
    out=[]
    for tag in ['I2','I1','I6','I6distance']:
        for ch in ['green','background']:
            z=sum(float(r['weight']) for r in rows[tag])
            v=sums(rows[tag],lambda r:float(r[ch])/z)
            k,n=count(list(v.values()))
            out.append(dict(test=tag,channel=ch,clusters=len(v),k=k,n=n,p=k/n))
            print(out[-1],flush=True)
    save(B/'ink_exact.tsv',out)
