"""Infer the positions of marginal stars in a bifolio withheld from the fit."""
from hashlib import sha256
from itertools import chain
from collections import defaultdict,Counter
from functools import lru_cache
import re,csv
import numpy as np
from mark_rulers import META,PAGES,table,BASE
from loci import corpus
HASHES={}


def records(name):
    with (BASE/name).open(encoding='UTF-8') as fp:return list(csv.DictReader(fp,delimiter='\t'))


@lru_cache(maxsize=None)
def key(tag,text):
    h=sha256((tag+'\0'+text).encode()).digest()
    assert HASHES.setdefault(h,(tag,text))==(tag,text)
    return h


def string_features(words,what='all'):
    out=set()
    for j,w in enumerate(words):
        if not w:continue
        if what in ('word','all'):out.add(key('w',w))
        if what in ('all','pair','triple'):
            if j and words[j-1] and what!='triple':out.add(key('d',words[j-1]+' '+w))
            if j>=2 and words[j-1] and words[j-2] and what=='triple':out.add(key('t',' '.join(words[j-2:j+1])))
        if what not in ('char','all','abbr','head'):continue
        seq='^'+w+'$'
        for n in range(1,5):
            for k in range(len(seq)-n+1):
                value=seq[k:k+n]
                out.add(key('c',value))
                if j==0 and what=='all':out.add(key('first',value))
    return out


def cosine(sets):
    # Binary incidences indexed by SHA. A collision in key() fails immediately.
    locations=defaultdict(list)
    for i,v in enumerate(sets):
        for w in v:locations[w].append(i)
    n=len(sets);g=np.zeros((n,n))
    for ids in locations.values():
        if len(ids)>1:g[np.ix_(ids,ids)]+=1
    d=np.array([len(v) for v in sets],float)
    g[np.diag_indices(n)]=d
    r=np.sqrt(np.maximum(1,d))
    return g/r[:,None]/r[None,:]


def predict(gram,targets,fold):
    out=np.zeros(targets.shape)
    for b in sorted(set(fold)):
        train=np.flatnonzero(fold!=b)
        test=np.flatnonzero(fold==b)
        avg=targets[train].mean(axis=0)
        alpha=np.linalg.solve(gram[np.ix_(train,train)]+np.eye(len(train)),targets[train]-avg)
        out[test]=gram[np.ix_(test,train)]@alpha+avg
    return out


def score(y,f):
    # AUC and expected hits if ties straddle the cutoff.
    n=len(y);k=int(y.sum())
    assert 0<k<n
    diff=f[y==1,None]-f[y==0]
    auc=((diff>1e-10).sum()+.5*(abs(diff)<=1e-10).sum())/diff.size
    bound=np.sort(f)[-k]
    above=f>bound+1e-10
    ties=abs(f-bound)<=1e-10
    wt=above+ties*((k-above.sum())/ties.sum())
    assert np.isclose(wt.sum(),k)
    return (n,k,float(auc),float(wt@y),float(k*k/n))


def eval_all(mode,rows,y,predictions,include,target,scope,pages,out):
    pageset=np.array([r['page'] for r in rows])
    for kind,val in predictions.items():
        vals=[]
        for p in PAGES:
            ids=np.flatnonzero((pageset==p)&include)
            if not len(ids) or y[ids].sum() in (0,len(ids)):continue
            n,k,a,h,b=score(y[ids],val[ids])
            vals.append((n,k,a,h,b))
            pages.append((mode,target,scope,kind,p,META[p]['bifolio'],n,k,round(a,6),round(h,4),round(b,4)))
        if not vals:continue
        n,k,a,h,b=np.array(vals).T
        out.append((mode,target,scope,kind,len(vals),int(n.sum()),int(k.sum()),
            round(np.average(a,weights=k),6),round(a.mean(),6),round(h.sum(),4),
            round(h.sum()/k.sum(),6),round(b.sum(),4),int(sum(a>.5))))


def data(mode):
    lines=corpus(mode)
    rows=[r for r in records('mark_lines.tsv') if r['line'] in lines]
    mark={r['line']:r for r in records('mark_rows.tsv')}
    old={r['page']+'.'+r['former'] for r in mark.values() if r['former']}
    former_pages={r['page'] for r in mark.values() if r['former']}
    p=np.array([r['page'] for r in rows])
    b=np.array([r['bifolio'] for r in rows])
    y=np.array([int(bool(r['star'])) for r in rows])
    start=np.array([int(r['start']) for r in rows])
    ordinal=np.array([int(r['ordinal']) for r in rows])
    far=np.array([min(abs(ordinal[i]-ordinal[(p==z)&(start==1)]))>1 for i,z in enumerate(p)])
    clear=np.array([int(mark[r['line']]['confident']) if r['line'] in mark else 1 for r in rows],bool)
    prev=np.array([int(r['line'] in old) for r in rows])
    subsets={'all':np.ones(len(y),bool),'clear':clear,'far':far,'far_clear':far&clear,
             'nonstart':start==0,'T6':b=='T6','rest':b!='T6','far_T6':far&(b=='T6'),'far_rest':far&(b!='T6'),
             'former':np.isin(p,list(former_pages))}
    return rows,[tuple(lines[r['line']][1]) for r in rows],p,b,y,start,prev,subsets


