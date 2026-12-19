from decay import *
from math import log2
from itertools import groupby

def run_res(book):
    rows=load(D/f'{book}-decay-bits.tsv')
    streams_out=[];stats=[];tests=[];values=[];comparisons=[]
    rng=np.random.default_rng(42)
    for (f,seg),group in groupby(rows,lambda r:(r['family'],r['segment'])):
        a=list(group)
        state=0.;decoded=''
        for i,r in enumerate(a):
            p=sigmoid(float(r['offset'])+float(r['beta'])*state)
            bit=int(r['error'])^int(p>=.5)
            state=float(r['alpha'])*state+bit-float(r['mu'])
            decoded+=str(bit)
            assert int(r['depth'])==i and abs(p-float(r['probability']))<1e-10
        assert decoded==''.join(r['z'] for r in a)
        streams_out.append(dict(family=f,start=a[0]['loc'],end=a[-1]['loc'],raw=decoded,
                                no_history=''.join(r['base_error'] for r in a),error=''.join(r['error'] for r in a)))
    for f in ('K','C','G'):
        a=[r for r in rows if r['family']==f]
        depth=np.array([int(r['depth']) for r in a])
        q=np.array([r['q'] for r in a])
        page=ids((r['page'],r['loc'].endswith('.w1')) for r in a)
        order=np.argsort(page)
        x=np.array([[float(r[k]) for r in a] for k in ['z','base_error','error','residual']])
        for name,v in zip(['raw','base_error','error'],x):
            p=v.mean()
            entropy=-p*log2(p)-(1-p)*log2(1-p)
            stats.append(dict(family=f,stream=name,N=len(v),ones=p,H=entropy))
        batches=[];names=[]
        for j in range(10):
            perm=np.empty((100,len(a)),int)
            perm[:,order]=np.argsort(page+rng.random(perm.shape),axis=1)
            if j==0:perm[0]=np.arange(len(a))
            result=[]
            for name,v in zip(['raw','base_error','error','residual'],x):
                r=v[perm]
                for d in range(1,5):
                    k=np.flatnonzero(depth>=d)
                    if len(k)<30:continue
                    y=r[:,k];prev=r[:,k-d]
                    result.append((y*prev).mean(1) if name=='residual' else (y==prev).mean(1))
                    if j==0:names.append((name,'lag'+str(d),len(k)))
                if name=='residual':continue
                for d in (4,6,8):
                    k=np.flatnonzero(depth>=d-1)
                    if len(k)<30:continue
                    codes=sum((1<<l)*r[:,k-l].astype(int) for l in range(d))
                    counts=np.bincount((codes+(np.arange(100)<<d)[:,None]).ravel(),minlength=100<<d).reshape(100,-1)
                    result.append((counts*(counts-1)).sum(1)/2)
                    if j==0:names.append((name,'repeat'+str(d),len(k)))
            batches.append(np.column_stack(result))
        values.append(np.vstack(batches))
        tests.extend(dict(family=f,stream=n,test=t,N=m) for n,t,m in names)
        y=x[0];o=np.array([float(r['offset']) for r in a]);mu=np.array([float(r['mu']) for r in a])
        beta=np.array([float(r['beta']) for r in a])
        valid=np.array([r['valid']=='1' for r in a])
        folds=load(D/f'{book}-decay-folds.tsv')
        choices={(r['q'],r['hand']):r for r in folds if r['family']==f}
        s=streams(book)[f]
        assert [r['loc'] for r in a]==[r['loc'] for r in s]
        for t in sorted(set(q)):
            tr=q!=t
            tm=(tr&valid)
            mat=np.zeros((len(a),len(grid)))
            # Recalculate training frequencies in this fold, never reuse another fold's estimates.
            form=ids(r['form'] for r in a)
            ctx=ids((r['lang'],r['opening'],r['first']) for r in s)
            avg=(y[tr].sum()+.5)/(tr.sum()+1)
            def smooth(k,m):return (np.bincount(k,weights=y*tr)[k]+m*avg)/(np.bincount(k,weights=tr)[k]+m)
            freq=smooth(form,8)
            offset=logit(freq)+logit(smooth(ctx,20))-logit(avg)
            for d in range(1,depth.max()+1):
                k=np.flatnonzero(depth==d)
                mat[k]=(y[k-1]-freq[k-1])[:,None]+grid*mat[k-1]
            b=np.array([regression(v[:,None],y,tm,3,offset)[0] for v in mat.T])
            ix=np.flatnonzero(~tr)
            personal=np.array([round(10*float(choices[t,a[k]['hand']]['personal'])) for k in ix])
            if t==sorted(set(q))[0]:allloss=np.zeros((len(y),4))
            allloss[ix]=loss(offset[ix,None]+np.column_stack([mat[ix,5]*b[5],mat[ix,7]*b[7],
                     mat[ix,personal]*b[personal],mat[ix,round(10*float(a[ix[0]]['alpha']))]*beta[ix]]),y[ix,None])
        for l,r,desc in [(0,1,'fixed07_over_05'),(2,3,'shared_over_personal'),(0,3,'shared_over_05')]:
            delta=allloss[:,l]-allloss[:,r]
            m=np.array([(delta[valid&(q==t)].sum(),np.sum(valid&(q==t))) for t in sorted(set(q[valid]))])
            boot=rng.multinomial(len(m),np.full(len(m),1/len(m)),4999)@m
            lo,hi=np.quantile(boot[:,0]/boot[:,1],[.025,.975])
            comparisons.append(dict(family=f,comparison=desc,gain=delta[valid].mean(),low=lo,high=hi,wins=int((m[:,0]>1e-10).sum()),folds=len(m)))
    v=np.column_stack(values)
    z=np.abs(v-v.mean(0))/np.maximum(v.std(0),1e-12)
    for j,r in enumerate(tests):
        r.update(actual=v[0,j],null=v[1:,j].mean(),adjusted=np.mean(z.max(1)>=z[0,j]-1e-10))
    for k,data in [('streams',streams_out),('entropy',stats),('tests',tests),('comparison',comparisons)]:
        write(D/f'{book}-decay-{k}.tsv',data)

if __name__=='__main__':
    for b in ('ZL','IT'):run_res(b)
