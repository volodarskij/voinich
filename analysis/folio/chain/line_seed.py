"""Held-quire prediction of variants after the first word."""
import numpy as np
from collections import defaultdict, Counter
from inside_forms import encode,families,read,FILES,write,D

def collect(book):
    rows=[]
    lines=[]
    prev=None
    rank=0
    for r in read(book):
        if r.kind!='P0':continue
        same=prev is not None and prev.p==r.p
        rank=1 if r.start or not same or prev.end else rank+1
        tail=prev.words[-1][-1:] if same else ''
        prev=r
        if not r.words[0] or len(r.words)<2:continue
        first=r.words[0]
        hist={}
        seeds={}
        out=defaultdict(list)
        for j,w in enumerate(r.words,1):
            if not w:continue
            key,bits=encode(w)
            form=''.join(key)
            for i,(f,z) in enumerate(zip([c for c in key if c in families],bits)):
                if j==1:
                    seeds[f]=z
                else:
                    rows.append(dict(q=r.q,line=r.name,j=j,slot=i,f=f,z=z,lang=r.lang,
                        form=form+'_'+str(i),position=min(j,6),last=int(j==len(r.words)),
                        char=first[0],word=first,tail=tail or '?',rank=rank,length=len(r.words),
                        opening=int(rank==1),intervened=bool(out[f]),previous=hist.get(f,'?'),seed=seeds.get(f,'?')))
                    out[f].append(str(z))
                hist[f]=z
        lines.append(dict(line=r.name,q=r.q,char=first[0],word=first,tail=tail or '?',rank=rank,length=len(r.words),
                    **{'seed'+f:seeds.get(f,'?') for f in families},**{f:''.join(out[f]) for f in families}))
    write(D/f'{book}-line-input.tsv',lines)
    return rows

def ids(vals):
    d={}
    return np.array([d.setdefault(v,len(d)) for v in vals])

def sigmoid(a):return 1/(1+np.exp(-a))

def fit(x,y,train,base,alpha,steps):
    score=base.copy()
    coefs=[np.zeros(k.max()+1) for k in x]
    for _ in range(steps):
        for k,b in zip(x,coefs):
            p=sigmoid(score)
            u=np.bincount(k,(y-p)*train)-alpha*b
            h=np.bincount(k,p*(1-p)*train)+alpha
            delta=np.clip(u/h,-1,1)
            b+=delta
            score+=delta[k]
    return score

def run(book):
    rows=collect(book)
    reports=[]
    details=[]
    methods=['char','word','tail','rank','length','seed','opening']
    for f in families:
        a=[r for r in rows if r['f']==f]
        y=np.array([r['z'] for r in a])
        q=np.array([r['q'] for r in a])
        far=np.array([r['j']>=5 for r in a])
        known=np.array([r['seed']!='?' for r in a])
        cols={k:ids(r[k] for r in a) for k in ['lang','form','position','last','previous']+methods}
        for online in [False,True]:
            keys=['lang','form','position','last']+(['previous'] if online else [])
            preds={m:np.zeros(len(y)) for m in ['base']+methods}
            for fold in sorted(set(q)):
                test=q==fold
                base=fit([cols[k] for k in keys],y,~test,np.zeros(len(y)),3,12)
                preds['base'][test]=base[test]
                for m in methods:
                    pred=fit([cols[m]],y,~test,base,6,4)
                    # Unknown values do not supply a starting bit or a previous ending.
                    if m in ('tail','seed'):
                        missing=cols[m]==next((cols[m][j] for j,r in enumerate(a) if r[m]=='?'),-1)
                        pred[missing]=base[missing]
                    preds[m][test]=pred[test]
            losses={m:np.logaddexp(0,s*(1-2*y))/np.log(2) for m,s in preds.items()}
            for m in methods:
                valid=known if m=='seed' else np.array([r[m]!='?' for r in a])
                subsets=[('all',valid),('far',valid&far)]
                if m=='seed':
                    subsets.append(('intervened',valid&np.array([r['intervened'] for r in a])))
                if m=='rank':
                    subsets.append(('later_lines',valid&np.array([r['rank']>1 for r in a])))
                for subset,mask in subsets:
                    if not mask.any():continue
                    gain=losses['base']-losses[m]
                    info=dict(stream=f,online=int(online),feature=m,subset=subset)
                    folds=[]
                    for fold in sorted(set(q[mask])):
                        ix=mask&(q==fold)
                        folds.append(gain[ix].mean())
                        details.append(dict(**info,fold=fold,N=int(ix.sum()),gain=folds[-1]))
                    reports.append(dict(**info,N=int(mask.sum()),base=losses['base'][mask].mean(),
                        loss=losses[m][mask].mean(),gain=gain[mask].mean(),wins=sum(v>1e-10 for v in folds),folds=len(folds)))
    write(D/f'{book}-line-seed.tsv',reports)
    write(D/f'{book}-line-folds.tsv',details)

if __name__=='__main__':
    for b in FILES:run(b)
