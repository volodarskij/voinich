"""Small checks independent of aggregate scores, on both orientations."""
from infer import pack
from network import Predictor, ABC, C, Lattice, dataset, restore, torch, np, D
from analyze import Corpus,collect,normalized
from boundaries import joints
from probe.run import features
import unittest

class Tests(unittest.TestCase):
    def test_causal(self):
        for mode in ('moe','dense','fixed'):
            m,_=restore('IT','fwd',mode,521)
            # Changing the target and the entire suffix must not affect its forecast.
            x=torch.tensor([[19,0,1,2,3,4,5],[19,0,1,3,4,5,6]])
            for y in m(x):
                if y is not None:torch.testing.assert_close(y[0,:3],y[1,:3],atol=1.e-6,rtol=0.)
            self.assertFalse(torch.allclose(m(x)[0][0,3],m(x)[0][1,3]))
    def test_matched(self):
        for mode,count in [('moe',43092),('dense',43108),('fixed',42896)]:
            torch.manual_seed(173)
            m=Predictor(mode)
            self.assertEqual(sum(p.numel() for p in m.parameters() if p.requires_grad),count)
            if mode=='moe':shared=m
            else:
                for p,q in zip(shared.body.parameters(),m.body.parameters()):torch.testing.assert_close(p,q)
            if mode=='fixed':
                for p,q in zip(shared.experts.parameters(),m.experts.parameters()):torch.testing.assert_close(p,q)
                self.assertTrue((m(torch.tensor([[19,1,2]]))[1]==.25).all())
    @torch.no_grad()
    def test_indexing(self):
        for d in ['fwd','rev']:
            model,_=restore('ZL',d,'moe',173)
            test=Corpus('ZL','test',d)
            z=collect('ZL','test',d,173)
            for i in [0,5,52,len(test.n)-1]:
                txt=test.rows[i]['text']
                for j in [0,len(txt)//2,len(txt)-1]:
                    prev=txt[:j] if d=='fwd' else txt[j+1:][::-1]
                    x=torch.tensor([[C-1]+[ABC.index(ch) for ch in prev]])
                    logp,g,lp=model(x)
                    q=test.pos[i]+j
                    np.testing.assert_allclose(z['gate'][q],g[0,-1],atol=3e-6)
                    a=ABC.index(txt[j])
                    vals=lp[0,-1,:,a].exp().numpy()
                    np.testing.assert_allclose(z['py'][q],vals,atol=3e-6)
                    np.testing.assert_allclose(vals@g[0,-1].numpy(),logp[0,-1,a].exp().item(),atol=1e-6)
                    self.assertEqual(logp[0,-1].argmax().item(),int(z['pred'][q]))
    def test_gaps(self):
        for ed in ['ZL','IT']:
            x,w,y,_,g=joints(ed,'test')
            head=collect(ed,'test','fwd',173)['gate']
            tail=collect(ed,'test','rev',173)['gate']
            for i in [0,6,len(g.n)-1]:
                words=g.gold[i]['words'].split()
                expected=set(np.cumsum(list(map(len,words)))[:-1])
                for j in range(1,g.n[i]):
                    t=g.pos[i]+j
                    k=t-i-1
                    self.assertEqual(y[k]!='-',j in expected)
                    np.testing.assert_allclose(x[k,:8],features(head[t:t+1].astype('d'))[0])
                    np.testing.assert_allclose(x[k,24:32],features(tail[t-1:t].astype('d'))[0])
    def test_removal(self):
        z=collect('ZL','test','fwd',173)
        g=normalized(z['gate'])
        prob=z['py'].astype('d')
        mix=(g*prob).sum(1)
        for i in range(4):
            keep=np.arange(4)!=i
            without=(normalized(g[:,keep])*prob[:,keep]).sum(1)
            np.testing.assert_allclose(without,(mix-g[:,i]*prob[:,i])/(1-g[:,i]),atol=1.e-9)
if __name__=='__main__':unittest.main()
