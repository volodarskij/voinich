"""First-pass visual observations vs long bars obtained by contrast.
All angles clockwise from north in the fixed normalisation of geometry.py.
"""
from lines import *
import itertools
# The visual inventory is the original set after merging overlap. For a
# problem case do not pick the sample with the most convenient angle.
def condense():
    c=[]
    for j,s in enumerate(rows('raw'),1):
        a=float(s['angle'])
        dest=next((u for u in c if abs(u[0][1]-a)<2),None)
        if dest is None:c.append([]);dest=c[-1]
        dest.append((j,a,s))
    return sorted(c,key=lambda u:u[0][1])
def values():
    return np.array([np.mean([q[1] for q in box]) for box in condense()])
# Manual notes from tangent views, including uncertainty. Gap *following*
# a cap, not its affiliation. d = obliques/dashes or numerous paired dots,
# v = opposed chevrons, p = single pair, y = yellow wash (sometimes worn),
# b = light / indistinct, f = fold. '?' marks doubt, not an extra mark.
GAPS=('v y p y v y? d b? v p? y? d '
      'p y d b? p p d b d y? d b '
      'y p y p y p y p y? d? b? f '
      'p? y? v b p? d b d y b').split()
def radialmodels():
    yield 'rim',model()
    yield 'sectors',sector_model(0)
    yield 'free',sector_model(2)
    for i in range(4):yield str(i),model((i,))
def signed(d):return (d+180)%360-180
def membership():
    pack=[];a=values()
    assert len(GAPS)==len(a)==46
    p=rows('bars')
    for i,box in enumerate(condense()):
        key=[z for z in p if abs(signed(float(z['angle'])-a[i]))<1.5]
        sure=[z for z in key if abs(float(z['slope']))<=.35 and float(z['score'])>=9]
        x,y=polar(a[i],1178)
        delta=(a[(i+1)%len(a)]-a[i])%360
        pack.append([i+1,' '.join(str(k) for k,t,q in box),a[i],round(x),round(y),
                     ' '.join(q['tentative'] for k,t,q in box),
                     min(signed(float(q['first'])-a[i])+a[i] for _,_,q in box),
                     max(signed(float(q['last'])-a[i])+a[i] for _,_,q in box),
                     len(key),len(sure),' '.join(z['angle'] for z in sure),GAPS[i],delta])
    table('caps','cap survey angle x y eye left right peaks steep strokes after step',pack)
    print(len(a),np.sum([z[8]>=2 for z in pack]),np.sum([z[9]>=2 for z in pack]))
    print('step',np.round(np.percentile([z[-1] for z in pack if z[-2]!='f'],[0,25,50,75,100]),2))
    return pack
def estimate(L,R,step):
    # The rotating lines intersect each box iff the intervals for the
    # unknown phase have nonempty intersection.
    i=np.arange(len(L),dtype=float)
    lo=L-i*step;hi=R-i*step
    a=float(lo.max());b=float(hi.min())
    return [int(lo.argmax()),int(hi.argmin()),a,b,(a+b)/2,max(0.,(a-b)*.5)]
def bounds():
    c=values()
    out=[];D=2.
    for lab,geo in radialmodels():
        # A square covering in polar coordinates, greater than the drawing:
        # half-width 2 degrees = 41 px vs 13-30 px observed; +/-40 radially.
        angles=np.array([degrees(*polar(c+d,r),geo)[0] for d in (-D,D) for r in (1138.,1218.)])
        valid=signed(angles-c)+c
        for i in range(1,len(c)+1):
            if i==36:continue
            assert all(abs(float(signed(float(s[u])-c[i-1])))<D for k,a,s in condense()[i-1] for u in ['first','last'])
        for name,idx,step in [('all',list(range(24,32)),7.5),('starts',[24,26,28,30],15),
                              ('ends',[25,27,29,31],15),('midpoints',[24,26,28,30],15)]:
            b=valid[:,idx]
            if name=='midpoints':b=(b+valid[:,np.add(idx,1)])/2
            p=np.mean(b,0)
            for ext in [0.,.5,1.]:
                l=b.min(0)-ext;r=b.max(0)+ext
                i,j,*res=estimate(l,r,step)
                out.append([lab,name,ext,idx[0]+1,idx[-1]+1,p[0],p[-1],p[-1]-p[0],
                           r[-1]-l[0],(len(idx)-1)*step,idx[i]+1,idx[j]+1,*res])
    table('bounds','model class extra first last center1 center2 span max_span need left_id right_id max_left min_right phase short_per_side',out)
    for z in out:
        if z[0]=='rim' and not z[2]:print(z[1],*[round(x,3) for x in z[7:10]],round(z[-1],3))
    print('range extremes',max(z[8] for z in out if z[1]!='all'))
