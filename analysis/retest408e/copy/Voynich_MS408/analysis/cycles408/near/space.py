"""How much room for frames on the exposed surface of f67v1?"""
from geometry67 import *
from collections import Counter
# Approximate endpoints where the short side of each box crosses its axis.
# Original measurement view is point(195), edge-to-edge.
ENDS=[(174,305,271,198),(293,175,432,97),(475,84,659,53),(692,57,892,112),
      (922,135,1068,249),(1083,278,1185,459),(1172,891,1072,1054),
      (1047,1081,885,1193),(853,1209,665,1255),(635,1258,430,1227),
      (399,1192,230,1083),(214,1057,106,878)]
true=np.array([i not in (13,20,21,28,29) for i in range(13,30)])
def edges():
    im=photo(195)[:,:,1].astype(float)
    hist=[];sides=[]
    for h in [55,35,80]:
        for y in range(300,2900,25):
            p=np.median(im[y-h:y+h],0)
            q=np.convolve(p,np.ones(10)*.1,'same')
            row=[h,y]
            for a,b in [(2476,2592),(4805,4910)]:
                x=q[a:b].argmin()+a
                row.extend([x,q[x],np.median(q[a:b])-q[x]])
            hist.append(row)
        vec=np.array([t for t in hist if t[0]==h])
        for column,name in [(2,'fold'),(5,'edge')]:
            t=vec[:,1]
            y=vec[:,column]
            X=np.stack([np.ones(len(t)),t-1500],1)
            beta=np.array([2520. if column==2 else 4864.,0.])
            for width in (50,20,10,7,5,4,3):
                w=1/(1+((y-X@beta)/width)**2)
                beta=np.linalg.lstsq(X*w[:,None],y*w,rcond=None)[0]
            sides.append([h,name,*beta,np.median(abs(y-X@beta)),sum(abs(y-X@beta)<8),len(t)])
    tbl('edges','height y left intensity0 contrast0 right intensity1 contrast1',hist)
    tbl('limits','height name x1500 slope median within8 n',sides)
def profiles():
    v=rr('edges')
    ss=rr('limits')
    def pair(src):
        def fn(q):return lambda y:float(q['x1500'])+(y-1500)*float(q['slope'])
        return [fn(s) for s in src]
    for h in (55,35,80):
        a,b=pair(z for z in ss if z['height']==str(h))
        yield 'line'+str(h),a,b
        p=[s for s in v if s['height']==str(h)]
        for f in ('raw','smooth'):
            def loc(kw):
                ys=[float(z['y']) for z in p]
                kel=np.array([float(z[kw]) for z in p])
                if f=='smooth':
                    kel=np.median(np.stack([np.roll(kel,i) for i in (-2,-1,0,1,2)]),0)
                return lambda y:np.interp(y,ys,kel)
            yield f+str(h),loc('left'),loc('right')
def shapes():
    for r in rr('fits'):
        if r['panel']!='V':continue
        x,y,a,b,d=[float(r[k]) for k in ('x','y','cos2','sin2','radius')]
        yield d,(np.array([x,y]),np.array([[1+a/d,b/d],[b/d,1-a/d]]))
def endpoints(geo):
    rr=[]
    for u,v,w,h in ENDS:
        a,b=physical(point(195),u,v)
        x,y=physical(point(195),w,h)
        t0,r0=degrees(a,b,geo);t1,r1=degrees(x,y,geo)
        span=wrap(t1-t0)
        assert 12<span<24,(u,span)
        rr.append([a,b,x,y,t0,t1,(t0+span/2)%360,span,r0,r1])
    return np.array(rr)
def angles(geo,at):
    if at=='middle':v=[z for z in rr('loci') if z['kind']=='ray'];p,q='x','y'
    else:
        v=rr('rays')
        p,q=('x1','y1') if at=='inner' else ('x2','y2')
    return np.array([degrees(float(z[p]),float(z[q]),geo)[0] for z in v])
