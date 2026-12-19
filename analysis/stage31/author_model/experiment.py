#!/usr/bin/env python3
"""Prospective test of title formation from adjacent words, IVTFF loci O/S."""
from pathlib import Path
import os
for var in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[var] = '1'
import sys
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / 'stage30'))
import iv
import numpy as np
from itertools import groupby, permutations, product
from collections import Counter, defaultdict
from functools import lru_cache
import csv
import math

SEED, REPS, B = 310731, 1500, 999
ALPHA = .05 / 3
NAMES = ('A', 'C', 'E', 'A_hits')
EPS = 1e-10

def write(file, rows):
    with (HERE / file).open('w', encoding='utf-8', newline='') as f:
        out = csv.DictWriter(f, fieldnames=rows[0].keys(), delimiter='\t', lineterminator='\n')
        out.writeheader()
        out.writerows(rows)

def chains(r):
    chain = []
    for z, w in enumerate(r.words):
        if not w or (z and r.cuts[z-1] != '.'):
            if chain:
                yield chain
            chain = []
        if w:
            chain.append(w)
    if chain:
        yield chain

def subseq(x, w):
    it = iter(w)
    return all(c in it for c in x)

@lru_cache(None)
def combine(u, v):
    return frozenset(u[:i] + v[-j:] for i in range(2, len(u)) for j in range(2, len(v)))

def reduce_one(w):
    return {w[:i] + w[-j:] for i in range(2, len(w)-2) for j in range(2, len(w)-i)}

class Paragraph:
    def __init__(self, rows):
        self.lines = f'{rows[0].line}-{rows[-1].line}'
        self.near = defaultdict(list)
        self.single = defaultdict(list)
        self.exact = defaultdict(list)
        self.expected = Counter()
        self.words = [w for r in rows for w in r.words if w]
        for w in self.words:
            if len(w) >= 4:
                self.exact[w].append(w)
            for x in sorted(reduce_one(w)):
                self.single[x].append(w)
        for r in rows:
            for chain in chains(r):
                t = len(chain)
                for a,u in enumerate(chain):
                    for b,v in enumerate(chain):
                        if a == b:
                            continue
                        for x in sorted(combine(u, v)):
                            self.expected[x] += 1/t
                            if b == a+1:
                                self.near[x].append(u + '.' + v)
        # One entry per source (word or ordered neighbour pair), equal weights at a given length.
        self.sources = []
        for source in (self.near, self.single, self.exact):
            by_length = defaultdict(list)
            for x, occurrences in source.items():
                by_length[len(x)].extend([x] * len(occurrences))
            self.sources.append(by_length)
        self.cache = {}

    def scores(self, x):
        if x not in self.cache:
            e = int(x in self.exact)
            c = int(x in self.single and not e)
            a, h = 0., 0
            if (self.expected[x] > 0 and not (e or c) and
                not any(len(w) >= len(x) and subseq(x,w) for w in self.words)):
                h = len(self.near.get(x, ()))
                a = max(-1., min(1., h - self.expected[x]))
            self.cache[x] = np.array([a,c,e,h])
        return self.cache[x]

def pages(book, join, q, inventory):
    result = []
    for p, rows in groupby((r for r in iv.read(book, join) if r.q == q), key=lambda r:r.p):
        blocks, pars, prev = [], [], None
        for r in rows:
            if r.kind in ('Lc','Lf'):
                if not prev or prev.kind not in ('Lc','Lf'):
                    blocks.append([])
                blocks[-1].append(r)
            elif r.kind == 'P0':
                if not prev or prev.kind != 'P0' or r.start or prev.end:
                    pars.append([])
                pars[-1].append(r)
            prev = r
        n = min(len(blocks), len(pars))
        labels = [[r for r in block if len(r.words)==1 and len(r.words[0])>=4] for block in blocks]
        inventory.append(dict(q=q, source=book+('+' if join else ''), page=p, groups=len(blocks),
                         paragraphs=len(pars), pairs=n if n>=2 else 0,
                         labels=sum(map(len,blocks)), unpaired=sum(map(len,blocks[n if n>=2 else 0:])),
                         eligible=sum(map(len,labels[:n])) if n>=2 else 0,
                         group_lines=' '.join(f'{g[0].line}-{g[-1].line}' for g in blocks),
                         para_lines=' '.join(f'{g[0].line}-{g[-1].line}' for g in pars)))
        if n>=2:
            result.append((p,labels[:n],[Paragraph(rs) for rs in pars[:n]],len(blocks)==len(pars)))
    return result

