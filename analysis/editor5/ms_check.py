"""Checks on contrast choices, the three lower minims, and spatial resolution."""
from ms_spectrum import *
def robust(mats):
    results=[]
    for g,target in (('n','426'),('sh','427')):
        regs=[(row,c) for row,c in mats if row['g']==g]
        for radius in (-3,0,3):
            pad=32-radius
            for cut in (.15,.22,.30):
                for q in (50,70,85,95):
                    scores={}
                    for row,c in regs:
                        a=c[1,pad:-pad,pad:-pad];a=a[a>cut]
                        if len(a)>10:scores[row['j']]=float(np.percentile(a,q))
                    results.append(dict(g=g,expand=radius,cut=cut,q=q,value=round(scores[target],5),rank=1+sum(v>scores[target] for v in scores.values()),N=len(scores)))
    return results
def lower(mats):
    """16–24 profiles per downstroke. Saturation or a shoulder is not an isolated second line."""
    result=[];profiles=[]
    for (j,a,b,s0,s1) in [(424,25,34,6,25),(425,66,85,6,29),(426,107,130,6,26)]:
        row,c=next((r,z)for r,z in mats if r['j']==str(j))
        slope=(b-a)/35
        t=np.arange(-13,14)[:,None]/np.sqrt(1+slope**2);p=np.arange(-1,2)[None,:]/np.sqrt(1+slope**2)
        for weak in (.15,.2,.26):
            peaks=[]
            for y in range(s0,s1+1):
                u=672+a+y*slope-int(row['u'])+32
                v=4080+y-int(row['v'])+32
                section=cv.remap(c.transpose(1,2,0),(u+t+slope*p).astype('float32'),(v-slope*t+p).astype('float32'),cv.INTER_LINEAR).mean(1).T
                d,i,q,k=multi(section,weak)
                peaks.append(d)
                if weak==.2:
                    for m,z in enumerate(section.T):
                        profiles.append(dict(j=j,y=y,z=m-13,**{f'b{b}':round(z[k],5) for k,b in enumerate(BANDS)}))
            for dep in (.15,.3,.45):
                hit=[d>=dep for d in peaks]
                result.append(dict(j=j,weak=weak,drop=dep,N=len(hit),n=sum(hit),run=longest(hit)))
    return result,profiles
def power():
    # Use one-dimensional measurements only, not a reconstruction of this manuscript.
    # Place a Gaussian second peak alongside the observed primary peak in a 1D instrument signal.
    rows=read(OUT/'arc.tsv')
    x=np.arange(-16,17);base=np.array([[float(r['b'+str(k)])for k in BANDS]for r in rows]).reshape(-1,33,7).transpose(0,2,1)
    runs=[]
    for offset in (0,4,8,12,16,20):
        for height in (.15,.25,.40):
            for width in (2.,4.):
                out=[]
                for curve in base:
                    # Preserve the signal for -16..16, extend the numerical background at one end.
                    a=np.pad(curve,((0,0),(0,17)),mode='edge')
                    extra=height*np.exp(-.5*((np.arange(a.shape[1])-16-offset)/width)**2)
                    q=a+(1-np.clip(a,0,1))*extra[None,:]
                    d,i,t,j=multi(q,.2)
                    out.append(d>=.30)
                runs.append(dict(separation=offset,extra=height,sigma=width,N=len(out),n=sum(out),run=longest(out)))
    return runs
def run():
    mats=list(load())
    write(OUT/'spectra_robust.tsv',robust(mats))
    res,p=lower(mats)
    write(OUT/'minims.tsv',res);write(OUT/'minim_profiles.tsv',p)
    write(OUT/'spectra_power.tsv',power())
if __name__=='__main__':run()
