"""Other glyphs, validation and exhaustive reweighting of the six lines of f65v."""
from unused import *
from neighbors import features,distance,SMALL,prepare,FOCUS
import itertools,math
PRIMARY=('k','t')+SMALL
def original():
    _,Z=prepare()
    data=read(OUT/'leaf_index.tsv')
    return data,Z[[int(t['index']) for t in data]]
def spans(r):
    by=defaultdict(list)
    for i,t in enumerate(r):by[t['p'],t['g']].append(i)
    return by
def nearest(ps,M,name):
    f=[fol(p)for p in ps];sheets=np.array([a['bifolio']for a in f]);labels=np.array([a['hand'] for a in f])
    results=[]
    for i,p in enumerate(ps):
        candidates=np.flatnonzero(sheets!=sheets[i])
        near=candidates[np.argsort(M[i,candidates],kind='stable')]
        h=labels[near]
        above=lambda v:next((j+1 for j,t in enumerate(v)if t),'')
        prefix=next((k for k,a in enumerate(h)if a!='5'),len(h))
        ranks={k:above(h==k) for k in ('1','2','3','5')}
        results.append(dict(model=name,p=p,h=labels[i],sheet=sheets[i],N=len(near),wins=prefix,first=ps[near[0]],first_h=h[0],
                        closest=','.join(ps[j]for j in near[:5]),first4_5=int(sum(h[:4]=='5')),first4_H1=int(sum(sheets[near[:4]]=='H1')),
                        H1=above(sheets[near]=='H1'),F1=above(sheets[near]=='F1'),**{'h'+k:v for k,v in ranks.items()}))
    return results
def test_scales():
    rows=read(OUT/'unused.tsv');A=np.load(IN/'unused.npz')['f'].astype(float);by=spans(rows);pop=cohort()
    audit=[];focus=[]
    ps,modes=features()
    for k,M in modes.items():audit+=nearest(ps,M,'main_'+k)
    for group,glyphs in list(GROUPS.items())+[(g,(g,))for g in GROUPS['all6']]:
        for fair in (False,True):
            ps=[p for p in pop if all(len(by[p,g])>int(fair) for g in glyphs)]
            if 'f65v' not in ps:continue
            M=np.zeros((len(ps),len(ps)))
            for g in glyphs:
                samples=[A[by[p,g]] for p in ps];D=distance(np.stack([v.mean(0) for v in samples]))
                if fair:
                    corr=np.array([v.var(0,ddof=1).sum()/len(v)for v in samples])
                    D-=corr[None,:]+corr[:,None]
                M+=D/(np.var(np.concatenate(samples),axis=0).sum()*len(glyphs))
            name=group+('_fair' if fair else '')
            audit+=nearest(ps,M,name)
            j=ps.index('f65v')
            near=[i for i in np.argsort(M[j],kind='stable') if fol(ps[i])['bifolio']!='H2']
            for k,i in enumerate(near,1):
                f=fol(ps[i])
                focus.append(dict(model=name,rank=k,p=ps[i],hand=f['hand'],sheet=f['bifolio'],distance=round(float(M[j,i]),6)))
    write(OUT/'distance_audit.tsv',audit);write(OUT/'unused_list.tsv',focus)
    out=[]
    for model in dict.fromkeys(r['model']for r in audit):
        for h in '*1235':
            z=[a for a in audit if a['model']==model and (h=='*' or a['h']==h) and a['p']!='f65v']
            if z:
                out.append(dict(model=model,h=h,n=len(z),first_ok=sum(a['first_h']==a['h']for a in z),first5=sum(a['first_h']=='5'for a in z),
                    first2_5=sum(a['wins']>=2 for a in z),first3_5=sum(a['wins']>=3 for a in z),first4_5=sum(a['wins']>=4 for a in z),
                    threeH1=sum(a['first4_H1']>=3 for a in z)))
    write(OUT/'distance_quality.tsv',out)
def weights():
    yield 'all',np.ones(6),0
    yield 'top',np.array([1,1,1,0,0,0]),0
    yield 'bottom',np.array([0,0,0,1,1,1]),0
    for i in range(6):yield 'drop'+str(i+1),np.ones(6)-np.eye(6)[i],0
    for seq in itertools.combinations_with_replacement(range(6),6):
        w=np.bincount(seq,minlength=6)
        mult=720//math.prod(math.factorial(k)for k in w)
        yield 'repeat',w,mult
def resample():
    draws=list(weights())
    assert sum(d[2]for d in draws)==6**6
    W=np.stack([r[1] for r in draws]);out=[];tab=[]
    extra=read(OUT/'unused.tsv');U=np.load(IN/'unused.npz')['f'];org,A=original()
    for name,glyphs,rows,Z in [('main',PRIMARY,org,A)]+[(s,g,extra,U)for s,g in GROUPS.items()]:
        pop=cohort();by=spans(rows)
        pop=[p for p in pop if all(by[p,g]for g in glyphs)]
        ps=[p for p in pop if fol(p)['bifolio']!='H2']
        f=[fol(p)for p in ps]
        sheets=np.array([o['bifolio']for o in f]);h=np.array([o['hand'] for o in f])
        X=Z.astype(float);D=np.zeros((len(draws),len(ps)));used=np.zeros(len(draws))
        for g in glyphs:
            ref=[X[by[p,g]] for p in pop];var=np.var(np.concatenate(ref),axis=0).sum()
            means=np.stack([X[by[p,g]].mean(0) for p in ps])
            ix=by['f65v',g];lines=np.array([int(rows[i]['line'].split('.')[1])-1 for i in ix]);weight=W[:,lines];count=weight.sum(axis=1)
            body=(weight/np.maximum(count,1)[:,None])@X[ix]
            B=np.sum(body**2,axis=1)[:,None]+np.sum(means**2,axis=1)[None,:]-2*body@means.T
            a=(.25 if g in ('k','t') else .1) if name=='main' else 1/len(glyphs)
            D+=(B/var)*a*(count>0)[:,None]
            used+=(count>0)
        for (q,w,n),values,G in zip(draws,D,used):
            near=np.argsort(values,kind='stable');a=near[0]
            other=[i for i in near if fol(ps[i])['quire']!=fol('f65v')['quire']]
            out.append(dict(model=name,scenario=q,weights=''.join(str(int(k))for k in w),multiplicity=n,ng=int(G),complete=int(G==len(glyphs)),
              first=ps[a],h=h[a],sheet=sheets[a],first3=int(sum(h[near[:3]]=='5')),first4=int(sum(h[near[:4]]=='5')),
              r3=int(np.flatnonzero(h[near]=='3')[0]+1),r5=int(np.flatnonzero(h[near]=='5')[0]+1),
              firstoutside=ps[other[0]],h_outside=h[other[0]],closest=','.join([ps[i]for i in near[:4]])))
        for complete in (0,1):
            sel=[r for r in out if r['model']==name and r['scenario']=='repeat' and r['complete']>=complete]
            def ct(check):return sum(r['multiplicity']for r in sel if check(r))
            tab.append(dict(model=name,full=complete,N=ct(lambda r:True),H1=ct(lambda r:r['sheet']=='H1'),F1=ct(lambda r:r['sheet']=='F1'),hand3=ct(lambda r:r['h']=='3'),
                            hand5=ct(lambda r:r['h']=='5'),outside5=ct(lambda r:r['h_outside']=='5'),all4=ct(lambda r:r['first4']==4),closer5=ct(lambda r:r['r5']<r['r3'])))
    write(OUT/'line_resample.tsv',out);write(OUT/'line_summary.tsv',tab)
def run():test_scales();resample()
if __name__=='__main__':run()
