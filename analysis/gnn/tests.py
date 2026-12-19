from train import *
from evaluate import rank
from recovery import run as rec
import unittest,itertools
class Tests(unittest.TestCase):
    def test_no_leak_on_pairs(self):
        _,a,b,x,e,y,z=rec.data()
        self.assertEqual(len(set(zip(a.tolist(),b.tolist()))),11781)
        self.assertTrue((a<b).all())
        for f in range(5):
            tr,te=rec.build(f,a,b,e,y,z)
            altered=y.copy()
            altered[z==f]=1-altered[z==f]
            tr2,te2=rec.build(f,a,b,e,altered,z)
            for u,v in zip(te,te2):self.assertTrue(torch.equal(u,v))
            for (l,labels),(m,q) in zip(tr,tr2):
                self.assertTrue(torch.equal(labels,q))
                for u,v in zip(l,m):self.assertTrue(torch.equal(u,v))
                self.assertFalse(l[0][l[1],l[2]].any())
                self.assertFalse(l[0][a[z==f],b[z==f]].any())
            self.assertFalse(te[0][te[1],te[2]].any())
            self.assertTrue(torch.equal(te[0]>0,te[0].T>0))
    def test_ap(self):
        s=np.array([2,2,1,1,1],dtype=float);y=np.array([1,0,0,1,1])
        vals=[]
        for seq in itertools.permutations(range(5)):
            if np.any(np.diff(s[list(seq)])>0):continue
            yy=y[list(seq)]
            vals.append((sum(yy*(yy.cumsum()/np.arange(1,6)))/3,sum(yy[:3])))
        m,_,_=rec.evaluate(s,y)
        np.testing.assert_allclose(np.mean(vals,0),[m['ap'],m['topK']])
    def test_rank(self):
        p=np.array([[.7,.1,.1,.1]])
        q=rank(p,np.array([[0,1,1,1]],bool))
        np.testing.assert_allclose(q['hit1'][0,1:],1/3)
        np.testing.assert_allclose(q['mrr'][0,1:],(1+1/2+1/3)/3)
        np.testing.assert_allclose(q['bits'][0,1:],np.log2(3))
    def test_directions(self):
        a=np.array([[0,1,0],[2,0,2],[0,0,0]])
        z=graph(a,a+a.T,'full').numpy()
        np.testing.assert_allclose(z.sum(-1),1.)
        np.testing.assert_allclose(z[2,1],[1.,0.,0.])
        np.testing.assert_allclose(z[3,1],[.5,0,.5])
        np.testing.assert_allclose(z[3,2],[0.,0.,1.])
    def test_physical_split(self):
        for ed in EDS:
            parts,assignment=folds(ed)
            assert set(assignment).isdisjoint({s['leaf'] for s in samples(ed,'test')})
            obs=list(samples(ed,'train'))
            for j,masked in enumerate(parts):
                other=counts(r for r in obs if assignment[r['leaf']]!=j)
                np.testing.assert_array_equal(parts.sum(0)-masked,other)
    @torch.no_grad()
    def test_saved_models(self):
        x=tensor(features());s=edges()
        for ed in EDS:
            a=counts(samples(ed,'train'))
            with np.load(OUT/f'{ed}.npz') as z:
                for mode in VARIANTS:
                    for k,seed in enumerate(SEEDS):
                        net=Network(x.shape[1])
                        net.load_state_dict(torch.load(D/f'net/{ed}_{mode}_{seed}.pt',map_location='cpu',weights_only=True))
                        net.eval()
                        g=s
                        if mode=='permuted':
                            ix=np.random.default_rng(seed+301).permutation(len(s));g=s[np.ix_(ix,ix)]
                        p,h=net(x,graph(a,g,mode),prior(a))
                        np.testing.assert_array_equal(p.double().exp().numpy(),z[mode][k])
                        if mode=='full':np.testing.assert_array_equal(h.numpy(),z['embedding'][k])
if __name__=='__main__':unittest.main()
