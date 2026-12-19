"""Test relative similarity to hand 5 versus three rivals across whole pages.
Neither the identity in the title nor a percentage probability is being estimated.
"""
from leaf_data import *
from dataclasses import dataclass
SMALL=('o','a','d','y','ch')
GLYPHS=('k','t','n')+SMALL
FOCUS={'f65v','f58r','f58v','f82v','f66r','f57r','f66v','f41r','f41v','f48r','f48v'}
PROFILES=('plain','adjusted','curves','ink','herbal')
@dataclass
class Moment:
    n:int
    mu:np.ndarray
    raw:np.ndarray
    @staticmethod
    def from_samples(a):
        return Moment(len(a),a.mean(axis=0),a.T@a/len(a))
    @staticmethod
    def combine(values):
        return Moment(sum(x.n for x in values),np.mean([x.mu for x in values],axis=0),np.mean([x.raw for x in values],axis=0))
def coefficients(a,b,dims,corrected=False):
    # ‘a’ and ‘b’ are already balanced (each sheet equally weighted within a hand).
    tot=(a.raw+b.raw-np.outer(a.mu,a.mu)-np.outer(b.mu,b.mu))*.5
    k=len(a.mu);E=np.eye(k)[:,:dims]
    if corrected:
        # Learn the dependence of shape on physical nuisance variables with no access to the test page.
        xx=tot[dims:,dims:]
        E[dims:]=-np.linalg.solve(xx+np.eye(len(xx))*.08,tot[dims:,:dims])
    if len(a.mu)==dims:cov=tot
    else:cov=E.T@tot@E
    gap=a.mu-b.mu
    ax=E@np.linalg.solve(cov+np.eye(dims)*max(1e-8,np.trace(cov)/dims),E.T@gap)
    ax/=max(1e-7,gap@ax)
    return ax,.5*(a.mu+b.mu)@ax
def nuisance(mats,xh):
    q=mats[:,78:].astype(float)
    q=np.column_stack([q,np.log(np.maximum(xh,8))])
    # Fixed physical units; no normalization fitted on a held-out page.
    s=(q-np.array([70,100,188,2,7.3,.32,3.10]))/np.array([35,40,28,1,.6,.11,.21])
    return np.column_stack([s,s**2,s[:,0]*s[:,3],s[:,1]*s[:,5],s[:,2]*s[:,3],s[:,4]*s[:,6]])
def aggregate_by_index(idx,rows):
    special=defaultdict(list)
    for t,i in enumerate(idx):
        r=rows[i];p=r['p']
        special[p].append(t)
        if p=='f65v':
            number=int(r['line'].split('.')[1])
            special[p+('.top' if number<=3 else '.bottom')].append(t)
            special[p+('.left' if float(r['x'])<1680 else '.right')].append(t)
            special[r['line']].append(t)
        if p=='f82v':
            number=int(r['line'].split('.')[1])
            special[p+('.opening' if number<=10 else '.rest')].append(t)
            special[r['line']].append(t)
    return special
