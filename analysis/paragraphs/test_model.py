"""Cross-check filtering against full enumeration and a symbol-by-symbol reader."""
from infer import *
import copy

def test(ed,fold):
    net=lower(ed,fold)
    tr,te=read_docs(ed,fold)
    assert not {p['q'] for p in tr}&{p['q'] for p in te}
    page=next(p for p in te if len(split_page(p))>=3)
    pack=Pack([page],net)
    m=choose(ed,fold)
    a=infer(pack,m)
    for k in ('prior','post','marginal'):
        np.testing.assert_allclose(a[k].sum(1),1)
    # Independent exhaustive enumeration of all latent paths in the prefix.
    n=min(5,len(pack.parts))
    delta=np.zeros(4)
    for path in itertools.product(range(4),repeat=n):
        val=m['ini'][pack.lang[0],path[0]]
        for j,z in enumerate(path):
            if j:val*=m['T'][path[j-1],z]
            val*=np.exp(a['e'][j,z])
        delta[path[-1]]+=val
    np.testing.assert_allclose(delta/delta.sum(),a['post'][n-1],atol=1e-10)
    np.testing.assert_allclose(np.log2(delta.sum()),a['gain'][:n].sum(),atol=1e-9)
    for j in range(n):
        er=[]
        for tag,col in [('prior','gain'),('marginal','blind')]:
            prior=a[tag][j]
            value=0.
            for i in range(pack.ptr[j],pack.ptr[j+1]):
                p=pack.p[i,:]*np.exp(m['b'])
                p/=p.sum(1,keepdims=True)
                pred=prior@p
                np.testing.assert_allclose(pred.sum(),1.,atol=1e-10)
                y=pack.y[i]
                value+=np.log2(pred[y]/pack.p[i,y])
                prior=prior*p[:,y]/pred[y]
                if i+1==pack.ten[j]:
                    np.testing.assert_allclose(value,a['start' if tag=='prior' else 'start_blind'][j],atol=1e-8)
            np.testing.assert_allclose(value,a[col][j],atol=1e-8)
            if tag=='prior':np.testing.assert_allclose(prior,a['post'][j],atol=1e-9)
    # No future paragraph may change the first two predictions.
    p2=copy.deepcopy(page)
    target=split_page(p2)[2]['lines'][0]
    target['words']=['aaaa' for _ in target['words']]
    pack2=Pack([p2],net)
    c=infer(pack2,m)
    for k in ('post','prior','gain'):
        np.testing.assert_allclose(c[k][:2],a[k][:2],rtol=1e-4,atol=2e-5)
    np.testing.assert_allclose(c['prior'][2],a['prior'][2],rtol=1e-4,atol=2e-5)
    assert not np.allclose(c['post'][2],a['post'][2])
    print('passed',ed,fold,page['id'],n,'paragraphs',flush=True)
if __name__=='__main__':
    for ed in ('ZL','IT'):
        for f in range(4):test(ed,f)
