"""Deterministic checks with synthetic inputs only. No access to model outputs."""
import io
import itertools
import tempfile
import unittest
from pathlib import Path

import numpy as np

import run


class TestAgreement(unittest.TestCase):
    def test_matching(self):
        x = np.array([0]*10 + [1]*5 + [2]*3 + [3])
        for perm in itertools.permutations(range(4)):
            y = np.array(perm)[x]
            p, score, gap = run.matching(x, y)
            self.assertEqual(p, perm)
            self.assertAlmostEqual(score, 1 - (100+25+9+1)/19**2)
            self.assertGreater(gap, 0)
            metrics = run.agreement(np.eye(4)[x], np.eye(4)[y], p, x)
            self.assertEqual(metrics['kappa'], 1)
            self.assertAlmostEqual(metrics['soft_corr'], 1)
            self.assertEqual(metrics['excess1'], 0)
        zeros = np.zeros_like(x)
        self.assertEqual(run.matching(zeros, x), ((0, 1, 2, 3), 0, 0))

    def test_optimized_excess(self):
        # The most frequent pair (0, 0) co-occurs less often than expected.
        x = np.array([0]*15 + [1]*5)
        y = np.array([0]*10 + [1]*5 + [0]*5)
        p, excess, _ = run.matching(x, y)
        self.assertEqual(p, (1, 0, 2, 3))
        self.assertAlmostEqual(excess, .125)
        self.assertEqual((np.array(p)[x] == y).mean(), .5)
        m = run.agreement(np.eye(4)[x], np.eye(4)[y], p, np.zeros_like(x))
        self.assertAlmostEqual(m['excess1'], .125)

    def test_tied_gates(self):
        g = np.ones((5, 4))/4
        m = run.agreement(g, g, (1, 0, 2, 3), np.zeros(5))
        self.assertEqual(m['A'], 0)
        self.assertTrue(np.isnan(m['soft_corr']))
        m = run.agreement(g, g, (0, 1, 2, 3), np.zeros(5))
        self.assertTrue(np.isnan(m['kappa']))

    def test_averaged_permutations(self):
        x = np.array([0, 1, 2, 2, 1])
        y = np.array([0, 2, 3, 0, 1])
        p = (2, 3, 1, 0)
        exact = np.mean([(np.array(p)[x] == a+b).mean()
                         for a in itertools.permutations(y[:3])
                         for b in itertools.permutations(y[3:])])
        m = run.agreement(np.eye(4)[x], np.eye(4)[y], p, np.array([0, 0, 0, 2, 2]))
        self.assertAlmostEqual(m['E1'], exact)

    def test_directions(self):
        z = run.Lines(b'id\ttext\np.1\txabcdefghijklmno\np.2\tuv\n')
        t = run.Lines(b'id\ttext\np.2\tuv\np.3\tyyabcdefghijklmno\n')
        lines = dict(ZL=z, IT=t)
        idx, count, pages = run.common(lines)
        self.assertEqual((count, pages), (1, 1))
        self.assertEqual(idx['ZL'].tolist(), [16, 17])
        self.assertEqual(idx['IT'].tolist(), [0, 1])
        self.assertEqual(z.previous('rev')[-3:].tolist(), ['', 'v', ''])
        self.assertEqual(t.previous('fwd')[:4].tolist(), ['', 'u', '', 'y'])
        addr = (b'group\tnear_edit\tZL\tpos_ZL\tIT\tpos_IT\n'
                b'edited\t1\tp.1\t4\tp.3\t5\n')
        idx, _, _ = run.changed(lines, addr, 'fwd')
        self.assertEqual(idx['ZL'].tolist(), [4])
        self.assertEqual(idx['IT'].tolist(), [7])
        with self.assertRaisesRegex(ValueError, 'Empty edited'):
            run.changed(lines, addr, 'rev')
        lines['IT'] = run.Lines(b'id\ttext\np.2\tuv\np.3\tyyabcdefgZijklmno\n')
        idx, _, _ = run.changed(lines, addr, 'rev')
        self.assertEqual(idx['ZL'].tolist(), [3])
        self.assertEqual(idx['IT'].tolist(), [6])

    def test_end_to_end(self):
        with tempfile.TemporaryDirectory(dir=run.HERE) as td:
            root = Path(td)
            data, out = root/'data', root/'out'
            data.mkdir()
            out.mkdir()
            for b, s in run.MODELS:
                (data/f'{b}_train.tsv').write_text('id\ttext\np.1\tabcdabcd\n')
                for d in run.DIRECTIONS:
                    g = np.eye(4)[(np.arange(8)+s)%4]
                    np.savez(out/f'{b}_train_{d}_{s}.npz', gate=g, lengths=[8])
            # No test inputs exist when the mappings are first computed.
            run.train(root, root, [])
            before = (root/'train_maps.tsv').read_bytes()
            for b, s in run.MODELS:
                x = 'xabcdefgzi' if b == 'ZL' else 'yabcdefghi'
                (data/f'{b}_test.tsv').write_text(f'id\ttext\nq.1\tabcd\nq.2\t{x}\n')
                for d in run.DIRECTIONS:
                    g = np.eye(4)[(np.arange(14)+s+int(b == 'IT'))%4]
                    np.savez(out/f'{b}_test_{d}_{s}.npz', gate=g, lengths=[4, 10])
            addr = root/'anchors'
            addr.write_text('group\tnear_edit\tZL\tpos_ZL\tIT\tpos_IT\n'
                            'edited\t0\tq.2\t4\tq.2\t4\n')
            run.evaluate(root, root, addr)
            self.assertEqual(before, (root/'train_maps.tsv').read_bytes())
            rows = list(run.csv.DictReader(io.StringIO((root/'pairs.tsv').read_text()),
                                           delimiter='\t'))
            self.assertEqual(len(rows), 60)
            self.assertTrue(all(float(r['A']) == int(r['book_A'] == r['book_B']) for r in rows))


if __name__ == '__main__':
    unittest.main()
