"""Nested leave-quire-out decay selection and reversible prediction errors."""
from state_rules import *
from hands import sigmoid
from itertools import combinations
grid=np.arange(11)/10

def run(book):
    curves=[];folds=[];bits=[];summary=[]
    cross=[]
    for f,a in streams(book).items():
        col=lambda k:np.array([r[k] for r in a])
        q=col('q');hand=col('hand');y=col('z');line=col('line')
        form=ids(r['form'] for r in a)
        ctx=ids((r['lang'],r['opening'],r['first']) for r in a)
        i=np.arange(len(y))
        depth=i-np.maximum.accumulate(np.where(np.r_[True,line[1:]!=line[:-1]],i,0))
        valid=(depth>0)&(form!=np.roll(form,1))
        levels=[i[depth==d] for d in range(1,depth.max()+1)]
        def fit(tr):
            avg=(y[tr].sum()+.5)/(tr.sum()+1)
            def smooth(k,m):
                return (np.bincount(k,weights=y*tr)[k]+m*avg)/(np.bincount(k,weights=tr)[k]+m)
            mu=smooth(form,8)
            offset=logit(mu)+logit(smooth(ctx,20))-logit(avg)
            x=np.zeros((len(y),len(grid)))
            for j in levels:x[j]=(y[j-1]-mu[j-1])[:,None]+x[j-1]*grid
            train=tr&valid
            X=x[train];z=y[train,None];o=offset[train,None]
            b=np.zeros(len(grid))
            for _ in range(6):
                p=sigmoid(o+X*b)
                b+=((X*(z-p)).sum(0)-3*b)/((X**2*p*(1-p)).sum(0)+3)
            return offset,mu,x,b
        qs=sorted(set(q));hs=sorted(set(hand))
        inner=defaultdict(lambda:np.zeros(len(grid)))
        for t,u in combinations(qs,2):
            o,mu,x,b=fit((q!=t)&(q!=u))
            for outer,other in [(t,u),(u,t)]:
                for h in hs:
                    mask=(q==other)&valid&(hand==h)
                    if mask.any():
                        inner[outer,h]+=loss(o[mask,None]+x[mask]*b,y[mask,None]).sum(0)
        scores=np.zeros((len(y),len(grid)))
        pred=defaultdict(lambda:np.zeros(len(y)))
        params={}
        for t in qs:
            o,mu,x,b=fit(q!=t)
            shared=sum(inner[t,h] for h in hs)
            common=int(np.argmin(shared))
            test=q==t
            scores[test]=loss(o[test,None]+x[test]*b,y[test,None])
            pred['base'][test]=o[test]
            for h in sorted(set(hand[test])):
                ix=test&(hand==h)
                v=inner[t,h]
                personal=int(np.argmin(v)) if np.ptp(v)>1e-10 else common
                params[t,h]=(grid[common],b[common])
                for name,k in [('last',0),('half',5),('sum',10),('shared',common),('personal',personal)]:
                    pred[name][ix]=o[ix]+x[ix,k]*b[k]
                folds.append(dict(family=f,q=t,hand=h,common=grid[common],personal=grid[personal],
                    fallback=int(np.ptp(v)<=1e-10),N=int((ix&valid).sum()),beta=b[common]))
                state=0.
                for j in i[ix]:
                    if not depth[j]:state=0.
                    assert abs(state-x[j,common])<1e-9
                    prob=sigmoid(o[j]+b[common]*state)
                    error=int(y[j])^int(prob>=.5)
                    recovered=error^int(prob>=.5)
                    assert recovered==y[j]
                    bits.append(dict(family=f,loc=a[j]['loc'],page=a[j]['page'],q=t,hand=h,segment=line[j],depth=depth[j],
                        valid=int(valid[j]),form=a[j]['form'],z=y[j],mu=mu[j],offset=o[j],alpha=grid[common],beta=b[common],
                        probability=prob,error=error,residual=y[j]-prob,base_error=int(y[j])^int(o[j]>=0)))
                    state=grid[common]*state+recovered-mu[j]
        if f in ('K','C'):
            for t in qs:
                cross.append((t,f,sum(inner[t,h] for h in hs),scores[(q==t)&valid]))
        for h in ['all']+hs:
            mask=valid if h=='all' else valid&(hand==h)
            if not mask.any():continue
            profile=scores[mask].mean(0)
            for k,alpha in enumerate(grid):curves.append(dict(family=f,hand=h,alpha=alpha,N=int(mask.sum()),bits=profile[k]))
            summary.append(dict(family=f,hand=h,N=int(mask.sum()),descriptive_best=grid[profile.argmin()],
                **{name:loss(v[mask],y[mask]).mean() for name,v in pred.items()}))
        print(book,f,flush=True)
    joint=[]
    for t,f,v,s in cross:
        k=int(np.argmin(sum(b for u,_,b,_ in cross if t==u)))
        joint.append(dict(q=t,family=f,alpha=grid[k],N=len(s),loss=s[:,k].sum(),separate=s[:,v.argmin()].sum(),half=s[:,5].sum()))
    write(D/f'{book}-decay-joint.tsv',joint)
    bits.sort(key=lambda r:(r["family"],r["segment"],r["depth"]))
    for name,data in [('curves',curves),('folds',folds),('bits',bits),('summary',summary)]:write(D/f'{book}-decay-{name}.tsv',data)

if __name__=='__main__':
    for book in ('ZL','IT'):run(book)
