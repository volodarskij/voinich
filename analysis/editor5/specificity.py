"""Are locally darker letters specifically drifting towards hand 5?"""
from classify import *
from dark import permtest,weights
def blockshift(s,inds,w):
    out=[]
    for a,b in zip(inds,w):
        t=s[a];out.append(((1-b)@t)/(len(b)-b.sum())-(b@t)/b.sum())
    return float(np.mean(out))
def adjust(Z,ink,tr,extended=False):
    # Regress morphology against physical appearance in other sheets by the target-page scribe.
    # No observations from the scored sheet or either reference of hand 5 enter this regression.
    x=ink[:,[0,2,3,4]] # span, stroke-weight proxy, paper, log box area
    if extended:x=ink.copy()
    x=np.clip((x-x[tr].mean(0))/np.maximum(x[tr].std(0),.015),-3,3)
    x=np.column_stack([x]+[x[:,i]*x[:,j] for i in range(x.shape[1]) for j in range(i,x.shape[1])])
    x-=x[tr].mean(0)
    beta=np.linalg.solve(x[tr].T@x[tr]+np.eye(x.shape[1])*len(tr)*.035,x[tr].T@Z[tr])
    return Z-x@beta
def scores(f,a,b,q):
    # Restrict scoring to the held-out unit and its unaffected controls.
    w=np.zeros(len(f))
    w[a]=.5/len(a)
    cats,ii,n=np.unique(q[b],return_inverse=True,return_counts=True)
    w[b]=.5/len(cats)/n[ii]
    mu1=f[a].mean(0);mu0=2*w[b]@f[b]
    h=np.vstack((f[a]-mu1,f[b]-mu0))*np.sqrt(w[np.r_[a,b],None])
    v=h.T@h
    axis=np.linalg.solve(v+np.eye(len(v))*np.trace(v)/len(v),mu1-mu0)
    return axis
def rank(x):
    return (len(x)-np.searchsorted(np.sort(x),x,side='left'))/len(x)