def fill():
    # Descriptive only. A spacing constraint from outside the fold is not
    # an observation of any missing marking.
    a=values()
    diff=(np.roll(a,-1)-a)%360
    gap=diff[35]
    tbl=[]
    for name,i in [('all',np.arange(46)!=35),('near',np.r_[30:35,36:41]),
                   ('near3',np.r_[32:35,36:39]),('SW',np.r_[24:31])]:
        v=diff[i];lo=v.min();hi=v.max()
        for n in range(0,12):
            step=gap/(n+1)
            tbl.append([name,n,46+n,gap,step,lo,np.median(v),hi,int(lo<=step<=hi),step-np.mean(v)])
        print(name,'hidden under strict bounds',[z[1] for z in tbl if z[0]==name and z[-2]])
    table('fold','sample hidden total angle spacing shortest median longest permitted difference',tbl)
def project(t,off,height=1178.,a=0,b=1):
    # Intersect a fitted ray in one coordinate frame with a target ring
    # in another one. Iteration compensates for the different centres.
    r=height
    for _ in range(7):
        x,y=polar(direction(t,off,r),r,sector_model(a))
        q,s=degrees(x,y,sector_model(b))
        r=r+height-s
    assert abs(s-height)<1.e-5
    return q
def lines():
    tab=[];spans=[]
    cap=values()
    g=photo()[:,:,1].astype(float)
    for j,s in enumerate(rows('tilted')):
        t=float(s['angle']);d=float(s['offset']);rank=int(s['rank'])
        r=np.arange(562,1002)
        u=direction(t,d,r)
        theta=u[:,None]+np.rad2deg(np.arange(-10,11)[None,:]/r[:,None])
        raw=sample(g,*polar(theta,r[:,None],sector_model()))
        z=(raw[:,2:7].mean(1)+raw[:,-7:-2].mean(1))*.5-raw[:,9:12].mean(1)
        tab.append([s['first'],rank,t,d,*[project(t,d,x) for x in (1150.,1178.,1206.)],
                    *[int((z>n).sum()) for n in (0,3,6,9)],*np.median(z.reshape(8,-1),1)])
    for start in range(0,len(tab),24):
        lines=sorted(tab[start:start+11],key=lambda z:z[2])
        for begin,end in zip(lines,lines[1:]+lines[:1]):
            left=begin[5];width=(end[5]-left)%360
            near=(cap-left)%360
            for pad in (0.,.5,1.,1.5,2.):
                idx=np.flatnonzero((near>pad)&(near<width-pad))
                pos=np.flatnonzero(((near+pad)%360<width+2*pad))
                spans.append([begin[0],pad,begin[2],end[2],left,end[5],width,len(idx),len(pos),
                              ' '.join(str(x+1) for x in idx),' '.join(str(x+1) for x in pos),
                              int(left>213 and left<230 or left>261 and left<280)])
    table('coverage','first rank theta d near middle far above0 above3 above6 above9 s1 s2 s3 s4 s5 s6 s7 s8',tab)
    table('sector_counts','first pad from to left right span min max certain possible fold',spans)
    for z in spans[:55:5]:print(round(z[4],2),'→',round(z[5],2),z[9])
if __name__=='__main__':
    membership();bounds();fill();lines()
