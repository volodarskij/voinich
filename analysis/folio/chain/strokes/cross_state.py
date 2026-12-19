"""Directed cross-family history, trained without each held-out quire."""
from state_rules import *
from hands import sigmoid
from itertools import product
letters='KCQY'
blocks=['TAI','MBJ','CFNO','DEGHSQ']

def collect(book):
    words=[]
    seg=0
    for r in read(book):
        if r.kind!='P0':continue
        seg+=1
        for j,w in enumerate(r.words):
            if not w or (j and r.cuts[j-1]!='.'):seg+=1
            if not w:continue
            prev=r.words[j-1] if j and r.cuts[j-1]=='.' else ''
            t=units(w)
            marks={}
            for f in 'KC':
                for i,c in enumerate(t):
                    if c in families[f]:
                        marks[f]=(''.join(t[:i])+'_'+''.join(t[i+1:]),int(c==families[f][1]))
                        break
            u=w.removeprefix('q')
            if u.startswith('o') and len(u)>1:marks['Q']=(u,int(w.startswith('q')))
            if w.endswith('y'):
                v=w[:-1].removesuffix('d')
                if v and not v.endswith('d'):marks['Y']=(v,int(w.endswith('dy')))
            words.append(dict(loc=r.name+'.w'+str(j+1),q=r.q,hand=r.hand,page=r.p,lang=r.lang,
                opening=int(r.start),position=min(j,4),last=int(j+1==len(r.words)),ill=r.ill,
                tail=prev[-1:] or '#',seg=seg,marks=marks))
    return words

def first_stage(keys,y,train):
    # Penalized additive log odds for the masked word and contextual categories.
    total=(y[train].sum()+.5)/(train.sum()+1)
    logits=np.full(len(y),logit(total))
    coefs=[np.zeros(x.max()+1) for x in keys]
    for _ in range(7):
        for x,b in zip(keys,coefs):
            p=sigmoid(logits)
            d=np.clip((np.bincount(x,(y-p)*train)-3*b)/(np.bincount(x,p*(1-p)*train)+3),-1,1)
            logits+=d[x];b+=d
    return logits

def histories(a,targets,train,inner):
    n=len(a)
    page=ids(r['page'] for r in a)
    seg=ids(r['seg'] for r in a)
    history=np.zeros((n,4));long=np.zeros_like(history);near=np.zeros_like(history)
    offsets={}
    for col,f in enumerate(letters):
        i,y,keys=targets[f]
        o=np.empty(len(y))
        o[~train[i]]=first_stage(keys,y,train[i])[~train[i]]
        for k in sorted(set(inner[i][train[i]])):
            use=train[i]&(inner[i]==k)
            o[use]=first_stage(keys,y,train[i]&(inner[i]!=k))[use]
        offsets[f]=o
        err=y-sigmoid(o)
        # No information from the word being predicted, even if it has several marks.
        state=0.;last=-1;old=-1;total=0.;count=0
        e=np.full(n,np.nan);e[i]=err
        for j in range(n):
            if page[j]!=old:total=0.;count=0;old=page[j]
            if seg[j]!=last:state=0.;last=seg[j]
            history[j,col]=state
            long[j,col]=total/np.sqrt(4+count)
            if j and seg[j-1]==last and np.isfinite(e[j-1]):near[j,col]=e[j-1]
            if np.isfinite(e[j]):
                state=.7*state+e[j]
                total+=e[j];count+=1
    return offsets,history,long,near

def run(book,mode='quire'):
    a=collect(book)
    q=np.array([r['q'] for r in a]);hand=np.array([r['hand'] for r in a])
    inner=np.array([next(j for j,v in enumerate(blocks) if t in v) for t in q])
    targets={}
    for f in letters:
        i=np.array([j for j,r in enumerate(a) if f in r['marks']])
        y=np.array([a[j]['marks'][f][1] for j in i])
        keys=[ids(a[j]['marks'][f][0] for j in i)]+[ids(a[j][k] for j in i) for k in
            ['lang','hand','ill','opening','position','last','tail']]
        targets[f]=i,y,keys
    results=[];predictions=[]
    splits=[(t,q!=t,q==t) for t in sorted(set(q))] if mode=='quire' else [(h,(hand!=h)&(hand!='-'),hand==h) for h in sorted(set(hand)-{'-'})]
    for fold,train,test in splits:
        o,h,l,m=histories(a,targets,train,inner)
        for k,f in enumerate(letters):
            i,y,_=targets[f];tr=train[i];te=test[i]
            if not te.any():continue
            others=[j for j in range(4) if j!=k]
            own=np.c_[np.ones(len(i)),h[i,k],l[i,k],m[i,k]]
            additional={letters[j]:h[i,j,None] for j in others}
            additional['combined']=h[i][:,others]
            additional['shared']=h[i][:,others].sum(1,keepdims=True)
            additional['adjacent']=m[i][:,others]
            def estimate(x):
                b=regression(x,y,tr,6,o[f])
                return o[f]+x@b,b
            ref,_=estimate(own)
            costs=loss(ref,y)
            probs={'own':sigmoid(ref)}
            for name,t in additional.items():
                logits,b=estimate(np.c_[own,t])
                gain=costs-loss(logits,y)
                probs[name]=sigmoid(logits)
                for quire in sorted(set(q[i][te])):
                    w=te&(q[i]==quire)
                    results.append(dict(target=f,source=name,fold=fold,quire=quire,N=int(w.sum()),
                        nonzero=int(np.any(t[w]!=0,axis=1).sum()),base=costs[w].sum(),gain=gain[w].sum(),
                        weights=','.join(str(v) for v in b[own.shape[1]:])))
            if mode=='quire':
                for j in np.flatnonzero(te):
                    predictions.append(dict(loc=a[i[j]]['loc'],q=fold,target=f,bit=y[j],
                        **{name:round(p[j],7) if name in probs else '' for name,p in [(s,probs.get(s)) for s in ['own',*letters,'combined','shared','adjacent']]}))
    summary=[]
    for f in [*letters,'all']:
        for source in [*letters,'combined','shared','adjacent']:
            if source==f or (f=='all' and source in letters):continue
            group=[r for r in results if r['source']==source and f in ('all',r['target'])]
            n=sum(r['N'] for r in group)
            deltas=np.array([sum(r['gain'] for r in group if r['quire']==t) for t in sorted(set(q))])
            gains=deltas.sum()/n
            p=np.mean(signs@deltas>=deltas.sum()-1e-10)
            summary.append(dict(target=f,source=source,N=n,nonzero=sum(r['nonzero'] for r in group),
                base=sum(r['base'] for r in group)/n,gain=gains,wins=int((deltas>0).sum()),
                p=p,adjusted=min(1.,p*(12 if source in letters else 15))))
    for suffix,data in [('scores',summary),('folds',results),('predictions',predictions)]:
        if data:write(D/f'{book}-cross-{mode}-{suffix}.tsv',data)
    print(book,mode,flush=True)
signs=np.array(list(product([-1.,1.],repeat=16)))
if __name__=='__main__':
    for book in ('ZL','IT'):
        for mode in ('quire','hand'):run(book,mode)
