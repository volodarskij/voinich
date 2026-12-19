"""Out-of-leaf scores, ordered vs. unordered attention, causal interventions."""
from study import *

def prior(y):
    # Constant conditional mixture. Symmetric pseudocount regularization.
    like=(y.double()-y.double().amax(-1,True)).exp().numpy()
    p=np.full(4,.25)
    for it in range(5000):
        q=like*p
        q=(1+(q/q.sum(1,keepdims=True)).sum(0))/(len(y)+4)
        if np.max(abs(p-q))<1e-12:return q
        p=q
    raise RuntimeError('constant prior failed to converge')

def predict(nets,x):
    pairs=[net(x) for net in nets]
    q=torch.stack([p.double().exp() for p,w in pairs]).mean(0).numpy()
    return q/q.sum(-1,keepdims=True),torch.stack([w.double() for p,w in pairs]).mean((0,2)).numpy()

def gain(q,e):
    return np.logaddexp.reduce(np.log(q)+e,axis=-1)/np.log(2)

@torch.no_grad()
def score(ed):
    rng=np.random.default_rng(88241)
    data=Batch(fetch(ed))
    rows=[]
    for fold in data.folds:
        train,test=data.split(fold)
        const=prior(data.y[train][data.good[train]])
        models=restored(ed,fold)
        for i in test:
            v=data.idx[i]
            x=data.x[i:i+1,:len(v)-1]
            Q={}
            for kind in KINDS:
                p,w=predict(models[kind],x)
                Q[kind]=p[0]
                if kind=='order':W=w[0]
            for j,idx in enumerate(v[1:]):
                r=data.rows[idx]
                a=dict(case=ed,leaf=fold,page=r['page'],para=r['para'],n_train=int(data.good[train].sum()),
                    words=r.get('words',1),base=r['base'],short=r['short'])
                assert r['para']==j+2
                priors={k:v[j] for k,v in Q.items()}
                priors['constant']=const
                if 'hmm' in r:
                    priors['hmm']=np.array(r['hmm'])
                    priors['mix']=(priors['order']+priors['hmm'])/2
                for k,p in priors.items():
                    a[k]=gain(p,r['emit'])
                    a['start_'+k]=gain(p,r['first'])
                    a['p_'+k]=' '.join(map(str,p))
                a['attn']=' '.join(map(str,W[j,:j+1]))
                if j>=2:
                    # Each question gets its own swaps. The query token is intact.
                    indices=np.column_stack([rng.random((REPS,j)).argsort(1),np.full(REPS,j)])
                    y=x[0,indices]
                    q,_=predict(models['order'],y)
                    a['shuffle']=gain(q[:,-1],r['emit']).mean()
                    a['start_shuffle']=gain(q[:,-1],r['first']).mean()
                else:a['shuffle']=a['start_shuffle']=''
                rows.append(a)
    write(D/'out'/f'{ed}.tsv',rows)
    return rows

def compare(ed,rows):
    pairs=[('order','bag'),('order','shuffle'),('order','last'),('order','constant'),
           ('bag','last'),('last','constant'),('bag','constant')]
    if ed in CASES[:2]:
        pairs += [('order','hmm'),('mix','hmm'),('mix','order'),('hmm','constant'),('mix','constant')]
    results=[]
    leaves=sorted(set(r['leaf'] for r in rows))
    ix=np.random.default_rng(321327).integers(len(leaves),size=(19999,len(leaves)))
    for prefix in (['','start_'] if ed in CASES[:2] else ['']):
        for a,b in pairs:
            use=[r for r in rows if r[prefix+b]!='']
            sample=np.array([[r[prefix+a]-r[prefix+b],1,min(10,r['words']) if prefix else r['words']] for r in use])
            groups=np.stack([sample[[r['leaf']==leaf for r in use]].sum(0) for leaf in leaves])
            boot=groups[ix].sum(1)
            lo,hi=np.quantile(boot[:,0]/boot[:,1],[.025,.975])
            delta,n,words=sample.sum(0)
            results.append(dict(case=ed,scope='first10' if prefix else 'whole',a=a,b=b,n=int(n),units=int(words),
                   win_leaves=int((groups[:,0]>0).sum()),bits=delta,per_target=delta/n,low=lo,high=hi,per_unit=delta/words))
    return results

def run():
    summary=[];cost=[]
    for ed in CASES:
        rows=score(ed)
        comparisons=compare(ed,rows)
        summary.extend(comparisons)
        for r in comparisons:
            if r['scope']=='whole':
                print(ed,r['a'],r['b'],'%+.4f [%+.4f, %+.4f]'%(r['per_target'],r['low'],r['high']),r['win_leaves'],flush=True)
        for k in ('constant','last','bag','order','hmm','mix'):
            if k not in rows[0]:continue
            bits=sum(r['base']-r[k] for r in rows)
            u=sum(r['words'] for r in rows)
            cost.append(dict(case=ed,model=k,n=len(rows),units=u,bits=bits,per_unit=bits/u))
    write(D/'out'/'contrasts.tsv',summary)
    write(D/'out'/'cost.tsv',cost)

if __name__=='__main__':run()
