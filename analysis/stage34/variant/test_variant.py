"""Reproduce the masked-ending experiments and conditional randomization tests."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from source import read, write, Counter, defaultdict
from typing import NamedTuple
import numpy as np
from concurrent.futures import ProcessPoolExecutor
HERE=Path(__file__).resolve().parent
ordinary=['r','l','y','n','s','d','other','delete']
names=['all']+ordinary+['m','g','hidden']
alph='oeaydiklrtnqshcpfmg'
class Word(NamedTuple):
    q:str
    hand:str
    end:int # 0 internal, 1 line-final, 2 paragraph-final
    name:str
    v:str
    c:str
    stem:str

def tokens(book='ZL',join=False):
    for row in read(book,join=join):
        if row.kind not in ('P0','P1'): continue
        for i,w in enumerate(row.words):
            if not w: continue
            end=1+int(row.end) if i==len(row.words)-1 else 0
            c=w[-1] if w[-1] in 'rlynsdmg' else 'other'
            if len(w)>1:yield Word(row.q,row.hand,end,row.name,w,c,w[:-1])
            if c not in ('m','g'):yield Word(row.q,row.hand,end,row.name,w,'delete',w)

def keys(w): return ('',w[-1],w[-2:],w)
def fit(rows,targets,names=names,*,prior_extra=(),levels=False):
    # Prefix tree of reversed stems with three levels. Pool ordinary categories for backoff.
    voc=[{} for _ in range(4)]
    def code(w):
        return [v.setdefault(k,len(v)) for v,k in zip(voc,keys(w))]
    code_rows=np.array([code(r.stem) for r in rows]).T
    code_test=np.array([code(r.stem) for r in targets]).T
    counts=[]
    q=sorted(set(r.q for r in rows))
    nc=len(names)
    a=np.array([names.index(r.c) for r in rows])
    h=np.array([q.index(r.q) for r in rows])
    e=np.array([r.end for r in rows])
    for co,vc in zip(code_rows,voc):
        mat=np.zeros((len(q),3,nc,len(vc)),np.int32)
        np.add.at(mat,(h,e,a,co),1)
        mat[:,:,0]=mat[:,:,1:8].sum(axis=2)
        counts.append(mat)
    s=np.array([r.end for r in targets])
    alen=len(alph)
    # Geometric base measure on nonempty strings. A single-character suffix
    # at level 2 indicates STOP and has exactly one continuation at level 3.
    base=[1/alen,
          np.array([.25 if len(r.stem)==1 else .75/alen for r in targets]),
          np.array([1. if len(r.stem)==1 else .25*(.75/alen)**(len(r.stem)-2) for r in targets])]
    def enrich(N,D,alpha,b):
        return (N+alpha*b)/(D+alpha)
    def predict(q0):
        tables=[]
        for t,idx in zip(counts,code_test):
            tr=(t.sum(axis=0)-t[q.index(q0)])[:,:,idx].astype(float)
            tables.append((tr.sum(0),tr[1:].sum(0),np.where(s==1,tr[1],tr[2])))
        out=1.
        layers=[]
        for lev,(d,n) in enumerate(zip(tables,tables[1:])):
            # Common prior trained outside test quire, equally pooling stems and full words.
            prior=[0,8]+[names.index(t) for t in prior_extra]
            p=enrich(n[0][prior].sum(0),d[0][prior].sum(0),1.,base[lev])
            p=enrich(n[0],d[0],[25,15,12][lev],p)
            p=enrich(n[1],d[1],[50,25,15][lev],p)
            p=enrich(n[2],d[2],[50,25,15][lev],p)
            out=out*p
            if levels: layers.append(p.T)
        return np.stack(layers) if levels else out.T
    return predict

def mix(x):
    w=np.ones(8)/8
    for _ in range(120):
        resp=x*w
        new=(resp/resp.sum(axis=1,keepdims=True)).sum(axis=0)+.5
        new/=new.sum()
        if abs(new-w).max()<1e-8: break
        w=new
    return w

def runmodel(rows,label,targets=('m','g')):
    tests=[r for r in rows if r.end and r.c in targets]
    pred=fit(rows,tests)
    out=[];details=[];weights=[]
    for q in sorted(set(r.q for r in tests)):
        prob=pred(q)
        for t in targets:
            held=np.array([r.q==q and r.c==t for r in tests])
            train=np.array([r.q!=q and r.c==t for r in tests])
            if not held.any():continue
            w=mix(prob[train,1:9])
            weights.append(dict(dataset=label,target=t,q=q,count=int(held.sum()),**dict(zip(ordinary,w))))
            for i in np.flatnonzero(held):
                r=tests[i]
                p=prob[i]
                scores=np.log2(np.r_[p[1:9],p[names.index(t)],p[1:9]@w]/p[0])
                details.append(dict(dataset=label,target=t,q=q,loc=r.name,end=r.end,word=r.v,stem=r.stem,
                                    **dict(zip(ordinary+['own','mix'],scores))))
    for t in targets:
        sub=[d for d in details if d['target']==t]
        qs=sorted(set(d['q'] for d in sub))
        groups={q:[r for r in sub if r['q']==q] for q in qs}
        groups.update(ALL=sub,nonT=[r for r in sub if r['q']!='T'],line=[r for r in sub if r['end']==1],par=[r for r in sub if r['end']==2])
        for q,grp in groups.items():
            if grp: out.append(dict(dataset=label,target=t,group=q,count=len(grp),
                    **{k:np.mean([r[k] for r in grp]) for k in ordinary+['own','mix']}))
        out.append(dict(dataset=label,target=t,group='equal_q',count=len(qs),
                    **{k:np.mean([np.mean([r[k] for r in groups[q]])for q in qs]) for k in ordinary+['own','mix']}))
    return out,details,weights

def permute(args):
    rows,t,c,strat,seed,label,B=args
    rng=np.random.default_rng(seed)
    strata=defaultdict(list)
    for r in rows:
        if not r.end or r.c not in (t,c):continue
        key=(r.q,r.end)
        if 'hand' in strat: key+=(r.hand,)
        if 'prefix' in strat:key+=(r.stem[-1],)
        if 'len' in strat:key+=(len(r.stem),)
        strata[key].append(r)
    kept=[]
    for key,rs in strata.items():
        n=sum(r.c==t for r in rs)
        if n>0 and n<len(rs):kept.append((rs,n))
    # Sum squared residuals in three categorical partitions.
    # Given the number carrying t in each stratum, relabel complete stems
    # without replacement. Sparse crosstabs handle ties among repeated stems.
    vocab=sorted({r.stem for rs,n in kept for r in rs})
    ids={v:i for i,v in enumerate(vocab)}
    obs=np.zeros(len(vocab))
    exp=np.zeros(len(vocab))
    sam=np.zeros((len(vocab),B),dtype=np.int16)
    for rs,n in kept:
        counts=Counter(r.stem for r in rs)
        ix=[ids[k] for k in counts]
        vals=np.array(list(counts.values()),dtype=int)
        obs+=np.bincount([ids[r.stem] for r in rs if r.c==t],minlength=len(vocab))
        exp[ix]+=vals*n/len(rs)
        sam[ix]+=rng.multivariate_hypergeometric(vals,n,size=B,method='count').T.astype(np.int16)
    val=np.zeros(B+1)
    for L in (1,2,-1):
        gr=defaultdict(list)
        for i,v in enumerate(vocab):
            gr[v[-L:] if L>0 else v].append(i)
        for ii in gr.values():
            expected=exp[ii].sum()
            val[0]+=(obs[ii].sum()-expected)**2
            val[1:]+=(sam[ii].sum(axis=0)-expected)**2
    p=(1+np.sum(val[1:]>=val[0]-1e-7))/(1+B)
    return dict(dataset=label,target=t,ref=c,strata=strat,n_target=sum(n for rs,n in kept),
                n_ref=sum(len(rs)-n for rs,n in kept),groups=len(kept),stat=val[0],p=p,p16=min(1.,16*p),B=B)

def hide(rows,kind,seed):
    rng=np.random.default_rng(seed)
    out=[]
    for r in rows:
        if r.c in ('m','g'):continue
        if r.end and r.c!='delete':
            rate= (0.25 if r.c in 'rl' else 0.) if kind=='r+l' else (
                (.80 if r.stem[-1]=='a' else .05) if r.c=='r' else 0.) if kind=='r(a)' else (
                .50 if r.c==kind else 0.)
            if rng.random()<rate:
                r=r._replace(c='hidden')
        out.append(r)
    marked={r.name for r in out if r.c=='hidden'}
    return [r for r in out if not (r.c=='delete' and r.end and r.name in marked)]
def main():
    summary=[];ds=[];ws=[];tasks=[];ctrl=[]
    for label,book,join in [('ZL','ZL',False),('IT','IT',False),('ZLjoin','ZL',True)]:
        rows=list(tokens(book,join))
        a,b,c=runmodel(rows,label);summary+=a;ds+=b;ws+=c
        final=[r for r in rows if r.end]
        for target in 'mg':
            for cand in ordinary:
                for strat in (['q+end','q+end+hand'] if label=='ZL' else ['q+end']):
                    tasks.append((final,target,cand,strat,1000+len(tasks),label,9999))
            if label=='ZL':
                for cand in ('rl' if target=='m' else 'y'):
                    for strat in ['q+end+hand+prefix','q+end+hand+len','q+end+hand+prefix+len']:
                        tasks.append((final,target,cand,strat,1000+len(tasks),label,9999))
    rows=list(tokens())
    for i,kind in enumerate(['r','l','y','n','r+l','r(a)']):
        masked=hide(rows,kind,510+i)
        label='sim_'+kind
        a,b,c=runmodel(masked,label,['hidden']);summary+=a;ds+=b;ws+=c
        for ref in (['r','l'] if kind=='r+l' else [kind[0]]):
            tasks.append(([r for r in masked if r.end],'hidden',ref,'q+end',1000+len(tasks),label,9999))
        x=np.array([[r[k] for k in ordinary] for r in b])
        rng=np.random.default_rng(1080+i)
        for n in (15,61):
            ids=np.array([rng.choice(len(b),n,replace=False) for j in range(1000)])
            wins=np.bincount(x[ids].mean(1).argmax(1),minlength=len(ordinary))
            ctrl.append(dict(dataset=label,count=n,**dict(zip(ordinary,wins))))
    for name,obj in [('scores',summary),('held',ds),('weights',ws),('sim_wins',ctrl)]:
        write(HERE/(name+'.tsv'),obj)
    with ProcessPoolExecutor(4) as executor:
        tests=list(executor.map(permute,tasks))
    write(HERE/'permutation.tsv',tests)
if __name__=='__main__':main()