def measure():
    detail=[];stats=[];spans=[];test=[]
    p=list(profiles())
    zs=np.linspace(-1,1,121)
    for k,(d,geo) in enumerate(shapes()):
        box=endpoints(geo)
        widths=box[:,7]/2
        q=np.percentile(widths,(50,25,75,0,100))
        cols=angles(geo,'outer')
        for j,row in enumerate(box):
            span=row[7];mid=row[6]
            gaps=wrap(cols-mid)
            a=np.argmin(abs(gaps))
            spans.append([k,j+1,*row,a+13,gaps[a],span*.5-abs(gaps[a])])
        for at in ('outer','middle','inner'):
            axis=angles(geo,at)
            wset=[*zip(('median','p25','p75','min','max'),q),('ten',10.),('point',0.)]
            for mode,w in wset:
                for rshift in (-8,0,8):
                    tt=axis[:,None]+zs*w
                    x,y=polar(tt,d+rshift,geo)
                    for name,l,r in p:
                        left=np.min(x-l(y),1)
                        right=np.min(r(y)-x,1)
                        margin=np.minimum(left,right)
                        for off in (-5,0,5):
                            pass_=margin+off>0
                            stats.append([k,at,mode,w,rshift,name,off,np.sum(pass_),np.sum(pass_!=true),
                                          np.min(margin[true])+off,np.max(margin[~true])+off,
                                          ''.join('1' if u else '0' for u in pass_)])
                        if k==0 and at=='outer' and mode=='median' and rshift==0 and name=='line55':
                            for i in range(17):
                                j=np.argmin(np.minimum(x[i]-l(y[i]),r(y[i])-x[i]))
                                detail.append([i+13,int(true[i]),axis[i],w,d,x[i,60],y[i,60],x[i,j],y[i,j],l(y[i,j]),r(y[i,j]),left[i],right[i],margin[i],int(margin[i]>0)])
    tbl('endpoints','geometry id x1 y1 x2 y2 start end middle width r1 r2 ray diff margin',spans)
    tbl('exposure','line present angle half span x y worst_x worst_y left right clear_left clear_right space predicted',detail)
    tbl('freedom','geometry point width half radial edge offset predicted errors present_min absent_max mask',stats)
    print('margin',np.round([z[-2] for z in detail],1))
    print('spans',np.round([q[9] for q in spans[:12]],2),'margin',np.round([q[-1] for q in spans[:12]],1))
    filters=[('strict',lambda q:q[1]=='outer' and q[2]=='median' and q[4]==0 and q[6]==0),
             ('end',lambda q:q[1]=='outer' and q[2]!='point'),('other',lambda q:q[2]!='point'),('centre',lambda q:q[2]=='point')]
    for key,fn in filters:
        subset=[z for z in stats if fn(z)]
        freqs=Counter(z[8] for z in subset)
        print(key,freqs)
        test.append([key,len(subset),freqs[0],min(z[9] for z in subset),max(z[10] for z in subset),
                     ' '.join(str(s)+':'+str(n) for s,n in sorted(freqs.items()))])
    tbl('exposure_check','trial n perfect minimum_present maximum_absent errors',test)
def models():
    d,geo=next(shapes())
    dims=endpoints(geo)
    offset=np.r_[np.arange(6),np.arange(6)]
    detail=[];summary=[]
    for obj,t in [('mid',dims[:,6]),('word',np.array([degrees(float(z['x']),float(z['y']),geo)[0] for z in rr('loci') if z['kind']=='edge']))]:
        for n in range(12,21):
            for cut in range(6,n-5):
                tags=offset+np.r_[np.zeros(6),np.full(6,cut)]
                raw=t-360*tags/n
                delta=wrap(raw-raw[0])
                # solve for one global phase; each of the two stretches has 6 consecutive boxes
                m=delta.mean()
                rem=delta-m
                detail.append([obj,n,cut,(raw[0]+m)%360,math.sqrt(np.mean(rem**2)),max(abs(rem)),np.std(np.r_[delta[:6]-delta[:6].mean(),delta[6:]-delta[6:].mean()])])
        for at in ('outer','middle','inner'):
            a=angles(geo,at)[true];dist=wrap(a-t)
            def seq(x):return wrap(np.r_[np.diff(x[:6]),np.diff(x[6:])])
            def score(X,Y):return np.corrcoef(X,Y)[0,1]
            ns=seq(t);q=seq(a);obs=score(ns,q)
            scores=[]
            for rev in (1,-1):
                for i,j in itertools.product(range(5),repeat=2):
                    scores.append(score(ns,np.r_[np.roll(q[:5][::rev],i),np.roll(q[5:][::rev],j)]))
            rmse=np.mean(dist**2)**.5
            summary.append([obj,at,rmse,np.std(dist),max(abs(dist)),obs,sum(v>=obs-1e-10 for v in scores),len(scores)])
    tbl('regular','object divisions advance phase rmse max split_rmse',detail)
    tbl('intervals','object point rmse centered max r ge n',summary)
    print('best regular',*[q for q in sorted(detail,key=lambda z:z[4])[:3]])
    print('angles',summary[0])
if __name__=='__main__':edges();measure();models()

