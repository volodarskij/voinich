"""Insert one page at a time. Only the planted source and copy need scoring."""
from itertools import chain
from random import Random
from collections import defaultdict, Counter
from scan import blocks, save, frequency, triples, local, prefix

N = 1000
LENGTHS = (12,18,21,24,30,36,48,60,72)
MODES = ('exact','sub10','sub20','sub30','sub50','join10','split10','lead4','break','sub20join10')


def change(w, mode, pool, rng):
    v = list(w)
    if mode.startswith('sub'):
        for i,s in enumerate(w):
            if s and rng.random()<int(mode[3:5])/100:
                while v[i]==s:
                    v[i] = rng.choice(pool)
    if mode.endswith('join10'):
        out = []
        for s in v:
            if out and rng.random()<0.1:
                out[-1] = out[-1]+s if s and out[-1] else ''
            else:
                out.append(s)
        v = out
    elif mode=='split10':
        out = []
        for s in v:
            if len(s)>1 and rng.random()<0.1:
                cut = rng.randrange(1,len(s))
                out.extend((s[:cut], s[cut:]))
            else:
                out.append(s)
        v = out
    elif mode=='lead4':
        v = [''] + [rng.choice(pool) for _ in range(3)] + v
    elif mode=='break':
        mid = len(v)//2
        v[mid] = ''
        return (tuple(v[:mid]), tuple(v[mid:]))
    v.extend(rng.choice(pool) for _ in range(max(0,24-len(v))))
    return (tuple(v),)


def index(w):
    out = defaultdict(list)
    for i,t in triples(w):
        out[t].append(i)
    return out


def tail_hit(idx, anchors, df, added):
    # For 3 anchors, a possible middle must have compatible left and right.
    pts = [(i,j) for j,t in anchors if t in idx and df[t]+added[t]<=30 for i in idx[t] if i>=12]
    if len(pts)<3:
        return False
    return any(any(x<=i-3 and y<=j-3 for x,y in pts) and
               any(x>=i+3 and y>=j+3 for x,y in pts) for i,j in pts)


def trials():
    rng = Random(371213)
    para, pages = blocks('ZL')
    tail_df = frequency(w[12:] for w in para.values() if len(w)>=24)
    page_df = frequency(pages.values())
    pool = [s for w in para.values() for s in w if s]
    sources = [(w,index(w),set(prefix(w))) for w in para.values()]
    for size in LENGTHS:
        choices = [item for item in sources if len(item[0])>=size]
        sample = [rng.choice(choices) for _ in range(N)]
        for mode in MODES:
            tail = both = near = 0
            for src,idx,pre in sample:
                pieces = change(src[:size],mode,pool,rng)
                if len(src)>=24:
                    tails = [(w,list(triples(w[12:]))) for w in pieces if len(w)>=24]
                    added = Counter()
                    for _,anchors in tails:
                        added.update({t for j,t in anchors})
                    good = [w for w,anchors in tails if tail_hit(idx,anchors,tail_df,added)]
                    tail += int(bool(good))
                    both += any(len(pre.intersection(prefix(w)))>=5 for w in good)
                copy = tuple(chain.from_iterable(pieces))
                pts = [(i,j) for j,t in triples(copy) if t in idx and page_df[t]+1<=30 for i in idx[t]]
                near += len(local(pts))>=3
            yield [size,mode,len(choices),N,tail,both,near]


if __name__=='__main__':
    save('injected.tsv','length mode available n tail both local',trials())
