"""Masked prefix/vowel transfer by quire. Penalized binary logistic model in NumPy."""
import math, re, csv
from collections import defaultdict, Counter
from itertools import product
from os import environ
environ['OPENBLAS_NUM_THREADS']='1'
import numpy as np
from loci import info, paragraphs, single_labels, corpus, M1, MODES, table, raw
from dataclasses import dataclass


@dataclass(frozen=True)
class Case:
    task:str
    page:str
    quire:str
    line:str
    pos:int
    stem:str
    answer:int
    prev:str
    nxt:str
    scope:str
    prev_cat:str
    flags:tuple
    focus:bool


def examples(mode):
    labelset={s for p,address,k,s in single_labels()}
    for p,key,k,words,gaps in paragraphs(mode):
        metadata=info(p)
        n=len(words)
        paragraph=int('<%>' in raw()[key][mode[:2]])
        for i,w in enumerate(words):
            targets=[]
            if w.startswith(('o','qo')) and len(w.removeprefix('q'))>=4:
                root=w.removeprefix('q')
                targets.append(('Q',root,int(w.startswith('q')),root in labelset))
            m=re.fullmatch(r'(.*?)(e+)dy',w)
            if m and len(m[2])<=2:
                targets.append(('E',m[1]+'edy',int(len(m[2])==2),m[1]=='qok'))
            for task,stem,value,focus in targets:
                left=words[i-1] if i and gaps[i]=='.' else ''
                right=words[i+1] if i+1<n and gaps[i+1]=='.' else ''
                if not i:scope='first'
                elif gaps[i] in ('<->','<~>'):scope='image'
                elif not left:scope='unclear'
                elif i==n-1:scope='last'
                elif not right:scope='unclear'
                else:scope='middle'
                flags=('lang='+str(metadata['language']), 'section='+scope,
                       'pos='+str(i*3//n),'top='+str(paragraph),
                       'root='+stem,'head='+stem[:2],'end='+stem[-2:],
                       'l='+str(min(8,len(stem))))
                yield Case(task,p,metadata['quire'],key,i+1,stem,value,left,right,scope,
                           'y' if left.endswith('y') else 'other' if left else '-', flags,focus)


def features(sample,kind):
    flags=[]
    for a in sample:
        row=['constant',*a.flags]
        if kind!='base':
            row+=['y='+a.prev_cat]
        if kind=='more':
            row+=['dbl='+str(int('ee' in a.prev)),'p1='+a.prev[-1:],'p2='+a.prev[-2:],
                  'n1='+a.nxt[:1],'n2='+a.nxt[:2],'nxt='+a.nxt]
        flags.append(row)
    vocabulary={}
    data=np.array([[vocabulary.setdefault(x,len(vocabulary)) for x in row] for row in flags],dtype=int)
    return data,len(vocabulary)


def fit(x,y,n):
    # L2 = 1 for every one-hot coefficient. Gradient and products via bincount.
    # Newton iterations, conjugate gradient on the positive definite Hessian.
    w=np.zeros(n)
    flat=x.ravel()
    def transpose(v):return np.bincount(flat,weights=np.repeat(v,x.shape[1]),minlength=n)
    for it in range(24):
        logits=w[x].sum(axis=1)
        p=1/(1+np.exp(-logits))
        r=transpose(y-p)-w
        if np.max(np.abs(r))<2e-6:return w
        weight=p*(1-p)
        diag=1+transpose(weight)
        z=r/diag; t=r@z;d=z.copy()
        delta=np.zeros(n)
        limit=t*1e-10
        for j in range(60):
            b=d+transpose(weight*d[x].sum(axis=1))
            alpha=t/(d@b)
            delta+=alpha*d
            r-=alpha*b
            z=r/diag
            u=r@z
            if u<limit:break
            d=z+(u/t)*d
            t=u
        # The objective must never increase when taking a large update.
        def cost(coeff):
            lin=coeff[x].sum(axis=1)
            return np.logaddexp(0.,lin).sum()-y@lin+.5*(coeff@coeff)
        initial=cost(w)
        step=1.
        while cost(w+step*delta)>initial+1e-8:
            step*=.5
            assert step>1e-7
        w+=step*delta
    raise RuntimeError('No convergence')


def paired(cases,mode):
    choices=[]; stats=defaultdict(Counter)
    stack=defaultdict(lambda:[[],[]])
    for a in cases:
        if a.task=='Q' and a.scope=='middle':
            stack[a.page,a.stem][a.answer].append(a)
    for (p,s),(no,qo) in stack.items():
        for a,b in product(no,qo):
            if a.prev_cat==b.prev_cat:continue
            val=int(b.prev_cat=='y')
            matched=int(a.prev.removesuffix('y')==b.prev.removesuffix('y'))
            choices.append([mode,p,s,a.line,a.pos,a.prev,b.line,b.pos,b.prev,val,matched])
            for group in ('all','label' if a.focus else 'other')+(('okedy_pair',) if s in ('okedy','okeedy') else ()):
                for sample in ['all',a.quire if a.quire in ('M','T') else 'outside']:
                    stats[group,sample].update(n=1,win=val,strict=matched,right=val*matched)
    return choices,[[mode,*key,*[v[k] for k in ('n','win','strict','right')]] for key,v in stats.items()]


def cross(sample,kind,scheme):
    x,n=features(sample,kind)
    if scheme=='quire':
        folds=np.array([a.quire for a in sample])
    else:
        folds=np.array(['MT' if a.quire in ('M','T') else 'rest' for a in sample])
    out=np.full(len(sample),np.nan)
    y=np.array([a.answer for a in sample],float)
    for k in sorted(set(folds)):
        test=folds==k
        assert test.any() and (~test).any()
        w=fit(x[~test],y[~test],n)
        out[test]=1/(1+np.exp(-w[x[test]].sum(axis=1)))
    assert np.isfinite(out).all()
    return out


def validate():
    # Compare against a dense gradient. An absent feature must get zero weight.
    rng=np.random.default_rng(108)
    x=np.array([np.r_[0,rng.choice(np.arange(1,28),6,replace=False)] for i in range(500)])
    y=rng.binomial(1,.27,len(x))
    w=fit(x,y,31)
    design=np.eye(len(w))[x].sum(axis=1)
    prob=1/(1+np.exp(-design@w))
    assert np.max(np.abs(design.T@(y-prob)-w))<3e-6 and w[-1]==0


def evaluate(cases,mode,task,scheme):
    sample=[a for a in cases if a.task==task and a.scope in ('middle','last')]
    preds=np.array([cross(sample,k,scheme) for k in ('base','y','more')]).T
    observed=np.array([a.answer for a in sample])[:,None]
    loss=-np.log2(np.where(observed,preds,1-preds))
    correct=(preds>=.5)==observed
    export=[];agg=defaultdict(list)
    for i,a in enumerate(sample):
        names=['all',a.quire,('MT' if a.quire in ('M','T') else 'rest')]
        labels=['all',('focus' if a.focus else 'other')]
        if task=='Q' and a.stem in ('okedy','okeedy'):labels.append('okedy_pair')
        for g in names:
            for kind in labels:agg[g,kind,a.scope].append(i)
        if scheme=='quire':
            export.append([mode,task,a.quire,a.page,a.line,a.pos,a.scope,a.stem,a.answer,a.prev,a.nxt,int(a.focus),
                           *[round(v,8) for v in preds[i]]])
    report=[]
    for (g,k,scope),idx in agg.items():
        l=loss[idx].mean(axis=0)
        success=correct[idx].sum(axis=0)
        report.append([mode,task,scheme,g,k,scope,len(idx),int(observed[idx].sum()),*success,
                       *[round(v,6) for v in (*l,l[0]-l[1],l[1]-l[2])]])
    return report,export


def run():
    validate()
    metrics=[];rows=[];comp=[];stats=[];positions=[]
    for mode in MODES:
        cases=list(examples(mode))
        ag=defaultdict(Counter)
        for a in cases:
            for focus in ['all','focus' if a.focus else 'other']:
                ag[a.task,focus,a.scope,a.prev_cat].update(n=1,yes=a.answer)
        positions.extend([mode,*k,d['n'],d['yes']] for k,d in sorted(ag.items()))
        sub,agg=paired(cases,mode);comp.extend(sub);stats.extend(agg)
        print(mode,len(cases),len(sub),flush=True)
        for task in ('Q','E'):
            for scheme in ('quire','split'):
                report,export=evaluate(cases,mode,task,scheme)
                metrics.extend(report);rows.extend(export)
                print(*(r for r in report if r[3:6]==['all','focus','middle']),flush=True)
    table('predict.tsv','mode task exclusion scope sample slot n target correct0 correct_y correct_more bits0 bits_y bits_more delta_y delta_more',metrics)
    table('predict_cases.tsv','mode task quire page line pos slot stem positive left right focus base y more',rows)
    table('predict_pairs.tsv','mode page stem line_o pos_o left_o line_q pos_q left_q right same_left',comp)
    table('predict_swap.tsv','mode sample scope pairs right same_left right_same_left',stats)
    table('predict_pos.tsv','mode task sample scope after n positive',positions)


if __name__=='__main__':run()
