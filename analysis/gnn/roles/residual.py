"""Descriptive test, specified after the basic comparison. See EXTENSION.md."""
from run import *

def correction(base,prior,groups,a,b):
    # Rows of R group word probabilities by destination class.
    onehot=np.eye(K)[groups]
    expected=onehot[a].T @ (base @ onehot)[a]
    actual=onehot[a].T @ onehot[b]
    assert np.allclose(expected.sum(1),actual.sum(1))
    add=10*(prior@onehot)
    multiplier=(actual+add)/(expected+add)
    answer=base*multiplier[groups[:,None],groups[None,:]]
    return answer/answer.sum(1,keepdims=True)

def evaluate(word,ed,models):
    a,b,_=observed(ed,'train',word)
    u,v,leaf=observed(ed,'test',word)
    prior=train_table(a,b,len(word))
    before=np.unique([w[-1] for w in word],return_inverse=True)[1]
    after=np.unique([w[0] for w in word],return_inverse=True)[1]
    base=prior[None,:]*2**gain(a,b,prior,before,after)[before[:,None],after[None,:]]
    assert np.allclose(base.sum(1),1)
    entropy=-np.log2(base[u,v]).mean()
    folios,inverse,counts=np.unique(leaf,return_inverse=True,return_counts=True)
    assert len(folios)==12
    boot=np.random.default_rng(10841).integers(12,size=(19999,12))
    rows=[]
    for kind,groups in models:
        q=correction(base,prior,groups,a,b)
        assert np.allclose(q.sum(1),1)
        bits=np.log2(q[u,v]/base[u,v])
        sums=np.bincount(inverse,weights=bits)
        ci=np.quantile(sums[boot].sum(1)/counts[boot].sum(1),[.025,.975])
        rows.append(dict(ed=ed,method=kind,n=len(u),base=entropy,bits=entropy-bits.mean(),
                         gain=bits.mean(),wins=int((sums>0).sum()),lo=ci[0],hi=ci[1]))
    return rows

if __name__=='__main__':
    word=[r['label'] for r in read(NODES)]
    models=[]
    for kind in ('full','plain'):
        mats=[]
        for ed in ED:
            with np.load(OUT/f'{ed}.npz',allow_pickle=False) as z:
                mats.append(z[kind].astype(float).mean(0))
        means=np.mean(mats,axis=0)
        x=profiles(means)[0]
        labels=label_order(ward(x)[K],x)[0]
        if kind=='full':
            assert np.array_equal(labels,[int(r['group'])-1 for r in read(HERE/'nodes.tsv')])
        models.append((kind,labels))
    write('residual',[r for ed in ED for r in evaluate(word,ed,models)])
