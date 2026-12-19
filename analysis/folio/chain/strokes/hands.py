"""Reversible residuals by hand and held-quire tests of within-line dependence."""
from extended import *
from inside_forms import encode,families

def events(book):
    images={(r['loc'],int(r['unit'])):int(r['joined']) for r in load(D/'extended-samples.tsv')} if book=='ZL' else {}
    rows=defaultdict(list)
    catalog=defaultdict(Counter)
    hands=defaultdict(Counter)
    for r in read(book):
        if r.kind!='P0':continue
        hands[r.hand,r.lang][r.q]+=1
        prev={}
        for j,w in enumerate(r.words):
            if not w or (j and r.cuts[j-1]!='.'):prev={}
            if not w:continue
            key,bs=encode(w)
            word=r.name+'.w'+str(j+1)
            slot=0
            for pos,c in enumerate(key,1):
                if c not in families:continue
                slot+=1
                choices=[(c,bs[slot-1],''.join(key)+'_'+str(slot))]
                if (word,pos) in images:
                    assert c=='C' and bs[slot-1]==1
                    choices.append(('S',images[word,pos],w+'_'+str(pos)))
                for f,z,form in choices:
                    catalog[r.hand,r.lang,f,form][z]+=1
                    if r.hand=='-':continue
                    rows[f].append(dict(loc=word,unit=pos,q=r.q,page=r.p,hand=r.hand,lang=r.lang,
                        opening=int(r.start),first=int(j==0),word=w,form=form,z=z,prev=prev.get(f,-1)))
                    prev[f]=len(rows[f])-1
    write(D/f'{book}-hands.tsv',[dict(hand=h,lang=l,lines=sum(v.values()),quires=','.join(sorted(v))) for (h,l),v in sorted(hands.items())])
    write(D/f'{book}-variants-by-hand.tsv',[dict(hand=h,lang=l,family=f,form=s,n0=v[0],n1=v[1],majority=int(v[1]>v[0]) if v[1]!=v[0] else '-') for (h,l,f,s),v in sorted(catalog.items())])
    return rows

def ids(vals):
    d={}
    return np.array([d.setdefault(x,len(d)) for x in vals],int)
def sigmoid(x):return 1/(1+np.exp(-x))
def logit(p):return np.log(p/(1-p))
def regression(X,y,train,penalty,offset):
    b=np.zeros(X.shape[1])
    a=X[train];o=offset[train];v=y[train]
    if not len(v):return b
    for _ in range(8):
        p=sigmoid(o+a@b)
        b+=np.linalg.solve(a.T@(a*(p*(1-p))[:,None])+np.eye(len(b))*penalty,a.T@(v-p)-penalty*b)
    return b

