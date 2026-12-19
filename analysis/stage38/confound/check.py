"""Small independent checks on the fast path against literal set construction."""
import sys
sys.dont_write_bytecode=True
from randomize import *
from geometry import kernels,regress,matched

def main():
    y=[tm.labels('heads',j)for j in range(2)]
    rng=np.random.default_rng(1284)
    for join in (False,True):
        rows=slots(join)
        src=np.array([r['i']for r in rows])
        score=evaluate(src,rows,y)
        for mode in ('slots','strict','segments'):
            g,possible,expected=part(rows,mode)
            pages=random_pages(src,g,rng,3)
            assert np.all(pages[:,~possible]==src[~possible])
            assert np.all(np.asarray(tm.sheets)[pages]==np.asarray(tm.sheets)[src])
            fast=score(pages)
            for k,ps in enumerate(pages):
                ws=[set()for _ in range(n)]
                assert np.array_equal(np.bincount(src),np.bincount(ps))
                for i,r in zip(ps,rows):
                    if r['word']:ws[i].add(r['word'])
                miss=np.array([not r['word'] for r in rows])
                assert np.array_equal(np.bincount(src[miss]),np.bincount(ps[miss]))
                M=tm.matrix(ws)
                for j in (0,1):
                    slow=tm.Trial(y[j],'sheet',1).test(M)[0]['score']
                    assert abs(fast[k,j]-slow)<1.e-6
    K=kernels()['joint']
    lambdas=(.1,1,10)
    for target in y:
        pairs,_=matched(K,target)
        assert len(set(sum(([i,j]for i,j in pairs),[])))==2*len(pairs)
        V,Q=np.linalg.eigh(K)
        X=Q*np.sqrt(np.maximum(0,V))
        tr=tm.Trial(target,'sheet',1)
        for lam,(name,L) in zip(lambdas,regress(K,target,{})):
            _,v=tr.test(L)
            for q in set(tm.qs):
                ii=np.asarray(tm.qs)==q
                train=np.zeros((n,n))
                for sh in set(tm.sheets):
                    ix=np.flatnonzero((np.asarray(tm.sheets)==sh)&(target>=0)&~ii)
                    m=len(ix)
                    if m:train[np.ix_(ix,ix)]=(np.eye(m)-1/m)/np.sqrt(m)
                A=train@X
                beta=np.linalg.solve(A.T@A+lam*np.eye(n),A.T@train@target)
                np.testing.assert_allclose(X[ii]@beta,v[ii],atol=1.e-9)
    print('OK')
if __name__=='__main__':main()