def prediction(words,b,y,flags):
    def pf(t):return float(any('p' in w or 'f' in w for w in t))
    answers={'letters':np.array([sum(map(len,v)) for v in words],float),
             'slots':np.array([len(v) for v in words],float),
             'pf':np.array([pf(v) for v in words]),'pf_body':np.array([pf(v[1:]) for v in words]),
             'pf_first':np.array([pf(v[:1]) for v in words])}
    # Key prefix "first" is absent after the first word is hidden. No flag
    # for a removed p/f, and a second test omits entire groups containing one.
    for tag in ['text','words','head','body','without_pf','omit_words']:
        vector=[]
        for w in words:
            part=w if tag in ('text','words') else w[:1] if tag=='head' else w[1:]
            if tag=='without_pf':part=tuple(re.sub('[pf]','',s) for s in part)
            if tag=='omit_words':part=tuple('' if re.search('[pf]',s) else s for s in part)
            feats=string_features(part,'word' if tag=='words' else 'all')
            if tag not in ('text','words','head'):feats={t for t in feats if HASHES[t][0]!='first'}
            vector.append(feats)
        gram=cosine(vector)
        out=predict(gram,np.column_stack([y,flags]).astype(float),b)
        answers[tag]=out[:,0];answers['para_'+tag]=out[:,1]
    return answers


def shifts(mode,p,y,preds,out):
    # Preserve the vertical gaps in rows, including a circular wrap.
    for name,v in preds.items():
        expected=observed=0
        prob=np.array([1.])
        for page in PAGES:
            t=p==page
            a=v[t];g=y[t];k=int(g.sum())
            # Ties here are broken by ordinal. Also show AUC (tie-neutral) separately.
            selected=np.argsort(-a,kind='stable')[:k]
            near=np.zeros(len(g),int)
            for j in selected:near[max(0,j-1):j+2]=1
            count=[int(near@np.roll(g,i)) for i in range(len(g))]
            dist=np.bincount(count)/len(g)
            prob=np.convolve(prob,dist)
            observed+=count[0];expected+=np.mean(count)
        assert np.isclose(prob.sum(),1)
        out.append((mode,name,int(y.sum()),observed,round(expected,3),f'{prob[observed:].sum():.6g}'))


def check():
    assert score(np.array([1,0,1,0]),np.array([3,1,4,2]))[:4]==(4,2,1.,2.)
    assert score(np.array([1,0,1,0]),np.ones(4))[:4]==(4,2,.5,1.)
    sets=[string_features(['o','qokedy','ol'] if i%2 else ['tedy','ch','raiin']) for i in range(12)]
    g=cosine(sets)
    z=np.array([i%2 for i in range(12)])
    f=np.array([i//4 for i in range(12)])
    assert (abs(predict(g,z.astype(float),f)-z)<.1).all()
    v=z.copy();v[f==0]=1-v[f==0]
    assert np.array_equal(predict(g,z.astype(float),f)[f==0],predict(g,v.astype(float),f)[f==0])


def main():
    check()
    by=[];aggregate=[];risk=[];loc=[]
    for mode in ('ZL','IT'):
        rows,words,p,b,y,flags,former,subsets=data(mode)
        pred=prediction(words,b,y,flags)
        cols=list(pred)
        for i,r in enumerate(rows):
            loc.append([mode,r['page'],r['line'],r['bifolio'],y[i],flags[i],int(subsets['far'][i]),
                    int(subsets['clear'][i]),*(round(float(pred[k][i]),8) for k in cols)])
        for sample,t in subsets.items():
            if sample=='former':
                eval_all(mode,rows,former,pred,t,'old',sample,by,aggregate)
                eval_all(mode,rows,y,pred,t,'geo',sample,by,aggregate)
            else:eval_all(mode,rows,y,pred,t,'geo',sample,by,aggregate)
        eval_all(mode,rows,flags,pred,subsets['all'],'paragraph','all',by,aggregate)
        shifts(mode,p,y,{k:v for k,v in pred.items() if k in
                        ('text','para_text','body','without_pf','omit_words','words','letters','pf')},risk)
    table('mark_predictions.tsv','mode page tag bifolio star paragraph far clear '+' '.join(cols),loc)
    table('mark_auc.tsv','mode target sample model pages n k by_star_auc mean_auc hit_topk recall random pages_over_half',aggregate)
    table('mark_auc_each.tsv','mode target sample model page bifolio n k auc hit_topk random',by)
    table('mark_shift.tsv','mode model n near expected p_high',risk)


if __name__=='__main__':main()
