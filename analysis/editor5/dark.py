"""In-page dark outliers. The controls are real data; only tabular scores are resampled."""
from sources import *
import numpy as np
def ranktable():
    data=read(OUT/'glyphs.tsv')
    ranks=defaultdict(dict)
    for r in read(OUT/'rank_normal.tsv'):
        ranks[int(r['index'])][r['origin']]=float(r['rank'])
    bypage=defaultdict(list)
    for i,rs in ranks.items():
        r=data[i]
        if len(rs)==2 and r['delta'] and r['g'] in ('k','n','f','s','sh','t'):
            bypage[(r['p'],r['g'])].append(dict(r,i=i,F=rs['F1'],H=rs['H1'],both=float(max(rs.values())<=.05),two=float(max(rs.values())<=.01)))
    return bypage
def weights(v):
    a=np.asarray(v,float);k=len(a)//10
    cut=np.sort(a)[-k]
    return (a>cut).astype(float)+(a==cut)*(k-sum(a>cut))/sum(a==cut)
def permtest(deltas,seed=2405):
    x=np.array(deltas,float); n=len(x)
    rng=np.random.default_rng(seed)
    boots=[]
    for i in range(10):boots.extend(rng.choice(x,(2000,n),replace=True).mean(axis=1))
    if n<=17:
        a=np.arange(1<<n)[:,None]
        stats=(((a>>np.arange(n))&1)*2-1)@x
        p=float(np.mean(stats>=x.sum()-1e-10))
    else:
        ge=sum(int((((rng.integers(0,2,(5000,n))*2-1)@x)>=x.sum()-1e-10).sum()) for _ in range(10))
        p=(ge+1)/50001
    l,u=np.quantile(boots,[.025,.975])
    return np.round([x.mean(),l,u,p],6)
def context(r,sub):
    if sub=='loose':return (r['pre']=='#',r['post']=='#')
    if sub=='strict':return (r['pre'],r['post'])
    return 'all'
def page_level(bypage):
    full=[];inds=[]
    for (p,g),rs in bypage.items():
        if len(rs)<10:continue
        for feat in ['delta','contrast']:
            w=weights([r[feat] for r in rs])
            if feat=='delta':
                inds.extend(dict(index=r['i'],p=p,g=g,h=r['hand'],sheet=r['sheet'],word=r['word'],j=r['j'],level=r[feat],fraction=round(t,6),F=r['F'],H=r['H'],both=r['both'],two=r['two']) for t,r in zip(w,rs))
            for sub in ['all','loose','strict'] if feat=='delta' else ['all']:
                A=np.zeros(len(rs),float);B=A.copy()
                for key in set(context(r,sub) for r in rs):
                    loc=np.array([context(r,sub)==key for r in rs])
                    # Dark and baseline groups disjoint except unresolved equal contrasts at cut.
                    pos=w[loc].sum();neg=(1-w[loc]).sum()
                    if pos<1e-6 or neg<1e-6:continue
                    A[loc]=w[loc];B[loc]=(1-w[loc])*pos/neg
                if A.sum()<1e-6:continue
                meta=dict(p=p,g=g,h=rs[0]['hand'],sheet=rs[0]['sheet'],feat=feat,how=sub,N=len(rs),dark=round(A.sum(),5))
                for mod in ['F','H','both','two']:
                    values=np.array([r[mod] for r in rs])
                    true=A@values/A.sum();other=B@values/B.sum()
                    full.append(meta|dict(model=mod,dark_avg=round(true,7),other_avg=round(other,7),shift=round((other-true if mod in ['F','H'] else true-other),7)))
    write(OUT/'dark_samples.tsv',inds)
    write(OUT/'dark_pages.tsv',full)
    return full,inds
def summary(full):
    groups=defaultdict(list)
    for r in full:
        for glyph in ([r['g'],'kn'] if r['g'] in ('k','n') else [r['g']]):
            for hand in ['ALL',r['h']]:
                groups[r['feat'],r['how'],glyph,hand,r['model']].append(r)
    result=[]
    for (feat,sub,g,h,m),rs in groups.items():
        block=defaultdict(list)
        for q in rs:block[q['sheet']].append(q['shift'])
        effect=[np.mean(z) for z in block.values()]
        if len(effect)<3:continue
        if len(effect)>=6 and g in ('k','n','kn') and (h=='ALL' or (feat=='delta' and sub=='all')) and m in ('F','H'):
            val,lo,hi,p=permtest(effect)
        else:val,lo,hi,p=round(float(np.mean(effect)),6),'','',''
        result.append(dict(feat=feat,how=sub,g=g,h=h,model=m,pages=len({v['p']for v in rs}),page_g=len(rs),blocks=len(block),sample=sum(v['N'] for v in rs),dark=round(sum(v['dark'] for v in rs),4),shift=val,low=lo,high=hi,one_sided=p))
    write(OUT/'dark_summary.tsv',result)
def power(inds):
    ref=defaultdict(list)
    for a in read(OUT/'rank_other5.tsv'):
        ref[a['testblock'],a['g'],a['origin'][0]].append(float(a['rank']))
    groups=defaultdict(list)
    for r in inds:
        if r['g'] in ('k','n'):groups[r['p'],r['g']].append(r)
    rng=np.random.default_rng(1526)
    R=1000
    results=[]
    for model in ['F','H']:
        perblock=defaultdict(list)
        for (page,g),sub in groups.items():
            b=sub[0]['sheet'];v=np.array([a[model] for a in sub]);k=len(sub)//10
            # 1000 neutral reassignments of 'dark' within page and glyph.
            pick=np.argsort(rng.random((R,len(sub))),axis=1)[:,:k]
            obs=v[pick]
            usual=(v.sum()-obs.sum(axis=1))/(len(v)-k)
            five=rng.choice(ref[b,g,model],size=obs.shape)
            rand=rng.random(obs.shape)
            perblock[b].append(np.stack([usual-np.where(rand<q,five,obs).mean(axis=1) for q in [0,.05,.10,.20,.50,1]]))
        v=np.stack([np.mean(group,axis=0) for group in perblock.values()],axis=-1)
        flips=rng.integers(0,2,(999,v.shape[-1]))*2-1
        for q,M in zip([0,.05,.10,.20,.50,1],np.moveaxis(v,0,0)):
            p=(1+np.sum((M@flips.T)>=M.sum(axis=-1,keepdims=True)-1e-10,axis=1))/1000
            results.append(dict(model=model,replaced=q,rep=R,blocks=M.shape[1],mean_shift=round(float(M.mean()),6),detection=round(float((p<=.05).mean()),4)))
    write(OUT/'dark_injection.tsv',results)
def run():
    full,inds=page_level(ranktable())
    summary(full);power(inds)
if __name__=='__main__':run()
