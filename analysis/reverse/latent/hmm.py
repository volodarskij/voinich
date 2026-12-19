"""Finite-state generator for nonempty words. All models include a stop transition."""
from pathlib import Path
from dataclasses import dataclass
from collections import Counter
import itertools, sys
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from corpus import ABC, FOLDS, pages, layout, save, write, read_book, validate, OUT

L = len(ABC)
K = 26
STEPS = 72
LANG = 'AB'
WEIGHTS = HERE/'weights'
INDEX = {x:i for i,x in enumerate(ABC)}
def norm(a):
    return a/a.sum(-1,keepdims=True)
def shrink(counts,pseudo):
    pooled = norm(counts.sum(0)+pseudo)
    return norm(counts+pseudo+10*pooled)

@dataclass
class Model:
    mix: np.ndarray
    begin: np.ndarray
    letter: np.ndarray
    exit: np.ndarray

    def valid(self):
        k = len(self.letter)
        assert [x.shape for x in vars(self).values()]==[(2,), (2,k), (k,L), (2,k,k+1)]
        for x in vars(self).values():
            assert np.allclose(x.sum(-1),1) and np.isfinite(x).all() and (x>=0).all()
        assert (self.exit[:,:,-1]>0).all()
        return self

    def probability(self,word):
        assert word
        v = self.begin*self.letter[:,INDEX[word[0]]]
        for c in word[1:]:
            v = np.einsum('gi,gij->gj',v,self.exit[:,:,:-1])*self.letter[:,INDEX[c]]
        return (v*self.exit[:,:,-1]).sum(1)

    def store(self,path):
        np.savez_compressed(path,**vars(self))

def load(path):
    with np.load(path) as a:
        return Model(**dict(a)).valid()

def words(ps):
    for p in ps:
        for line in p['lines']:
            for w in line['words']:
                if w:
                    yield p['q'],p['lang'],p['id'],w

def counts(ps):
    bylang = [Counter(),Counter()]
    for q,g,p,w in words(ps):
        if g in LANG:
            bylang[LANG.index(g)][w]+=1
    assert all(bylang)
    return bylang

def initialize(counters,seed=74672):
    rng = np.random.default_rng(seed)
    mix = norm(np.array([sum(c.values()) for c in counters]))
    begin = norm(rng.gamma(1,size=K))
    letter = norm(rng.gamma(.4,size=(K,L)))
    step = rng.gamma(1,size=(K,K+1))
    step[:,-1] *= K/4
    return Model(mix,np.stack([begin,begin]),letter,np.stack([norm(step)]*2)).valid()

def visible(counters,mix):
    start = np.zeros((2,L))
    exits = np.zeros((2,L,L+1))
    for g,c in enumerate(counters):
        for w,freq in c.items():
            seq = [INDEX[x] for x in w]
            start[g,seq[0]]+=freq
            for i,j in zip(seq,seq[1:]+[L]):
                exits[g,i,j]+=freq
    return Model(mix,shrink(start,.1),np.eye(L),shrink(exits,.02)).valid()

def batch(counter):
    ordered = sorted(counter,key=lambda w:(-len(w),w))
    lens = np.array([len(w) for w in ordered])
    freq = np.array([counter[w] for w in ordered],dtype=float)
    seq = [np.array([INDEX[w[j]] for w in ordered[:sum(lens>j)]]) for j in range(max(lens))]
    return seq,freq

