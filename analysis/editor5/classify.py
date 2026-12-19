"""Grouped handwriting transfer. One model per true/working target hand, never an identity posterior."""
from shapes import *
import os
def auc(v,c):
    if not len(v) or not len(c):return np.nan
    a=np.sort(c)
    return float((np.searchsorted(a,v,side='left')+np.searchsorted(a,v,side='right')).mean()/(2*len(c)))
def topq(v,c):
    a=np.sort(c)
    return (len(a)-np.searchsorted(a,v,side='left')+1)/(len(a)+1)
def train(z,positive,negative,group):
    # Diagonal ridge fixed at one average within-class variance per coordinate.
    w=np.zeros(len(z),float)
    for ind in [positive,negative]:
        cats,ii,n=np.unique(group[ind],return_inverse=True,return_counts=True)
        w[ind]=.5/len(cats)/n[ii]
    plus=2*w[positive]@z[positive]
    minus=2*w[negative]@z[negative]
    ids=np.r_[positive,negative]
    q=(z[ids]-np.where((np.arange(len(ids))<len(positive))[:,None],plus,minus))*np.sqrt(w[ids,None])
    within=q.T@q
    scale=max(1e-8,np.trace(within)/len(plus))
    proj=np.linalg.solve(within+np.eye(len(plus))*scale,plus-minus)
    gap=(plus-minus)@proj
    return ((z-(plus+minus)/2)@proj)/max(1e-8,gap)
def scoreset(v,idx,hand,sheet,eligible,h,posgroup,negativegroup):
    trainpos=eligible&(hand=='5')&(sheet==posgroup)
    trainneg=eligible&(hand==h)&(sheet!=negativegroup)&(sheet!='H1')&(sheet!='F1')
    if trainpos.sum()<4 or trainneg.sum()<6:return None
    ids=np.where(trainpos|trainneg)[0]
    return train(v,np.flatnonzero(trainpos),np.flatnonzero(trainneg),sheet)
def runs():
    data=read(OUT/'glyphs.tsv')
    features=np.load(IN/'measures.npz')
    geom=features['f'];params=features['ink']
    audit=[];trans=[];caseout=[];pred=[];baserates=[]
    for g in GLYPHS:
        j=np.array([i for i,r in enumerate(data) if r['g']==g])
        r=[data[i] for i in j]
        toarr=lambda k:np.array([a[k] for a in r])
        eligible=toarr('eligible')=='1';hand=toarr('hand');sheet=toarr('sheet');page=toarr('p');case=toarr('case')
        core={mode:geom[j,k,:].astype(float) for k,mode in enumerate(MODES)}
        core['simple']=core['base'][:,:8]
        core['shape']=core['base'][:,8:]
        core['ink']=params[j][:,[0,1,2,3]].astype(float)/np.array([.15,.15,1.5,.1])
        for h in '1234':
            counts=Counter(sheet[eligible&(hand==h)])
            for testblock,n in sorted(counts.items()):
                if testblock in ['F1','H1']:continue
                ctrl=eligible&(hand==h)&(sheet==testblock)
                selected=((hand==h)&(sheet==testblock)&(case!=''))|((case=='43')&(testblock=='T1'))
                watch=(case=='42')|(case=='43')
                cc=np.flatnonzero(ctrl)
                if not n:continue
                for origin,check in [('F1','H1'),('H1','F1')]:
                    hold=eligible&(hand=='5')&(sheet==check)
                    for mode,z in core.items():
                        use=np.all(np.isfinite(z),axis=1)
                        reference=ctrl&use;true=hold&use
                        if not reference.any() or not true.any():continue
                        values=scoreset(z,j,hand,sheet,eligible&use,h,origin,testblock)
                        if values is None:continue
                        u=values[true];v=values[reference];cp=topq(u,v)
                        a=auc(u,v)
                        tr=dict(g=g,h=h,origin=origin,test=check,sheet=testblock,mode=mode,n5=len(u),nref=len(v),auc=round(a,6),
                            p05=round(float((cp<=.05).mean()),6),p01=round(float((cp<=.01).mean()),6))
                        trans.append(tr)
                        if mode=='base':
                            vp=topq(v,v)-(1/(len(v)+1)) # for self references use ranks with own score among N
                            rank=vp*(len(v)+1)/len(v)
                            for loc,t in enumerate(np.flatnonzero(reference)):
                                pred.append(dict(index=int(j[t]),g=g,hand=h,origin=origin,testblock=testblock,p=page[t],score=round(values[t],7),rank=round(float(rank[loc]),7)))
                            for ix in np.flatnonzero(true):
                                audit.append(dict(g=g,h=h,origin=origin,testblock=testblock,p=page[ix],index=int(j[ix]),score=round(float(values[ix]),7),rank=round(float(topq(values[ix],v)),7)))
                        for t in np.flatnonzero((selected|watch)&use):
                            if case[t]=='42' and origin!='F1':continue
                            if case[t] in ('42','43') and mode not in ('base','deep','wide','faint'):continue
                            val=values[t];same=values[reference&(page==page[t])]
                            own=values[true&(page==page[t])]
                            caseout.append(dict(case=case[t],word=r[t]['word'],g=g,h=h,origin=origin,ref=testblock,mode=mode,nctrl=len(v),ge=int(sum(v>=val)),
                                p=round(float(topq(val,v)),6),npage=len(same),gepage=int(sum(same>=val)),n5=len(u),ge5=int(sum(u>=val)),
                                p5=round(float(topq(val,u)),6),nlocal5=len(own),gelocal5=int(sum(own>=val)),s=round(float(val),6)))
    write(OUT/'transfer.tsv',trans)
    write(OUT/'cases_rank.tsv',caseout)
    write(OUT/'rank_normal.tsv',pred)
    write(OUT/'rank_other5.tsv',audit)
    report(trans,pred,caseout)
