from source import *
from itertools import product
import numpy as np
def parse(x,part=False):
    return re.findall(r'@[0-9]+;|.' if part else r'@[0-9]+;|c[fkpt]h|sh|ch|.',x)
def pairs(a,part=False):
    for w in a.words:
        g=parse(w,part)
        yield from zip(g,g[1:])
def doubled():
    for edition in FILES:
        for j in [False,True]:
            T=[a for a in read(edition,j) if a.kind[0]=='P']
            for name,R in [('all',T),('HA1',[a for a in T if (a.ill,a.lang,a.hand)==('H','A','1')]),('B',[a for a in T if a.q=='B']),('f11v',[a for a in T if a.p=='f11v'])]:
                C=[(a,w) for a in R for w in a.words if 'dd' in w]
                D=[a for a in R if any(x==y for x,y in pairs(a))]
                print(edition,int(j),name,'dd_words lines pages / words lines pages ; doubled lines',len(C),len({a.name for a,w in C}),len({a.p for a,w in C}), '/',sum(sum(bool(w) for w in a.words) for a in R),len(R),len({a.p for a in R}),len(D))
                if not j and name=='all':print(' '.join(a.name+' '+w for a,w in C))
                if not j and name=='f11v':
                    cnt=Counter(k for a in T if a.q!='B' for k in pairs(a))
                    print('rarest',[(a.name,min((cnt[z],''.join(z)) for z in pairs(a))) for a in R])
def table(p,T,alt):
    A={a.line:a for a in T if a.p==p}
    sig=[a.line for a in A.values() if a.kind=='L0' and (p!='f66r' or a.line>=16)]
    targets={'f66r':list(range(50,68))+[67]+list(range(68,77))+[76]+list(range(77,82)),
             'f49v':[i+1 for i in sig],'f75v':[1,3,5,7,7,10],'f76r':[i+1 for i in sig]}[p]
    if alt and p=='f66r':
        for k in (33,43,47):targets[sig.index(k)]-=1
    assert len(targets)==len(sig)
    return [A[i] for i in sig],[A[i] for i in targets]
def survival(D):
    x=Counter({0:1})
    for d in D:
        t=Counter()
        for a,b in product(x,Counter(d)):t[a+b]+=x[a]*d.count(b)
        x=t
    N=sum(x.values())
    threshold=sum(d[0] for d in D)
    return dict(observed=threshold,mean=round(sum(a*c for a,c in x.items())/N,3),ge=sum(x[a] for a in x if a>=threshold),n=N,p=round(sum(x[a] for a in x if a>=threshold)/N,5))
def run(join,part,alt):
    T=read(join=join)
    print('join part alt',join,part,alt)
    groups=defaultdict(list); details=[]; tests=[]
    for p in ['f49v','f66r','f75v','f76r']:
        S,R=table(p,T,alt); print(p,len(S))
        sig=[a.raw for a in S]
        # Shift the column as a whole, keeping any paired marks together.
        loc=list(dict.fromkeys(r.line for r in R))
        ix=[loc.index(a.line) for a in R]
        assert list(sorted(ix))==ix
        def rot(j):return [R[ix.index((i+j)%len(loc))] for i in ix]
        def txt(r,w):
            v=r.words
            return v if not w else v[-w:] if p=='f75v' else v[:w]
        def units(r,w):return set(z for word in txt(r,w) for z in parse(word,part))
        def hit(r,t,w):
            return int(any(t in parse(word,part) or (len(t)>1 and t=='air' and 'air' in word) for word in txt(r,w)))
        for s,r in zip(S,R):details.append(dict(page=p,field=s.line,sign=s.raw,P=r.line,near=' '.join(txt(r,2)),two=hit(r,s.raw,2),all=hit(r,s.raw,0)))
        for w in (2,1,0):
            d=[sum(hit(r,t,w) for r,t in zip(rot(j),sig)) for j in range(len(loc))]
            groups[w].append(d)
            print(w,survival([d]))
            if w==2:
                C=np.array([[int(t in units(r,2)) for r in [rot(j)[i] for j in range(len(loc))]] for i,r0 in enumerate(R) for t in sorted(units(r0,2))])
                options=[len(units(r,2)) for r in R]
                assert min(options)>0
                rng=np.random.default_rng(1282)
                samples=np.cumsum([0]+options[:-1])+rng.integers(0,options,(1000,len(options)))
                tests.append(C[samples].sum(1))
    for k,D in groups.items():
        print('all',k,survival(D))
        print('no quire M',survival(D[:2]),'only M',survival(D[2:]))
    if (join,part,alt)==(0,0,0):
        write(B/'rows/positions.tsv',details)
        print('positive 1000',sum(survival([x[i].tolist() for x in tests])['p']<=.025 for i in range(1000)))
        p='f76r'
        S,R=table(p,T,alt)
        first=[a for a in T if a.p==p and a.kind[0]=='P' and a.line<=38]
        V=Counter(k for a in T if a.q!='M' and a.kind[0]=='P' for k in pairs(a))
        rare=[min((V[k],''.join(k)) for k in pairs(a)) for a in first]
        marks=[first.index(a) for a in R]
        Y=[sum(math.log1p(rare[(j+i)%len(first)][0]) for j in marks) for i in range(len(first))]
        print('rarity log1p low better',Y[0],sum(Y)/len(Y),sum(y<=Y[0]+1e-8 for y in Y),len(Y))
        write(B/'rows/rare.tsv',[dict(P=a.name,mark=int(i in marks),n=rare[i][0],pair=rare[i][1]) for i,a in enumerate(first)])
if __name__=='__main__':
    doubled()
    for x in [(0,0,0),(0,1,0),(1,0,0),(0,0,1)]:run(*x)
