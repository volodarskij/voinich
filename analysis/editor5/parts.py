"""Read the same k at two heights, check overlaps, and remeasure the important boxes."""
from shapes import *
from interline import level
from classify import scoreset,auc,topq
from dark import weights,permtest
KEY={'f82v.5.w4':[1584,590,1621,652],'f111r.41.w5':[1213,2332,1258,2387]}
# Extra checks only. The first protocol measurements remain unchanged.
def collision(f,wi,box,others):
    x,y,X,Y=box
    a,b=0.,0.
    for l,t,r,d,j in others:
        if j==wi:continue
        z=max(0,min(X,r)-max(x,l))*max(0,min(Y,d)-max(y,t))/((X-x)*(Y-y))
        if f['words'][j][1]!=f['words'][wi][1]:a=max(a,z)
        else:b=max(b,z)
    return a,b
def runlen(y):
    d=np.diff(np.r_[0,y.astype(int),0]);return int(np.max(np.flatnonzero(d<0)-np.flatnonzero(d>0),initial=0))
def k_parts(z,blur,box,xh):
    x,y,X,Y=box
    a=z[y:Y,x:X];b=blur[y:Y,x:X]
    h,w=a.shape
    # Matched thresholds across analyses, or independent contrast normalization in each height band.
    mid=int(round(.49*h))
    whole=contrast(a);top=contrast(a[:mid]);bot=contrast(a[mid:])
    if not top or not bot:return None
    t=whole[2]-whole[1]*.42
    m=b<whole[2]-whole[1]*.32
    yy=np.flatnonzero(m.sum(axis=1)>=2)
    if len(yy)<2:return None
    gap=runlen(m[yy.min():yy.max()+1].sum(axis=1)<2)
    # A two-leg proxy in the lower third. Two zones darker than their OWN background.
    l=contrast(a[mid:,:max(4,w//2)])
    rr=contrast(a[mid:,max(4,w//2):])
    if not l or not rr:return None
    A=shape(b[:mid],t,0)
    B=shape(b[mid:],t,0)
    def adaptive():
        # A local rule for reading ink. The threshold is linearly interpolated in the support,
        # avoiding any discontinuity at mid-height.
        top_t=top[2]-.42*top[1]
        bot_t=bot[2]-.42*bot[1]
        wgt=np.clip((np.arange(h)/h-.28)/.44,0,1)
        level=(top_t*(1-wgt)+bot_t*wgt)[:,None]
        return shape(b,level,0)
    return dict(upper=top[1],lower=bot[1],upper13=top[0],lower13=bot[0],left=l[1],right=rr[1],gap=gap,height=round(h/max(xh,1),4)),np.stack([v if v is not None else np.full(NDIM,np.nan,dtype=np.float32) for v in (A,B,adaptive())])
def page_sample(task):
    p,rr=task
    f=fol(p)
    z=cv.imread(str(scan(p)),1)[:,:,1].copy()
    blur=cv.GaussianBlur(z,(3,3),.65)
    neighbors=defaultdict(list)
    for j,wi,w,l,g,b,ti,cf,man in stripinfo(f):
        for k in range(b[1]//100,b[3]//100+1):neighbors[k].append((*b,wi))
    vals=[]
    for idx,r in rr:
        box=ibox(r['box'])
        j=int(r['j'])
        wi=f['glyphs'][j][0];line=f['lines'][f['words'][wi][1]];base=line[4]
        if not base or not base[4]: continue
        xh=base[4];x,y,X,Y=box
        side=[v for k in range(y//100,Y//100+1) for v in neighbors[k]]
        a,b=collision(f,wi,box,side)
        parts=k_parts(z,blur,box,xh)
        if not parts: continue
        row,F=parts
        clean=int(row['gap']<3 and a<.07 and b<.15 and 1.55<=row['height']<=4.2)
        vals.append((dict(index=idx,word=r['word'],g=r['g'],p=p,sheet=r['sheet'],hand=r['hand'],delta=r['delta'],overlap=round(a,4),side=round(b,4),clean=clean,**row),F))
    return vals
def collect():
    data=read(OUT/'glyphs.tsv')
    sel=defaultdict(list)
    for j,r in enumerate(data):
        if r['g']=='k' and r['eligible']=='1' and r['delta']:sel[r['p']].append((j,r))
    with Pool(4) as pool:
        results=[v for rr in pool.map(page_sample,sorted(sel.items())) for v in rr]
    write(OUT/'parts.tsv',[r for r,z in results])
    np.savez_compressed(IN/'parts.npz',f=np.stack([z for r,z in results]))
def effect(rank,page,delta,usable):
    means=[];n=0;dark=0
    for p in np.unique(page[usable]):
        ij=np.where(usable&(page==p))[0]
        if len(ij)<10:continue
        w=weights(delta[ij]);r=rank[ij]
        means.append((1-w)@r/(1-w).sum()-w@r/w.sum());n+=len(r);dark+=int(round(w.sum()))
    if not means:return None
    return (np.mean(means),n,dark,len(means))
def analyze():
    r=read(OUT/'parts.tsv')
    idx=[int(a['index']) for a in r]
    features=np.load(IN/'measures.npz')['f'][idx,0].astype(float)
    split=np.load(IN/'parts.npz')['f'].astype(float)
    value=lambda k:np.array([float(a[k]) for a in r])
    label=lambda k:np.array([a[k] for a in r])
    group=label('sheet');h=label('hand');p=label('p')
    cleaned=value('clean')==1
    delta=value('delta')
    sel=np.array([True]*len(r))
    d13=(value('upper13')+value('lower13'))*.5-(np.array([float(a['contrast']) for a in read(OUT/'glyphs.tsv')])[idx]-delta)
    upper=value('upper');lower=value('lower')
    metrics=[];fiveref=[]
    for mode,z,ok0 in [('all',features,sel),('clean',features,cleaned),('top',split[:,0],cleaned),('legs',split[:,1],cleaned),('local',split[:,2],cleaned)]:
        ok=ok0&np.all(np.isfinite(z),axis=1)
        for hand in '1234':
            for site in np.unique(group[ok&(h==hand)]):
                test=(group==site)&ok&(h==hand)
                if test.sum()<10:continue
                for origin,reverse in [('F1','H1'),('H1','F1')]:
                    scores=scoreset(z,idx,h,group,ok,hand,origin,site)
                    if scores is None:continue
                    other=(group==reverse)&ok&(h=='5')
                    roc=auc(scores[other],scores[test])
                    def empirical(sel):
                        v=scores[sel]
                        return (len(v)-np.searchsorted(np.sort(v),scores))/len(v)
                    scale=empirical(test)
                    for feat,w in [('delta',delta),('top_minus_bottom',upper-lower),('lower_minus_top',lower-upper),('low_tail',d13)]:
                        obj=effect(scale,p,w,test)
                        if obj is None:continue
                        val,N,k,n=obj
                        metrics.append(dict(mode=mode,feat=feat,h=hand,dst=site,origin=origin,test=reverse,n=N,dark=k,pages=n,effect=round(val,7),auc=round(roc,6)))
                    # Does the same behavior occur within ordinary writing attributed to 5?
                    obj=effect(empirical(other),p,delta,other)
                    if obj:
                        diff,N,k,n=obj
                        fiveref.append(dict(mode=mode,h=hand,dst=site,origin=origin,test=reverse,n=N,dark=k,pages=n,effect=round(diff,7)))
    write(OUT/'part_effects.tsv',metrics)
    write(OUT/'within_five.tsv',fiveref)
    sub=defaultdict(list)
    for q in metrics:
        for hand in ['ALL',q['h']]:sub[q['mode'],q['feat'],hand,q['origin']].append(q)
    result=[]
    for (mode,feat,hand,o),rows in sub.items():
        vals=[q['effect']for q in rows]
        if hand=='ALL' and feat=='delta':est,lo,hi,pv=permtest(vals)
        else:est,lo,hi,pv=round(float(np.mean(vals)),6),'','',''
        own=[q['effect']for q in fiveref if q['mode']==mode and q['origin']==o and (hand=='ALL' or q['h']==hand)]
        result.append(dict(mode=mode,feat=feat,h=hand,origin=o,blocks=len(rows),N=sum(q['n']for q in rows),dark=sum(q['dark']for q in rows),
            effect=est,lo=lo,hi=hi,p=pv,auc=round(float(np.mean([q['auc']for q in rows])),5),inside5=round(float(np.mean(own)),6) if own and feat=='delta' else ''))
    write(OUT/'parts_summary.tsv',result)
if __name__=='__main__':collect();analyze()