def projections():
    _,Z=prepare();rows=read(OUT/'leaf_index.tsv')
    raw=np.load(IN/'contours.npz')['f']
    results=[];glyphs=[]
    for g in GLYPHS:
        idx=np.array([i for i,r in enumerate(rows) if r['g']==g])
        ar=lambda key:np.array([rows[i][key] for i in idx])
        shape=Z[ar('index').astype(int)].astype(float);curve=raw[idx,:78].astype(float);phy=nuisance(raw[idx],ar('xh').astype(float))
        hand=ar('hand');sheet=ar('sheet');page=ar('p');sect=ar('sect')
        clusters=aggregate_by_index(idx,rows)
        parts={key:np.asarray(v) for key,v in clusters.items()}
        for mode in PROFILES:
            X={'plain':shape,'adjusted':np.column_stack([shape,phy]),'curves':curve,'ink':phy,'herbal':shape}[mode]
            dims=shape.shape[1] if mode=='adjusted' else X.shape[1]
            ok=~np.isin(sheet,['H2','M3'])
            if mode=='herbal':ok&=sect=='H'
            blocks={k:Moment.from_samples(X[ok&(sheet==k)]) for k in np.unique(sheet[ok])}
            labels={k:hand[np.flatnonzero(ok&(sheet==k))[0]] for k in blocks}
            for h in '123':
                pool=[k for k in blocks if labels[k]==h and k not in ('F1','H1')]
                for src in ('F1','H1'):
                    if src not in blocks:continue
                    a=blocks[src]
                    # If the held-out page comes from another class its block is already excluded.
                    # Test the comparison only with a real independent template left.
                    for dst in ['OTHER']+pool:
                        ps=[blocks[k] for k in pool if k!=dst]
                        if not ps:continue
                        b=Moment.combine(ps)
                        ax,mid=coefficients(a,b,dims,mode=='adjusted')
                        keys=[key for key,sel in parts.items() if sheet[sel[0]]!=src and (sheet[sel[0]]==dst or (dst=='OTHER' and sheet[sel[0]] not in pool))]
                        if not keys:continue
                        ix=np.concatenate([parts[q] for q in keys])
                        score=np.empty(len(X));score[ix]=X[ix]@ax-mid
                        for q in keys:
                            sel=parts[q];p=page[sel[0]]
                            if mode=='herbal' and sect[sel[0]]!='H' and p not in FOCUS:continue
                            m=score[sel]
                            results.append(dict(p=p,part=q,hand=hand[sel[0]],sheet=sheet[sel[0]],g=g,N=len(m),mode=mode,origin=src,rival=h,n5=a.n,nneg=b.n,
                                avg=round(float(m.mean()),6),med=round(float(np.median(m)),6),n_above=int(sum(m>0))))
                            if q==p and p in ('f65v','f82v') and mode in ('plain','herbal','adjusted'):
                                for i in sel:
                                    glyphs.append(dict(p=p,idx=idx[i],word=rows[idx[i]]['word'],j=rows[idx[i]]['j'],g=g,mode=mode,origin=src,rival=h,axis=round(float(score[i]),6)))
    write(OUT/'leaf_by_glyph.tsv',results)
    write(OUT/'leaf_candidates.tsv',glyphs)
    return results
def report(results):
    groups=defaultdict(dict)
    for a in results:
        key=tuple(a[k]for k in ('p','part','hand','sheet','mode','origin','rival'))
        groups[key][a['g']]=(float(a['avg']),int(a['N']))
    out=[]
    for (p,q,h,b,m,o,r),v in groups.items():
        tall=[v[g] for g in ('k','t') if g in v]
        low=[v[g] for g in SMALL if g in v]
        high_score=np.mean([x[0]for x in tall]) if tall else np.nan
        low_score=np.mean([x[0]for x in low]) if low else np.nan
        nh=sum(x[1]for x in tall);nl=sum(x[1]for x in low)
        both=(high_score+low_score)/2
        n0=v.get('n',(np.nan,0))
        fmt=lambda f:round(float(f),5) if np.isfinite(f) else ''
        out.append(dict(p=p,part=q,h=h,sheet=b,mode=m,origin=o,rival=r,tall=fmt(high_score),low=fmt(low_score),finial=fmt(n0[0]),mix=fmt(both),n_tall=nh,n_low=nl,n_fin=n0[1],eligible=int(nh>=4 and nl>=20 and len(low)>=3 and len(tall)==2)))
    out=sorted(out,key=lambda a:tuple(a[k] for k in ('part','mode','origin','rival')))
    write(OUT/'leaf_scores.tsv',out)
    collect=defaultdict(list)
    for q in out:
        if q['eligible'] and q['part']==q['p']:
            collect[q['p'],q['h'],q['sheet'],q['mode'],q['origin']].append(q)
    joint=[]
    for (p,h,s,m,o),zs in collect.items():
        if len(zs)!=3:continue
        joint.append(dict(p=p,h=h,sheet=s,mode=m,origin=o,rival=min(zs,key=lambda v:v['mix'])['rival'],score=min(v['mix'] for v in zs),tall_min=min(v['tall'] for v in zs),low_min=min(v['low'] for v in zs),**{'vs'+v['rival']:v['mix'] for v in zs}))
    write(OUT/'leaf_joint.tsv',joint)
    block=defaultdict(list)
    for v in joint:
        if v['sheet'] in ('H2','M3'):continue
        block[v['mode'],v['origin'],v['h']].append(v)
    write(OUT/'leaf_validation.tsv',[dict(mode=m,origin=o,h=h,sheets=len({v['sheet'] for v in zs}),pages=len(zs),closer5=sum(v['score']>0 for v in zs),
        both_halves=sum(v['tall_min']>0 and v['low_min']>0 for v in zs),lo=min(v['score'] for v in zs),median=round(float(np.median([v['score']for v in zs])),5),hi=max(v['score']for v in zs)) for (m,o,h),zs in sorted(block.items())])
if __name__=='__main__':report(projections())
