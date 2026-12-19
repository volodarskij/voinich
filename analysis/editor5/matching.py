"""Nonparametric paired comparisons, direction defined without learning scribal axes.
Each selected sign is compared with controls of exactly the same type.
Each win compares ONE control of either hand, with fractional credit for ties.
"""
from leaf import *
from itertools import product
MODES=('position','literal','physical','herbal','ink_only')
def beat(x,y):
    # vector of squared distances to each control
    s=np.sort(y)
    return 1-(np.searchsorted(s,x,'left')+np.searchsorted(s,x,'right')).mean()/(2*len(s))
def collect():
    _,Z=prepare();rows=read(OUT/'leaf_index.tsv')
    raw=np.load(IN/'contours.npz')['f']
    results=[];detail=[]
    for g in GLYPHS:
        idx=np.array([i for i,r in enumerate(rows) if r['g']==g])
        ar=lambda key:np.array([rows[i][key] for i in idx])
        shape=Z[ar('index').astype(int)].astype(float);curve=raw[idx,:78].astype(float)
        phy=nuisance(raw[idx],ar('xh').astype(float))[:,:7]
        # Prior to selection, measure four nuisance dimensions in the same fixed units.
        nuisance4=phy[:,[1,2,3,6]]
        hand=ar('hand');sheet=ar('sheet');page=ar('p');sect=ar('sect')
        pre=ar('pre');post=ar('post');line=ar('line')
        control=np.flatnonzero(~np.isin(sheet,['H2','M3']))
        for i in np.flatnonzero(np.isin(page,['f65v','f58r','f58v','f82v'])):
            s=control[((pre[control]=='#')==(pre[i]=='#'))&((post[control]=='#')==(post[i]=='#'))]
            exact=s[(pre[s]==pre[i])&(post[s]==post[i])]
            d2=lambda x,j:np.sum((x[j]-x[i])**2,axis=1)
            for mode in MODES:
                cand=exact if mode in ('literal','physical','herbal') else s
                if mode=='herbal':cand=cand[sect[cand]=='H']
                if len(cand)==0:continue
                h=hand[cand];b=sheet[cand]
                D=d2(nuisance4,cand)
                d=d2(shape if mode!='ink_only' else nuisance4,cand)
                k=d2(curve,cand)
                for src in ('F1','H1'):
                    I=np.flatnonzero((h=='5')&(b==src))
                    if not I.size:continue
                    for rival in '123':
                        J=np.flatnonzero(h==rival)
                        if not J.size:continue
                        if mode in ('physical','herbal'):
                            count=min(5,len(I),len(J))
                            ia=I[np.argsort(D[I],kind='stable')[:count]]
                            ib=J[np.argsort(D[J],kind='stable')[:count]]
                        else:ia,ib=I,J
                        detail.append(dict(p=page[i],line=line[i],j=rows[idx[i]]['j'],word=rows[idx[i]]['word'],g=g,pre=pre[i],post=post[i],mode=mode,origin=src,rival=rival,
                          n5=len(ia),nr=len(ib),win=round(beat(d[ia],d[ib]),6),curve=round(beat(k[ia],k[ib]),6),
                          gap5=round(float(np.sqrt(np.mean(D[ia])/4)),5),gapr=round(float(np.sqrt(np.mean(D[ib])/4)),5),
                          near5=rows[idx[cand[ia[d[ia].argmin()]]]]['word'],nearr=rows[idx[cand[ib[d[ib].argmin()]]]]['word']))
    write(OUT/'matched_signs.tsv',detail)
    return detail
def summary(detail):
    groups=defaultdict(list)
    for r in detail:
        keys=[r['p']]
        if r['p']=='f65v' and r['line']!='f65v.5':keys+=['f65v.except5']
        if r['line']=='f82v.5':keys+=['f82v.5']
        for k in keys:groups[k,r['mode'],r['origin'],r['rival']].append(r)
    results=[]
    for (q,m,s,h),rs in sorted(groups.items()):
        hi=[r for r in rs if r['g'] in ('k','t')];lo=[r for r in rs if r['g'] in SMALL];fin=[r for r in rs if r['g']=='n']
        def value(rr,key='win'):
            by=defaultdict(list)
            for r in rr:by[r['g']].append(float(r[key]))
            if not by:return ''
            return round(float(np.mean([np.mean(v) for v in by.values()])),5)
        def mix(key):
            if not hi or not lo:return ''
            return round((value(hi,key)+value(lo,key))/2,5)
        results.append(dict(p=q,mode=m,origin=s,rival=h,nt=len(hi),nl=len(lo),nn=len(fin),tall=value(hi),low=value(lo),fin=value(fin),mix=mix('win'),other_contour=mix('curve'),gap5=mix('gap5'),gapr=mix('gapr')))
    write(OUT/'matched_pages.tsv',results)
def run():summary(collect())
if __name__=='__main__':run()
