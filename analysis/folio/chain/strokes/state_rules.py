"""Cross-hand and cross-quire evaluation of binary variant sequences."""
from hands import ids,regression,logit
from extended import *
from inside_forms import encode,families

def streams(book):
    out=defaultdict(list)
    line=para=0
    prev=None
    for r in read(book):
        if r.kind!='P0' or r.hand=='-':
            prev=None
            continue
        line+=1
        if prev is None or prev.p!=r.p or prev.end or r.start or prev.hand!=r.hand:para+=1
        prev=r
        for j,w in enumerate(r.words):
            if (j and r.cuts[j-1]!='.') or not w:
                line+=1;para+=1
            if not w:continue
            key,bs=encode(w)
            seen=set()
            for s,(f,z) in enumerate(zip((c for c in key if c in families),bs)):
                if f in seen:continue
                seen.add(f)
                out[f].append(dict(loc=r.name+'.w'+str(j+1),q=r.q,hand=r.hand,page=r.p,
                    form=''.join(key)+'_'+str(s+1),z=z,line=line,para=para,lang=r.lang,
                    opening=int(r.start),first=int(j==0)))
    return out

def loss(s,y):return np.logaddexp(0,s*(1-2*y))/np.log(2)

def features(group,y,mu):
    before=np.r_[False,group[1:]==group[:-1]]
    i=np.arange(len(y))
    start=np.maximum.accumulate(np.where(before,0,i))
    depth=i-start
    diff=y-mu
    surprise=y^(mu>.5)
    def prior_sum(a):
        s=np.r_[0,np.cumsum(a)]
        return s[i]-s[start]
    last=lambda a:np.roll(a,1)*before
    one=last(diff)
    memory=np.zeros(len(y))
    for j in range(1,len(y)):
        if before[j]:memory[j]=diff[j-1]+.5*memory[j-1]
    bit=last(y-.5)
    yield 'copy',bit[:,None]
    yield 'invert',-bit[:,None]
    yield 'innovation',one[:,None]
    yield 'sum',prior_sum(diff)[:,None]
    yield 'decay',memory[:,None]
    yield 'two_lags',np.c_[one,last(one)]
    yield 'alternate',np.eye(2)[depth%2]*before[:,None]
    for k in (2,3):
        state=prior_sum(surprise)%k
        yield 'switch'+str(k),np.eye(k)[state]*before[:,None]

def run(book):
    summary=[];byfold=[];byhand=[];comparisons=[];coeff=[];traces=[]
    for f,a in streams(book).items():
        col=lambda k:np.array([r[k] for r in a])
        q=col('q');hand=col('hand');y=col('z')
        form=ids(r['form'] for r in a)
        ctx=ids((r['lang'],r['opening'],r['first']) for r in a)
        line=col('line');para=col('para')
        boundary=(line!=np.roll(line,1))&(para==np.roll(para,1))
        boundary[0]=False
        inside=(line==np.roll(line,1))
        inside[0]=False
        different=form!=np.roll(form,1)
        masks={'all':(inside|boundary)&different,'within':inside&different,'across':boundary&different}
        scores=defaultdict(lambda:np.zeros(len(y)))
        check=np.zeros(len(y),int)
        for h,t in sorted(set(zip(hand,q))):
            train=(hand!=h)&(q!=t)
            test=(hand==h)&(q==t)
            check[test]+=1
            avg=(y[train].sum()+.5)/(train.sum()+1)
            def smooth(k,m):
                return (np.bincount(k,weights=y*train)[k]+m*avg)/(np.bincount(k,weights=train)[k]+m)
            mu=smooth(form,8)
            offset=logit(mu)+logit(smooth(ctx,20))-logit(avg)
            scores['base'][test]=offset[test]
            for reset,grp in [('line',line),('para',para)]:
                valid=train&different&(grp==np.roll(grp,1))
                valid[0]=False
                for name,X in features(grp,y,mu):
                    beta=regression(X,y,valid,3,offset)
                    if name in ('copy','invert'):beta=np.maximum(beta,0)
                    key=reset+'_'+name
                    scores[key][test]=offset[test]+X[test]@beta
                    coeff.append(dict(family=f,hand=h,q=t,rule=key,beta=','.join(str(v) for v in beta)))
        assert np.all(check==1)
        for k in scores:
            if k.startswith('line_'):assert np.array_equal(scores[k][boundary],scores['base'][boundary])
        for i in np.flatnonzero(masks['all']):
            traces.append(dict(family=f,loc=a[i]['loc'],prior=a[i-1]['loc'],hand=hand[i],q=q[i],
                               edge='across' if boundary[i] else 'within',z=y[i],**{k:round(1/(1+np.exp(-v[i])),7) for k,v in scores.items()}))
        losses={k:loss(v,y) for k,v in scores.items()}
        for edge,mask in masks.items():
            if not mask.any():continue
            for key,v in losses.items():
                gain=losses['base']-v
                stat=dict(family=f,edge=edge,rule=key,N=int(mask.sum()),bits=v[mask].mean(),gain=gain[mask].mean())
                for dest,g,what in [(byfold,q,'quire'),(byhand,hand,'hand')]:
                    wins=0
                    for k in sorted(set(g[mask])):
                        ix=mask&(g==k)
                        delta=gain[ix].mean()
                        wins+=int(delta>1e-10)
                        dest.append(dict(family=f,edge=edge,rule=key,group=k,N=int(ix.sum()),gain=delta))
                    stat[what+'_wins']=wins
                summary.append(stat)
            # Paired differences in loss, with whole quires resampled.
            rng=np.random.default_rng(42)
            for x1,x2 in [('line_decay','line_innovation'),('line_two_lags','line_innovation'),('line_decay','line_copy'),('line_sum','line_decay'),('line_copy','base'),('line_decay','base'),('line_innovation','base'),('para_decay','line_decay'),('para_copy','line_copy'),('para_innovation','line_innovation')]:
                delta=losses[x2]-losses[x1]
                arr=np.array([(delta[mask&(q==k)].sum(),sum(mask&(q==k))) for k in sorted(set(q[mask]))])
                rep=rng.multinomial(len(arr),np.full(len(arr),1/len(arr)),size=4999)@arr
                lo,hi=np.quantile(rep[:,0]/rep[:,1],[.025,.975])
                comparisons.append(dict(family=f,edge=edge,model=x1,reference=x2,gain=delta[mask].mean(),low=lo,high=hi))
    for suffix,data in [('scores',summary),('quires',byfold),('hands',byhand),('comparisons',comparisons),('coeff',coeff),('predictions',traces)]:
        write(D/f'{book}-rules-{suffix}.tsv',data)

if __name__=='__main__':
    for book in ['ZL','IT']:run(book)
