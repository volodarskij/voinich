import unittest
from collections import Counter
from string import ascii_lowercase

import corpora


def layout(rows):
    return [(q, page, tuple(map(bool, words))) for q, page, words in rows]


def by_role(rows):
    return Counter((page, i == 0, i == len(words) - 1, word)
                   for _, page, words in rows for i, word in enumerate(words) if word)


class CorpusTests(unittest.TestCase):
    def test_editions(self):
        for name, count in [('zl', 32782), ('it', 33057)]:
            rows = corpora.load(name)
            self.assertEqual(len({q for q, _, _ in rows}), 14)
            self.assertEqual(len({p for _, p, _ in rows}), 195)
            self.assertEqual(sum(bool(w) for _, _, line in rows for w in line), count)
            self.assertTrue(all(isinstance(line, tuple) and any(line) for _, _, line in rows))

    def test_shuffle(self):
        real, shuffled = corpora.load('zl'), corpora.load('shuffle')
        self.assertEqual(layout(real), layout(shuffled))
        self.assertEqual(by_role(real), by_role(shuffled))
        self.assertNotEqual(real, shuffled)
        self.assertEqual(shuffled, corpora.load('shuffle'))

    def test_latin(self):
        text = corpora._caesar()
        self.assertEqual(len(text), 15912)
        self.assertEqual(text[:3], ['gallia', 'est', 'omnis'])
        self.assertEqual(text[-3:], ['in', 'hibernis', 'conlocavit'])
        self.assertEqual(len({tuple(text[i:i+8]) for i in range(len(text)-7)}), len(text)-7)
        latin = corpora.load('latin')
        pages = {p for _, p, _ in latin}
        self.assertEqual(len({q for q, _, _ in latin}), 14)
        self.assertEqual(layout(latin), layout(r for r in corpora.load('zl') if r[1] in pages))
        self.assertCountEqual(corpora.KEY, ascii_lowercase)
        self.assertNotEqual(corpora.KEY, ascii_lowercase)
        undo = str.maketrans(corpora.KEY, ascii_lowercase)
        plain = [w.translate(undo) for _, _, line in latin for w in line if w]
        self.assertGreater(len(plain), 15000)
        self.assertEqual(plain, text[:len(plain)])


if __name__ == '__main__':
    unittest.main()
