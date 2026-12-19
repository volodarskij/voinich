"""Direct and deliberately simple measures. X coordinates in units of nearby x-height.
A 'reach' is horizontal separation of upper and lower leading edges, not pen direction.
Do not attempt to turn detached components into one connected skeleton.
"""
from shapes import *
def distances(z,r,box,xh):
    x,y,X,Y=box
    patch=z[y:Y,x:X]
    co=contrast(patch)
    if co is None or xh<7:return
    h=Y-y
    # Lower-left minim edge is estimated at 58-82% of box height from top.
    # Measure high-left ink at 0-40%, including a little space beyond the annotated box.
    # Spread across very different binarizations is diagnostic of low quality.
    I=cv.GaussianBlur(z[y:Y,x-round(xh*.65):X],(3,3),.65)
    sep=I.shape[1]-(X-x); result={}
    for q in [.32,.42,.52]:
        m=I<co[2]-co[1]*q
        def at(y0,y1,add):
            a=m[round(y0*h):round(y1*h),sep-add:]
            _,xs=np.nonzero(a)
            if len(xs)<5:return None
            return np.partition(xs,round(.06*len(xs)))[round(.06*len(xs))]-add
        low=at(.58,.82,0);up=at(0,.40,sep);narrow=at(0,.40,0)
        if any(v is None for v in [low,up,narrow]):return
        # Alternative excluding ink of a preceding minim. Select the lower
        # component intersecting the most pixels at the bottom centre.
        t=m[round(.48*h):,sep:].astype(np.uint8)
        _,lab,st,_=cv.connectedComponentsWithStats(t,8)
        labels=lab[round(len(t)*.5):,round(t.shape[1]*.25):round(t.shape[1]*.8)]
        hist=np.bincount(labels.ravel(),minlength=len(st));hist[0]=0
        if hist.max()>=3:
            sy,sx=np.nonzero(lab[:round(.35*h)]==int(hist.argmax()))
            lead=np.partition(sx,int(.04*len(sx)))[int(.04*len(sx))] if sx.size else low
        else:lead=low
        result.update({'clean'+str(round(q*100)):round(float(lead-up)/xh,4),'stem'+str(round(q*100)):int(lead)})
        result.update({'reach'+str(round(q*100)):round(float(low-up)/xh,4),'within'+str(round(q*100)):round(float(low-narrow)/xh,4),
            'left'+str(round(q*100)):int(up),'start'+str(round(q*100)):int(low)})
    return result
def page(args):
    p,rs=args;z=cv.imread(str(scan(p)),1)[:,:,1].copy()
    out=[]
    for r,xh in rs:
        box=ibox(r['box']);w=box[2]-box[0];h=box[3]-box[1]
        q=distances(z,r,box,xh)
        if q is None:continue
        row={k:r[k]for k in ('p','sheet','hand','section','word','eva','box','pre')}
        out.append(dict(**row,h=h,w=w,xh=xh,aspect=round(h/w,4),relative=round(h/xh,4),**q))
    return out
def build():
    height={r['line']:float(r['xh'] or '0')for r in read(OUT/'locations.tsv')}
    by=defaultdict(list)
    for r in read(OUT/'glyphs.tsv'):
        if r['eligible']=='1' and r['g']=='n':
            by[r['p']].append((r,height.get(r['line'],0)))
    with Pool(4) as pool:
        out=[r for a in pool.map(page,sorted(by.items()))for r in a]
    write(OUT/'finial.tsv',out)
def report():
    rows=read(OUT/'finial.tsv'); stats=[]
    pools={'1':lambda r:r['h']=='1','2':lambda r:r['h']=='2','3':lambda r:r['h']=='3' and r['sheet']!='H2','4':lambda r:r['h']=='4',
        'F1':lambda r:r['sheet']=='F1' and r['h']=='5','H1':lambda r:r['sheet']=='H1' and r['h']=='5',
        'Q2':lambda r:r['sheet']=='Q2' and r['h']=='3','58':lambda r:r['p'] in ('f58r','f58v'),'65v':lambda r:r['p']=='f65v',
        '66r':lambda r:r['p']=='f66r','66v':lambda r:r['p']=='f66v','57r':lambda r:r['p']=='f57r'}
    def describe(q,e,k,values):
        if not len(values):return
        y=np.percentile(values,[10,25,50,75,90]).round(4)
        stats.append(dict(pool=q,g=e,indicator=k,n=len(values),mean=round(float(np.mean(values)),4),p10=y[0],p25=y[1],median=y[2],p75=y[3],p90=y[4],max=round(float(max(values)),4)))
    ar=read(OUT/'leaf_index.tsv')
    for q,ok in pools.items():
        n=[r for r in rows if ok({**r,'h':r['hand']}) and r['pre']=='i']
        for k in ('reach32','reach42','reach52','within42','clean32','clean42','clean52','aspect','relative'):
            describe(q,'n',k,[float(r[k])for r in n])
        for g in ('k','t','d','o','a','ch','y'):
            rr=[r for r in ar if r['g']==g and ok({**r,'h':r['hand']})]
            describe(q,g,'aspect',[float(r['h'])/float(r['w'])for r in rr])
            describe(q,g,'relative',[float(r['h'])/float(r['xh'])for r in rr])
            describe(q,g,'xh',[float(r['xh'])for r in rr])
    write(OUT/'finial_compare.tsv',stats)
if __name__=='__main__':build();report()
