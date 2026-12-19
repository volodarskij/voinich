"""Pairwise, quire-held-out detectors for original and generated Voynich pages."""
import os
for var in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[var]='1'
import argparse
from collections import Counter
import csv
from pathlib import Path
import random
import sys
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from corpus import pages, read_book, validate, layout, actual, FOLDS, ABC
SEEDS=range(6)
CONTROLS=('identity','shuffle')
TOL=1e-10

def ratio(x,n):
    return x/n if n else 0.0

def mean(items):
    x=list(items)
    return ratio(sum(x),len(x))

def collision(items):
    counts=Counter(items)
    n=sum(counts.values())
    return ratio(sum(k*(k-1) for k in counts.values()),n*(n-1))

def one_edit(a,b):
    if len(a)==len(b):
        return sum(x!=y for x,y in zip(a,b))==1
    if len(a)>len(b):
        a,b=b,a
    return len(a)+1==len(b) and any(a==b[:i]+b[i+1:] for i in range(len(b)))

def features(lines):
    """Only one page's string lists. No named characters, metadata or learned lexicon."""
    words=[w for row in lines for w in row if w]
    lengths=[len(w) for w in words]
    counts=Counter(words)
    chars=''.join(words)
    n=len(words)
    grams=lambda k:[w[i:i+k] for w in words for i in range(len(w)-k+1)]
    bi,tri=grams(2),grams(3)
    first=[w[0] for w in words]
    last=[w[-1] for w in words]
    comp=dict(
        mean_length=mean(lengths),
        variance_length=mean(a*a for a in lengths)-mean(lengths)**2,
        short=mean(a<=2 for a in lengths),long=mean(a>=8 for a in lengths),
        type_ratio=ratio(len(counts),n),
        singleton_type_share=mean(m==1 for m in counts.values()),
        modal_share=ratio(max(counts.values(),default=0),n),
        word_collision=collision(words),
        char_count=len(set(chars)),char_collision=collision(chars),
        bigram_types=ratio(len(set(bi)),len(bi)),trigram_types=ratio(len(set(tri)),len(tri)),
        doubled=mean(g[0]==g[1] for g in bi),aba=mean(g[0]==g[-1] for g in tri),
        head_collision=collision(first),tail_collision=collision(last),
        prefix_collision=collision(w[:2] for w in words if len(w)>=2),
        suffix_collision=collision(w[-2:] for w in words if len(w)>=2),
    )
    adj=[(a,b) for row in lines for a,b in zip(row,row[1:]) if a and b]
    long_adj=[(a,b) for a,b in adj if min(len(a),len(b))>=2]
    prior=[]
    for row in lines:
        for i,w in enumerate(row):
            if w and i>=2 and all(row[i-2:i]):
                # Compare with lags 2-5, ending the window at gaps.
                found=False
                for j in range(i-2,max(-1,i-6),-1):
                    if not row[j]:break
                    found |= row[j]==w
                prior.append(found)
    edges=[(row[0],row[-1]) for row in lines if len(row)>=2 and row[0] and row[-1]]
    vert=[(a,b) for prev,row in zip(lines,lines[1:]) for a,b in zip(prev,row) if a and b]
    border=[(prev[-1],row[0]) for prev,row in zip(lines,lines[1:])
            if prev and row and prev[-1] and row[0]]
    order=dict(
        adjacent_equal=mean(a==b for a,b in adj),
        adjacent_one_edit=mean(one_edit(a,b) for a,b in adj),
        adjacent_head=mean(a[0]==b[0] for a,b in adj),
        adjacent_tail=mean(a[-1]==b[-1] for a,b in adj),
        adjacent_prefix=mean(a[:2]==b[:2] for a,b in long_adj),
        adjacent_suffix=mean(a[-2:]==b[-2:] for a,b in long_adj),
        adjacent_seam=mean(a[-1]==b[0] for a,b in adj),
        adjacent_length_gap=mean(abs(len(a)-len(b)) for a,b in adj),
        repeat_lag2_5=mean(prior),
        edge_length=mean(len(a)-len(b) for a,b in edges),
        first_offset=mean(len(a) for a,b in edges)-mean(lengths) if edges else 0.,
        first_head=collision(a[0] for a,b in edges),
        last_tail=collision(b[-1] for a,b in edges),
        across_seam=mean(a[-1]==b[0] for a,b in border),
        vertical_equal=mean(a==b for a,b in vert),
        vertical_head=mean(a[0]==b[0] for a,b in vert),
        vertical_tail=mean(a[-1]==b[-1] for a,b in vert),
    )
    return comp,order

