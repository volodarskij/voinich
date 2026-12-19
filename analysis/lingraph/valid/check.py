"""Small exact checks for graph relabeling and cross-folio frequencies."""
import csv, unittest
from itertools import permutations
import numpy as np
from run import HERE,pairs,distance,nearest,random_scores,mutual,restricted

class Check(unittest.TestCase):
    def test_leaf(self):
        left=[('f1','ba','ab'),('f2','xx','xb')]
        right=[('f1','xa','ax'),('f3','xx','ab')]
        # first/first is excluded. On the others there are one right, zero,
        # and one left match at both character and word levels.
        self.assertEqual(pairs(left,right),(3,2/6,2/6))
        self.assertEqual(pairs([('f1','xx','y')],[('f2','bx','yz')]),(1,1.,0.))
    def test_distance(self):
        self.assertEqual(distance('qokedy','qokeey'),1)
        self.assertEqual(distance('aiin','qokaiin'),3)
        self.assertEqual(distance('ol','ol'),0)
    def test_ties(self):
        self.assertTrue(np.array_equal(nearest(np.eye(3)),(1-np.eye(3))*.5))
        a=np.array([[1,.5,.5],[.5,1,.4],[.5,.4,1.]])
        self.assertTrue(np.array_equal(mutual([a],1),[[0,1,0],[1,0,0],[0,0,0]]))
        b=a[::-1,::-1]
        self.assertFalse(mutual([a,b],1).any())
    def test_permutation(self):
        pp=np.array(list(permutations(range(4))))
        class All:
            def random(self,shape):
                assert shape==pp.shape
                return np.argsort(pp,axis=1)
        edges=nearest(np.array([[1,2,2,0],[2,1,5,0],[2,5,1,0],[0,0,0,1]]))
        obs=np.random.default_rng(42).random((4,4,2))
        np.fill_diagonal(obs[:,:,0],0)
        np.fill_diagonal(obs[:,:,1],0)
        ans=random_scores(edges,obs,All(),len(pp))
        for p,row in zip(pp,ans):
            exact=sum(edges[i,j]*obs[p[i],p[j]] for i in range(4) for j in range(4))
            np.testing.assert_allclose(row,exact)
        np.testing.assert_allclose(ans.mean(axis=0),obs.sum(axis=(0,1))/3)
    def test_isolated_nodes(self):
        x=np.zeros((4,4,2))
        links=np.zeros((4,4),dtype=bool)
        links[0,1]=links[1,0]=True
        x[0,1]=x[1,0]=[1,.5]
        x[2,3]=x[3,2]=[.5,.5]
        out=restricted([('group',list(range(4)))],links,x,'test',6000)
        self.assertEqual(out[0]['n'],2)
        self.assertEqual(out[0]['edges'],1)
        self.assertAlmostEqual(out[0]['gain'],2/3)
        self.assertLess(abs(out[0]['p']-1/6),.02)
        self.assertLess(abs(out[1]['p']-2/6),.02)
    def test_totals(self):
        def read(name):
            with (HERE/name).open(encoding='utf8') as f:return list(csv.DictReader(f,delimiter='\t'))
        rows=read('choices.tsv')
        for s in read('scores.tsv'):
            v=[r for r in rows if s['ed']==r['ed'] and s['mode']==r['mode']]
            self.assertEqual(len(v),int(s['n']))
            for col in ['net','base','edit']:
                computed=np.mean([float(r[col+'_'+s['metric']]) for r in v])
                self.assertAlmostEqual(computed,float(s[col]),9)
            for r in v:
                w=r['word']
                for z in r['nearest'].split():
                    self.assertNotEqual(w,z)
                    if r['mode']!='all':self.assertEqual(w[0]+w[-1],z[0]+z[-1])
                    if r['mode']=='ends_length':self.assertEqual(len(w),len(z))

if __name__=='__main__':unittest.main()
