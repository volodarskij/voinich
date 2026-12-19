#!/usr/bin/env python3
"""Exploratory: can the k distribution transfer between different stem endings?"""
from experiment import collect,save,K,SEED,np,defaultdict,D,MODELS,csv
def adjust(prob,Y,data,sd,exclude):
    out=np.zeros_like(prob)
    lam=sd**-2
    eye=np.eye(K)
    end=np.array([x.stem[-1:] for x in data])
    history=np.zeros(len(data),dtype=int)
    for i,x in enumerate(data):
        if i==0 or data[i-1].side!=x.side: start=i
        if i==0 or data[i-1].line!=x.line: j=i
        rows=np.arange(start,j)
        if exclude: rows=rows[end[rows]!=end[i]]
        history[i]=len(rows)
        if not len(rows):
            out[i]=prob[i]
            continue
        base=prob[rows]
        counts=np.bincount(Y[rows],minlength=K)
        off=np.zeros_like(prob[i])
        for _ in range(25):
            tmp=base*np.exp(off)
            tmp/=tmp.sum(2,keepdims=True)
            tot=tmp.sum(0)
            g=tot-counts+lam*off
            if np.max(abs(g))<1e-8: break
            H=(tot+lam)[:,:,None]*eye[None,:,:]-tmp.transpose(1,2,0)@tmp.transpose(1,0,2)
            step=np.linalg.solve(H,g[:,:,None])[:,:,0]
            off-=step/max(1,np.max(abs(step)))
        assert np.max(abs(g))<1e-8
        out[i]=prob[i]*np.exp(off)
    out/=out.sum(2,keepdims=True)
    return out,history

if __name__=='__main__':
    data=collect('ZL',False)
    Y=np.array([x.k for x in data])
    Q=np.array([x.q for x in data])
    prev=np.array([x.prev>=0 and data[x.prev].stem!=x.stem for x in data])
    ds=np.array([x.stem=='d' for x in data])
    with open(D/'heldout.tsv') as fp:
        rows=list(csv.DictReader(fp,delimiter='\t'))
    assert len(data)==len(rows)
    assert all(r['line']==x.line and int(r['token1'])==x.index+1 and int(r['k'])==x.k for r,x in zip(rows,data))
    probs=np.array([[[float(r[f'{model}_{k}']) for k in range(K)] for model in MODELS] for r in rows])
    tab=[('sd','history','slice','N','with_history','model','bits','error','gain_bits','lo','hi','history_gain_bits','hist_lo','hist_hi')]
    for sd,exclude in ((.65,False),(.35,False),(1.,False),(.65,True)):
        prob,hist=adjust(probs,Y,data,sd,exclude)
        assert np.allclose(prob.sum(2),1)
        for sub,sel in [('all',Q!='!'),('T',Q=='T'),('exceptT',Q!='T'),('prev_diff',prev),
                        ('prev_diff_outsideT',prev&(Q!='T')),('d',ds),('new',np.array([r['new']=='1' for r in rows])),
                        ('12',np.isin(Y,[1,2])),('d12',ds & np.isin(Y,[1,2]))]:
            groups,codes=np.unique(Q[sel],return_inverse=True)
            n=len(groups); gen=np.random.default_rng(SEED)
            p=prob[sel].copy(); p0=probs[sel].copy()
            if sub.endswith('12'):
                for z in [p,p0]:
                    z[:,:,[0,3]]=0.
                    z/=z.sum(2,keepdims=True)
            loss=-np.log2(p[np.arange(sel.sum()),:,Y[sel]])
            gain=-np.log2(p0[np.arange(sel.sum()),:,Y[sel]])-loss
            err=p.argmax(2)!=Y[sel,None]
            draws=gen.multinomial(n,[1/n]*n,10000)
            cnt=np.bincount(codes)
            sums=lambda mat: np.stack([np.bincount(codes,v) for v in mat.T]).T
            boots=(draws@sums(loss))/(draws@cnt)[:,None]
            bootg=(draws@sums(gain))/(draws@cnt)[:,None]
            for j,model in enumerate(MODELS):
                h=max(j-1,0)
                lo,hi=np.percentile(boots[:,h]-boots[:,j],[2.5,97.5]) if n>1 else ('','')
                gl,gh=np.percentile(bootg[:,j],[2.5,97.5]) if n>1 else ('','')
                tab.append((sd,'diff' if exclude else 'all',sub,sel.sum(),(hist[sel]>0).sum(),model,loss[:,j].mean(),
                            err[:,j].mean(),(loss[:,h]-loss[:,j]).mean(),lo,hi,gain[:,j].mean(),gl,gh))
    save('adapt',tab)
