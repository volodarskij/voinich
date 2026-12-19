"""Regression tests. No trained model is needed."""
import tempfile
import unittest
from pathlib import Path

import numpy as np

import run


class ControlTests(unittest.TestCase):
    def test_fixed_corpus(self):
        data = run.corpus()
        for split, expected in (("train", (800, 37917)), ("test", (250, 11607))):
            rows = data[split]
            self.assertEqual((len(rows), sum(len(row[1]) for row in rows)), expected)
            self.assertEqual(len(set(row[0] for row in rows)), len(rows))
            for _, text, true, shifted, offset in rows:
                self.assertEqual(true[0], "0")
                self.assertEqual(shifted[offset:] + shifted[:offset], true)
                self.assertEqual(sorted(true), sorted(shifted))
                for i, (letter, role) in enumerate(zip(text, true)):
                    extra, final = run.SLOTS[int(role)]
                    self.assertIn(letter, extra + final + run.NOISE)
                    if i + 1 < len(true):
                        stride = (int(true[i + 1]) - int(role)) % 4
                        self.assertIn(stride, (0, 1))
                        self.assertIn(letter, (extra, final)[stride] + run.NOISE)

    def test_permutation_and_transfer(self):
        # A non-self-inverse permutation reveals swapped axes in assignment.
        classes = np.tile(np.arange(4), 20)
        gates = np.eye(4)[(classes + 1) % 4]
        mapping = run.assignment(gates, classes)
        self.assertEqual(mapping.tolist(), [3, 0, 1, 2])
        test = np.eye(4)[(classes + 2) % 4]
        np.testing.assert_array_equal(mapping[test.argmax(axis=1)], (classes + 1) % 4)
        np.testing.assert_array_equal(run.linear_probe(gates, classes, test), (classes + 1) % 4)

    def test_soft_signal_without_hard_signal(self):
        classes = np.tile(np.arange(4), 20)
        gates = np.array([[0.7, 0.1, 0.1, 0.1],
                          [0.5, 0.3, 0.1, 0.1],
                          [0.5, 0.1, 0.3, 0.1],
                          [0.5, 0.1, 0.1, 0.3]])[classes]
        self.assertTrue((gates.argmax(axis=1) == 0).all())
        np.testing.assert_array_equal(run.linear_probe(gates, classes, gates), classes)

    def test_lengths_and_probabilities(self):
        rows = run.generate("train")[:2]
        lengths = [len(r[1]) for r in rows]
        gates = np.full((sum(lengths), 4), 0.25)
        with tempfile.TemporaryDirectory(dir=run.HERE) as directory:
            path = Path(directory) / "mock.npz"
            np.savez(path, gate=gates, lengths=lengths)
            np.testing.assert_array_equal(run.load_gate(path, rows), gates)
            for bad, sizes in [(gates[:-1], lengths), (2 * gates, lengths),
                               (gates, lengths[::-1]), (gates * np.nan, lengths)]:
                np.savez(path, gate=bad, lengths=sizes)
                with self.assertRaises(ValueError):
                    run.load_gate(path, rows)

    def test_paired_bootstrap(self):
        rows = run.generate("test")[:12]
        labels = run.target(rows, 2)
        perfect = run.by_line(rows, labels, labels)
        poor = run.by_line(rows, labels, (labels + 1) % 4)
        self.assertEqual(run.details(perfect)["balanced_accuracy"], 1.)
        self.assertEqual(run.details(poor)["balanced_accuracy"], 0.)
        weights = run.resampling(len(rows))
        self.assertTrue((weights.sum(axis=1) == len(rows)).all())
        shared = run.by_line(rows, labels, run.target(rows, 3))
        scores = run.paired_summary({"true": [perfect, shared],
                                     "shifted": [poor, shared]}, weights)
        np.testing.assert_allclose(scores["difference"]["ci95"], [0.5, 0.5])

    def test_evaluate_no_test_calibration(self):
        data = {s: run.generate(s)[:20] for s in run.SPLITS}
        with tempfile.TemporaryDirectory(dir=run.HERE) as directory:
            out = Path(directory)
            for seed in run.SEEDS:
                for split, rows in data.items():
                    labels = run.target(rows, 2)
                    # Perfectly decodable, but mismatched train/test mapping.
                    expert = (labels + (1 if split == "train" else 2)) % 4
                    np.savez(out / f"toy_{split}_fwd_{seed}.npz", gate=np.eye(4)[expert])
            report = run.evaluate(data, out)
            for method in ("leading", "linear"):
                self.assertEqual(report["summary"][method]["true"]["balanced_accuracy"], 0.)


if __name__ == "__main__":
    unittest.main()
