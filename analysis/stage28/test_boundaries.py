import math
import unittest

import boundaries
import corpora
import pairs


class BoundaryTests(unittest.TestCase):
    def setUp(self):
        self.score = boundaries.fit([
            ('A', 'f1r', ('za', 'bb', 'cx')),
            ('A', 'f1r', ('a', 'b', '', 'c')),
            ('B', 'f2r', ('b', '', 'a')),
        ])

    def test_adjacent_edge_counted_once(self):
        # Training counts ab=2, bc=1. The swapped boundaries ba and ac are unseen.
        a = ('za', 'bb', 'cx')
        margin = self.score(a, 0, (), 1)
        self.assertAlmostEqual(margin, math.log(5 * 3))
        self.assertEqual(self.score(a, 1, (), 0), margin)
        self.assertEqual(self.score(('bb', 'za', 'cx'), 0, (), 1), -margin)

    def test_two_lines_and_empty_slots(self):
        a, b = ('a', 'b', '', 'c'), ('b', 'c')
        margin = self.score(a, 1, b, 1)
        self.assertAlmostEqual(margin, math.log(5 * 3))
        self.assertEqual(margin, self.score(b, 1, a, 1))
        self.assertEqual(-margin, self.score(('a', 'c', '', 'c'), 1, ('b', 'b'), 1))
        self.assertEqual(self.score(('a', '', 'b'), 0, (), 2), 0.0)

    def test_all_eo_pairs(self):
        rows = corpora.load('zl')
        score = boundaries.fit(rows)
        for row in pairs.build(rows):
            _, _, mask, a, b, x, y = row
            src, i, other, j = boundaries.eo_case(row)
            self.assertEqual((src, other), (a, b))
            self.assertEqual((a[i], (b or a)[j]), ((y or x)[j], x[i]))
            self.assertNotEqual(a[i], x[i])
            margin = score(a, i, b, j)
            self.assertEqual(margin, -score(x, i, y, j))
            if not mask.endswith('X'):
                self.assertEqual(margin, 0.0)


if __name__ == '__main__':
    unittest.main()
