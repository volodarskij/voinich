"""Exploratory only. Which rare words change the residual? Remove intercept from distant kernel."""
from compare import *
def scan(g):
    z=[]
    for threshold in (1,2,3,5):
        mask=g.v>=threshold
        p=g.v[mask]/g.v[mask].sum()
        w=np.array(g.words)[mask]
        c=g.c[:,mask]
        f=c/c.sum(1)[:,None]-p
        x=f/np.sqrt(p)
        a=features(w,g.v[mask],[2],10,5)
        q=basis(np.sqrt(p[:,None])*np.column_stack([np.ones(len(p)),a]))
        y=x@q
        s=y@y.T
        h=x@x.T
        for tag,m in [('short',s),('extra',h-s),('all',h)]:
            z.append((f'c{threshold}_{tag}',m))
        if threshold==1:
            zz=x@(g.far-far_matrix(g.words,np.sqrt(p[:,None])))@x.T
            z.append(('far_no_constant',zz))
            simple=f@a
            z.append(('simple',simple@simple.T))
            z.append(('simple_far',x@far_matrix(g.words,np.sqrt(p[:,None])*a)@x.T))
    return [name for name,_ in z],ucenter(np.stack([arr for _,arr in z]))

def main():
    rng=np.random.default_rng(SEED+101)
    gg=list(groups())
    rows=[]
    means=[]
    for g in gg:
        channels,z=scan(g)
        rows.append(g.evaluate(outrank(z)))
        means.append(g.evaluate(z))
    t=combined(gg,rows,rng,99999)
    r=combined(gg,means,rng,99999)
    out=[dict(channel=c,auc=t[i,0],p=test(t)[i],p_lower=test(-t)[i],mean_pair=r[i,0])
         for i,c in enumerate(channels)]
    write(D/'sensitivity.tsv',out)
    for row in out:print(row['channel'],*(round(float(row[k]),5) for k in ('auc','p','mean_pair')))
if __name__=='__main__':main()
