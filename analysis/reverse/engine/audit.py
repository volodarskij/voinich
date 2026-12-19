"""Read-only checks for mix.py. Run with python3 -B audit.py [--real]."""
import os
for var in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):
    os.environ[var]='1'
import argparse
from collections import Counter, defaultdict
from contextlib import redirect_stdout
import csv
from io import StringIO
import itertools
import math
import random
from unittest.mock import patch
import mix as m
from corpus import validate


def page(q, rows, lang='A'):
    return dict(id='f'+q,q=q,lang=lang,hand='1',ill='H',
                lines=[dict(id=f'f{q}.{i}',head=i==1,end=i==len(rows),words=row)
                       for i,row in enumerate(rows,1)])


class Split(Exception):
    """Branch at a finite random choice."""


class Replay:
    """Follow a prescribed word through character generation, exhaust finite choices."""
    def __init__(self,target,decisions):
        self.target=target+'$'
        self.step=0
        self.decisions=iter(decisions)
        self.mass=1.

    def branch(self,pop,weights):
        probs=Counter()
        for v,w in zip(pop,weights):
            probs[v]+=w
        assert min(probs.values())>=0
        try:
            chosen=next(self.decisions)
        except StopIteration:
            raise Split(tuple(probs)) from None
        self.mass*=probs[chosen]/sum(probs.values())
        return chosen

    def choice(self,pop):
        return self.branch(pop,[1.]*len(pop))

    def choices(self,pop,weights,k=1):
        assert len(pop)==len(weights) and k==1
        if isinstance(pop,str):
            assert pop==(m.ABC if self.step==0 else m.CHARS)
            c=self.target[self.step]
            self.step+=1
            self.mass*=weights[pop.index(c)]/sum(weights)
            return [c]
        return [self.branch(pop,weights)]


def probability(machine,ctx,z,target):
    # No Monte Carlo. A spelling path has unique character decisions for this target.
    pending=[()]
    mass=0.
    while pending:
        path=pending.pop()
        rng=Replay(target,path)
        try:
            word,used,src=machine.draw(*ctx,z,rng)
        except Split as exc:
            pending.extend(path+(x,) for x in exc.args[0])
            continue
        if word==target:
            mass+=rng.mass
    return mass


def small():
    words=['a','o','a','aa','ao','a','ka','ko','a','o','o']
    full=m.Machine([page('A',[words,['a','ao','a','o']])])
    # Only substitutions. 'gg' has no edit, 'a' has a valid one.
    sub=m.Machine([page('A',[['a','o','a','o']])])
    assert sub.variants('a')=={'o':1.} and not sub.variants('gg')
    cases=[(full,'A',0,1,words),(full,'A',1,0,['a','o','a']),
           (full,'A',3,2,['a','o','']),(full,'B',2,0,[]),
           (sub,'A',0,4,['a','a','gg']),(sub,'A',0,4,['gg','a']),
           (m.Machine([]),'B',2,0,[])]
    targets=[''.join(x) for k in (1,2,3) for x in itertools.product('aokg',repeat=k)]
    targets+=['kaoao','oooooo','gggaa']
    checked=0
    worst=0.
    for model,g,r,i,history in cases:
        h=m.History()
        for w in history:h.update(w)
        ctx=g,r,h,i
        assert h.prior==([] if not history or not history[-1] else history[-8:])
        assert h.all==[w for w in history if w]
        for src in h.all:
            variants=model.variants(src)
            if variants:
                assert math.isclose(sum(variants.values()),1.)
                assert all(w and w!=src and m.rule(src,w) for w in variants)
        for word in targets:
            pred=model.score(*ctx,word)
            assert len(pred)==len(m.CHANNELS)
            for z,p in enumerate(pred):
                exact=probability(model,ctx,z,word)
                assert 0<=p<=1 and math.isclose(p,exact,rel_tol=1e-12,abs_tol=1e-20),(
                    z,g,r,i,history,word,p,exact)
                worst=max(worst,abs(p-exact))
                checked+=1
        for u in ['^','^a','o','gg','aaa','aaoo']:
            prob=model.spell.dist(g,r,u)
            assert all(p>0 for p in prob) and math.isclose(sum(prob),1.)
            assert len(prob)==len(m.ABC)+(u!='^')
    print(f'{checked} exact draw/score checks, max absolute error {worst:.3g}')
    h=m.History()
    for w in ['a','o','a']:h.update(w)
    ctx=('A',0,h,1)
    rng=random.Random(92173)
    n=5000
    for z in range(len(m.CHANNELS)):
        obs=Counter(full.draw(*ctx,z,rng)[0] for _ in range(n))
        for w in ('a','o','ao','aa','ko'):
            p=full.score(*ctx,w)[z]
            assert abs(obs[w]-n*p)<7*math.sqrt(n*p*(1-p))+4
    print(f'{n*len(m.CHANNELS)} random draws checked against selected marginals')


