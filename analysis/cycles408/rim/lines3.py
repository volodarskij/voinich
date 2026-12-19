"""Registration of the three lines beneath f67r2. Positions in Yale 1006194."""
from geometry import *
import json,itertools,math
from core import data
def source():
    t=json.loads((H.parent/'concordance.json').read_text())['rows']
    r={int(k.split('.')[1]):z for k,t,u,v,b,z in t if k.startswith('f67r2.')}
    return {i:r[i] for i in (72,73,74)}
def gaps():
    # These are simply transcription boxes, not hand-inferred glyph widths.
    table1=[]
    txt={k:[] for k in ('wide','ZL','IT')}
    by=source()
    for i,b in by.items():
        for j,(t,u) in enumerate(zip(b,b[1:]),1):
            l=t[2][2];r=u[2][0]
            an1=degrees(l,(2748,2831,2934)[i-72])[0]
            an2=degrees(r,(2748,2831,2934)[i-72])[0]
            angle=180-(an1+an2)/2
            skip0=(i==73 and j==2)
            skip1=(i==73 and j in (2,9)) or (i==74 and j==12)
            table1.append([i,j,t[0],u[0],l,r,r-l,(l+r)/2,angle,int(not skip0),int(not skip1),int(r-l>=22)])
            for k,v in zip(('ZL','IT','wide'),table1[-1][-3:]):
                if v:txt[k].append(table1[-1])
    table('gaps','line after end start left right width x angle ZL IT wide',table1)
    for ed in ['ZL','IT']:
        d=data(ed)
        for i in by:
            assert len(d['f67r2.'+str(i)][2].split('.'))==1+sum(z[0]==i for z in txt[ed])
    return txt
def translate(z,coord,by,skip=0):
    x=(z[7]-2715)/2140
    if coord=='angle':return (z[8]+35)/75
    if coord=='x':return x
    b=by[z[0]]
    if coord=='body':return (z[7]-b[0][2][0])/(b[-1][2][2]-b[0][2][0])
    raise ValueError
K=4096
def lagprofile(a,b,sd):
    # Unit kernel at every pair of gaps centred on the shift aligning them.
    # Grid FFT of a circularly smoothed histogram with linear interpolation.
    d=((a[:,None]-b[None,:]).ravel()*K)%K
    u=d.astype(int);v=d-u
    w=np.bincount(u,1-v,minlength=K)+np.bincount((u+1)%K,v,minlength=K)
    x=np.arange(K)/K
    kernel=np.exp(-.5*(np.minimum(x,1-x)/sd)**2)
    return np.fft.irfft(np.fft.rfft(w)*np.fft.rfft(kernel),K)
def hits(a,b,sd):
    x=a[:,None]-b[None,:]
    return np.sum(np.exp(-.5*((x+.5)%1-.5)**2/sd**2))
def tests():
    by=source()
    txt=gaps();output=[];combined=[];freq=[];fs=[]
    rng=np.random.default_rng(671274)
    for ed in ('ZL','IT','wide'):
        for coord in ('x','body','angle'):
            for trim in (0.,.07):
                r={i:np.array([translate(z,coord,by) for z in txt[ed] if z[0]==i and trim<translate(z,'x',by)<1-trim]) for i in by}
                if not trim:
                    t=np.arange(1,31)
                    v=np.array([np.mean(np.exp(2j*np.pi*t[:,None]*r[i][None,:]),1) for i in r])
                    vals=np.abs(v.mean(0))**2
                    ix=np.argsort(-vals,kind='stable')
                    for j in ix:freq.append([ed,coord,int(t[j]),vals[j],*list(abs(v[:,j])**2)])
                    fs.append([ed,coord,*(ix[:3]+1),vals[ix[0]],int(1+sum(vals>vals[11])),vals[11]])
                for scale in (10,20,35):
                    sd=scale/2140
                    stats=[]
                    for p,q in itertools.combinations(r,2):
                        z=lagprofile(r[p],r[q],sd)
                        value=hits(r[p],r[q],sd)
                        assert abs(z[0]-value)<.01
                        best=int(np.argmax(z))
                        output.append([ed,coord,trim,scale,p,q,len(r[p]),len(r[q]),value,z.mean(),z.max(),round(((best/K+.5)%1-.5)*2140,1),np.mean(z>=z[0]-1.e-8)])
                        stats.append(z)
                    s,t,u=stats
                    score=sum(x[0] for x in stats)
                    # Independent rotation of lines two and three. Sign of
                    # the relative lag for the last two is shift3-shift2.
                    i,j=rng.integers(0,K,size=(2,19999));control=s[i]+t[j]+u[(j-i)%K]
                    combined.append([ed,coord,trim,scale,*(len(r[i]) for i in r),score,float(np.mean(control)),float(np.std(control)),int((control>=score-1.e-8).sum()),(1+int((control>=score-1.e-8).sum()))/20000])
    table('pair_align','scheme axis trim scale a b na nb observed average maximum lag ge',output)
    table('joint_align','scheme axis trim scale na nb nc observed average sd ge p',combined)
    table('gap_period','scheme axis number joint top red bottom',freq)
    table('gap_leaders','scheme axis peak second third fraction rank12 frac12',fs)
    for z in combined:
        if z[1]=='x' and z[3]==20:print(*z[:7],*[round(q,4) for q in z[7:]])
    print('min',min(z[-1] for z in combined),'max',max(z[-1] for z in combined))