COMP,ORDER=features([])
NAMES=list(COMP)+list(ORDER)
SLICES={'all':slice(None),'composition':slice(None,len(COMP)),'order':slice(len(COMP),None)}

def vector(rows):
    comp,order=features(rows)
    return [*comp.values(),*order.values()]

def getmatrix(ps,book):
    validate(layout(ps),book)
    return np.array([vector(book[p['id']]) for p in ps],dtype=float)

def shuffle(original,seed):
    rng=random.Random(737213+seed)
    result={}
    for key,rows in original.items():
        result[key]=[]
        for row in rows:
            words=[w for w in row if w]
            rng.shuffle(words)
            result[key].append([words.pop() if w else '' for w in row])
    return result

def to_marks(s):
    return ((s>TOL)*1.0+0.5*(np.abs(s)<=TOL))

def learn(X,fold,q):
    """All out-of-fold margins and the linear response to each quire's orientation."""
    n,k=X.shape
    contributions=np.zeros_like(X)
    coefficients=np.empty((len(FOLDS),k))
    influences=np.zeros((n,q.max()+1))
    for f in range(len(FOLDS)):
        train=fold!=f
        test=~train
        assert not set(q[train])&set(q[test])
        scale=np.sqrt(np.mean(X[train]**2,axis=0))
        Z=X/np.where(scale>TOL,scale,np.inf)
        A=Z[train]
        # Ridge normal equation for target +1 on all original-minus-copy differences.
        gram=A.T@A+np.eye(k)*len(A)
        rhs=np.zeros((q.max()+1,k))
        np.add.at(rhs,q[train],A)
        by_quire=np.linalg.solve(gram,rhs.T)
        w=by_quire.sum(axis=1)
        coefficients[f]=w
        influences[test]=Z[test]@by_quire
        contributions[test]=Z[test]*w
    margins=contributions.sum(axis=1)
    assert np.allclose(margins,influences.sum(axis=1))
    return margins,contributions,coefficients,influences

def flip_reference(influences,q,observed):
    """A reversal of all 16 signs at once leaves every predicted label unchanged."""
    k=q.max()+1
    assert k==16
    if not influences.any():return 1.0
    total=1<<(k-1)
    hits=0
    # Each training block changes only the right hand side, not the Gram matrix.
    for start in range(0,total,256):
        signs=1.0-2*((np.arange(start,start+256)[:,None]>>np.arange(k))&1)
        margins=(signs@influences.T)*signs[:,q]
        hits+=np.count_nonzero(to_marks(margins).mean(axis=1)>=observed-1e-12)
    return hits/total

def summarize(margins,q):
    marks=to_marks(margins)
    qm=np.bincount(q,weights=marks)/np.bincount(q)
    by_seed=marks.reshape(len(SEEDS),-1).mean(axis=1)
    return dict(pages=len(marks)//len(SEEDS),pairs=len(marks),wins=sum(marks==1),
                losses=sum(marks==0),ties=sum(marks==.5),accuracy=marks.mean(),
                equal_quires=qm.mean(),winning_quires=sum(qm>.5),n_quires=len(qm),
                min_seed=by_seed.min(),max_seed=by_seed.max())

def audit_invariance(original,ps,base):
    # A global bijection on symbols must leave every feature identical.
    tr=str.maketrans(ABC,ABC[1:]+ABC[:1])
    recoded={pid:[[w.translate(tr) for w in row] for row in rows] for pid,rows in original.items()}
    assert np.array_equal(getmatrix(ps,recoded),base)

