"""Small exact checks against complete enumeration."""
import itertools
from collections import Counter
import numpy as np
import study as st
def d(x,y):
    a=list(range(1+len(y)))
    for i,k in enumerate(x):
        b=[i+1]
        for j,h in enumerate(y):
            b.append(min(a[j+1]+1,b[j]+1,a[j]+int(k!=h)))
        a=b
    return a[-1]
def tr(rows):
    return sum(d(a,b)>1 and d(b,c)>1 and d(a,c)==1
             for r in rows for a,b,c in zip(r,r[1:],r[2:]))
def edges(rows,mode):
    return Counter((a[-1],b[0]) if mode else (a,b) for r in rows for a,b in zip(r,r[1:]))
def exact(rows,mode):
    observed=edges(rows,mode)
    result=[]
    for p in set(itertools.permutations(sum((r[1:-1] for r in rows),()))):
        for i in ([len(p)] if mode else range(1,len(p))):
            blocks=[p] if mode else [p[:i],p[i:]]
            for ends in itertools.permutations([r[-1:] for r in rows]):
                cand=[r[:1]+c+e for r,c,e in zip(rows,blocks,ends)]
                if edges(cand,mode)==observed:result.append(tr(cand))
    assert len(set(result))>1
    return sum(result)/len(result)
if __name__=='__main__':
    syms=[x for n in range(1,5) for x in itertools.product('abc',repeat=n)]
    D=st.table(syms)
    for i,x in enumerate(syms):
        for j,y in enumerate(syms):
            assert (1 if D[i,j]==3 else D[i,j])==min(2,d(x,y))
    st.evaluate=st.build()
    for mode,rows in enumerate([[('aib','fde','agh','fde','agb'),('abg','fde','atg','abi')],
                                [('aib','fdk','agh','fek','agb','ffk','atg')]]):
        ref=exact(rows,mode)
        sample=st.run({('q','p'):rows},50000,1)['q'][mode,:,1]
        assert tr(rows)==sample[0]
        print(ref,Counter(sample))
        assert abs(ref-sample[1:].mean())<.02
        print('MS'[mode],ref,sample[1:].mean())
