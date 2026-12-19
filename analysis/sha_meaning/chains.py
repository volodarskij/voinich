"""Reassemble continuous runs uniformly conditional on all page-specific word pairs."""
import sys, random, csv, statistics
from pathlib import Path
from collections import defaultdict, Counter
from itertools import groupby
BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE.parent/'sha_repeats'))
from scan import read
KEY=('ol','shedy','qokedy','qokeedy','qokeedy','chedy')
N=499


def runs(edition):
    pages=defaultdict(list)
    for addr,(typ,ws) in read(edition).items():
        if typ.startswith('P'):
            for good,block in groupby(ws,bool):
                if good: pages[addr.split('.')[0]].append(tuple(block))
    return pages


def makegraph(lines):
    graph=defaultdict(list)
    for line in lines:
        for a,b in zip(('',)+line,line+('',)):
            graph[a].append(b)
    return dict(graph)


def sample(g,rng):
    # Wilson/cycle popping for the last outgoing edge of every vertex other than ''.
    state={w:rng.randrange(len(d)) for w,d in g.items() if len(d)>1 and w}
    done={''}
    for word in g:
        while word not in done:
            trail={}
            w=word
            while w not in done and w not in trail:
                trail[w]=len(trail)
                w=g[w][state.get(w,0)]
            if w in done:
                done.update(trail)
            else:
                for t,i in trail.items():
                    if i>=trail[w] and t in state:state[t]=rng.randrange(len(g[t]))
    edges={w:targets.copy() for w,targets in g.items()}
    for w,j in state.items():
        seq=edges[w]
        last=seq.pop(j)
        rng.shuffle(seq)
        seq.append(last)
    rng.shuffle(edges[''])
    # Each step consumes exactly one original directed edge, including boundaries.
    result=[]
    for token in edges['']:
        run=[]
        while token:
            run.append(token)
            token=edges[token].pop(0)
        result.append(tuple(run))
    assert not any(seq for w,seq in edges.items() if w)
    return result


def stats(lines):
    three=Counter()
    four=Counter()
    whole=0
    for s in lines:
        three.update(zip(s,s[1:],s[2:]))
        four.update(zip(s,s[1:],s[2:],s[3:]))
        whole+=sum(s[i:i+6]==KEY for i in range(len(s)-5))
    starts=[]
    which={}
    for j,s in enumerate(lines):
        for i,key in enumerate(zip(s,s[1:],s[2:])):
            if three[key]<2:continue
            if which.setdefault(key,j)!=j:which[key]=-1
            starts.append((j,i,key))
    prev=(-1,-1)
    current=best=0
    for j,i,key in starts:
        if which[key]!=-1:continue
        current=current+1 if prev==(j,i-1) else 1
        best=max(best,current)
        prev=j,i
    def pairs(counts):return sum(n*(n-1)//2 for n in counts.values() if n>1)
    return pairs(three),pairs(four),best,int(best>=4),four[KEY[:4]],whole


def table(name,header,rows):
    with (BASE/name).open('w',encoding='utf-8',newline='') as f:
        w=csv.writer(f,delimiter='\t',lineterminator='\n')
        w.writerow(header.split())
        w.writerows(rows)


def run(mode):
    seed=1584022+['ZL','IT','ZL+'].index(mode)
    rng=random.Random(seed)
    pages=runs(mode)
    graphs=[makegraph(part) for part in pages.values()]
    real=stats([r for lines in pages.values() for r in lines])
    print(mode,seed,len(pages),sum(len(rows) for rows in pages.values()),real,flush=True)
    rows=[]
    for j in range(N):
        parts=[]
        for g in graphs:
            v=sample(g,rng)
            if j==0:
                assert {a:sorted(b) for a,b in makegraph(v).items()}=={a:sorted(b) for a,b in g.items()}
            parts.extend(v)
        rows.append(stats(parts))
    names='pairs3 pairs4 max_run run4 ABCD ABCDDE'
    table('chains_'+mode+'.tsv','trial '+names,((i,*r) for i,r in enumerate([real]+rows)))
    summary=[]
    for label,obs,arr in zip(names.split(),real,zip(*rows)):
        ge=sum(x>=obs for x in arr)
        summary.append([mode,label,obs,round(statistics.mean(arr),4),min(arr),max(arr),ge,N])
        print(*summary[-1])
    table('test_'+mode+'.tsv','mode metric observed mean min max ge trials',summary)


if __name__=='__main__':
    for mode in sys.argv[1:] or ['ZL','IT','ZL+']:run(mode)
