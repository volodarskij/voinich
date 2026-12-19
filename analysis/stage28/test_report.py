from tempfile import TemporaryDirectory
from pathlib import Path
import unittest

from corpora import load
from experiment import FOLDS, TEST_SEED, cases, split
from boundaries import fit
import random
from report import summarize


class TestReport(unittest.TestCase):
    def test_seed_aggregation(self):
        # A tie after averaging the two margins gets a half point.
        jobs = [dict(source='zl', main=[('T','f1r','1',v,0.),('M','f2r','2',1.,-1.)],
                     eo=[('T','f1r','chXdy',2.,0.)]) for v in (1.,-1.)]
        with TemporaryDirectory() as d:
            main, extra = summarize(jobs, Path(d)/'scores.csv')
            self.assertEqual((main['n'],main['accuracy'],main['baseline']), (2,75.,25.))
            self.assertEqual((extra['n'], extra['accuracy']), (1,100.))
            self.assertEqual(main['better_quires'],1)

    def test_full_baseline(self):
        for source in ('zl','it','latin','shuffle'):
            lines = load(source)
            held_out = list(cases(lines, random.Random(TEST_SEED)))
            by_fold = []
            for group in FOLDS:
                tr, te = split(lines, group)
                model = fit(tr)
                by_fold += [(q,p,key,model(*ex)) for q,p,key,ex in held_out if q in group]
            self.assertEqual(len(by_fold), len(held_out))
            self.assertEqual(len(by_fold),len(set(k for q,p,k,m in by_fold)))
