"""Simulate row observations under actual Latin and under random reordering."""
from wheel import *
def counts_onto(out,mat,i,weights):
    # mat=[trials, types, orientation, lexicon], out=[trials, train/test, orientation, 23].
    both=bits(mat[:,:,:,i])
    out+=np.einsum('ntob,tw->nwob',both,weights,optimize=False)
def test(b,ed):
    rng=np.random.default_rng(161216)
    N=48;J=199
    ws,count,_=dataset(ed,'an')
    codes=[cut(w,'an') for w in ws]
    shuf=np.zeros((J+1,2,2,P),np.int64)
    ctrl=np.zeros((N,2,2,P),np.int64)
    full=np.zeros_like(ctrl)
    rot=np.vstack([np.arange(P)]+[rng.permutation(P) for _ in range(J)]).astype(np.int16)
    steps=rng.integers(P,size=N);rev=rng.integers(2,size=N)
    for n,pos,ids,arr in groups(codes):
        wordcounts=count[ids]
        mask=rot[:,arr]
        q=lookup(b,n,pos,mask)
        counts_onto(shuf,q,0,wordcounts)
        take=np.repeat(np.eye(2,dtype=np.int64),wordcounts.sum(0),axis=0)
        length=len(take)
        native=b.ctrl[n]
        words=native[rng.integers(len(native),size=(N,length))]
        start=rng.integers(P,size=(N,length,1))
        coded=(words-start-steps[:,None,None]*np.arange(n)[None,None,:])%P
        coded[rev==1]=coded[rev==1,:,::-1]
        score=lookup(b,n,pos,coded[:,:,pos])
        counts_onto(ctrl,score,1,take)
        counts_onto(full,score,0,take)
    for r in range(N):
        assert np.all(full[r,:,rev[r],steps[r]]==count.sum(0))
    n1,n2=count.sum(0);out=[]
    for group,arr in [('order',shuf),('held',ctrl),('complete',full)]:
        for i,(before,after) in enumerate(arr):
            k,d,hit,ties=choice(before)
            if group=='order':
                targets=['','','','','']
            else:
                r,s=rev[i],steps[i]
                targets=[r,s,int(k==r and d==s),int(before[r,s]==before.max()),after[r,s]]
            out.append((ed,group,i,n1,k,d,hit,ties,n2,after[k,d],*choice(after),*targets))
    return out
def run():
    b=Bank();samples=[]
    for ed in FILES:
        samples.extend(test(b,ed));print(ed,flush=True)
    write('wheel_controls.tsv','ed group seed_index n1 rev step hit ties n2 transfer top_rev top_step top ties_out true_rev true_step match incl true_held',samples)
    summary=[]
    for ed in FILES:
        r=[t for t in read('wheel_controls.tsv') if t['ed']==ed]
        for k in ['transfer','top']:
            vals=lambda n,key:np.array([int(t[key]) for t in r if t['group']==n])
            real=vals('order',k)[0];others=vals('order',k)[1:]
            lo,med,hi=np.quantile(vals('held',k),[.025,.5,.975])
            f=sum(others>=real)
            summary.append((ed,k,r[0]['n2'],real,int(f),len(others),float((1+f)/(1+len(others))),
                       np.median(others),lo,med,hi,sum(vals('held','match')),sum(vals('held','incl')),
                       sum(vals('complete','match')),sum(vals('complete','incl'))))
    write('wheel_compare.tsv','ed stat n true at_least trials tail reordered_med held025 held50 held975 step48 incl48 step_full48 incl_full48',summary)
if __name__=='__main__':run()
