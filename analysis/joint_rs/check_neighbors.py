"""Generate valid random walks, then compare the fast filter with an exhaustive search."""
from neighbors import *

def test():
    rng=random.Random(27451)
    templates_all=templates()
    sample={k:templates_all[k] for k in ('Z00000','Z10000','IT','Z11111')}
    checks=[]
    for m in (22,23,26):
        alphabet=HEB if m==22 else LAT if m==23 else AZ
        lib={};known=set()
        for case,(ls,n) in sample.items():
            seq=links(ls,n)
            for d in (1,-1):
                for model in ['swap','step','free']:
                    t=rng.choices(range(m),k=n+36)
                    for i,j,flip in seq:
                        z=rng.randint(-1,1)
                        if flip and model=='free':z=7
                        if flip and model=='swap':z=flip
                        t[j]=(t[i]+z)%m
                    k=('heb.' if m==22 else 'west.pliny_')+str(len(lib))
                    v=''.join(alphabet[i] for i in t)[::d]
                    lib[k]=v.translate(str.maketrans(HEB,AZ[:22])) if m==22 else v
                    known.add((case,d,model,k+(':0' if m==23 else ''),0 if d==1 else 36,1))
        totals,hits=scan(sample,lib,m)
        fast={(r[2],r[1],r[3],r[4],r[5],r[-1]) for r in hits}
        brute=set()
        for k,t in native(lib,m).items():
            for case,(ls,n) in sample.items():
                seq=links(ls,n)
                for d in (1,-1):
                    for p in range(len(t)-n+1):
                        s=sourcepart(t,p,n,d)
                        for model in ['step','swap','free']:
                            bad,knownpos,correct=check(s,seq,n,m,model)
                            if not bad or bad[0]>n:
                                ok=(len(s)==n+36 and not bad and knownpos>=5)
                                brute.add((case,d,model,k,p,int(ok)))
        assert fast==brute and known<=fast
        checks.append((m,len(known),len(fast),len(brute)))
    table('neighbor_check.tsv','mod plants filtered exhaustive',checks)
    print(checks)
if __name__=='__main__':test()
