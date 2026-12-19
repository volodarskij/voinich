"""Post-hoc check: learn Pearson weights and projection from disjoint tokens."""
from compare import *
def score(g,train):
    vocab=train.sum(0)>0
    v=train.sum(0)[vocab]
    c=(g.c-train)[:,vocab]
    p=v/v.sum()
    f=c/c.sum(1)[:,None]-p
    x=f/np.sqrt(p)
    a=features(np.asarray(g.words)[vocab],v,[2],5,3)
    q=np.sqrt(p[:,None])*np.column_stack([np.ones(len(v)),a])
    y=x@q
    s=y@np.linalg.pinv(q.T@q,rcond=1e-10,hermitian=True)@y.T
    h=x@x.T
    return np.array([s,h-s,h]),c.sum()/(g.c-train).sum()

def main():
    rng=np.random.default_rng(SEED+77)
    gg=list(groups())
    z=[]
    cov=[]
    for g in gg:
        out=[]
        coverage=[]
        for _ in range(32):
            train=rng.binomial(g.c,.5)
            for a in (train,g.c-train):
                r,v=score(g,a)
                out.append(ucenter(r))
                coverage.append(v)
        z.append(np.mean(out,axis=0))
        cov.append(np.mean(coverage))
        print(g.name,cov[-1],g.evaluate(outrank(z[-1]))[:,0]/g.n,flush=True)
    t=combined(gg,[g.evaluate(outrank(s)) for g,s in zip(gg,z)],rng,99999)
    r=combined(gg,[g.evaluate(s) for g,s in zip(gg,z)],rng,99999)
    rows=[dict(channel=c,auc=t[i,0],p=test(t)[i],p_lower=test(-t)[i],mean_pair=r[i,0],
               coverage=np.average(cov,weights=[g.n for g in gg]))
          for i,c in enumerate(('short','extra','all'))]
    write(D/'holdout.tsv',rows)
    print(rows)
if __name__=='__main__':main()
