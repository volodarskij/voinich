"""Test only the neighbouring Zodiac emblems, no conditions from the others."""
from nulls import *
from encrypt import calculate
def run():
    details=[];examples=[]
    for ed,g,b,wrap in product(FILES,[False,True],[False,True],[False,True]):
        ctx=(ed,'joined' if g else 'simple','back' if b else 'forward',int(wrap))
        sets=sequences(data(ed),g,b,wrap)[8:];tar=['scorpio','sagittarius']
        for fam in ('simple','silent','encode'):
            if fam=='encode':
                if not wrap:
                    key,sizes,cert=calculate(sets,tar)
                    assert key is not None
                # An existing non-wrapping positive witness also fits with wrapping.
                details.append((*ctx,fam,'','','',int(key is not None),keystr(key or {})))
                for i in cert:examples.append((*ctx,fam,*cert[i]))
                continue
            D=[variable(s,t,0 if fam=='silent' else 1,1,40) for s,t in zip(sets,tar)]
            solver=Solver(D)
            n=sum(solver.allowed(1,v,0).bit_count() for v in range(len(D[1])))
            sol=solver.solution(range(2))
            key=show(sol,D) if sol else {}
            details.append((*ctx,fam,len(D[0]),len(D[1]),n,int(sol is not None),keystr(key)))
            for j in sol or []:
                a,k,s,t=D[j][sol[j]]
                examples.append((*ctx,fam,a,k,s,t,' '.join(key[c] or '-' for c in s)))
            print(ctx,fam,details[-1][5:9],flush=True)
    pre='ed units direction wrap family '
    write('pair.tsv',pre+'n_scorpio n_sagittarius paired_maps compatible key',details)
    write('pair_examples.tsv',pre+'locus start cipher reading chunks',examples)
if __name__=='__main__':run()
