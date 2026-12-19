"""Diagnostics defined in follow.md, after the primary results."""
import numpy as np
from test_topic import FILES, SEED, assignments, avg_gain, data, pvalue, power, selection, tsv

def gain(dat,i,j,weight):
    p,y,_,_,sub = dat
    a,b = sub[i],sub[j]
    observed = np.eye(p.shape[1])[y[a]].sum(0)
    z = np.log2((2+observed)/(2+p[a].sum(0)))
    if weight==0:
        return (z[y[b]]-p[b]@z).mean()
    return (weight*z[y[b]]-np.log2(p[b]@np.exp2(weight*z))).mean()

def run():
    paired,neighbours,cal = [],[],[]
    for ed in FILES:
        names,group,features,pairs,adj,_ = selection(ed)
        dat = data(ed,1,names)
        assert all(len(ix) for ix in dat[-1])
        delta,sim,_,_ = assignments(group,features,pairs,adj)
        signs = np.sign(delta)
        mask = signs[0]!=0
        for weight in [1.,.1,0.]:
            tag = dict(edition=ed, measure='gain' if weight else 'derivative',weight=weight)
            def value(i,j):
                return gain(dat,i,j,weight)
            direct = np.array([(value(i,j)+value(i+1,j+1))/2 for i,j in pairs])
            crossed = np.array([(value(i+1,j)+value(i,j+1))/2 for i,j in pairs])
            score = avg_gain(signs,direct-crossed)
            matched = np.where(signs[0]>0,direct,crossed)
            other = np.where(signs[0]>0,crossed,direct)
            paired.append(dict(**tag,similar_vs_base=matched[mask].mean(),
                               other_vs_base=other[mask].mean(),difference=score[0],p=pvalue(score)))
            gains = np.array([value(i,j) for i,j in adj])
            x = sim.astype(float)
            y = gains.copy()
            for g in sorted(set(group)):
                for direction in [0,1]:
                    idx = [k for k,(i,j) in enumerate(adj) if group[i]==g and i%2==direction]
                    if not idx:continue
                    y[idx]-=y[idx].mean()
                    x[:,idx]-=x[:,idx].mean(1,keepdims=True)
            for direction in ['all','rv','vr']:
                use = np.array([direction=='all' or names[i][-1]+names[j][-1]==direction for i,j in adj])
                z = x[:,use]
                denom = (z*z).sum(1)
                assert (denom>0).all()
                beta = z@y[use]/denom
                neighbours.append(dict(**tag,direction=direction,n=use.sum(),
                                       mean_gain=gains[use].mean(),slope=beta[0],p=pvalue(beta)))
            if ed=='ZL' and weight==1.:
                for k in range(10):
                    seed = SEED+100+2*k
                    pre = assignments(group,features,pairs,adj,seed,499)
                    rows = power(dat,features,pairs,pre[0],list(range(len(pairs))),
                                 direct-crossed,seed+1,(0.,.2,.4))
                    cal.extend(dict(seed=seed,**row) for row in rows)
    tsv('shrink.tsv',paired)
    tsv('directions.tsv',neighbours)
    tsv('calibration.tsv',cal)
    for d in (0.,.2,.4):
        rows = [r for r in cal if r['d']==d]
        print(d,sum(r['detected'] for r in rows),sum(r['books'] for r in rows))
if __name__=='__main__':run()