def permutation_index(n):
    return np.array(list(permutations(range(n))),dtype=np.int16)

def evaluate(q, source, data, kind, diagnostics):
    counts, perm_scores, actual, total = 0, [], np.zeros(4), np.zeros(4)
    for p,labels,pars,equal in data:
        if kind=='equal' and not equal:
            continue
        n = len(labels)
        mat = np.zeros((n,n,4))
        for i,group in enumerate(labels):
            for r in group:
                if kind in ('Lc','Lf') and kind != r.kind:
                    continue
                x = r.words[0]
                counts += 1
                for j,para in enumerate(pars):
                    score = para.scores(x)
                    mat[i,j] += score
                    if kind=='all':
                        diagnostics.append(dict(q=q,source=source,page=p,locus=r.name,kind=r.kind,x=x,
                             group=i+1,para=j+1,para_lines=para.lines, own=int(i==j),
                             A=round(score[0],8),C=int(score[1]),E=int(score[2]),A_hits=int(score[3]),
                             ordered_raw=' '.join(para.near.get(x,())),expected_raw=round(para.expected[x],8),
                             C_raw=' '.join(para.single.get(x,())),subseq=' '.join(w for w in para.words if subseq(x,w))))
        perm_scores.append(mat[np.arange(n),permutation_index(n)].sum(axis=1))
        actual += np.trace(mat,axis1=0,axis2=1)
        total += mat.sum(axis=(0,1))/n
    size = math.prod(len(u) for u in perm_scores)
    if size<=200000:
        dist = np.zeros((1,4))
        for u in perm_scores:
            dist = (dist[:,None,:]+u[None,:,:]).reshape(-1,4)
        assert np.allclose(dist.mean(axis=0),total)
        assert np.allclose(dist[0],actual)
    else:
        rng = np.random.default_rng(SEED)
        dist = np.vstack([actual,sum(u[rng.integers(len(u),size=49999)] for u in perm_scores)])
    pval = (dist>=actual-EPS).mean(axis=0)
    ceiling = dist.max(axis=0)
    pmin = (dist>=ceiling-EPS).mean(axis=0)
    summary = []
    for i, name in enumerate(NAMES):
        summary.append(dict(q=q,source=source,subset=kind,measure=name,n=counts,
          actual=round(actual[i],7),null_sum=round(total[i],7),
          delta_per_label=round((actual[i]-total[i])/counts,7),p=round(pval[i],8),
          permutations=len(dist),max_sum=round(ceiling[i],7),best_attainable_p=round(pmin[i],8)))
    return summary

