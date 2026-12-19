"""Cross-Currier equality patterns, with order controls."""
from chain import D,FILES,write
from source import read
from collections import Counter,defaultdict
from itertools import product
from random import Random
import numpy as np

def signature(seq):
    ids={}
    return tuple(ids.setdefault(w,len(ids)+1) for w in seq)

def collect(book):
    groups=defaultdict(list)
    para=[]
    def add(kind,loc,seq,shape=()):
        if len(seq)-len(set(seq))>=2 and len(set(seq))>=2:
            groups[kind].append((r.lang,r.q,loc,tuple(seq),shape))
    for r in read(book):
        if r.kind!='P0' or r.lang not in ('A','B'):
            para=[]
            continue
        if r.start:para=[r]
        elif para and para[-1].p==r.p:para.append(r)
        else:para=[]
        clean=all(r.words) and set(r.cuts)<={'.'}
        if not clean:para=[]
        if r.end and para:
            if len(para)>=2:
                add('paragraph',para[0].name+'-'+r.name,[w for row in para for w in row.words],tuple(len(row.words) for row in para))
            para=[]
        if clean and len(r.words)>=5:
            add('line',r.name,r.words)
            add('letters_line',r.name,''.join(r.words),tuple(map(len,r.words)))
        for i,w in enumerate(r.words):
            loc=r.name+'.w'+str(i+1)
            if len(w)>=7:add('letters_word',loc,w)
            a=r.words[i:i+7]
            if len(a)==7 and all(a) and r.cuts[i:i+6]==['.']*6:add('window',loc,a)
    return groups

def scan(items,rng=None):
    idx=defaultdict(list)
    for lang,q,loc,s,shape in items:
        if rng:
            a=list(s)
            if shape:
                j=0
                for n in shape:
                    a[j:j+n]=rng.sample(a[j:j+n],n)
                    j+=n
            else:rng.shuffle(a)
            s=tuple(a)
        idx[lang,shape,signature(s)].append((q,loc,s))
    for (lang,shape,key),v in idx.items():
        if lang!='A':continue
        for a,b in product(v,idx.get(('B',shape,key),())):
            if a[2]!=b[2]:yield key,a,b

def validate(pairs):
    # Each source/target pair contributes once per fold combination.
    grouped=defaultdict(set)
    for _,(qa,_,a),(qb,_,b) in pairs:
        grouped[qa,qb].add((a,b))
    results=[]
    for (qa,qb),test in sorted(grouped.items()):
        train=set().union(*(s for k,s in grouped.items() if not set(k)&{qa,qb}))
        for a,b in sorted(test):
            table=defaultdict(Counter)
            pos=defaultdict(Counter)
            for x,y in train:
                if x in (a,b) or y in (a,b):continue
                for i,(u,v) in enumerate(zip(x,y)):
                    if u!=v:
                        table[u][v]+=1
                        pos[len(x),i][v]+=1
            def guess(c):
                return min(c,key=lambda v:(-c[v],v)) if c else None
            for i,(u,v) in enumerate(zip(a,b)):
                if u==v:continue
                pred=guess(table[u])
                baseline=guess(pos[len(a),i])
                results.append((pred is not None, pred==v, baseline==v))
    return (len(results),*(sum(col) for col in zip(*results))) if results else (0,0,0,0)

def run(book):
    groups=collect(book)
    summary=[]
    matches=[]
    for k in ['letters_word','letters_line','window','line','paragraph']:
        items=groups[k]
        pairs=list(scan(items))
        rng=Random(42)
        trials=199 if k!='letters_line' else 39
        null=np.array([sum(1 for _ in scan(items,rng)) for j in range(trials)])
        for key,(qa,ia,a),(qb,ib,b) in pairs:
            sep='' if k.startswith('letters') else ' '
            matches.append(dict(level=k,A=ia,B=ib,pattern=' '.join(map(str,key)),source=sep.join(a),target=sep.join(b)))
        n,seen,correct,base=validate(pairs)
        summary.append(dict(level=k,A=sum(r[0]=='A' for r in items),B=sum(r[0]=='B' for r in items),
            pairs=len(pairs),unique=len({(a[2],b[2]) for _,a,b in pairs}),patterns=len({key for key,_,_ in pairs}),
            trials=trials,mean=round(null.mean(),3),low=np.quantile(null,.025),high=np.quantile(null,.975),
            p=(1+sum(null>=len(pairs)))/(trials+1),changes=n,covered=seen,correct=correct,position=base))
        print(book,summary[-1],flush=True)
    write(D/f'{book}-patterns.tsv',summary)
    write(D/f'{book}-matches.tsv',matches)

if __name__=='__main__':
    for b in FILES:run(b)
