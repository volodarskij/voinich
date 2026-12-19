"""Predict at different kinds of boundary with identical covariates."""
from xor_test import *

def run_edges(book):
    events=load(D/f'{book}-bits.tsv')
    x=np.array([int(r['bit']) for r in events])
    plans=plan(book,events)
    perms=shuffle_plan(events)
    jobs=[]
    for i in range(0,len(plans),5):
        f,_,idx,q,_,_=plans[i]
        word,line,para,page,quire=[p[4] for p in plans[i:i+5]]
        assert np.all(word>=line) and np.all(line>=para) and np.all(para>=page)
        kind=np.unique([events[j]['family']+events[j]['lang'] for j in idx],return_inverse=True)[1]
        for label,mask in zip(('inside_word','next_word','next_line','next_paragraph','next_page'),
                              (~word,word&~line,line&~para,para&~page,page&~quire)):
            jobs.append((f,label,idx[mask],np.roll(idx,1)[mask],q[mask],kind[mask]))
    rng=np.random.default_rng(42)
    rows=[]
    values=[]
    for t in range(1000):
        a=x.copy()
        if t:
            for ids,g in perms:a[ids]=x[ids[np.argsort(g+rng.random(len(g)))]]
        tests=[]
        for f,label,idx,prev,q,c in jobs:
            base=losses(q,c,a[idx])
            lag=losses(q,2*c+a[prev],a[idx])
            n=len(idx)
            tests.append((base-lag).sum()/n)
            if not t:rows.append(dict(stream=f,edge=label,N=n,base=base.sum()/n,lag=lag.sum()/n,wins=int((base>lag+1e-10).sum()),folds=len(set(q))))
        values.append(tests)
    v=np.array(values)
    z=np.abs(v-v.mean(0))/np.maximum(v.std(0),1e-12)
    for i,r in enumerate(rows):
        r.update(gain=v[0,i],null=v[1:,i].mean(),adjusted=np.mean(z.max(1)>=z[0,i]))
    write(D/f'{book}-xor-edges.tsv',rows)
    diff=v[:,1::5]-v[:,2::5]
    z=np.abs(diff-diff.mean(0))/np.maximum(diff.std(0),1e-12)
    write(D/f'{book}-xor-contrast.tsv',[dict(stream=f,difference=diff[0,i],
         null=diff[1:,i].mean(),adjusted=np.mean(z.max(1)>=z[0,i]))
         for i,f in enumerate(['all','K','C','G'])])
if __name__=='__main__':
    for b in FILES:run_edges(b)