def power(data,q,mech):
    # Reassign whole groups to real paragraphs independently by page in each synthetic data set.
    # Each row has its own B random permutations plus identity. Cumulative replacements are nested.
    rng = np.random.default_rng(np.random.SeedSequence([SEED,ord(q),mech]))
    n = sum(len(g) for _,groups,_,_ in data for g in groups)
    null_scores = np.zeros((REPS,B+1,3))
    # Each replacement only updates the score contribution from a single label.
    allops = []
    for p,groups,pars,_ in data:
        m = len(pars)
        assert all(para.sources[mech] for para in pars)
        choices = permutation_index(m)
        base = choices[rng.integers(len(choices),size=REPS)]
        perms = choices[rng.integers(len(choices),size=(REPS,B+1))]
        perms[:,0,:] = np.arange(m)
        for i,g in enumerate(groups):
            js = base[:,i]
            dest = perms[np.arange(REPS)[:,None],np.arange(B+1),js[:,None]]
            for r in g:
                x = r.words[0]
                before = np.array([a.scores(x)[:3] for a in pars])
                null_scores += before[dest]
                after = np.zeros((REPS,m,3))
                different = np.zeros(REPS,dtype=bool)
                for a,para in enumerate(pars):
                    indices = np.flatnonzero(js==a)
                    lengths = para.sources[mech]
                    z = min(lengths,key=lambda t:(abs(t-len(x)),t))
                    different[indices] = z!=len(x)
                    pool = lengths[z]
                    draws = rng.integers(len(pool),size=len(indices))
                    for b,idx in zip(indices,draws):
                        after[b] = [pp.scores(pool[idx])[:3] for pp in pars]
                # Save a reference to the same set of random permutation destinations for this group.
                allops.append((dest,after-before,different))
    order = np.argsort(rng.random((REPS,n)),axis=1)
    out = []
    different = 0
    k = 0
    while True:
        exceed = (null_scores >= null_scores[:,:1,:]-EPS).sum(axis=1)
        sig = (exceed <= ALPHA*(B+1))
        rate = sig.mean(axis=0)
        out.append(dict(q=q,inject=NAMES[mech],n=n,k=k,runs=REPS,controls=B,rate_A=rate[0],rate_C=rate[1],
                        rate_E=rate[2],any_rejected=sig.any(axis=1).mean(),changed_length=different/(REPS*k) if k else 0.))
        if k == n:
            return out
        # After 99% detection the 80% target has been located. Also check complete replacement.
        nxt = n if rate[mech] >= .99 else k+1
        for z,(dest,delta,resized) in enumerate(allops):
            rows = np.flatnonzero((order[:,k:nxt]==z).any(axis=1))
            different += int(resized[rows].sum())
            null_scores[rows] += delta[rows[:,None],dest[rows]]
        k = nxt

def coverage(diagnostics):
    """Post hoc attainability bounds for literal constructions, independent of p-values."""
    out=[]
    for q,src,which in product(('O','S'),('ZL','IT','ZL+'),('own','any')):
        rows = [r for r in diagnostics if r['q']==q and r['source']==src and (which=='any' or r['own'])]
        def hits(key):
            return {r['locus'] for r in rows if r[key]}
        pair,sub = hits('ordered_raw'),hits('subseq')
        out.append(dict(q=q,source=src,paragraph=which,n=len(hits('x')),before_filter=len(pair),
                        after_filter=len(hits('A_hits')),single_subsequence=len(sub),union=len(pair|sub),
                        union_Lc=len({r['locus'] for r in rows if r['kind']=='Lc'} & (pair|sub))))
    return out

def check_rules():
    """Check formulae against exhaustive shuffling of a tiny word chain."""
    from types import SimpleNamespace
    words = ['okear','cheold','okair','shedy']
    def make(ws,cuts):
        return Paragraph([SimpleNamespace(line=1,words=ws,cuts=cuts)])
    test = make(words,['.']*3)
    x = 'okold'
    def hits(ws):
        return sum(u.startswith('ok') and v.endswith('old') for u,v in zip(ws,ws[1:]))
    assert np.isclose(test.expected[x], np.mean([hits(w) for w in permutations(words)]))
    assert np.isclose(test.scores(x)[0],.5)
    assert make(words,[',','.','.']).scores(x)[3]==0
    assert make([words[0],'',words[1]],['.','.']).scores(x)[3]==0
    assert tuple(make(words+['okaaold'],['.']*4).scores(x))==(0,1,0,0)
    assert tuple(make(words+[x],['.']*4).scores(x))==(0,0,1,0)
    assert tuple(make(words+['okaoald'],['.']*4).scores(x))==(0,0,0,0)

def main():
    check_rules()
    summary, inventory, diagnostics, topower = [], [], [], {}
    for q in ['O','S']:
        for book,join in [('ZL',False),('IT',False),('ZL',True)]:
            data = pages(book,join,q,inventory)
            if book=='ZL' and not join:
                topower[q] = data
            for kind in ('all','equal','Lc','Lf'):
                summary += evaluate(q,book+('+' if join else ''),data,kind,diagnostics)
    write('results.tsv',summary)
    write('pages.tsv',inventory)
    write('audit.tsv',diagnostics)
    write('coverage.tsv',coverage(diagnostics))
    controls=[]
    for q,data in topower.items():
        for mech in range(3):
            run = power(data,q,mech)
            controls += run
            write('controls.tsv',controls)
            print(q,NAMES[mech], next((r for r in run if r['rate_'+NAMES[mech]]>=.8),None),flush=True)

if __name__=='__main__':
    main()