def grid():
    # Can ALL eleven internal boundaries of 12 evenly spaced cells fit in
    # the nominated gaps? Estimate the best maximin width of a strip for
    # unknown positive period. A[i]-i*d <= phase <= B[i]-i*d for all i
    # max lower minus min upper is the upper envelope of affine terms.
    # For 12-13 words allow *any* subset of 11 gaps.
    ed=gaps()
    allout=[];bestout=[]
    for lab in ('ZL','IT'):
        for ln in (72,73,74):
            pair=[v[4:6] for v in ed[lab] if v[0]==ln]
            results=[]
            for ix in itertools.combinations(range(len(pair)),11):
                P=np.array([pair[k] for k in ix],float)
                A,B=P.T
                alpha=(A[:,None]-B[None,:]).ravel()
                t=np.arange(len(A))
                beta=(t[None,:]-t[:,None]).ravel()
                arg=np.array([[a,b] for a,b in itertools.combinations(range(len(A)),2)])
                i,j=arg.T
                opts=np.r_[0,(A[j]-A[i])/(j-i),(B[j]-B[i])/(j-i)]
                cost=(alpha[:,None]+beta[:,None]*opts[None,:]).max(0)
                d=opts[cost.argmin()]
                l=A-t*d;r=B-t*d
                x=(l.max()+r.min())*.5;dev=max(0,(l.max()-r.min())*.5)
                residual=np.maximum(A-(x+t*d),x+t*d-B)
                assert np.isclose(residual.max(),cost.min()/2)
                results.append([lab,ln,len(pair),' '.join(str(k+1) for k in ix),d,x,dev,ix[l.argmax()]+1,ix[r.argmin()]+1])
            allout+=results
            if results:bestout.append(min(results,key=lambda z:z[6]))
            else:bestout.append([lab,ln,len(pair)]+['']*6)
    table('grid_options','scheme line gaps subset step origin need left right',allout)
    table('grid_best','scheme line gaps subset step origin need left right',bestout)
def obstacle():
    # Three visible ink strokes suffice, without any inherited word boxes.
    # x1 is in the first letter of ytalchos, x2 in its final sign, x3
    # in the beginning of okey. Any boundary just before ytalchos must
    # lie left of x1. The next is right of x2, the last left of x3.
    pts=[4401,4593,4728]
    a,b,c=pts
    g=photo()[2690:2795,4200:4850,1]
    out=[]
    for hi,lo in itertools.product((12,20,25),(1,2,3)):
        m=(box(g,hi)-box(g,lo))[30:80]
        for j,x in enumerate(pts):
            z=m[:,x-4200]
            n=int(z.argmax())
            out.append([hi,lo,j+1,x,2720+n,z[n],np.sort(z)[-6:].mean(),(z>14).sum()])
    table('ink','background smooth stroke x y peak top6 dark',out)
    out=[]
    for extra in (0,5,10,14,15,20):
        left=b-a-2*extra;right=c-b+2*extra
        out.append([extra,left,right,left-right,int(left>right)])
    table('obstacle','error minimum maximum contradiction rules_out',out)
    # How much of this difficulty is near the uneven right edge?
    out=[]
    spaces=gaps()['ZL']
    for ln in (72,73,74):
        g=[v[4:6] for v in spaces if v[0]==ln]
        for count in range(3,14):
            if len(g)<count:break
            A,B=np.array(g[:count]).T
            i,j=np.triu_indices(count,1)
            opts=np.r_[0,(A[j]-A[i])/(j-i),(B[j]-B[i])/(j-i)]
            S=np.arange(count)
            cost=(A[None,:]-opts[:,None]*S).max(1)-(B[None,:]-opts[:,None]*S).min(1)
            out.append([ln,count,opts[cost.argmin()],max(cost.min()/2,0)])
    table('prefix','line gaps step need',out)
def main():tests();grid();obstacle()
if __name__=='__main__':main()
