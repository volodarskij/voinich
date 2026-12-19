"""Exploratory comparison on one two-way split per trial, equal for all scenarios."""
from holdout import *
def main():
    gg=list(groups())
    rng=np.random.default_rng(SEED+731)
    out=[]
    for mode,dose in [('real',0),('short',.4),('same',.025)]:
        vv=[]
        for _ in range(32):
            a=np.zeros(3)
            for g in gg:
                original=g.c
                if mode!='real':g.c=g.artificial(mode,dose,rng)
                split=rng.binomial(g.c,.5)
                z=sum(ucenter(score(g,t)[0]) for t in (split,g.c-split))/2
                a+=g.evaluate(outrank(z))[:,0]
                g.c=original
            vv.append(a/sum(g.n for g in gg))
        for ch,v in zip(('short','extra','all'),np.array(vv).T):
            out.append(dict(mode=mode,dose=dose,channel=ch,reps=len(v),mean=v.mean(),
                q05=np.quantile(v,.05),q95=np.quantile(v,.95)))
        print(mode,np.mean(vv,axis=0),flush=True)
    write(D/'check_split.tsv',out)
if __name__=='__main__':main()
