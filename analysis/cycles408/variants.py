from nulls import *
from encrypt import calculate
def variants(kind):
    full=targets('signs')
    oth=full[:];oth[2]='thaurus';oth[8:]=['scorpius','sagitarius']
    return [[a] if kind=='common' else [b] if kind=='morgan' else sorted(set([a,b])) for a,b in zip(full,oth)]
def known():
    s='ikchyytedar';t='sagittarius'
    k=dict(zip(s,t))
    assert ''.join(k[x] for x in s)==t
    return k
def runs():
    rows=[];pairs=[];examples=[]
    for ed,g,b in product(FILES,[False,True],[False,True]):
        seq=sequences(data(ed),g,b)
        for fam in ('simple','silent'):
            cache={}
            for c,kind in enumerate(('common','morgan','both')):
                ctx=(ed,'joined' if g else 'simple','back' if b else 'forward',fam,kind)
                V=variants(kind)
                D=[]
                for i,ts in enumerate(V):
                    r={}
                    for t in ts:
                        if t not in cache:cache[t]=variable(seq[i],t,0 if fam=='silent' else 1,1)
                        r.update(cache[t])
                    D.append(r)
                solver=Solver(D)
                sol=solver.solution(range(10))
                n=sum(solver.allowed(9,v,8).bit_count() for v in range(len(D[9])))
                ss=solver.solution([8,9])
                assert bool(ss)==bool(n)
                pairs.append((*ctx,len(D[8]),len(D[9]),n,int(sol is not None)))
                if ss:
                    key=show(ss,D)
                    for i in (8,9):examples.append((*ctx,*D[i][ss[i]],keystr(key)))
                if fam=='simple':
                    best,cc,count=solver.survey()
                    rows.append((*ctx,len(best),len(cc),min(map(len,cc),default=0),keystr(show(best,D))))
    h='ed units direction family spellings '
    write('variants.tsv',h+'n_scorpio n_sagittarius n_pairs all_ten',pairs)
    write('variant_best.tsv',h+'n max_conflicts smallest key',rows)
    write('variant_pairs.tsv',h+'address start cipher reading key',examples)
def anchor():
    rows=[];fits=[];across=[]
    key=known()
    for ed in FILES:
        d=data(ed);Z=sequences(d,False,False)
        for i,s in enumerate(Z):
            for t in ('sagittarius','sagitarius'):
                D=candidates(s,t)
                across.append((ed,SIGNS[i],t,len(D),len({(a,p) for a,p,_,_ in D.values()})))
        for fam in ('simple','silent'):
            def match(label,s,t):
                D=variable(s,t,0 if fam=='silent' else 1,1)
                A={k:v for k,v in D.items() if all(key.get(x,y)==y for x,y in k)}
                if A:
                    k=next(iter(A))
                    sample=A[k]
                else:sample=('','','','')
                rows.append((ed,fam,label,t,len(D),len(A),*sample[:3]))
                return A
            sets=[]
            for i,tt in enumerate(variants('both')):
                sets.append({})
                for t in tt:sets[-1].update(match(SIGNS[i],Z[i],t))
            sol=Solver(sets)
            best,_,_=sol.survey()
            for i in sorted(best):fits.append((ed,fam,len(best),SIGNS[i],*sets[i][best[i]],keystr(show(best,sets))))
            for addr in 'f68r1.37 f68r2.6 f68r2.31 f68r3.22'.split():
                s=flat(d[addr][2]);seq=[(addr,m.start()+1,m[0]) for m in re.finditer('[a-z]+',s)]
                for t in ['sol','luna']:match(addr,seq,t)
    write('anchor.tsv','ed family place name free known example_locus position cipher',rows)
    write('anchor_joint.tsv','ed family best sign locus position cipher target added_and_overlapping',fits)
    write('elsewhere.tsv','ed sign name unique_maps sample_positions',across)
def runperm():
    stats=[];maxs=[]
    sets=sequences(data('ZL'),False,False)
    rng=random.Random(8733)
    orders=[tuple(range(10))]+[rng.sample(range(10),10) for _ in range(199)]
    for kind in ('signs','months','notes','morgan'):
        tar=targets(kind) if kind in LISTS else [a[0] for a in variants('morgan')]
        mat=[[candidates(s,t) for s in sets] for t in tar]
        # Cache compatibility bitsets for every reusable pair of domains.
        solver=Solver([d for row in mat for d in row])
        vals=[]
        for k,order in enumerate(orders):
            sub=[i*10+s for i,s in enumerate(order)]
            best=0
            for size in range(1,11):
                if not any(solver.solution(c) is not None for c in combinations(sub,size)):break
                best=size
            vals.append(best)
            maxs.append((kind,k,' '.join(map(str,order)),best))
        stats.append((kind,vals[0],sum(vals[1:])/199,min(vals[1:]),max(vals[1:]),sum(x>=vals[0] for x in vals[1:]),199))
        print(stats[-1],flush=True)
    write('shuffle.tsv','list original mean low high at_least n',stats)
    write('shuffle_all.tsv','list trial diagram_order score',maxs)
if __name__=='__main__':runs();anchor();runperm()
