"""Minimal pairs, masked reconstruction and conditional continuation."""
from chain import D,FILES,write
from source import read
from collections import Counter,defaultdict
from itertools import combinations
from math import log2
import re

def units(w):
    return tuple(re.findall('ckh|cth|cph|cfh|ch|sh|.',w))

def run(book):
    corpus=defaultdict(Counter)
    examples={}
    for r in read(book):
        if r.kind!='P0':continue
        for j,w in enumerate(r.words,1):
            if w:
                corpus[r.q][w]+=1
                examples.setdefault(w,f'{r.name}.w{j}')
    allwords=sum(corpus.values(),Counter())
    masks=defaultdict(list)
    for w in sorted(allwords):
        for i,c in enumerate(w):masks[w[:i]+'_'+w[i+1:]].append((c,w))
    pairs=[]
    for mask,items in masks.items():
        for (u,x),(v,y) in combinations(items,2):
            pairs.append(dict(pair=u+'/'+v,mask=mask,x=x,y=y,nx=allwords[x],ny=allwords[y],lx=examples[x],ly=examples[y]))
    write(D/f'{book}-minimal.tsv',pairs)
    print(book,len(pairs),len([s for s in masks.values() if len(s)>1]),flush=True)
    stats=[]
    folds=[]
    for mode in ('eva','unit'):
        words={w:tuple(w) if mode=='eva' else units(w) for w in allwords}
        families=[('k','t'),('a','o'),('c','s') if mode=='eva' else ('ch','sh'),('l','r'),('e','o'),('o','y')]
        if mode=='unit':families.append(('ckh','cth'))
        index=defaultdict(list)
        for a,b in families:
            for c in (a,b):index[c].append((a,b))
        events=defaultdict(list)
        for w,t in words.items():
            for i,c in enumerate(t):
                for f in index[c]:
                    for d in range(min(4,len(t)-i)):
                        j=i+d+1
                        events[w].append(((f,t[:i],t[i+1:j]),int(c==f[1]),t[j] if j<len(t) else '$'))
        for fold,test in sorted(corpus.items()):
            train=allwords-test
            counts=defaultdict(lambda:[Counter(),Counter()])
            for w,n in train.items():
                for key,z,v in events[w]:counts[key][z][v]+=n
            scores=defaultdict(Counter)
            for w,n in test.items():
                for key,z,v in events[w]:
                    a,b=counts[key]
                    if min(a.total(),b.total())<3:continue
                    f,left,bridge=key
                    side=(a,b)[z]
                    # Equal probability floor for unseen symbols in both models.
                    pool=(a[v]+b[v]+.1)/(a.total()+b.total()+.1*alphabet[mode])
                    for strength in [10,50]:
                        split=(side[v]+strength*pool)/(side.total()+strength)
                        for sample,weight in [('all',n),('new',int(not train[w]))]:
                            if not weight:continue
                            row=scores['/'.join(f),len(bridge),strength,sample]
                            row['n']+=weight
                            row['pool']-=weight*log2(pool)
                            row['split']-=weight*log2(split)
            for (f,d,s,sample),c in scores.items():
                folds.append(dict(mode=mode,pair=f,bridge=d,strength=s,sample=sample,fold=fold,**c))
    grouped=defaultdict(list)
    for r in folds:grouped[tuple(r[k] for k in ('mode','pair','bridge','strength','sample'))].append(r)
    for (mode,f,d,s,sample),rows in sorted(grouped.items()):
        n=sum(r['n'] for r in rows)
        p,q=[sum(r[k] for r in rows)/n for k in ('pool','split')]
        stats.append(dict(mode=mode,pair=f,bridge=d,strength=s,sample=sample,N=n,pooled=round(p,6),separate=round(q,6),
                          gain=round(p-q,6),wins=sum(r['pool']>r['split'] for r in rows),folds=len(rows)))
    write(D/f'{book}-inside.tsv',stats)
    write(D/f'{book}-inside-folds.tsv',folds)

alphabet={'eva':len(set('oeaydiklrtnqshcpfmg'))+1,'unit':len(set('oeaydiklrtnqshcpfmg'))+7}
if __name__=='__main__':
    for b in FILES:run(b)