def evaluate(ed,model,ps,original,base):
    meta=dict(edition=ed,model=model)
    X=[]
    for seed in SEEDS:
        if model=='identity':book=original
        elif model=='shuffle':book=shuffle(original,seed)
        else:book=read_book(ed,model,seed)
        X.append(base-getmatrix(ps,book))
    X=np.concatenate(X)
    assert np.isfinite(X).all()
    if model in CONTROLS:assert not X[:,SLICES['composition']].any()
    if model=='identity':assert not X.any()
    repeated=ps*len(SEEDS)
    qnames=sorted(set(p['q'] for p in ps))
    q=np.array([qnames.index(p['q']) for p in repeated])
    fold=np.array([next(i for i,group in enumerate(FOLDS) if p['q'] in group) for p in repeated])
    keys=[(seed,p) for seed in SEEDS for p in ps]
    rows={name:[] for name in ('summary','groups','features','scores')}
    results={}
    for method,part in SLICES.items():
        margins,contributions,coefs,influences=learn(X[:,part],fold,q)
        results[method]=margins
        if method!='all':continue
        flip=flip_reference(influences,q,to_marks(margins).mean())
        for i,name in enumerate(NAMES):
            desc=dict(feature=name,family='composition' if name in COMP else 'order',
                      real_minus_copy=X[:,i].mean(),mean_contribution=contributions[:,i].mean())
            for f,group in enumerate(FOLDS):
                desc['weight_'+group]=coefs[f,i]
            rows['features'].append(dict(**meta,**desc))
    results['fixed_edge']=X[:,NAMES.index('edge_length')]
    for method,margins in results.items():
        overall=summarize(margins,q)
        if model=='identity' or (model=='shuffle' and method=='composition'):
            assert overall['ties']==len(margins)
        rows['summary'].append(dict(**meta,method=method,**overall,flip_reference=flip if method=='all' else ''))
        marks=to_marks(margins)
        for split,x,names in [('fold',fold,FOLDS),('quire',q,qnames),
                             ('seed',np.repeat(list(SEEDS),len(ps)),SEEDS)]:
            for j,name in enumerate(names):
                vals=marks[x==j]
                rows['groups'].append(dict(**meta,method=method,split=split,name=name,
                    pairs=len(vals),wins=sum(vals==1),losses=sum(vals==0),ties=sum(vals==.5),
                    accuracy=vals.mean()))
    marks=to_marks(results['all'])
    for i,(seed,p) in enumerate(keys):
        rows['scores'].append(dict(**meta,seed=seed,page=p['id'],quire=p['q'],fold=FOLDS[fold[i]],
                                   mark=marks[i],**{k:v[i] for k,v in results.items()}))
    return rows

def update(tables):
    for name,new in tables.items():
        dst=HERE/(name+'.tsv')
        prev=[]
        if dst.exists():
            with dst.open() as stream:
                reader=csv.DictReader(stream,delimiter='\t')
                assert reader.fieldnames==list(new[0]),dst
                prev=[r for r in reader if (r['edition'],r['model'])!=(new[0]['edition'],new[0]['model'])]
        tmp=dst.with_suffix('.tmp')
        def value(x):
            return f'{x:.10g}' if isinstance(x,(float,np.floating)) else x
        with tmp.open('w') as stream:
            output=csv.DictWriter(stream,fieldnames=list(new[0]),delimiter='\t',lineterminator='\n')
            output.writeheader()
            for row in sorted(prev+new,key=lambda r:(r['edition'],r['model'])):
                output.writerow({k:value(x) for k,x in row.items()})
        tmp.replace(dst)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('models',nargs='+',help='Names under books/EDITION or identity / shuffle')
    parser.add_argument('--edition',choices=['ZL','IT','both'],default='both')
    args=parser.parse_args()
    for ed in (['ZL','IT'] if args.edition=='both' else [args.edition]):
        ps=pages(ed)
        original=actual(ps)
        base=getmatrix(ps,original)
        audit_invariance(original,ps,base)
        for model in dict.fromkeys(args.models):
            rows=evaluate(ed,model,ps,original,base)
            update(rows)
            print(ed,model,' '.join(f"{r['method']}={r['accuracy']:.4f}" for r in rows['summary']),flush=True)

if __name__=='__main__':main()
