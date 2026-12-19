"""One-sided filtering. True test states are used only for scoring the simulations."""
from levels import *
OUT=D/'results'

def final_counts(x,pack,early=False):
    edges=pack.ten if early else pack.ptr[1:]
    total=np.concatenate([np.zeros((1,)+x.shape[1:]),np.cumsum(x,axis=0)])
    return total[edges]-total[pack.ptr[:-1]]

def evidence(pack,b):
    # The per-event additive change in log probability, computed for every state.
    return b.T[pack.y]-np.log(pack.p@np.exp(b).T)

def infer(pack,m):
    r=evidence(pack,m['b'])
    full=final_counts(r,pack)
    first=final_counts(r,pack,True)
    prior=np.empty_like(full)
    post=np.empty_like(full)
    marginal=np.empty_like(full)
    for lang,ii in zip(pack.lang,pack.ranges):
        prev=base=m['ini'][lang]
        for j in ii:
            prior[j]=prev
            marginal[j]=base
            z=prev*np.exp(full[j]-full[j].max())
            post[j]=z/z.sum()
            if m['kind']=='chain':
                prev=post[j]@m['T']
                base=base@m['T']
            else:prev=base=m['T'][lang]
    def change(a,f):
        return np.logaddexp.reduce(np.log(a)+f,axis=1)/LOG2
    return dict(prior=prior,post=post,marginal=marginal,e=full,
                gain=change(prior,full),blind=change(marginal,full),
                start=change(prior,first),start_blind=change(marginal,first))

def map_to(ref,candidate):
    def norm(a):return a/np.maximum(np.linalg.norm(a,axis=1,keepdims=True),1e-12)
    similarity=norm(candidate)@norm(ref).T
    return np.array(max(itertools.permutations(range(len(ref))),
                      key=lambda p:sum(similarity[j,s] for j,s in enumerate(p))))

def best_train_map(labels,target,k):
    return np.array(max(itertools.permutations(range(k)),key=lambda p:int((np.array(p)[labels]==target).sum())))

def ref_feedback(pack,ps,net):
    """Previous baseline on real pages. Same slot history, but continuous LSTM plus transition counts."""
    qs=[];labels=[]
    with torch.no_grad():
        for p in ps:
            x=encode(p)
            a=net(x[:,None,:-1])[0][:,0].double().softmax(-1).numpy()
            use=x[:,0].numpy()!=GAP
            c=x[:,0].numpy()[use];y=x[:,-1].numpy()[use]
            raw=a[use]
            out=raw.copy()
            for prev in range(N):
                ids=np.flatnonzero(c==prev)
                if len(ids)<2:continue
                cnt=np.eye(N)[y[ids[:-1]]].cumsum(0)
                exp=raw[ids[:-1]].cumsum(0)
                out[ids[1:]]*=(4+cnt)/(4+exp)
            out/=out.sum(1,keepdims=True)
            qs.append(-np.log2(out[np.arange(len(y)),y]))
            labels.extend(y)
    assert np.array_equal(pack.y,labels)
    return final_counts(np.concatenate(qs),pack)

def format_profile(b):
    labels=list(ABC)+['·']
    return ''.join(labels[j] for j in np.argsort(-b)[:3])

def evaluate(ed,fold,training,states,scores,starts,profiles,sims):
    is_sim=ed in MODES
    train,test=read_docs(ed,fold)
    net=lower(ed,fold)
    pack=Pack(test,net)
    selected=choose(ed,fold)
    main=infer(pack,selected)
    alt=choose(ed,fold,'iid')
    independent=infer(pack,alt)
    method=[('chain',4),('iid',4)] if is_sim else [('chain',4),('iid',4),('chain',2),('chain',6)]
    for kind,k in method:
        best=choose(ed,fold,kind,k)
        for seed in SEEDS if k==4 else SEEDS[:1]:
            m=getmodel(ed,fold,kind,k,seed)
            training.append(dict(ed=ed,fold=fold,kind=kind,k=k,seed=seed,selected=int(best['seed']==seed),
                                 objective=m['obj'],log_gain=m['likelihood']))
    extra={}
    if not is_sim:
        for k in (2,6):extra[k]=infer(pack,choose(ed,fold,k=k))
        baseline=ref_feedback(pack,test,net)
    else:
        truth={(r['page'],int(r['para'])):int(r['state']) for r in load_table(D/'sim/truth.tsv') if r['mode']==ed}
        if ed!='plain':
            aux=Pack(train,net)
            known=np.array([truth[r['page'],r['para']] for r in aux.meta])
            mapping=best_train_map(infer(aux,selected)['post'].argmax(1),known,K)
        for j,m in enumerate(pack.meta):
            actual=truth[m['page'],m['para']]
            sims.append(dict(ed=ed,page=m['page'],para=m['para'],truth=actual,
                   prior=int(mapping[main['prior'][j].argmax()]) if actual>=0 else -1,
                   after=int(mapping[main['post'][j].argmax()]) if actual>=0 else -1))
    base=-final_counts(pack.orig,pack)/LOG2
    short=-final_counts(pack.orig,pack,True)/LOG2
    labels=main['post'].argmax(1)
    votes=[]
    for seed in SEEDS:
        m=getmodel(ed,fold,'chain',4,seed)
        other=infer(pack,m)
        perm=map_to(selected['b'],m['b'])
        v=perm[other['post'].argmax(1)]
        votes.append(v)
        starts.append(dict(ed=ed,fold=fold,seed=seed,chosen=int(seed==selected['seed']),
                   n=len(v),equal=int((v==labels).sum()),memory_bits=(other['gain']-other['blind']).sum()))
    for s,b in enumerate(selected['b']):
        profiles.append(dict(ed=ed,fold=fold,state=s+1,signature=format_profile(b),seed=selected['seed'],
            **{f'next{i+1}':x for i,x in enumerate(selected['T'][s])},
            **{'bias_'+l:x for l,x in zip(list(ABC)+['end'],b)}))
    votes=np.array(votes).T
    for j,meta in enumerate(pack.meta):
        g=main['gain'][j]
        delta=g-main['blind'][j]
        detail=dict(ed=ed,fold=fold,**meta)
        states.append(dict(**detail,label=int(labels[j]+1),confidence=main['post'][j].max(),
            votes=int(sum(votes[j]==labels[j])),
            **{f'prior{i+1}':q for i,q in enumerate(main['prior'][j])},
            **{f'post{i+1}':q for i,q in enumerate(main['post'][j])},
            **{f'emit{i+1}':q for i,q in enumerate(main['e'][j])}))
        scores.append(dict(**detail,base=base[j],chain=base[j]-g,
            no_memory=base[j]-main['blind'][j],iid=base[j]-independent['gain'][j],
            feedback='' if is_sim else baseline[j],gain=delta,first_n=min(10,meta['words']),
            first_gain=main['start'][j]-main['start_blind'][j],
            first_chain=short[j]-main['start'][j],
            **{f'gain{k}':'' if is_sim else x['gain'][j]-x['blind'][j] for k,x in
               [(2,extra.get(2)),(6,extra.get(6))]}))
    print(ed,fold,selected['seed'],len(pack.meta),flush=True)

def main():
    tables={key:[] for key in ('training','states','scores','starts','profiles','sim_labels')}
    for ed in ('ZL','IT')+MODES:
        for fold in (range(4) if ed not in MODES else range(1)):
            evaluate(ed,fold,*tables.values())
    for name,rr in tables.items():
        write(OUT/(name+'.tsv'),rr)
if __name__=='__main__':main()
