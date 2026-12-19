"""Run python3 -B test_search.py. The independent oracles do not write TSVs."""
import random
import unittest
from unittest.mock import patch

import corpus61
from exact import masks, search
from identify import Index, forecast, identify
from wikilatin import extract


def brute(lib, q):
    # Try no omission, then every single omission, without a frequency formula.
    for name, words in lib.items():
        for start in range(len(words) - len(q) + 1):
            pairs = [(x, y) for x, y in zip(q, words[start:]) if x]
            for skip in range(-1, len(pairs)):
                key = {}
                for i, (x, y) in enumerate(pairs):
                    if i != skip and key.setdefault(x, y) != y:
                        break
                else:
                    yield name, start, int(skip >= 0)
                    break


def repeats(q):
    for j, x in enumerate(q):
        if x and x in q[:j]:
            yield j - 1 - q[:j][::-1].index(x), j


def brute_rank(lib, q, n):
    eq = list(repeats(q))
    best = None
    for name, words in lib.items():
        for start in range(len(words) - n + 1):
            t = words[start:start + len(q)]
            count = sum(t[i] == t[j] for i, j in eq)
            rev = sum(q[i] != q[j] for i, j in repeats(t) if q[i] and q[j])
            if count and (best is None or (count, -rev) > (best[2], -best[4])):
                best = (name, start, count, len(eq), rev)
    return best


class SearchTests(unittest.TestCase):
    def compare(self, ix, q):
        eq, three = masks(q)
        self.assertEqual(len(three), 3)
        found = list(search(ix, q, eq, three))
        self.assertCountEqual(found, brute(ix.lib, q))
        prefix = q[:len(q) * 7 // 10]
        self.assertEqual(ix.rank(prefix, len(q)), brute_rank(ix.lib, prefix, len(q)))
        return found

    def test_short_sources(self):
        for lib in [{}, {'a': list('abc'), 'b': list('def')}]:
            self.assertIsNone(Index(lib,6).rank(list('abab'),6))

    def test_edges(self):
        q = list("abcabcabc")
        # A spurious perfect match would cross between 'a' and 'b'.
        lib = dict(a=list("1231"), b=list("23123"), good=list("0123123123"),
                   error=list("123423123"), two=list("123453123"))
        ix = Index(lib, len(q))
        self.assertCountEqual(self.compare(ix, q), [('good', 0, 1), ('good', 1, 0), ('error', 0, 1)])
        q[3] = ''  # Unknown occupies its slot.
        self.assertCountEqual(self.compare(ix, q), [('good', 0, 1), ('good', 1, 0), ('error', 0, 0), ('two', 0, 1)])
        self.assertEqual(forecast(['', 'x', 'x', '', 'x'], list('ABCDB'), 3)[:2], (1, 1))

    def test_random(self):
        r = random.Random(6123)
        for _ in range(50):
            lib = {str(n): r.choices("0123", k=n) for n in (6, 11, 17, 25)}
            ix = Index(lib, 12)
            q = list('abcabc') + r.choices(['a', 'b', 'c', '', 'd'], k=6)
            r.shuffle(q)
            self.compare(ix, q)

    def test_html(self):
        samples = {
            'isidore_XVII': 'triticum vel a tritura dictum',
            'celsus_II': 'ex tempestatibus aquilo tussim movet',
            'pliny_XXIV': 'centunculum vocant nostri foliis',
        }
        for path in sorted((corpus61.BASE / 'sources').glob('*.html')):
            with self.subTest(source=path.stem):
                words = extract(path.read_text(encoding='utf-8'))
                self.assertTrue(words)
                self.assertFalse(set(words) & {'recensere', 'review', 'vicifons', 'wikimedia'})
                if path.stem in samples:
                    self.assertIn(samples[path.stem], ' '.join(words))

    def test_real_passages(self):
        with patch.object(corpus61, 'save'):
            lib = {**corpus61.control(), **corpus61.historic()}
        for name in ('latin', 'pliny_XX', 'celsus_II', 'isidore_IV'):
            with self.subTest(source=name):
                words = lib[name]
                i = next(i for i in range(10, len(words)-150)
                         if len(list(repeats(words[i:i+64]))) >= 6
                         and len({words[i+j] for _, j in repeats(words[i:i+64])}) >= 3)
                ix = Index({name: words[i-9:i+140]}, 96)
                q = ['x' + w for w in words[i:i+128]]
                self.assertIn((name, 9, 0), self.compare(ix, q[:64]))
                # Replace a singleton with a repeated code for a different word.
                noisy = q[:64]
                noisy[next(j for j, x in enumerate(noisy) if noisy.count(x) == 1)] = noisy[next(repeats(noisy))[0]]
                self.assertIn((name, 9, 1), self.compare(ix, noisy))
                a = identify(ix, q, 96)
                b = identify(ix, q[:67] + [''] * 61, 96)
                for key in ('source', 'start', 'hits', 'links', 'reverse'):
                    self.assertEqual(a[key], b[key])


if __name__ == '__main__':
    unittest.main()