def run():
    data=read(OUT/'glyphs.tsv')
    files=np.load(IN/'measures.npz')
    geom=files['f'];params=files['ink']
    audit=[];variants=[];rivals=[];stability=[]
    for g in ('k','n','t'):
        idx=np.array([i for i,r in enumerate(data) if r['g']==g and r['eligible']=='1'])
        r=[data[i]for i in idx];hand=np.array([x['hand'] for x in r]);sheet=np.array([x['sheet'] for x in r]);page=np.array([x['p'] for x in r])
        v=np.asarray([float(x['delta']) if x['delta'] else np.nan for x in r])
        z=geom[idx,0].astype(float);ink=params[idx].astype(float)
        groups={s:np.flatnonzero(sheet==s) for s in np.unique(sheet)}
        for dst,ii in groups.items():
            h=hand[ii[0]]
            if h=='5' or (hand[ii]!=h).any():continue
            pp=[];ww=[]
            for p in np.unique(page[ii]):
                a=np.flatnonzero((page[ii]==p)&np.isfinite(v[ii]))
                if len(a)<10:continue
                pp.append(a);ww.append(weights(v[ii][a]))
            if not pp:continue
            train0=np.where((hand==h)&(sheet!=dst)&(sheet!='H1')&(sheet!='F1'))[0]
            if len(train0)<10:continue
            tgs=set(np.flatnonzero(np.isin([r0['word'] for r0 in r],['f82v.5.w4','f111r.41.w5','f38v.4.w1','f42r.18.w5','f106v.43.w2','f106v.43.w4']))).intersection(ii)
            for ref,jj in groups.items():
                if ref==dst or len(jj)<10 or (hand[jj]!=hand[jj[0]]).any():continue
                other=hand[jj[0]]
                tri=train0[sheet[train0]!=ref]
                if len(tri)<10:continue
                proj=scores(z,jj,tri,sheet)
                value=z[ii]@proj
                boost=blockshift(rank(value),pp,ww)
                rivals.append(dict(g=g,h=h,dst=dst,template=ref,other=other,nref=len(jj),diff=round(boost,7)))
            modes=dict(base=z,simple=z[:,:8],grid=z[:,8:33],direction=z[:,33:],
                residual=adjust(z,ink,train0),all_ink=adjust(z,ink,train0,True),ink=ink[:,[0,1,2,3]]/np.array([.15,.15,1.5,.1]),
                faint=geom[idx,1,:].astype(float),deep=geom[idx,2,:].astype(float),wide=geom[idx,3,:].astype(float))
            for origin,reverse in [('F1','H1'),('H1','F1')]:
                for mode,u in modes.items():
                    ok=np.all(np.isfinite(u),axis=1)
                    a=groups[origin];b=groups[reverse];a=a[ok[a]];b=b[ok[b]];tr=train0[ok[train0]]
                    if min(len(a),len(b),len(tr))<4:continue
                    ax=scores(u,a,tr,sheet)
                    now=u[ii]@ax
                    # Recompute empirical ranks over successfully measured ordinary signs for this mode.
                    ranks=np.full(len(ii),np.nan);sel=ok[ii];ranks[sel]=rank(now[sel])
                    au=auc(u[b]@ax,now[sel])
                    pp1=[];ww1=[]
                    for ids,w in zip(pp,ww):
                        q=ok[ii[ids]]
                        if not q.any() or w[q].sum()==0 or w[q].sum()==q.sum():continue
                        pp1.append(ids[q]);ww1.append(w[q])
                    if not pp1:continue
                    shift=blockshift(ranks,pp1,ww1)
                    variants.append(dict(g=g,h=h,dst=dst,origin=origin,mode=mode,n=len(pp1),diff=round(shift,7),auc=round(au,7)))
                    for tid in sorted(tgs):
                        local=np.flatnonzero(ii==tid)[0]
                        if not sel[local]:continue
                        stability.append(dict(word=r[tid]['word'],g=g,h=h,origin=origin,mode=mode,n=sum(sel),ge=int(sum(now[sel]>=now[local])),p=round(ranks[local],7)))
            for feature,vv in [('thickness',ink[:,2]),('paper',ink[:,3]),('area',ink[:,4]),('cover',ink[:,5]),('aspect',z[:,0]),('reach',z[:,1])]:
                diff=-blockshift(rank(vv[ii]),pp,ww)
                audit.append(dict(g=g,h=h,dst=dst,feature=feature,dark_minus_regular=round(diff,7)))
    write(OUT/'rival_blocks.tsv',rivals);write(OUT/'physical.tsv',audit)
    write(OUT/'variants.tsv',variants);write(OUT/'stability.tsv',stability)
    sub=defaultdict(list)
    for r in variants:
        for h in (r['h'],'ALL'):sub[r['g'],h,r['origin'],r['mode']].append(r)
    result=[]
    for (g,h,o,m),rr in sub.items():
        v=[x['diff'] for x in rr]
        if len(v)<3:continue
        if h=='ALL' and g in ('k','n') and m not in ('grid','direction','ink'):
            mean,lo,hi,p=permtest(v)
        else:mean,lo,hi,p=round(float(np.mean(v)),6),'','',''
        result.append(dict(g=g,h=h,origin=o,mode=m,num=len(v),avg=mean,lo=lo,hi=hi,p=p,auc=round(float(np.mean([x['auc'] for x in rr])),5)))
    write(OUT/'variation.tsv',result)
    sub=defaultdict(list)
    for r in rivals:sub[r['g'],r['h'],r['template'],r['other']].append(r['diff'])
    temp=[dict(g=g,h=h,ref=ref,other=o,N=len(v),avg=round(float(np.mean(v)),6)) for (g,h,ref,o),v in sub.items()]
    write(OUT/'templates.tsv',temp)
    grp=defaultdict(list)
    for z in temp:grp[z['g'],z['h'],z['other']].append(z['avg'])
    write(OUT/'rival_summary.tsv',[dict(g=g,h=h,other=o,templates=len(v),mean=round(np.mean(v),6),median=round(np.median(v),6),lo=round(np.min(v),5),hi=round(np.max(v),5)) for (g,h,o),v in grp.items()])
if __name__=='__main__':run()
