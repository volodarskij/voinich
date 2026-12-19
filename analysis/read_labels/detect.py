"""Location if it exists vs proposing a split for previously unmarked text."""
import zipfile
import math
import numpy as np
from PIL import Image
from common import group, read, write, rows, HERE
from breaks import tests, estimate, candidates, top
from inventory import machines, folio, separate, ARCHIVE
from optics import observe, scan_path

def outcomes(tag,method,cs,places,confidence,threshold):
    use=np.ones(len(cs))
    levels=np.asarray(confidence)
    if threshold=='top1pct':
        size=math.ceil(len(cs)/100)
        floor=sorted(levels,reverse=True)[size-1]
        use[levels<floor]=0
        use[levels==floor]=(size-(levels>floor).sum())/(levels==floor).sum()
    else:
        use=(levels>=threshold).astype(float)
    expected=np.array([bool(c.splits) for c in cs])
    correct=np.array([c.splits==(k,) for c,k in zip(cs,places)])
    wrong=use@(expected & ~correct)
    false=use@(~expected)
    good=use@correct
    missing=(1-use)@expected
    assert np.isclose(good+wrong+missing,expected.sum())
    assert np.isclose(good+wrong+false,use.sum())
    return [tag,method,threshold,len(cs),expected.sum(),use.sum(),good,wrong,false,missing,
            good/use.sum() if use.sum() else '',good/expected.sum() if expected.sum() else '']

def raw(cs,counts,tag):
    keys=[];conf=[]
    for c in cs:
        m=candidates(c.word,counts[c.q])
        hits=top(m)
        keys.append(hits[0] if len(hits)==1 else -1)
        conf.append(m[hits[0]][0] if len(hits)==1 else -np.inf)
    result=[]
    for cut in (0,1,2,3,4):
        trial=outcomes(tag,'text_unique_ratio_above',cs,keys,conf,np.nextafter(float(cut),np.inf))
        trial[2]=cut
        result.append(trial)
    return result

def measured(cs):
    # Re-measure every candidate in the same way, without using the true cut
    # to pick glyphs or locate the letter pair. Coverage includes controls.
    eligible={r['page'] for r in rows(HERE/'ink_sources.tsv')}
    locations={};out=[]
    with zipfile.ZipFile(ARCHIVE) as ar:
        for page,records in group(cs,lambda c:c.page).items():
            if page not in eligible:continue
            f=folio(ar,page)
            lookup=machines(f)
            with Image.open(scan_path(page)) as src:
                im=np.asarray(src.getchannel('G'))
            for c in records:
                k=(c.name,c.ix)
                if k in locations:continue
                seq=lookup(c.name,c.word,c.ix)
                if not seq or len(seq)<2 or any(a[3]!='T1' for a in seq):continue
                result={pos:observe(im,a,b) for pos,a,b in separate(seq)}
                if not all(result.values()):continue
                locations[k]={j:val[0] for j,val in result.items()}
                out.extend([[page,c.name,c.ix,c.word,j,val[0]] for j,val in result.items()])
    write('ink_positions.tsv','panel id ix word position blank',out)
    return locations

def sigmoid(t):
    return 1/(1+np.exp(-np.clip(t,-50,50)))

def regression(X,y):
    # Penalized binomial fit, standard intercept, deterministic Newton steps.
    assert 0<y.sum()<len(y)
    beta=np.zeros(X.shape[1])
    beta[0]=np.log(y.mean()/(1-y.mean()))
    R=np.eye(len(beta));R[0,0]=0
    def loss(b):
        h=X@b
        return np.logaddexp(0,h).sum()-y@h+0.5*b@R@b
    for _ in range(100):
        p=sigmoid(X@beta)
        H=(X.T*(p*(1-p)))@X+R
        gradient=X.T@(y-p)-R@beta
        step=np.linalg.solve(H,gradient)
        if np.max(np.abs(step))<1e-8:break
        previous=loss(beta)
        while loss(beta+step)>previous-0.0001*(gradient@step)+1e-12:
            step *= 0.5
        beta+=step
    assert np.max(np.abs(X.T@(y-sigmoid(X@beta))-R@beta))<1e-5
    return beta

def predict(tag,cs,locations,counts):
    sample=[c for c in cs if (c.name,c.ix) in locations]
    assert len(sample)==len(set((c.name,c.ix) for c in sample))
    decisions=[];details=[];coeff=[]
    ptr=[];y=[];ink=[];edges=[];ids=[]
    for i,c in enumerate(sample):
        items=locations[c.name,c.ix]
        ptr.append((len(y),len(y)+len(items)))
        for j,gap in items.items():
            edges.append(c.word[j-1:j+1]);ink.append(gap);y.append(int(c.splits==(j,)));ids.append(j)
    y=np.array(y,dtype=float)
    ink=np.minimum(ink,28)/8
    ix=np.repeat([c.q for c in sample],[r-l for l,r in ptr])
    predictions=np.zeros((len(y),3))
    methods=['text','ink','both']
    for q in sorted(set(ix)):
        d,i,_=counts[q]
        values=[math.log2((d[k]+.5)/(i[k]+.5)) for k in edges]
        features=np.column_stack([np.ones(len(y)),np.clip(values,-8,5)/3,ink])
        test=ix==q
        for num,cols in enumerate(([0,1],[0,2],[0,1,2])):
            X=features[:,cols]
            beta=regression(X[~test],y[~test])
            predictions[test,num]=sigmoid(X[test]@beta)
            coeff.append([tag,q,methods[num],int((~test).sum()),int(y[~test].sum()),beta[0],
                          beta[1] if num!=1 else '',beta[-1] if num!=0 else ''])
    for num,name in enumerate(methods):
        cuts=[];scores=[]
        for c,(l,r) in zip(sample,ptr):
            t=l+np.argmax(predictions[l:r,num])
            cuts.append(ids[t]);scores.append(predictions[t,num])
            details.append([tag,name,c.q,c.name,c.ix,c.word,c.divided(c.splits),c.divided([ids[t]]),ids[t],scores[-1],
                            int(bool(c.splits)),int(c.splits==(ids[t],)),locations[c.name,c.ix][ids[t]]])
        for th in [0.5,0.2,'top1pct']:
            decisions.append(outcomes(tag,name,sample,cuts,scores,th))
    return decisions,details,coeff

def main():
    z=read('ZL')
    counts=estimate(z)
    cs=[c for c in tests(z,{r.name:r for r in read('IT')}) if c.kind.startswith('P0') and len(c.splits)<=1]
    sub=group(cs,lambda c:c.kind)
    results=[];preds=[];model=[]
    fields='subset rule threshold n possible proposed correct misplaced false_alarm missed precision recall'
    for tag,cases in sub.items():results.extend(raw(cases,counts,tag))
    write('unmarked.tsv',fields,results)
    locations=measured(cs)
    for tag,cases in sub.items():
        a,b,c=predict(tag,cases,locations,counts)
        results.extend(a);preds.extend(b);model.extend(c)
    write('detection.tsv',fields,results)
    write('detection_predictions.tsv','subset model quire id ix word IT hypothesis cut estimate split right gap',preds)
    write('coefficients.tsv','subset quire_excluded model n_training positives intercept text gap',model)

if __name__=='__main__':main()
