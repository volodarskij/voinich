import random
import unittest

import torch

from corpora import load
from experiment import FOLDS, Restore, pack, cases, split


class CheckModel(unittest.TestCase):
    def test_splits(self):
        for name in ('zl', 'it', 'latin', 'shuffle'):
            lines = load(name)
            counts = [len(split(lines, f)[1]) for f in FOLDS]
            self.assertEqual(len(lines), sum(counts))
            self.assertEqual(sorted(''.join(FOLDS)), sorted({q for q, _, _ in lines}))

    def test_masking_and_swapping(self):
        torch.set_num_threads(2)
        data = list(cases(load('zl')[:10], random.Random(28)))
        data += [('Q','p','x', (('chedy','y'), 0, ('dy','chody'), 1))]
        x, slots, words = pack(data, 'cpu')
        self.assertEqual(int((x[:,:,0] == 28).sum()), 2*len(data))
        self.assertTrue((x[slots[:,:,0],slots[:,:,1]] == 28).all())
        model = Restore().eval()
        with torch.no_grad():
            a = model(x, slots, words)
            b = model(x, slots, words.flip(1))
            self.assertTrue(torch.allclose(a, -b))
            self.assertTrue(torch.isfinite(a).all())
            self.assertTrue((a != 0).any())
            self.assertTrue((model(x, slots, words[:,[0,0]]) == 0).all())
