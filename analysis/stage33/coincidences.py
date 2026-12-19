from margins import *
def local(ed):
    T=[a for a in read(ed) if a.kind[0]=='P']
    groups=defaultdict(Counter)
    for a in T:groups[a.p].update(pairs(a))
    members=list(groups)
    src=['f49v','f66r','f75v','f76r']
    print(ed)
    # Pairs sorted by the number of pages carrying them.
    allp=Counter(k for D in groups.values() for k in D)
    sub=Counter(k for p in src for k in groups[p])
    rows=sorted((allp[k],''.join(k),sub[k],','.join(p for p in src if groups[p][k])) for k in sub if sub[k]>=3)
    print('at least 3/4',len(rows),'/',len(allp),'rarest',rows[:9])
    write(B/('rows/'+ed+'-screen.tsv'),[dict(n=n,pair=g,hits=s,where=v) for n,g,s,v in rows])
    for p in ['f49r','f49v','f50r','f65v','f66r','f66v','f75r','f75v','f76r','f76v']:
        print(p,groups[p]['d','d'],sum(v for k,v in groups[p].items() if k[0]=='d'),sum(groups[p].values()))
    # Exact hypergeometric probability none in each chosen subset
    def none(n,f,k):
        return math.comb(n-f,k)/math.comb(n,k)
    def mult(a,b):
        return np.convolve(a,b)
    for base in ['d','all']:
        probs=[1.]
        for q in ['G','H','M']:
            O=sorted({a.p for a in T if a.q==q})
            col=[p for p in src if p in O]
            totals={p:sum(v for k,v in groups[p].items() if base=='all' or k[0]=='d') for p in O}
            N=sum(totals.values());K=sum(groups[p]['d','d'] for p in O)
            a=none(N,totals[col[0]],K)
            if len(col)==2:
                b=none(N,totals[col[1]],K);z=none(N,sum(totals[p] for p in col),K)
                qq=[z,a+b-2*z,1-a-b+z]
            else:qq=[a,1-a]
            print(base,q,col,'K',K,'N',N,'exposures',[totals[p] for p in col],np.round(qq,6))
            probs=mult(probs,qq)
        print(base,'at least 3',sum(probs[3:]).round(7))
    # Stronger baseline: sample whole pages with weight proportional to d opportunities,
    # within each quire. All page and within-page correlations are preserved.
    for base in ['d','flat']:
        probs=[1.]
        for q in ['G','H','M']:
            O=sorted({a.p for a in T if a.q==q})
            n=len(set(src)&set(O))
            totals={p:sum(v for k,v in groups[p].items() if k[0]=='d') if base=='d' else 1 for p in O}
            y=Counter()
            from itertools import combinations
            for window in combinations(O,n):
                y[sum(bool(groups[p]['d','d']) for p in window)]+=math.prod(totals[p] for p in window)
            probs=mult(probs,[y[k]/sum(y.values()) for k in range(n+1)])
        print(base,'whole pages at least 3',sum(probs[3:]).round(7))
for edition in FILES:local(edition)
