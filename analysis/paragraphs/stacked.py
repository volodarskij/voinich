"""Exploratory: assess incremental benefit over the earlier continuous feedback baseline."""
from infer import *

def continuous(ps,net):
    pack=Pack(ps,net)
    predictions=[];targets=[]
    with torch.no_grad():
        for p in ps:
            x=encode(p)
            prob=net(x[:,None,:-1])[0][:,0].double().softmax(-1).numpy()
            use=x[:,0].numpy()!=GAP
            c=x[:,0].numpy()[use];y=x[:,-1].numpy()[use]
            raw=prob[use]
            weight=raw.copy()
            for prev in range(N):
                r=np.where(c==prev)[0]
                if len(r)>1:
                    n=np.cumsum(np.eye(N)[y[r[:-1]]],axis=0)
                    e=np.cumsum(raw[r[:-1]],axis=0)
                    weight[r[1:]]*=(4+n)/(4+e)
            predictions.append(weight/weight.sum(1,keepdims=True))
            targets.extend(y)
    assert np.array_equal(pack.y,targets)
    pack.p=np.concatenate(predictions)
    pack.orig=np.log(pack.p[np.arange(len(targets)),targets])
    return pack

def path(ed,f,seed):return D/f'net/{ed}_{f}_combined_{seed}.npz'
def train(ed,f):
    net=lower(ed,f)
    ps,_=read_docs(ed,f)
    pack=continuous(ps,net)
    for seed in SEEDS:
        m=optimize(pack,4,seed,'chain')
        np.savez(path(ed,f,seed),**m)
        print(ed,f,seed,round(m['obj'],1),flush=True)

def summarize():
    rows=[];stats=[]
    baseline={(r['ed'],r['page'],int(r['para'])):float(r['feedback']) for r in load_table(OUT/'scores.tsv') if r['feedback']}
    for ed in ('ZL','IT'):
        for f in range(4):
            train,test=read_docs(ed,f)
            net=lower(ed,f)
            pack=continuous(test,net)
            opts=[]
            for seed in SEEDS:
                with np.load(path(ed,f,seed)) as x:
                    opts.append({k:v if v.ndim else v.item() for k,v in x.items()})
            m=max(opts,key=lambda x:x['obj'])
            r=infer(pack,m)
            for i,meta in enumerate(pack.meta):
                cost=baseline[ed,meta['page'],meta['para']]
                assert abs(-pack.orig[pack.ptr[i]:pack.ptr[i+1]].sum()/LOG2-cost)<1e-6
                rows.append(dict(ed=ed,fold=f,seed=m['seed'],**meta,feedback=cost,combined=cost-r['gain'][i],
                                 extra=r['gain'][i],memory=r['gain'][i]-r['blind'][i]))
        for scope in ('all','T','noT'):
            rr=[r for r in rows if r['ed']==ed and (scope=='all' or (r['q']=='T')==(scope=='T'))]
            n=sum(r['words'] for r in rr)
            later=sum(r['words'] for r in rr if r['para']>1)
            agg=defaultdict(float)
            for r in rr:agg[r['q']]+=r['extra']
            stats.append(dict(ed=ed,scope=scope,n=n,after_words=later,feedback=sum(r['feedback'] for r in rr)/n,
                              combined=sum(r['combined'] for r in rr)/n,extra=sum(agg.values())/n,
                              wins=sum(x>0 for x in agg.values()),quires=len(agg),
                              upper_memory=sum(r['memory'] for r in rr)/later))
    write(OUT/'combined.tsv',stats)
    write(OUT/'combined_pages.tsv',rows)

if __name__=='__main__':
    if len(sys.argv)>1:train(sys.argv[1],int(sys.argv[2]))
    else:summarize()