def run(book,cross=False):
    checks=[];details=[];norm=[];summary=[];byhand=[]
    for f,rows in events(book).items():
        def col(k):return np.array([r[k] for r in rows])
        z=col('z');q=col('q');h=col('hand');p=col('prev')
        form=ids(r['form'] for r in rows)
        specific=ids((r['hand'],r['form']) for r in rows)
        context=ids((r['lang'],r['opening'],r['first']) for r in rows)
        persona=ids((r['hand'],r['lang'],r['opening'],r['first']) for r in rows)
        # One target per pair; discard repeats of the same normalized form.
        valid=(p>=0)&(form!=form[p])
        if cross:valid &= col('loc')!=col('loc')[p]
        scores=defaultdict(lambda:np.zeros(len(rows)))
        predicted=np.zeros(len(rows),int)
        null_logits=np.zeros((len(z),3,2))
        for fold in sorted(set(q)):
            tr=q!=fold
            def smooth(k,prior,mass):
                n=np.bincount(k,weights=tr)[k]
                return (np.bincount(k,weights=z*tr)[k]+mass*prior)/(n+mass),n
            avg=(z[tr].sum()+.5)/(tr.sum()+1)
            pooled,_=smooth(form,avg,8)
            indiv,n=smooth(specific,pooled,8)
            base,_=smooth(context,avg,20)
            custom,_=smooth(persona,base,20)
            # Add the positional correction to the shared or hand-specific form odds.
            corr=logit(custom)-logit(avg)
            offset=logit(indiv)+corr
            def flags(prob):return (prob>.5).astype(int)
            common=flags(pooled);personal=flags(indiv)
            test=~tr&valid
            predicted[test]+=1
            for i in np.flatnonzero(~tr):
                norm.append(dict(family=f,**rows[i],prior_count=int(n[i]),common=int(common[i]),canonical=int(personal[i]),
                    residual=int(z[i]^personal[i]),expected=indiv[i],centered=z[i]-indiv[i]))
            def save(name,logits,ix):
                scores[name][ix]=np.logaddexp(0,(1-2*z[ix])*logits[ix])/np.log(2)
            save('pooled_base',logit(pooled)+logit(base)-logit(avg),test)
            save('base',offset,test)
            plain=logit(pooled)+logit(base)-logit(avg)
            for name,a in [('pooled_raw',z-.5),('pooled_centered',z-pooled)]:
                x=a[p,None]
                beta=regression(x,z,tr&valid,3,plain)
                save(name,plain+x@beta,test)
            for hand in set(h[test]):
                ix=test&(h==hand)
                old=tr
                tr=old&(h!=hand)
                prior=(z[tr].sum()+.5)/(tr.sum()+1)
                other,_=smooth(form,prior,8)
                otherctx,_=smooth(context,prior,20)
                imp=logit(other)+logit(otherctx)-logit(prior)
                save('unseen_base',imp,ix)
                null_logits[ix,0,:]=imp[ix,None]
                for name,a in [('unseen_raw',z-.5),('unseen_centered',z-other)]:
                    x=a[p,None]
                    beta=regression(x,z,tr&valid,3,imp)
                    save(name,imp+x@beta,ix)
                    null_logits[ix,1 if name=='unseen_raw' else 2,:]=imp[ix,None]+beta[0]*(np.array([0,1])-(.5 if name=='unseen_raw' else other[p[ix],None]))
                tr=old
            methods={'shared_centered':z-pooled,'raw':z-.5,'common':(z^common)-.5,'personal':(z^personal)-.5,'centered':z-indiv}
            for name,a in methods.items():
                orient=1-2*({'common':common,'personal':personal}.get(name,0))
                x=(a[p]*orient)[:,None]
                b=regression(x,z,tr&valid,3,offset)
                save(name,offset+x@b,test)
                for hand in set(h[test]):
                    ix=test&(h==hand)
                    beta=regression(x,z,tr&valid&(h!=hand),3,offset)
                    save('transfer_'+name,offset+x@beta,ix)
        assert np.array_equal(predicted,valid.astype(int))
        rng=np.random.default_rng(42)
        strata=ids((r['page'],r['form'],r['opening'],r['first']) for r in rows)
        order=np.argsort(strata)
        j=np.flatnonzero(valid)
        outcomes=np.logaddexp(0,null_logits[:,:,:,None]*(1-2*np.arange(2)))/np.log(2)
        vals=[]
        for t in range(1000):
            a=z.copy()
            if t:a[order]=z[np.argsort(strata+rng.random(len(z)))]
            vals.append(outcomes[j,:,a[p[j]],a[j]].mean(0))
        v=np.array(vals)
        assert np.allclose(v[0],[scores[k][valid].mean() for k in ['unseen_base','unseen_raw','unseen_centered']])
        for k,name in enumerate(('raw','centered'),1):
            gain=v[:,0]-v[:,k]
            checks.append(dict(family=f,model=name,N=len(j),gain=gain[0],null=gain[1:].mean(),
                               p=np.mean(gain>=gain[0]-1e-10),adjusted=min(1.,8*np.mean(gain>=gain[0]-1e-10))))
        for mode,groups,dest in [('fold',q,details),('hand',h,byhand),('all',np.array(['all']*len(q)),summary)]:
            for name in sorted(set(groups[valid])):
                ix=valid&(groups==name)
                dest.append(dict(family=f,group=name,N=int(ix.sum()),**{k:v[ix].mean() for k,v in scores.items()}))
    if cross:
        write(D/f'{book}-hand-cross.tsv',summary)
        write(D/f'{book}-hand-cross-control.tsv',checks)
        return
    assert all(int(r['residual'])^r['canonical']==r['z'] for r in norm)
    for suffix,data in [('control',checks),('normalized',norm),('scores',summary),('folds',details),('scores-hand',byhand)]:
        write(D/f'{book}-hand-{suffix}.tsv',data)

if __name__=='__main__':
    for b in ('ZL','IT'):
        run(b)
        run(b,True)
