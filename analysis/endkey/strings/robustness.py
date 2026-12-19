"""One omitted requirement in the 20+2 test, and exhaustive checks after fixing the K side."""
from unbounded import *
from itertools import product
from bisect import bisect_left
from context_o import lookup
ENDS=['y','ey','eey','edy','eedy','eody','eeody']
def sameprefix(words,s):
    return words[bisect_left(words,s):bisect_left(words,s+'{')]
def coverage(c,code,prefixes,tails):
    return [h+s for h in prefixes for s in tails if dec(h+s,code) in c]
def try_t(c):
    # Both orientations of E / EE are subsequently included.
    cores=[tuple(row.split()) for row in (B/'single_start.tsv').read_text().splitlines()[1:]]
    counts=Counter()
    best=0
    best28=0
    rows=[];prop=[];forb=None
    allw=sorted(c)
    for q,o,k,e,b,d,y in cores:
        assert e<b
        values=(q,o,k,e,b,d,y)
        tails=[y,e+y,b+y,e+d+y,b+d+y,e+o+d+y,b+o+d+y]
        # Any T covering at least one word starts between O and one of these endings.
        ts=set()
        for h in (o,q+o):
            for w in sameprefix(allw,h):
                s=w[len(h):]
                for r in tails:
                    if len(s)>len(r) and s.endswith(r):ts.add(s[:-len(r)])
        ts.discard(k)
        covered=Counter()
        for t in sorted(ts):
            code=dict(zip(SIGNS,[q,o,k,t,e,b,d,y]))
            u=set(coverage(c,code,['qot','ot'],ENDS))
            hits=sum(v in u for v in T10)
            covered[hits]+=1
            if hits>=9:
                for a,z in [(e,b),(b,e)]:
                    f=(q,o,k,t,a,z,d,y)
                    args=dict(zip(SIGNS,f))
                    w=coverage(c,args,['qot','ot'],ENDS[:5])
                    counts[tuple(sorted(set(T10)-set(w)))]+=1
                    rows.append(['T',*f,','.join(sorted(set(T10)-set(w)))])
            prop.append(sum(1<<i for i,w in enumerate(T10) if w in u))
            if hits>best:best=hits
            if len(u)>best28:best28=len(u)
        print('K-fixed',*values,'T choices',len(ts),'histogram',sorted(covered.items()))
    # Both orientations are equivalent for existence of a subset.
    switch=[0,2,1,4,3,5,7,6,9,8]
    poss=set(prop)
    for mask in prop:poss.add(sum((1<<j) for i,j in enumerate(switch) if (mask>>i)&1))
    first=[]
    for n in range(1,11):
        for subset in combinations(range(10),n):
            v=sum(1<<i for i in subset)
            if not any((m&v)==v for m in poss):first.append([T10[i] for i in subset])
        if first:break
    print('full K plus any single requirement from T, unsatisfiable smallest additions',len(first),first[:15])
    write('t_additions.tsv','minimum_size extra',[[len(x),','.join(x)] for x in first])
    print('best T out of 10 / 14',best,best28,'solutions missing at most one',counts)
    return rows

T10=[p+s for p in ['qot','ot'] for s in ENDS[:5]]
K12=[p+s for p in ['qok','ok'] for s in ENDS[:5]]+['qokeody','qokeeody']
def try_k(c):
    # T10 intact. P=O+T. With up to one loss at least one inserted form still exists.
    table=linked(c)
    groups=by_pattern(table)
    wanted=defaultdict(set);patterns=[]
    for (q,h,e,b,d,y),bases in groups.items():
        for p in bases:
            for i in range(1,len(p)):
                o=p[:i];t=p[i:]
                patterns.append((q,o,t,e,b,d,y))
                for u in (e,b):wanted[q+o].add(u+o+d+y)
    assoc=defaultdict(list)
    for w in sorted(c):
        for j in range(2,len(w)-4):
            h=w[:j]
            if h not in wanted:continue
            for z in range(j+1,len(w)-3):
                if w[z:] in wanted[h]:assoc[h,w[z:]].append(w[j:z])
    print('T patterns, prefix+suffix splits with insertion',len(patterns),len(assoc),flush=True)
    stats=Counter();examples=[];rows=[]
    for q,o,t,e,b,d,y in patterns:
        e_set=set(assoc.get((q+o,e+o+d+y),()))
        b_set=set(assoc.get((q+o,b+o+d+y),()))
        for k in sorted((e_set|b_set)-{t}):
            f=(q,o,k,t,e,b,d,y)
            code=dict(zip(SIGNS,f))
            misses=[w for w in K12 if dec(w,code) not in c]
            h=len(misses);both=k in e_set and k in b_set
            stats[both,h]+=1
            if both or h<=1:
                examples.append([*f,h,','.join(misses)])
            if h==1:
                for a,z in ((e,b),(b,e)):
                    f=(q,o,k,t,a,z,d,y)
                    code=dict(zip(SIGNS,f))
                    rows.append(['K',*f,','.join(w for w in K12 if dec(w,code) not in c)])
    print('K misses including insertions, E/EE unordered',sorted(stats.items()))
    print('K losses for exactly one omission',Counter(row[-1] for row in rows))
    write('k_misses.tsv','q o k t e ee d y n_missed missed',examples)
    return rows
def main():
    c=banks()
    rows=try_t(c)+try_k(c)
    for _,*args,gap in rows:
        key=dict(zip(SIGNS,args))
        assert gap and [w for w in K12+T10 if dec(w,key) not in c]==[gap]
    assert len(set(map(tuple,rows)))==len(rows)
    print('oriented solutions with one loss',len(rows),Counter(row[-1] for row in rows))
    write('one_loss.tsv','half q o k t e ee d y missed',rows)
if __name__=='__main__':main()