class Sink:
    def __truediv__(self,name):return self
    def mkdir(self,**kwargs):pass


def tiny_build(ps):
    # Run the actual nested cross-validation driver without touching any files.
    tables={}
    books={}
    def write(_,rows):
        tables[tuple(rows[0])]=rows
    def save(ed,model,s,book):
        validate(m.layout(ps),book)
        books[model,s]=book
    with patch.multiple(m,HOME=Sink(),pages=lambda ed:ps,write=write,save=save),redirect_stdout(StringIO()):
        m.build('ZL')
    def find(col):
        return next(v for k,v in tables.items() if col in k)
    return books,find('spell'),find('real'),find('position')


def no_leak():
    ps=[page(group[0],[['a','o','ka','ao','a',''],['ka','o','aa','a',m.ABC[i]]])
        for i,group in enumerate(m.FOLDS)]
    books,weights,pred,ops=tiny_build(ps)
    assert len(books)==len(m.SETS)*6
    for f,p in enumerate(ps):
        pid=p['id']
        q=p['q']
        altered=ps.copy()
        changed=[row['words'][:] for row in p['lines']]
        changed[1][2:]=['ggggggg','dd','ooooo']
        altered[f]=page(q,changed)
        assert m.layout(ps)==m.layout(altered)
        other,new_weights,new_pred,new_ops=tiny_build(altered)
        for left,right in ((weights,new_weights),(ops,new_ops)):
            assert [r for r in left if r['fold']==f]==[r for r in right if r['fold']==f]
        assert all(books[k][pid]==other[k][pid] for k in books)
        # Compare prefix forecasts, including two positions on the affected line.
        before=[r for r in pred if r['q']==q]
        after=[r for r in new_pred if r['q']==q]
        assert before[:7]==after[:7] and before[7]['real']!=after[7]['real']
        assert any(books[k][otherp['id']]!=other[k][otherp['id']]
                   for otherp in ps if otherp is not p for k in books)
    print('4 held-out perturbations, all 120 generated pages unchanged, prefix scores unchanged')


def real(ed):
    def read(name):
        with open(m.HOME/ed/(name+'.tsv')) as f:
            return list(csv.DictReader(f,delimiter='\t'))
    ps=m.pages(ed)
    assert len(set(''.join(m.FOLDS)))==sum(map(len,m.FOLDS))
    weights={(int(row['fold']),row['model'],row['role']):[float(row[z]) for z in m.CHANNELS]
             for row in read('weights')}
    for (f,model,role),p in weights.items():
        assert min(p)>=0 and math.isclose(sum(p),1.)
        assert all(i in m.SETS[model] or x==0 for i,x in enumerate(p))
    forecasts=iter(read('forecasts'))
    logloss=defaultdict(list)
    sample=m.read_book(ed,'full',0)
    validate(m.layout(ps),sample)
    trace=[]
    n=0
    for f,group in enumerate(m.FOLDS):
        test=m.part(ps,f)
        train=m.select(ps,group)
        assert not {p['id'] for p in test}&{p['id'] for p in train}
        assert len(train)+len(test)==len(ps)
        machine=m.Machine(train)
        # Reconstruct seed zero BEFORE computing evidence. The driver generated it afterwards.
        w=[weights[f,'full',r] for r in m.ROLES]
        book=machine.draw_pages(m.layout(test),w,m.random_seed(ed,f,0,'full'),trace)
        assert all(rows==sample[pid] for pid,rows in book.items())
        for q,pid,r,word,scores in machine.evidence(test):
            saved=next(forecasts)
            assert (q,pid,m.ROLES[r],word)==tuple(saved[k] for k in ('q','id','role','real'))
            for name in m.SETS:
                prob=math.fsum(a*b for a,b in zip(weights[f,name,m.ROLES[r]],scores))
                assert 0<prob<=1 and math.isclose(prob,float(saved[name]),rel_tol=1e-12)
                logloss[q,name].append(-math.log2(prob))
            n+=1
        machine.clear()
    assert next(forecasts,None) is None and read('trace')==trace
    for row in read('loss'):
        losses=logloss.pop((row['q'],row['model']))
        assert len(losses)==int(row['n'])
        assert math.isclose(math.fsum(losses),float(row['bits']),rel_tol=1e-12)
    assert not logloss
    print(ed,n,'positions checked for all five models, full seed 0 regenerated before scoring')


if __name__=='__main__':
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('--real',action='store_true',help='Also audit saved forecasts, weights, losses, trace and sample.')
    opt=args.parse_args()
    small()
    no_leak()
    if opt.real:
        for ed in ('ZL','IT'): real(ed)