def em(model,batches):
    # Prefix matrices shrink as shorter words reach the stop symbol.
    first,emissions,exits = [np.zeros_like(a) for a in (model.begin,model.letter,model.exit)]
    total = 0.
    for g,(seq,freq) in enumerate(batches):
        trans = model.exit[g,:,:-1]
        stop = model.exit[g,:,-1]
        obs = model.letter.T.copy()
        p = np.zeros_like(freq)
        alpha = []
        for j,s in enumerate(seq):
            n = len(s)
            start = model.begin[g] if not j else alpha[j-1][:n]@trans
            alpha.append(start*obs[s])
            b = len(seq[j+1]) if j+1<len(seq) else 0
            p[b:n] = alpha[-1][b:n]@stop
        # Maximal length in the training data is 15. Direct float64 is sufficient.
        assert (p>0.).all() and np.isfinite(p).all()
        total -= np.log2(p)@freq
        beta = np.empty_like(alpha[0])
        scale = freq/p
        for j in range(len(seq)-1,-1,-1):
            s = seq[j]
            n = len(s)
            b = len(seq[j+1]) if j+1<len(seq) else 0
            beta[b:n] = scale[b:n,None]*stop
            gamma = alpha[j]*beta[:n] # counts with multiplicity
            exits[g,:,-1]+=gamma[b:n].sum(0)
            np.add.at(emissions.T,s,gamma)
            if j:
                nxt = obs[s]*beta[:n]
                exits[g,:,:-1]+=trans*(alpha[j-1][:n].T@nxt)
                beta[:n]=nxt@trans.T
            else:
                first[g] = gamma.sum(0)
        assert np.isclose(first[g].sum(),freq.sum())
        assert np.isclose(exits[g,:,-1].sum(),freq.sum())
    assert np.allclose(exits.sum((0,2)),emissions.sum(1))
    return Model(model.mix,shrink(first,.1),norm(emissions+.02),shrink(exits,.02)).valid(),total

def fit(training,seed=74672):
    cs = counts(training)
    batches = [batch(c) for c in cs]
    m = initialize(cs,seed)
    trace = []
    n = sum(sum(c.values()) for c in cs)
    for i in range(STEPS):
        m,loss = em(m,batches)
        trace.append((i,n,loss/n))
    trace.append((STEPS,n,em(m,batches)[1]/n))
    return m,visible(cs,m.mix),trace

def sample(m,masked,ed,fold,seed):
    """No truncation, rejection, length information or real words."""
    assert all(w in ('','*') for p in masked for r in p['lines'] for w in r['words'])
    assert all(p['q'] in FOLDS[fold] for p in masked)
    rng = np.random.default_rng([93820,int(ed=='IT'),fold,seed])
    slots = [p['lang'] for p in masked for r in p['lines'] for w in r['words'] if w]
    group = np.array([LANG.index(g) if g in LANG else -1 for g in slots])
    missing = group==-1
    group[missing]=(rng.random(missing.sum())>=m.mix[0]).astype(int)
    def draw(matrix):
        # Last interval always extends to 1, including roundoff.
        return (rng.random((len(matrix),1))>=matrix.cumsum(1)[:,:-1]).sum(1)
    ids = np.arange(len(slots))
    states = draw(m.begin[group])
    result = ['']*len(slots)
    while len(ids):
        chars = draw(m.letter[states])
        for i,k in zip(ids,chars):
            result[i]+=ABC[k]
        following = draw(m.exit[group[ids],states])
        keep = following!=len(m.letter)
        ids,states = ids[keep],following[keep]
    stream = iter(result)
    book = {p['id']:[[next(stream) if w else '' for w in r['words']] for r in p['lines']] for p in masked}
    assert next(stream,None) is None
    validate(masked,book)
    return book

def file(ed,f):
    return WEIGHTS/f'{ed}_{f}.npz'

def main():
    import time
    WEIGHTS.mkdir(exist_ok=True)
    trace = []
    for ed in ['ZL','IT']:
        ps = pages(ed)
        books = [dict() for _ in range(6)]
        for f,test in enumerate(FOLDS):
            start = time.monotonic()
            train = [p for p in ps if p['q'] not in test]
            masked = layout([p for p in ps if p['q'] in test])
            model,control,curve = fit(train)
            model.store(file(ed,f))
            control.store(WEIGHTS/f'{ed}_{f}_visible.npz')
            for i,n,bits in curve:
                trace.append(dict(ed=ed,fold=test,iteration=i,n=n,train_bits_per_word=round(bits,8)))
            for seed,book in enumerate(books):
                book.update(sample(model,masked,ed,f,seed))
            print(ed,test,n,round(bits,5),round(time.monotonic()-start,1),'s',flush=True)
        for seed,book in enumerate(books):
            save(ed,'latent',seed,book)
            assert read_book(ed,'latent',seed)==book
    write(HERE/'trace.tsv',trace)

if __name__=='__main__':main()
