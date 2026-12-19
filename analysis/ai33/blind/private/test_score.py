"""Tests of fixed metrics and malformed submissions with no reading algorithm."""
import math
import unittest

import score


class Checks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _, cls.answers = score.verify()
        cls.uniform = "\t".join(score.HEADER) + "\n" + "".join(
            f"{uid}\t0.2\t0.2\t0.2\t0.2\t0.2\t1\n" for uid in cls.answers)

    def test_uniform(self):
        p = score.read_predictions(self.uniform.encode(), self.answers.keys())
        r = score.evaluate(self.answers, p)
        self.assertEqual(len(r["rows"]), len(self.answers))
        self.assertAlmostEqual(r["closed"]["accuracy"], .2)
        self.assertAlmostEqual(r["closed"]["mean_gain_bits"], 0)
        self.assertAlmostEqual(r["closed"]["brier"], .8)
        self.assertEqual(r["closed"]["false_message"], 0)
        self.assertIsNone(r["closed"]["accepted_accuracy"])
        self.assertEqual(r["other"]["n"], r["other"]["rejected"])

    def test_perfect(self):
        p = {uid: ([float(c == row["family"]) for c in score.CLASSES]
                   if row["family"] in score.CLASSES else [.2] * 5, row["family"] == "other")
             for uid, row in self.answers.items()}
        r = score.evaluate(self.answers, p)["closed"]
        self.assertEqual(r["accuracy"], 1.)
        self.assertEqual(r["accepted_accuracy"], 1.)
        self.assertAlmostEqual(r["mean_gain_bits"], math.log2(5))
        self.assertEqual(r["brier"], 0)
        self.assertEqual(r["false_message"], 0)
        self.assertEqual(r["true_message"], r["message_n"])
        self.assertEqual(r["true_message_argmax"], r["message_n"])
        self.assertEqual(r["false_message_argmax"], 0)

    def test_one_class(self):
        p = {uid: ([1., 0., 0., 0., 0.], False) for uid in self.answers}
        r = score.evaluate(self.answers, p)["closed"]
        self.assertAlmostEqual(r["accuracy"], .2)
        self.assertEqual(r["false_message"], r["no_message_n"])
        self.assertEqual(r["true_message"], r["message_n"])
        self.assertLess(r["mean_gain_bits"], 0)

    def test_bad_rows(self):
        first = self.uniform.splitlines()[1]
        for s in (self.uniform.replace("0.2", "nan", 1),
                  self.uniform.replace("0.2", "-0.2", 1),
                  self.uniform.replace("0.2", "0.3", 1),
                  self.uniform.replace("\t1\n", "\t2\n", 1),
                  self.uniform.replace(first + "\n", "", 1),
                  self.uniform + first + "\n"):
            with self.assertRaises(ValueError):
                score.read_predictions(s.encode(), self.answers.keys())


if __name__ == "__main__":
    unittest.main()
