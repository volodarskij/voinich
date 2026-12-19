"""Plant an overlapping key, including shorter endings, then erase dictionary entries."""
from optimize import *
from random import Random

def plant(code):
    a=('zzz','ar','al','an','ai')
    d,b,f=code
    v=(a[0],d,b,f,'tail')
    pats=patterns(a,v)
    assert pats is not None
    ids=[(name,0,'r%02d_'%i) for i,name in enumerate(n for n,number in NEED.items() for _ in range(number))]
    starts,ends,words=assignment(a,v,ids)
    assert len(set(words.values()))==234 and '' not in words
    return a,v,words

def test(exe):
    rng=Random(464477)
    n=0
    for code in [('dzzz','bzzz','fzzz'),('zz','bzzz','z'),('dzzz','z','zz'),('z','zz','fzzz'),('zz','bzzz','')]:
        a,v,words=plant(code)
        for k in (0,1,2,5,7):
            keys=sorted(words)
            removed=rng.sample(keys,k)
            if code[0]=='dzzz' and k==5:removed=[s for s in keys if s in ['qokedy','qokedar','qokedal','qokedain','qokedaiin']]
            c=Counter(w for s,w in words.items() if s not in removed)
            assert len(c)==234-k
            stats,rows=solve(exe,c,k,cols=[a])
            assert len(rows)==stats['possible']
            good=[r for r in rows if tuple('' if u=='#' else u for u in r[6:])==v]
            assert good,(code,k,len(rows),rows[:2])
            lib=Library(c)
            score,ans=analyze(lib,good[0],k,True,True,True)
            assert ans and score<=k
            assert sum(v for name,v,t in ans)==k
            if k:
                assert not analyze(lib,good[0],k-1,True,True,True)[1]
            for name,(hs,ws) in patterns(a,v).items():
                masks=lib.costs(ws,k)
                for i,p in enumerate(lib.starts):
                    h=sum(p+s not in c for s in ws)
                    assert all(bool(m&(1<<i))==(h==j) for j,m in enumerate(masks))
            n+=1
    print('Planted keys recovered at the exact cost, direct mask comparison passed',n)
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as name:test(compile_solver(Path(name)))
