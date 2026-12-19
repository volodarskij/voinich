from state_rules import *

def check(book):
    params={(r['family'],r['hand'],r['q'],r['rule']):float(r['beta']) for r in load(D/f'{book}-rules-coeff.tsv') if r['rule'].split('_')[1] in ('copy','decay','innovation')}
    actual={(r['family'],r['edge'],r['rule']):float(r['gain']) for r in load(D/f'{book}-rules-scores.tsv')}
    rng=np.random.default_rng(42)
    tests=[];values=[]
    for f,a in streams(book).items():
        col=lambda k:np.array([r[k] for r in a])
        q=col('q');hand=col('hand');y=col('z')
        form=ids(r['form'] for r in a)
        ctx=ids((r['lang'],r['opening'],r['first']) for r in a)
        strata=ids((r['page'],r['form'],r['opening'],r['first']) for r in a)
        order=np.argsort(strata)
        line=col('line');para=col('para')
        masks={}
        indices={}
        for name,g in [('line',line),('para',para)]:
            active=np.r_[False,g[1:]==g[:-1]]
            masks[name]=active
            pos=np.arange(len(y))
            depth=pos-np.maximum.accumulate(np.where(active,0,pos))
            indices[name]=[np.flatnonzero(depth==k) for k in range(1,depth.max()+1)]
        diff=form!=np.roll(form,1)
        ix=masks['line']&diff
        allix=masks['para']&diff
        mu=np.zeros(len(y));offset=mu.copy()
        slopes={name:mu.copy() for name in ['line_decay','line_copy','line_innovation','para_decay']}
        for h,t in sorted(set(zip(hand,q))):
            train=(hand!=h)&(q!=t)
            test=(hand==h)&(q==t)
            avg=(y[train].sum()+.5)/(train.sum()+1)
            def smooth(k,m):
                return (np.bincount(k,weights=y*train)[k]+m*avg)/(np.bincount(k,weights=train)[k]+m)
            mu[test]=smooth(form,8)[test]
            offset[test]=logit(mu[test])+logit(smooth(ctx,20)[test])-logit(avg)
            for k in slopes:slopes[k][test]=params[f,h,t,k]
        batches=[]
        for j in range(20):
            z=np.empty((50,len(y)),int)
            z[:,order]=y[np.argsort(strata+rng.random(z.shape),axis=1)]
            if not j:z[0]=y
            lag=np.roll(z,1,1)
            d=np.roll(z-mu,1,1)
            xx={'line_copy':(lag-.5)*masks['line'],'line_innovation':d*masks['line']}
            for name in ('line','para'):
                mem=np.zeros_like(d)
                for k in indices[name]:mem[:,k]=d[:,k]+.5*mem[:,k-1]
                xx[name+'_decay']=mem
            base=loss(offset,z)
            gains={k:base-loss(offset+slopes[k]*v,z) for k,v in xx.items()}
            if not j:
                for k in gains:
                    assert abs(gains[k][0,allix].mean()-actual[f,'all',k])<1e-10
            r=gains['line_decay']
            batches.append(np.column_stack([r[:,ix].mean(1),(r-gains['line_innovation'])[:,ix].mean(1),
                  (r-gains['line_copy'])[:,ix].mean(1),(gains['para_decay']-r)[:,allix].mean(1)]))
        values.append(np.vstack(batches))
        for test in ('line_vs_base','line_vs_innovation','line_vs_copy','para_vs_line'):
            tests.append(dict(family=f,test=test,N=int(allix.sum() if test=='para_vs_line' else ix.sum())))
    v=np.column_stack(values)
    z=(v-v.mean(0))/np.maximum(v.std(0),1e-12)
    for i,r in enumerate(tests):
        r.update(gain=v[0,i],null=v[1:,i].mean(),excess=v[0,i]-v[1:,i].mean(),adjusted=np.mean(z.max(1)>=z[0,i]-1e-10))
    write(D/f'{book}-rules-control.tsv',tests)
if __name__=='__main__':
    for b in ('ZL','IT'):check(b)
