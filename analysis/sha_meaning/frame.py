"""Independent occurrence and type controls for repeated neighbors of captions."""
from dataclasses import dataclass
from collections import defaultdict, Counter
from itertools import chain
from functools import lru_cache
from statistics import median
import csv,re
import numpy as np
from qgap import hyper,runs,META,blocks
from loci import single_labels,BASE,table

TYPES={'all':('L',),'plants':('Lf','Lc'),'water':('Ln','Lt'),'circles':('Lz',)}
TESTS=['daiin','equal']


@dataclass(frozen=True)
class Card:
    pg:str
    name:str
    pos:int
    left:str
    word:str
    right:str

    @property
    def tag(self):return self.name+'.w'+str(self.pos)
    @property
    def bifolio(self):return META[self.pg]['bifolio']
    @property
    def quire(self):return META[self.pg]['quire']

    def ok(self,kind):
        if kind=='daiin':return self.left==self.right=='daiin'
        return self.left==self.right


def mid(mode):
    rows=runs('ZL' if mode=='both' else mode)
    alt=runs('IT')
    for k,(p,t,w,g) in rows.items():
        def triples(w,g):
            for i in range(1,len(w)-1):
                a,b,c=w[i-1:i+2]
                if not a or not c or len(b)<4 or (g[i],g[i+1])!=('.','.'):continue
                if b in (a,c):continue
                yield i+1,(a,b,c)
        if mode=='both':
            if k not in alt:continue
            u=Counter(x for i,x in triples(w,g))
            v=Counter(x for i,x in triples(*alt[k][2:]))
        for pos,(a,b,c) in triples(w,g):
            if mode=='both' and not u[a,b,c]==v[a,b,c]==1:continue
            yield Card(p,k,pos,a,b,c)


def normalized(w,relax):
    return w[1:] if relax and w.startswith('qo') else w


@lru_cache(maxsize=12)
def vocab(label,relax):
    d=defaultdict(list)
    for p,k,t,w in single_labels(4,''):
        if t.startswith(TYPES[label]):d[normalized(w,relax)].append((p,k,t,w))
    return d


def refs(t,label,relax,limit):
    entries=vocab(label,relax).get(normalized(t.word,relax),())
    return tuple(name for p,name,k,s in entries if limit=='any' or
                 (limit=='self' and p==t.pg) or (limit=='out' and META[p]['quire']!=t.quire))


def pool(xs,kind,by):
    # For type tests, a word enters the page once. n is its eligible-center count.
    typ=by in ('type','type_freq')
    index=defaultdict(list);counts=Counter((x.pg,x.word) for x in xs)
    for t in xs:
        shape='qo' if t.word.startswith('qo') else 'o' if t.word.startswith('o') else '-'
        key=[t.pg]
        if by!='page':key.extend([min(len(t.word),8),shape])
        if by=='type_freq':key.append(counts[t.pg,t.word])
        if typ:key.append(t.word)
        index[tuple(key)].append(t)
    for k,ls in index.items():
        if typ:
            yield k[:-1],ls[0],int(any(t.ok(kind) for t in ls))
        else:
            for t in ls:yield k,t,int(t.ok(kind))


def probability(parts,positive=False):
    # Condition on every stratum's size, frame count and caption count.
    # A synthetic mark designates exactly each selected position.
    actual=0;expected=0.;frames=0;total=0;base=0;changing=0;fixed=0
    dist=np.array([1.])
    for g in parts:
        n=len(g);f=sum(x for x,y in g);k=sum(y if not positive else x for x,y in g)
        total+=n;base+=k
        if not f:continue
        obs=sum(x*(y if not positive else x) for x,y in g)
        frames+=f;actual+=obs;expected+=f*k/n
        if n==f or k in (0,n):fixed+=obs
        else:changing+=f
        dist=np.convolve(dist,hyper(n,f,k))
    assert np.isclose(np.sum(dist),1) and np.isclose(np.arange(len(dist))@dist,expected)
    return (total,base,frames,actual,round(expected,5),changing,fixed,f'{dist[actual:].sum():.6g}')


def evaluate(xs,settings,labels=('all',),limits=('any',),relaxes=(0,)):
    out=[]
    for kind in TESTS:
        for by in settings:
            buckets=defaultdict(list)
            for k,t,x in pool(xs,kind,by):buckets[k].append((t,x))
            for label in labels:
                for limit in limits:
                    for relax in relaxes:
                        parts=[[(x,int(bool(refs(t,label,relax,limit)))) for t,x in g] for g in buckets.values()]
                        out.append((kind,by,label,limit,relax,*probability(parts)))
    return out


def power(xs,kind,by):
    # Half of the frames marked deliberately, retaining all natural labels.
    # Monte Carlo modifies the marks. Each trial recomputes the exact size.
    g=defaultdict(list)
    for k,t,x in pool(xs,kind,by):
        g[k].append((x,int(bool(refs(t,'all',0,'any')))))
    active=[ls for ls in g.values() if any(x for x,y in ls)]
    d=probability(active,True)
    base=np.array([(len(ls),sum(x for x,y in ls),sum(y for x,y in ls),sum(x*y for x,y in ls)) for ls in active],dtype=int)
    rng=np.random.default_rng(625482);total=1999
    a,b,c,r=base.T
    changes=rng.binomial(b-r,0.5,(total,len(b)))
    rejects=0
    for extra in changes:
        dist=np.array([1.])
        for n,f,k in zip(a,b,c+extra):dist=np.convolve(dist,hyper(int(n),int(f),int(k)))
        need=(r+extra).sum()
        rejects+=dist[need:].sum()<=.05
    assert d[2]==d[3]
    return (kind,by,d[2],d[-1],total,rejects,round(rejects/total,6))


def main():
    report=[];sample=[];sensitivity=[];summary=[]
    for m in ['both','ZL','IT','ZL+']:
        src=list(mid(m))
        for scope in ['no99r','noS1','all']:
            xs=[t for t in src if scope=='all' or (scope=='no99r' and t.pg!='f99r') or (scope=='noS1' and t.bifolio!='S1')]
            additional=m=='both'
            settings=('page','length','type','type_freq') if additional else ('length',)
            for r in evaluate(xs,settings,TYPES if additional else ['all'],
                              ('any','self','out') if additional else ('any','self'),(0,1)):
                report.append((m,scope,*r))
            if m=='both' and scope=='no99r':
                for kind in TESTS:
                    for by in settings:sensitivity.append(power(xs,kind,by))
        freq=Counter((t.pg,t.word) for t in src)
        for t in src:
            if not t.ok('equal'):continue
            names=[','.join(refs(t,'all',q,z)) for q in (0,1) for z in ('any','self','out')]
            sample.append((m,t.pg,t.bifolio,t.tag,t.left,t.word,t.right,freq[t.pg,t.word],*names))
    table('frame_control.tsv','mode scope kind control labels source strip_q total marked frames hits expected variable fixed p_high',report)
    table('frames.tsv','mode page bifolio locus left word right n_word any self out clipped clipped_self clipped_out',sample)
    table('frame_power.tsv','kind control frames full_p simulations reject power_half',sensitivity)


if __name__=='__main__':main()