def report(trans,pred,caseout):
    grouped=defaultdict(list)
    for t in trans:grouped[tuple(t[k] for k in ('g','h','mode','origin','test'))].append(t)
    rows=[]
    for (g,h,m,o,c),z in grouped.items():
        a=np.array([r['auc'] for r in z],float)
        pick=lambda k,minn:[float(r[k]) for r in z if int(r['nref'])>=minn-1]
        m5,m1=pick('p05',20),pick('p01',100)
        rows.append(dict(g=g,h=h,mode=m,origin=o,test=c,sheets=len(a),n5=z[0]['n5'],nctrl=sum(int(r['nref']) for r in z),
            auc=round(float(a.mean()),5),med=round(float(np.median(a)),5),lo=round(float(a.min()),5),hi=round(float(a.max()),5),
            n05=len(m5),p05=round(float(np.mean(m5)),5) if m5 else '',n01=len(m1),p01=round(float(np.mean(m1)),5) if m1 else ''))
    write(OUT/'auc.tsv',rows)
    lookup=defaultdict(dict)
    for v in pred:lookup[int(v['index'])][v['origin']]=float(v['rank'])
    raw=read(OUT/'glyphs.tsv')
    b=defaultdict(list)
    for idx,rs in lookup.items():
        if len(rs)!=2:continue
        row=raw[idx]
        b[row['g'],row['hand']].append(max(rs.values()))
    write(OUT/'alerts.tsv',[dict(g=g,h=h,total=len(z),both05=sum(v<=.05 for v in z),both01=sum(v<=.01 for v in z)) for (g,h),z in b.items()])
    group=defaultdict(list)
    for v in caseout:group[v['case'],v['g'],v['h'],v['origin'],v['mode']].append(v)
    write(OUT/'cases_summary.tsv',[dict(case=case,g=g,h=h,origin=o,mode=m,nrefs=len(z),mid_p=round(float(np.median([float(x['p']) for x in z])),5),
            mid_p5=round(float(np.median([float(x['p5']) for x in z])),5),mid_local5=round(float(np.median([(1+int(x['gelocal5']))/(1+int(x['nlocal5'])) for x in z])),5) if int(z[0]['nlocal5']) else '')
            for (case,g,h,o,m),z in sorted(group.items())])
if __name__=='__main__':runs()
