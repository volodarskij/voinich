"""Estimate two masked binary choices and next-context effects by held-out quire."""
import os,sys,csv
from pathlib import Path
from collections import defaultdict, Counter
B=Path(__file__).resolve().parent
os.environ['OPENBLAS_NUM_THREADS']=os.environ['MKL_NUM_THREADS']=os.environ['OMP_NUM_THREADS']='1'
sys.path.insert(0,str(B.parent/'contexts'))
from run import records
import numpy as np

def load(fn):
    with fn.open(encoding='utf8') as f:return list(csv.DictReader(f,delimiter='\t'))

def save(fn,rows):
    with (B/fn).open('w',encoding='utf8',newline='') as f:
        csv.writer(f,delimiter='\t',lineterminator='\n').writerows(rows)

forms=load(B.parent/'forms.tsv')
V={r['eva']:(r['tail'],int(r['row'][0]=='q'),int(r['row'][-1]=='k')) for r in forms}
assert len(V)==64 and len(set(t for t,q,k in V.values()))==16
assert all(('q'*q+('ok' if k else 'ot')+t)==w for w,(t,q,k) in V.items())
language={r['page']:r['language'] for r in load(B.parents[1]/'sha_meaning/page_meta.tsv')}
titles=('ot','ok','qot','qok')
known={'f84r.15','f84r.18','f84r.22','f75v.47','f108r.48','f108v.52','f114v.14'}

def fit(x,y):
    # Logistic regression, Newton steps. All categorical indicators included.
    # Convert to contiguous row layout for BLAS.
    d=x.shape[1]; b=np.zeros(d)
    pen=np.full(d,4.);pen[0]=0.
    for _ in range(18):
        t=x@b
        p=1/(1+np.exp(-t))
        g=x.T@(p-y)+pen*b
        if max(abs(g))<1e-7:break
        H=x.T@((p*(1-p))[:,None]*x)+np.diag(pen)
        step=np.linalg.solve(H,g)
        def loss(u):
            z=x@u
            return (np.logaddexp(z,0)-z*y).sum()+.5*((pen*u)@u)
        old=loss(b)
        while loss(b-step)>old+1e-10:step/=2
        b-=step
    assert max(abs(g))<1e-5
    return b

def cv(cols,keys,target,groups):
    arrays=[np.ones((len(target),1))];bounds={}
    size=1
    for name in keys:
        choices,z=np.unique(cols[name],return_inverse=True)
        a=np.eye(len(choices))[z]
        arrays.append(a)
        bounds[name]=(size,size+len(choices))
        size+=len(choices)
    X=np.column_stack(arrays)
    single=np.empty(len(target))
    branch=np.empty((2,len(target))) if 'Q' in keys and target is cols['K'] else None
    for tag in np.unique(groups):
        test=groups==tag
        w=fit(X[~test],target[~test])
        Z=X[test]
        single[test]=Z@w
        if branch is not None:
            lo,hi=bounds['Q']
            assert hi==lo+2
            # Rebuild both counterfactual rows, without the observed q value.
            for j in (0,1):
                Z[:,lo:hi]=0
                Z[:,lo+j]=1
                branch[j,test]=Z@w
    prob=lambda z:1/(1+np.exp(-z))
    if branch is not None:
        assert np.allclose(single,branch[cols['Q'],np.arange(len(target))])
    return prob(single),None if branch is None else prob(branch)

def binary(p):
    return np.column_stack((1-p,p))

def loss(p,y):
    return -np.log2(p[np.arange(len(y)),y])

def aggregate(mode,task,y,probs,groups,pairs):
    qs=np.unique(groups)
    results={}
    for name,p in probs.items():
        assert np.allclose(p.sum(1),1)
        results[name]=loss(p,y),p.argmax(1)==y
    for tag in ('all','outside_MT',*qs):
        mask=np.ones(len(y),bool) if tag=='all' else ~np.isin(groups,['M','T']) if tag=='outside_MT' else groups==tag
        if not mask.sum():continue
        for nm,(cost,hit) in results.items():
            summary.append([mode,task,tag,nm,mask.sum(),round(cost[mask].mean(),7),round(hit[mask].mean(),7)])
        if tag not in ('all','outside_MT'):continue
        strata=[groups==q for q in np.unique(groups[mask])]
        idx=np.random.default_rng(216).integers(len(strata),size=(9999,len(strata)))
        n=np.array([s.sum() for s in strata])[idx].sum(1)
        for start,end in pairs:
            diff=results[start][0]-results[end][0]
            vals=np.array([diff[s].sum() for s in strata])
            draws=vals[idx].sum(1)/n
            delta=results[end][1][mask].mean()-results[start][1][mask].mean()
            gains.append([mode,task,tag,start,end,mask.sum(),round(diff[mask].mean(),7),round(100*delta,4),
                          sum(vals>0),len(vals),*np.round(np.quantile(draws,[.025,.975]),7)])

