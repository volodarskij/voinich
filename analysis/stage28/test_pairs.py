import unittest
from collections import Counter

import corpora
import pairs


class FirstOccurrenceTests(unittest.TestCase):
    def test_frozen_pairs(self):
        unique = []
        for source, same_line, singletons in (('zl', 2, 40), ('it', 3, 38)):
            with self.subTest(source=source):
                lines = corpora.load(source)
                cases = pairs.build(lines)
                self.assertEqual(len(cases), 103)
                self.assertEqual(len({(p, m) for _, p, m, *_ in cases}), 103)
                self.assertEqual(len({p for _, p, *_ in cases}), 60)
                self.assertEqual(sum(not b for _, _, _, _, b, *_ in cases), same_line)
                counts = Counter((p, w) for _, p, row in lines for w in row)
                once = set()
                for q, p, mask, a, b, x, y in cases:
                    e, o = (mask.replace('X', c) for c in 'eo')
                    if counts[p, e] == counts[p, o] == 1:
                        once.add((p, mask))
                    page = [row for quire, page, row in lines if (quire, page) == (q, p)]
                    i, j = (next(k for k, row in enumerate(page) if w in row) for w in (e, o))
                    self.assertEqual(a, page[i])
                    self.assertEqual(b, () if i == j else page[j])
                    self.assertEqual((len(a), len(b)), (len(x), len(y)))
                    changed = [(u, v) for u, v in zip(a + b, x + y) if u != v]
                    self.assertCountEqual(changed, [(e, o), (o, e)])
                    self.assertEqual(x[a.index(e)], o)
                    self.assertEqual((y or x)[(b or a).index(o)], e)
                self.assertEqual(len(once), singletons)
                unique.append(once)
        self.assertEqual(len(unique[0] & unique[1]), 36)

    def test_incomplete_corpus_is_rejected(self):
        with self.assertRaises(ValueError):
            pairs.build([])


if __name__ == '__main__':
    unittest.main()
