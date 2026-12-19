"""Recompute selected slots from scratch with explicit character-by-character calls."""
from predict import *
from run import similarity
import unittest

class Tests(unittest.TestCase):
    def test_context(self):
        words,slots=inputs()
        self.assertEqual(len(set(x['id'] for x in slots)),512)
        for ed in EDS:
            groups=[{s.split('.')[0] for s in rows(ed,k)} for k in ['train','test']]
            self.assertFalse(groups[0]&groups[1])
            for s in slots:
                w=s['line'].split();j=s['position']-1
                self.assertIn(s['id'].split('.')[0],groups[0])
                self.assertEqual(w[j],s['source'])
                self.assertEqual(s['left'],''.join(w[:j])[-10:])
                self.assertEqual(s['right'],''.join(w[j+1:])[:10])

    @torch.no_grad()
    def test_word(self):
        words,slots=inputs()
        words=words[::37]
        slots=[min(slots,key=lambda t:len(t['left'])),slots[1],min(slots,key=lambda t:len(t['right']))]
        for mode in ('moe','dense','init'):
            for way in ('fwd','rev'):
                net=model('ZL',173,way,mode)
                q=score(net,words,slots,way,bs=7)
                for i,w in enumerate(words):
                    for j,s in enumerate(slots):
                        text,w0=(s['left'],w) if way=='fwd' else (s['right'][::-1],w[::-1])
                        lp=[]
                        for ch in w0:
                            p=net(torch.tensor([[len(ABC),*encode(text)]]))[0][0,-1]
                            lp.append(float(p[ABC.index(ch)])/math.log(2));text+=ch
                        np.testing.assert_allclose(q[i,j],[sum(lp),lp[0]],atol=2e-5,rtol=2e-6)
    def test_center(self):
        rng=np.random.default_rng(42)
        t=rng.normal(size=(8,9))
        expected=similarity(t)
        np.testing.assert_allclose(expected,similarity(t+rng.normal(size=(8,1))+rng.normal(size=(1,9))),atol=1e-10)
if __name__=='__main__':unittest.main()