summary=[['mode','task','subset','model','n','bits','accuracy']]
gains=[['mode','task','subset','base','added','n','gain_bits','gain_pp','positive','quires','q025','q975']]
conflict=[['mode','task','group','n','classes','ambiguous_classes','ambiguous_cases','minimum_errors']]
counts=[['mode','left_end','n','q','k','ot','ok','qot','qok']]
example=[['mode','line','slot','left','target','right','freq','background','left_only','edges','full',*titles]]
def experiment(mode):
    raw=list(records(mode))
    freq=Counter(r.word for r in raw)
    assert all(freq[x['eva']]==int(x[mode]) for x in forms)
    rows=[r for r in raw if r.valid and r.left and r.right and r.word in V]
    groups=np.array([r.q for r in rows])
    z=defaultdict(list)
    for r in rows:
        t,q,k=V[r.word]
        u,a,b=V.get(r.right,('',-1,-1))
        f=dict(T=t,Q=q,K=k,H=language[r.page],P=r.pos,L=r.left[-1],R=r.right[0],
               A=r.left[0],Z=r.right[-1],U=u,NQ=a,NK=b)
        for c,h in f.items():z[c].append(h)
    z={key:np.asarray(v) for key,v in z.items()}
    y=2*z['Q']+z['K']
    for name,m in [('all',np.ones(len(rows),bool)),('y',z['L']=='y'),('non_y',z['L']!='y')]:
        counts.append([mode,name,m.sum(),z['Q'][m].sum(),z['K'][m].sum(),*np.bincount(y[m],minlength=4)])
    probs={a:{} for a in ('Q','K','four')}
    for name,features in [('tail','T'),('base','THP'),('left','THPL'),('edges','THPLR'),('full','THPLRAZ')]:
        pq,_=cv(z,features,z['Q'],groups)
        q,_=cv(z,features+'K',z['Q'],groups)
        k,branches=cv(z,features+'Q',z['K'],groups)
        probs['Q'][name]=binary(q)
        probs['K'][name]=binary(k)
        probs['four'][name]=np.column_stack((binary(branches[0])*(1-pq[:,None]),binary(branches[1])*pq[:,None]))
    pairs=[('tail','base'),('base','left'),('left','edges'),('edges','full'),('base','full'),('base','edges')]
    for task,pr in probs.items():
        ans=y if task=='four' else z[task]
        aggregate(mode,task,ans,pr,groups,pairs)
        for feat in ('THPLR','THPLRAZ'):
            inp=feat+dict(four='',Q='K',K='Q')[task]
            buckets=defaultdict(Counter)
            for i,out in enumerate(ans):
                buckets[tuple(z[h][i] for h in inp)][out]+=1
            mixed=[g for g in buckets.values() if len(g)>1]
            conflict.append([mode,task,inp,len(rows),len(buckets),len(mixed),sum(g.total() for g in mixed),
                             sum(g.total()-max(g.values()) for g in mixed)])
    data=[example[0]]
    for i,r in enumerate(rows):
        tail=z['T'][i]
        preds=[titles[p[i].argmax()]+tail for p in probs['four'].values()]
        line=[mode,r.line,r.number,r.left,r.word,r.right,*preds,*np.round(probs['four']['full'][i],6)]
        data.append(line)
        if r.line in known:example.append(line)
    save('calls_'+mode+'.tsv',data)
    # Rightward probes. First letter of the next word visible only for end-y.
    rng=np.random.default_rng(14963)
    for task,target,base,valid in [
        ('next_q',z['R']=='q','THPL',None),
        ('next_end_y',z['Z']=='y','THPLR',None),
        ('next_table_q',z['NQ'],'THPL U NK',z['NQ']>=0),
        ('next_table_k',z['NK'],'THPL U NQ',z['NQ']>=0),
        ('random',rng.random(len(y))<.5,'THPL',None),
        ('planted',np.logical_xor(z['K'],rng.random(len(y))<.2),'THPL',None)]:
        keys=list(base.split()[0])+base.split()[1:]
        m=np.ones(len(y),bool) if valid is None else valid
        cols={a:b[m] for a,b in z.items()}
        true=target[m].astype(int)
        pr={nm:binary(cv(cols,keys+list(extra),true,groups[m])[0]) for nm,extra in
            [('base',''),('Q','Q'),('K','K'),('QK','QK')]}
        aggregate(mode,task,true,pr,groups[m],[('base','QK'),('K','QK'),('Q','QK')])
    print(mode,len(rows),flush=True)

if __name__=='__main__':
    for mode in ('ZL','IT','ZL+'):
        experiment(mode)
        for name,x in [('models',summary),('gains',gains),('conflicts',conflict),('counts',counts),('examples',example)]:
            save(name+'.tsv',x)
