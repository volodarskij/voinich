"""Enumerate row and column intersections and test the four binary contrasts."""
from grid import *
from itertools import product

def tsv(filename,header,rows):
    with (ROOT / filename).open("w",encoding='utf-8',newline='') as f:
        out=csv.writer(f,delimiter='\t',lineterminator='\n')
        out.writerow(header.split())
        out.writerows(rows)

def endings(z):
    a,b,d,y=z
    return (a+y, a+d+y, b+y, b+d+y)

def matrix(h,z):
    return [p+s for p in prefixes(h) for s in endings(z)]

def byprefix(words):
    end=defaultdict(set)
    for w in sorted(words):
        for i in range(2,len(w)-1):
            end[w[:i]].add(w[i:])
    return end

def near(words,cols):
    """13/16 implies some full row AND some full column. Swap K,T or A,B freely."""
    end=byprefix(words)
    whole={p:list(ending4(end[p])) for p in {p for key in cols for p in prefixes(key)}}
    for key,common in cols.items():
        candidates=set(z for p in prefixes(key) for z in whole[p])
        for z in sorted(candidates):
            if common.isdisjoint(endings(z)):
                continue
            hits=[w in words for w in matrix(key,z)]
            yield sum(hits),key,z

def reduced(words,cols):
    """Erase exactly one contrast and require every remaining cell in the dictionary."""
    end=byprefix(words)
    for (q,o,k,t),shared in cols.items():
        for a,b in combinations(sorted(shared),2):
            # erase d; A+Y and B+Y have a common nonempty ending
            if a[-1]==b[-1]:
                yield 'd', (q,o,k,t),(a[:-1],b[:-1],'',a[-1])
            # identify e,ee; longer = A+D+Y, shorter = A+Y
            for long,short in ((a,b),(b,a)):
                for i in range(1,len(short)):
                    if len(long)>len(short) and long.startswith(short[:i]) and long.endswith(short[i:]):
                        yield 'e=ee',(q,o,k,t),(short[:i],short[:i],long[i:i+len(long)-len(short)],short[i:])
    for p,suffixes in end.items():
        for a,b,d,y in ending4(suffixes):
            # Find all second prefixes that carry these same four suffixes.
            for j in range(1,len(p)-1):
                if all(p[j:]+s in words for s in endings((a,b,d,y))):
                    yield 'k=t',(p[:j],p[j],p[j+1:],p[j+1:]),(a,b,d,y)
    # Dropping q needs two prefixes with the same nonempty O and all suffixes.
    shared=defaultdict(list)
    for p,ss in end.items():
        for z in ending4(ss):
            shared[p[0],z].append(p[1:])
    for (o,z),ks in shared.items():
        for k,t in combinations(sorted(ks),2):
            yield 'q',('',o,k,t),z

def control():
    h=('su','e','l','rn')
    z=('x','yz','bc','de')
    target=matrix(h,z)
    assert len(set(target))==16
    for drop in ([],[1,6,11]):
        w=set(target)-{target[i] for i in drop}
        assert (len(w),h,z) in set(near(w,rectangle(w,2)))
    for i,op in enumerate(('q','k=t','e=ee','d')):
        v,w=list(h),list(z)
        if i==0: v[0]=''
        if i==1: v[3]=v[2]
        if i==2: w[1]=w[0]
        if i==3: w[2]=''
        words=set(matrix(v,w))
        assert op in {x[0] for x in reduced(words,rectangle(words,2))}
    print('Synthetic controls recovered 16, 13, and all four single collapses.')

def main():
    control()
    bank,c=load()
    tokens=[w for b in bank.values() for w in b]
    lat=Counter(tokens)
    ms=c[0]+c[1]
    assert len(lat)==51269 and sum(ms.values())==9078
    for i,sample in enumerate([c[0],c[1],ms]):
        valid=set.intersection(*[{w[len(p):] for w in sample if w.startswith(p) and len(w)>len(p)} for p in PREF])
        print('open56',i,len(valid),'complete columns;',sum(sample[p+s] for s in valid for p in PREF),'tokens')
        if i==2: 
            tsv('columns.tsv','tail '+' '.join(PREF)+' occurrences',
                ([s,*[ms[p+s] for p in PREF],sum(ms[p+s] for p in PREF)] for s in sorted(valid)))
    print('16 cells',sum(ms[p+s] for p in PREF for s in SUFF[:4]),'in 32',sum(ms[p+s] for p in PREF for s in SUFF))
    def sizes(pool):
        return [max(map(len,rectangle({w for w in pool if pool[w]>=n}).values()),default=0) for n in (1,2,5,8)]
    all_counts=[['Latin',len(tokens),*sizes(lat)],['open56',sum(ms.values()),*sizes(ms)]]
    for i in range(len(tokens)//9078):
        sample=tokens[i*9078:i*9078+9078]
        all_counts.append([f'Latin{i:02}',len(sample),*sizes(Counter(sample))])
    tsv('controls.tsv','set size min1 min2 min5 min8',all_counts)
    print('max shared suffixes, freq>=1,2,5,8',all_counts[:2])
    print('Latin equal-size samples',len(all_counts)-2, 'maxima',list(map(max,zip(*(r[2:] for r in all_counts[2:])))))
    cols=rectangle(lat,2)
    print('min length 2',len(cols),'sets of Q O K T with >=1 common suffix')
    print('common suffix counts',sorted(Counter(map(len,cols.values())).items()))
    top=sorted(near(lat,cols),reverse=True)
    print('with full row and column',Counter(n for n,_,_ in top))
    tsv('near.tsv','hits Q O K T A B D Y rows_missing_marked_with_star',
        ([n,*key,*z,' '.join(w if w in lat else '*'+w for w in matrix(key,z))] for n,key,z in top))
    print('best',top[:4])
    drops=list(reduced(lat,cols))
    print('single collapses',Counter(a for a,_,_ in drops))
    examples={}
    for op,k,z in drops:
        assert all(w in lat for w in matrix(k,z))
        examples.setdefault(op,(k,z))
    for op,(k,z) in examples.items():
        print('example',op,k,z,' '.join(sorted(set(matrix(k,z)))))
    tsv('collapse.tsv','contrast Q O K T A B D Y words',
        ([op,*k,*z,' '.join(sorted(set(matrix(k,z))))] for op,k,z in sorted(drops)))
if __name__=='__main__':
    main()
