"""Small independent checks on clustering, scoring, and holdout tables."""
import unittest
from run import *
from residual import correction

class Checks(unittest.TestCase):
    def test_ward(self):
        x=np.random.default_rng(358).normal(size=(19,7))
        y=ward(x,scales=list(range(1,19)))
        # Slow implementation from the definition: recompute all centroid distances.
        c=[[i] for i in range(len(x))]
        for k in range(18,0,-1):
            pairs=[]
            for i,j in combinations(range(len(c)),2):
                u,v=x[c[i]],x[c[j]]
                pairs.append((len(u)*len(v)/(len(u)+len(v))*np.linalg.norm(u.mean(0)-v.mean(0))**2,i,j))
            _,i,j=min(pairs)
            c[i].extend(c.pop(j))
            self.assertEqual({frozenset(np.flatnonzero(y[k]==i)) for i in range(k)},
                             {frozenset(items) for items in c})

    def test_roles(self):
        p=np.array([[.4,.6],[.1,.9]])
        x,left,right=profiles(p)
        np.testing.assert_allclose(left,[[.8,.2],[.4,.6]])
        np.testing.assert_allclose(right,p)
        np.testing.assert_allclose((x**2).sum(1),[2,2])
        y=np.tile(np.arange(6),3)
        z=np.array([4,3,5,0,1,2])[y]
        self.assertEqual(ari(y,z),1.)
        np.testing.assert_array_equal(matching(y,z),y*0+z)
        self.assertAlmostEqual(ari(np.array([0,0,1,1]),np.array([0,1,0,1])), -.5)

    def test_shuffling(self):
        words=['abc','ac','acc','baa','ba','ab','a']
        idx=shuffle_bank(words,draws=25)
        ends=np.array([w[0]+w[-1] for w in words])
        for row in idx:
            self.assertEqual(sorted(row),list(range(len(words))))
            np.testing.assert_array_equal(ends[row],ends)
        self.assertTrue((idx[:,0]!=0).any())
        self.assertTrue((idx[:,3]!=3).any())

    def test_scoring(self):
        x=np.array([0,1,2,2,2])
        y=np.array([1,1,0,2,2])
        a=np.array([0,0,1])
        b=np.array([0,1,1])
        p=train_table(x,y,3)
        g=gain(x,y,p,a,b)
        probs=p[None,:]*2**g[a[:,None],b]
        np.testing.assert_allclose(probs.sum(1),1)
        self.assertAlmostEqual(probs[0,0],10*p[0]/12)
        self.assertAlmostEqual(probs[2,0],(1+10*p[0])/13)
        self.assertAlmostEqual(probs[0,2]/probs[0,1],p[2]/p[1])
        # Against a left-independent base, correction must reduce to the unsplit class model.
        c=np.arange(6).repeat(2)
        u=np.tile(c,5)
        v=np.tile((c+1)%6,5)
        p=train_table(u,v,12)
        base=np.tile(p,(len(c),1))
        q=correction(base,p,c,u,v)
        np.testing.assert_allclose(q,p*2**gain(u,v,p,c,c)[c[:,None],c])

    def test_tables(self):
        nodes=read(HERE/'nodes.tsv')
        groups=read(HERE/'classes.tsv')
        words=[r['word'] for r in nodes]
        g=np.array([int(r['group'])-1 for r in nodes])
        self.assertEqual(len(words),154)
        for group in groups:
            members=[r for r in nodes if r['group']==group['group']]
            self.assertEqual(len(members),int(group['n']))
            self.assertAlmostEqual(np.mean([float(r['agreement']) for r in members]),float(group['agreement']))
        scores=read(HERE/'scores.tsv')
        counts=read(HERE/'transitions.tsv')
        leaves=read(HERE/'leaves.tsv')
        for row in scores:
            sub=[t for t in leaves if t['ed']==row['ed'] and t['method']==row['method']]
            self.assertEqual(len(sub),12)
            self.assertAlmostEqual(sum(float(r['gain'])*int(r['n']) for r in sub)/int(row['n']),float(row['gain']))
            self.assertAlmostEqual(float(row['base'])-float(row['bits']),float(row['gain']))
            self.assertEqual(sum(float(r['gain'])>0 for r in sub),int(row['wins']))
        for ed in ED:
            rows=[c for c in counts if c['ed']==ed]
            n=sum(int(r['test']) for r in rows)
            self.assertEqual(n,1969 if ed=='ZL' else 2366)
            score,=[r for r in scores if r['ed']==ed and r['method']=='full6']
            self.assertAlmostEqual(sum(float(r['log_lift'])*int(r['test']) for r in rows)/n,float(score['gain']))
            for tag,part in [('train','train'),('test','test')]:
                a,b,_=observed(ed,part,words)
                for r in rows:
                    lhs=int(r['left_group'])-1
                    rhs=int(r['right_group'])-1
                    self.assertEqual(int(r[tag]),int(((g[a]==lhs)&(g[b]==rhs)).sum()))
            edge,=[r for r in scores if r['ed']==ed and r['method']=='last_first']
            for row in read(HERE/'residual.tsv'):
                if row['ed']==ed:
                    self.assertAlmostEqual(float(row['base']),float(edge['bits']))
                    self.assertAlmostEqual(float(row['base'])-float(row['bits']),float(row['gain']))

if __name__=='__main__':unittest.main()
