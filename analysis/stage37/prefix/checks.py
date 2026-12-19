"""Exploratory diagnostics decided after observing the main hold-out. No new tests."""
import itertools
from study import *

def audit():
    # Check subset maximisation and distribution recurrence by exhaustive enumeration.
    a=[.17,.03,.87,.41,.88]
    table=cdf_table(a)
    for k in range(len(a)+1):
        outcomes=list(itertools.product([0,1],repeat=k))
        pmfs=[]
        for subset in itertools.combinations(a,k):
            probabilities=[math.prod(p if g else 1-p for g,p in zip(z,subset)) for z in outcomes]
            pmfs.append([sum(p for z,p in zip(outcomes,probabilities) if sum(z)<=y) for y in range(len(a)+1)])
        assert np.allclose(table[k],np.max(pmfs,axis=0))
    print("Poisson-binomial and worst subset verified")
    for book,join in (("ZL",False),("ZL",True),("IT",False)):
        d=corpus(book,join,False)
        print(book,"join",join,"one-glyph",Counter((p,w) for f,n,L,p,w in d if w in ("p","f")))
        print("  tokens with initial p/f",Counter(p for f,n,L,p,w in d if w[0] in "pf"))
    train,test=corpus(),corpus(pilot=False)
    assert not {t[0] for t in train}&{t[0] for t in test}
    body=Counter(w for f,n,L,p,w in train if p in "FI")
    for arm in HEADS:
        Q=samples(test,arm)
        print("lexical",arm,"N",len(Q),"pilot ordinary seen",sum(h+x in body for *_,x,h in Q))
        # Compare with ordinary test words of the same beginning, language and length bin.
        # Holdout controls never include any first word of any line.
        slots={}
        for _,_,L,_,x,h in Q:
            key=(h,L,bucket(x))
            if key not in slots:
                pool=[w for f,n,l,w,u,_ in take(test,h,"A") if l==L and bucket(u)==bucket(x)]
                slots[key]=pool
        matched=[(h+x,slots[h,L,bucket(x)]) for _,_,L,_,x,h in Q if slots[h,L,bucket(x)]]
        rate=sum(w in body for w,t in matched)/len(matched)
        normal=np.mean([np.mean([w in body for w in t]) for _,t in matched])
        print(" matched N",len(matched),"target %.3f matched body %.3f"%(rate,normal))
        print(" secondary line-initial reservoir",summary(reservoir(train,Q,"B"),sum(gallows(q[4])for q in Q)))
    print("Breakdown of all P targets by glyph")
    for g in "pfkt":
        q=[(f,n,l,w,w[1:],"") for f,n,l,p,w in test if p=="P" and len(w)>1 and w[0]==g]
        print(g,"N",len(q),"Y",sum(gallows(t[4])for t in q),"ordinary E=%.2f"%reservoir(train,q,"A").sum())
    for name in ("f10r.1","f54v.1","f31v.1","f105v.5","f58v.23","f80v.38","f80v.7"):
        w=next(w for _,n,_,p,w in test if n==name and p=="P")
        x=w[1:]
        print(name,w,[(u,body[u])for u in dict.fromkeys((w,x,"k"+x,"t"+x,x[1:],x[2:]))])

if __name__=="__main__":audit()
