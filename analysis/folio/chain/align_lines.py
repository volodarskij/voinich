"""Global alignment and within-line permutation control."""
import random
from collections import Counter, defaultdict
from functools import lru_cache
from itertools import combinations
from chain import FILES, D
from source import read, write

@lru_cache(None)
def cost(x,y):
    if x==y: return 0
    if len(x)>len(y): return cost(y,x)
    if len(x)==len(y): return 1 if sum(a!=b for a,b in zip(x,y))==1 else 3
    if len(y)==len(x)+1 and any(y[:i]+y[i+1:]==x for i in range(len(y))): return 1
    return 3

def align(a,b):
    d=[[2*j for j in range(len(b)+1)]]
    for i,x in enumerate(a,1):
        row=[2*i]
        for j,y in enumerate(b,1):
            row.append(min(d[-1][j-1]+cost(x,y),2+min(row[-1],d[-1][j])))
        d.append(row)
    i,j=len(a),len(b)
    pairs=[]
    while i or j:
        if i and j and d[i][j]==d[i-1][j-1]+cost(a[i-1],b[j-1]):
            i-=1
            j-=1
            pairs.append((a[i],b[j]))
        elif i and d[i][j]==d[i-1][j]+2:
            i-=1
            pairs.append((a[i],'-'))
        else:
            j-=1
            pairs.append(('-',b[j]))
    return d[-1][-1],pairs[::-1]

def edit(x,y):
    i=next((k for k,(u,v) in enumerate(zip(x,y)) if u!=v),min(len(x),len(y)))
    if len(x)>len(y): return edit(y,x)
    return ('start' if i==0 else 'end' if i==len(y)-1 else 'inner',
            '↔'.join(sorted((x[i] if len(x)==len(y) else '∅',y[i]))))

def scan(words,candidates,ids):
    rows=[]
    edits=Counter()
    for i,j in candidates:
        a,b=words[i],words[j]
        score,pairs=align(a,b)
        mask=''.join('=' if x==y else '-' if '-' in (x,y) else '~' if cost(x,y)==1 else '×' for x,y in pairs)
        if len({x for x,y in pairs if x==y})<2: continue
        for (x,y),m in zip(pairs,mask):
            if m=='~': edits[edit(x,y)]+=1
        rows.append(dict(A=ids[i],B=ids[j],distance=round(score/(len(a)+len(b)),5),
                         prefix=int(mask.startswith('==')),suffix=int(mask.endswith('==')),
                         single=int(mask.count('=')==len(mask)-1 and '-' not in mask),
                         shifted=int(any(mask[k:k+2]=='==' and
                         sum(x=='-' for x,y in pairs[:k])!=sum(y=='-' for x,y in pairs[:k])
                         for k in range(len(mask)))),mask=mask,lineA=' '.join(x for x,y in pairs),
                         lineB=' '.join(y for x,y in pairs)))
    return sorted(rows,key=lambda r:r['distance']),edits

def main(book):
    data=[r for r in read(book) if r.kind=='P0' and len(r.words)>=5 and all(r.words) and set(r.cuts)=={'.'}]
    words=[r.words[:] for r in data]
    ids=[f'{r.p}.{r.line}' for r in data]
    index=defaultdict(list)
    for i,w in enumerate(words):
        for key in combinations(sorted(set(w)),2): index[key].append(i)
    candidates=sorted({ij for group in index.values() for ij in combinations(group,2)})
    print(book,len(data),len(candidates),flush=True)
    rng=random.Random(39)
    stats=[]
    controls=Counter()
    for run in range(11):
        if run:
            for w in words: rng.shuffle(w)
        rows,edits=scan(words,candidates,ids)
        stats.append(dict(run=run,total=len(rows),**{k:sum(r[k] for r in rows) for k in ('prefix','suffix','single','shifted')},
                          close=sum(r['distance']<=0.5 for r in rows)))
        if not run:
            write(D/f'{book}-aligned.tsv',rows)
            real=edits
        else: controls.update(edits)
    write(D/f'{book}-runs.tsv',stats)
    write(D/f'{book}-edits.tsv',[dict(position=k[0],change=k[1],count=n,shuffle_mean=controls[k]/10) for k,n in real.most_common()])

if __name__=='__main__':
    for book in FILES: main(book)
