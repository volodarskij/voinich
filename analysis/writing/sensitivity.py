"""Exploratory follow-up to forms.py. Read FORM_PLAN.md before interpretation."""
from collections import defaultdict
import numpy as np
from extract import readtab,write
from forms import combinations,product
def run(prefix='form'):
    seed=4082026
    repeats=1024
    rng=np.random.default_rng(seed)
    data=readtab(prefix+'_cells.tsv')
    graphs={r['annotation']:r for r in readtab('timm.tsv' if prefix=='form' else prefix+'_boxes.tsv')}
    scans={r['oid']:r for r in readtab('scans.tsv')}
    desc=readtab(prefix+'_counts.tsv')
    key=[r['sheet'] for r in desc]
    hand=np.array([int(r['hand']) for r in desc])
    quire=np.array([int(r['quire']) for r in desc])
    core=hand!=5
    allF={mode:[] for mode in ['raw',4,5,6,7]}
    for glyph in ['k','iin']:
        part=[a for a in data if a['glyph']==glyph]
        sheetrow=[]; X=[]; Z=[]; group=defaultdict(lambda:defaultdict(list))
        for i,a in enumerate(part):
            j=key.index(a['sheet']);sheetrow.append(j)
            group[j][a['panel']].append(i)
            r=graphs[a['annotation']];scan=scans[r['oid']]
            X.append([float(a[f'b{t}']) for t in range(64)])
            cx=(int(r['x'])+int(r['width'])/2)/int(scan['width'])
            cy=(int(r['y'])+int(r['height'])/2)/int(scan['height'])
            Z.append([1.]+[float(a[k]) for k in ['paper','contrast','width','height']]+[cx,cy])
        sheetrow=np.asarray(sheetrow)
        X=np.asarray(X);Z=np.asarray(Z)
        # A[0] averages all boxes within sides; A[1:] select just one box per side per form.
        A=np.zeros((repeats+1,len(key),len(part)))
        for j,sides in group.items():
            for boxids in sides.values():
                A[0,j,boxids]=1/len(sides)/len(boxids)
                pick=rng.choice(boxids,size=repeats,replace=True)
                A[np.arange(1,repeats+1),j,pick]=1/len(sides)
        assert np.allclose(A.sum(2),1.)
        for mode in allF:
            if mode=='raw':res=X
            else:
                train=core&(quire!=mode)
                weight=np.sqrt(A[0,train,:].sum(axis=0))[:,None]
                coef=np.linalg.lstsq(Z*weight,X*weight,rcond=None)[0]
                res=X-Z@coef
            allF[mode].append((A.reshape(-1,len(part)) @ res).reshape(len(A),len(key),64))
    allF={mode:np.concatenate(v,axis=2) for mode,v in allF.items()}
    labels=hand[core];qs=quire[core]
    perms=[list(combinations(np.flatnonzero(qs==q),sum((qs==q)&(labels==2)))) for q in (4,5,6,7)]
    Y=np.ones((288,15),int)
    for i,groups in enumerate(product(*perms)):Y[i,list(sum(groups,()))]=2
    original,=np.flatnonzero((Y==labels).all(1))
    metrics=[];individual=[]
    for method in ['raw','adjusted']:
        hits=np.zeros((repeats+1,288,15),dtype=bool)
        for q in [4,5,6,7]:
            x=allF['raw' if method=='raw' else q][:,core,:]
            kernel=x@x.transpose(0,2,1)
            weights=[]
            for g in (1,2):
                w=(Y==g)&(qs[None,:]!=q)
                weights.append(w/w.sum(1,keepdims=True))
            # positive d[2]-d[1] => choose 1. Test-fold coefficients in w are 0.
            w1,w2=weights
            const=kernel.reshape(len(x),-1)@(np.einsum('ij,ik->ijk',w2,w2)-np.einsum('ij,ik->ijk',w1,w1)).reshape(len(Y),-1).T
            delta=const[:,:,None]+2*((kernel[:,qs==q,:]@(w1-w2).T).transpose(0,2,1))
            assert np.min(np.abs(delta))>1.e-12
            hits[:,:,qs==q]=(delta>0)==(Y[None,:,qs==q]==1)
        vals=(hits*np.where(Y==1,.05,.10)[None,:,:]).sum(axis=2)
        for subset,score in [('all',vals[:1]),('one_per_side',vals[1:])]:
            m=score.mean(0)
            n=int((m>=m[original]-1e-10).sum())
            lo,med,hi=np.quantile(score[:,original],[.05,.5,.95])
            metric=dict(method=method,sampling=subset,repeats=len(score),mean=f'{m[original]:.6f}',
                        q05=f'{lo:.6f}',q50=f'{med:.6f}',q95=f'{hi:.6f}',perm_ge=n,perm_total=len(Y),p_ge=f'{n/len(Y):.6f}')
            print(metric);metrics.append(metric)
        for j,name in enumerate(np.array(key)[core]):
            individual.append(dict(method=method,sheet=name,hand=labels[j],correct=int(hits[0,original,j]),
                          sampled_hit_fraction=f'{hits[1:,original,j].mean():.6f}'))
    compare=readtab(prefix+'_scores.tsv')[0]
    assert abs(float(metrics[0]['mean'])-float(compare['balanced']))<1.e-6 and metrics[0]['perm_ge']==int(compare['ge'])
    ranks=[]
    for a,b in [np.flatnonzero(~core),np.flatnonzero(~core)[::-1]]:
        f=allF['raw']
        d=np.linalg.norm(f-f[:,a:a+1,:],axis=2)
        r=(d<d[:,b,None]).sum(axis=1) # includes self, excludes companion
        lo,med,hi=np.quantile(r[1:],[.05,.5,.95])
        row=dict(anchor=key[a],companion=key[b],rank_all=r[0],rank05=lo,rank50=med,rank95=hi,first=int((r[1:]==1).sum()),repeats=repeats)
        ranks.append(row);print(row)
    write(prefix+'_sensitivity.tsv',metrics);write(prefix+'_residuals.tsv',individual);write(prefix+'_pair.tsv',ranks)
if __name__=='__main__':run()
