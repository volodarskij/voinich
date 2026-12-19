"""Enumerate necessary conditions on opaque concatenations for two grids."""
import sys
from pathlib import Path
from itertools import combinations
B=Path(__file__).resolve().parent
sys.path.insert(0,str(B.parent/'density'))
from source import A,original,lists,normalize,check,LEX,csv,json,re,defaultdict,Counter,load
sys.path.insert(0,str(B))
SUF=('ey','edy','eey','eedy','y')
ALT=('y','ar','al','ain','aiin')
def write(name,header,rows):
    with (B/name).open('w',encoding='utf-8',newline='') as f:
        csv.writer(f,delimiter='\t',lineterminator='\n').writerows([header.split(),*rows])
def allstarts(c,ends):
    return {w[:-1] for w in c if len(w)>1 and w.endswith('y') and not (ends==SUF and w.endswith('ey')) and all(w[:-1]+t in c for t in ends)}
def bank():
    yield 'open56',Counter(''.join(w) for w in original())
    data=lists()
    lat=Counter(data['Latin'])
    yield 'Latin',lat.copy()
    lat.update(normalize((A.parent/'data/ref/latin.txt').read_text()))
    yield 'LatinRef',lat.copy()
    lat.update(data['Vulgate'])
    yield 'LatinAll',lat.copy()
    for group in ['Italian','Hebrew','CoReMA-full','CoReMA-short']:
        yield group,Counter(data[group])
def index(words,empty=False,mincols=5):
    out=defaultdict(set)
    for w in words:
        for i in range(1-int(empty),len(w)+int(empty)):
            out[w[:i]].add(w[i:])
    starts=sorted(p for p,r in out.items() if len(r)>=mincols)
    rev=defaultdict(int)
    for i,p in enumerate(starts):
        for s in out[p]:rev[s]|=1<<i
    return starts,dict(rev)
def bitindex(msk):
    while msk:
        b=msk&-msk;msk^=b
        yield b.bit_length()-1
def grids(rev,n,cols=5):
    """No distinct-word filter here. This only relaxes the necessary condition."""
    items=sorted(((s,m) for s,m in rev.items() if m.bit_count()>=n),key=lambda p:(-p[1].bit_count(),p[0]))
    def walk(t,rest):
        if len(t)==cols-1:
            for s,m in rest:yield t+(s,),m
            return
        for i,(s,m) in enumerate(rest):
            if len(rest)-i<cols-len(t):break
            opts=[]
            for j in range(i+1,len(rest)):
                y,js=rest[j]
                z=m&js
                if z.bit_count()>=n:opts.append((y,z))
            if len(opts)>=cols-len(t)-1:
                yield from walk(t+(s,),opts)
    yield from walk((),items)
def edges(starts,mask):
    """All pairs (p, p+x) of eligible starts grouped by the same nonempty x."""
    pool={starts[i]:i for i in bitindex(mask)}
    pairs=defaultdict(list)
    for p,i in pool.items():
        for j in range(len(p)):
            k=pool.get(p[:j])
            if k is not None:pairs[p[j:]].append((k,i))
    return pairs
