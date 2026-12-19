"""Shape recurrence measured without the transcriptions or reference boxes."""
from circles57 import *
from collections import Counter
import itertools
K=5760
TH=np.arange(K)*360./K
def geometry():
    _,c,m=next(models())
    with (H/'fitted_circles.tsv').open() as f:
        radii=np.array([float(z['radius']) for z in csv.DictReader(f,delimiter='\t')])
    return c,np.linalg.inv(m),radii.reshape(-1,2)[::-1]
def polar(angle,r,geom=None):
    if geom is None:geom=geometry()
    c,m,_=geom
    x,y=xy(angle,r,np.zeros(2))
    return c[0]+x*m[0,0]+y*m[0,1],c[1]+x*m[1,0]+y*m[1,1]
def ring_field(v,band=3):
    g=geometry();a,b=g[2][band-2]
    rad=np.arange(np.ceil(a)+6,np.floor(b)-6)
    return sample(v,*polar(TH[None,:],rad[:,None],g))
def contrast(a):
    # No estimation of glyph boundaries here.
    return box(a,16)-box(a,1)
def frequencies(v):
    rows=[]
    for band in range(2,6):
        x=ring_field(v,band)
        for floor in (8,12,16,20,24):
            y=np.clip(x-floor,0,40)
            for k in (1,4,8):
                mass=np.stack([z.mean(0) for z in np.array_split(y,k)])
                power=(np.abs(np.fft.rfft(mass))**2).sum(0)[1:33]
                norm=power.sum()
                for rank,idx in enumerate(np.argsort(-power),1):
                    rows.append([band,floor,k,rank,idx+1,power[idx]/norm])
    table('frequency','band floor radial_bins rank cycles share_1_32',rows)
def segment(y,minimum,span):
    active=np.where(y.sum(0)>=minimum)[0]
    gaps=np.flatnonzero((np.roll(active,-1)-active)%K>span+1)
    if not len(gaps):return []
    intervals=[]
    for i,j in zip(np.roll(gaps,1),gaps):
        start=active[(i+1)%len(active)];end=active[j]
        if end<start:end+=K
        area=int(y[:,np.arange(start,end+1)%K].sum())
        if area>=40:intervals.append((int(start),int(end),area))
    return intervals
def descriptor(x,ranges):
    # 8 radial by 12 angular cells (~10x10 sensors).
    # Common physical width 120 with no rescaling of the individual marks.
    items=[]
    for a,b,*_ in ranges:
        mid=(a+b)//2
        t=np.arange(mid-60,mid+60)
        z=x[:,t%K]*((t>=a)&(t<=b))
        p=np.stack([r.mean(0) for r in np.array_split(z,8)])
        items.append(p.reshape(8,12,10).mean(2).ravel())
    v=np.sqrt(np.maximum(np.array(items),0))
    return v/np.maximum(np.linalg.norm(v,axis=1,keepdims=True),1.e-10)
def measure(v):
    sim=v@v.T
    i=np.arange(len(v));k=np.arange(1,len(v)//2+1)
    return sim,sim[i,(i+k[:,None])%len(v)].mean(1)
def analyse(x):
    out=[];scores=[];places=[]
    for floor,n,w in itertools.product((12,15,18,21,24),(2,4),(4,8,12,16,20,24)):
        y=x>floor
        q=segment(y,n,w);a=descriptor(y,q);sim,s=measure(a)
        key=(floor,n,w)
        places.extend([(*key,i+1,p/16,l/16,m) for i,(p,l,m) in enumerate(q)])
        peak=np.argmax(s)+1
        scores.extend([(*key,len(q),i+1,v) for i,v in enumerate(s)])
        out.append([*key,len(q),peak,max(s),np.median(s),s[16] if len(s)>=17 else '',1+int(sum(s>s[16])) if len(s)>=17 else ''])
    table('segment','floor minimum gap count best score median lag17 rank17',out)
    table('autocorr','floor minimum gap count lag score',scores)
    table('angular_parts','floor minimum gap index first_deg last_deg points',places)
    print(Counter(r[4] for r in out))
    print(Counter(r[3] for r in out))
def run():
    v,_=photos('f57');v=contrast(v)
    frequencies(v)
    analyse(ring_field(v))
if __name__=='__main__':run()
