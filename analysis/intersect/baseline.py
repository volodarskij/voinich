"""Compare ranks at exactly the same number of available choices, ties split."""
from roles import *
def budget(s,k):
    lo,mid=ranks(s)
    width=np.rint(2*(mid-lo)+1)
    return np.clip((k+1-lo.diagonal())/width.diagonal(),0,1)
def go(mode,split):
    words,X,vocab=corpus(mode,split);rng=np.random.default_rng(27491)
    n=len(words);cap=int(round(n/10))
    freq=[np.log(np.array([len(a) for d,a,m in x])/sum(len(a)for d,a,m in x))for x in X]
    F=-abs(freq[0][:,None]-freq[1][None,:])
    out=[]
    for trial in range(N):
        (a,_),(b,_)=[draw(x,vocab,rng) for x in X]
        sims={k:np.round(a[k]@b[k].T,10)for k in 'LRPS'}
        sims['F']=F
        for direction in (0,1):
            ranks1={k:ranks(m.T if direction else m)[1]for k,m in sims.items()}
            for group in ['F','LRPS','FLRPS','LR','S']:
                score=-sum(ranks1[k] for k in group)
                out.append((group,budget(score,cap),budget(score,1)))
    for group in sorted({r[0]for r in out}):
        rr=[r for r in out if r[0]==group]
        yield dict(mode=mode,split=split,n=n,group=group,cap=cap,best=np.mean([r[2] for r in rr]),pass_cap=np.mean([r[1] for r in rr]),chance=cap/n)
if __name__=='__main__':
    save('budget.tsv',(r for m,s in [('ZL','bifolio'),('ZL','quire'),('ZL','small'),('IT','bifolio'),('ZL+','bifolio')]for r in go(m,s)))
