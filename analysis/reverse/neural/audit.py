"""Small independent checks on raw data, weights, masked generation and scores."""
import csv
from copy import deepcopy
import math
import torch

from model import D, ABC, EOS, BOS, GAP, FOLDS, encode, restore, training_set, need
from experiment import EDITIONS, SEEDS, simulate
from corpus import pages, layout, validate, read_book


@torch.inference_mode()
def audit(ed):
    original = pages(ed)
    with (D / "pages.tsv").open() as f:
        scores = {r["page"]: r for r in csv.DictReader(f, delimiter="\t") if r["ed"] == ed}
    need(set(scores) == {p["id"] for p in original}, "page score coverage")
    for s in SEEDS:
        validate(layout(original), read_book(ed, "neural", s))
    seen = set()
    for k, letters in enumerate(FOLDS):
        test = [p for p in original if p["q"] in letters]
        test_ids = {p["id"] for p in test}
        train = training_set(ed, k)
        need(test_ids.isdisjoint(p["id"] for p in train), "test page in training")
        need(len(test) + len(train) == len(original), "fold coverage")
        need(seen.isdisjoint(test_ids), "page tested twice")
        seen.update(test_ids)
        net = restore(ed, k)

        # The generator rejects unmasked slots. Substituting words with unrelated
        # lengths before masking must give exactly the same output with fixed seeds.
        sample = test[:2]
        try:
            simulate(net, sample, ed, k)
        except ValueError as error:
            need("unmasked" in str(error), "unexpected error")
        else:
            raise ValueError("generator accepted real words")
        altered = deepcopy(sample)
        for p in altered:
            for line in p["lines"]:
                line["words"] = [("yyyyyyyy" if w != "yyyyyyyy" else "o") if w else ""
                                 for w in line["words"]]
        need(simulate(net, layout(sample), ed, k) == simulate(net, layout(altered), ed, k),
             "hidden text affected simulation")

        # Compare vectorized evaluation with an explicit one-symbol recurrence,
        # resetting once at the beginning of each of two selected pages.
        for p in sample:
            rows = encode(p)
            h = None
            sums = [0., 0.]
            for row in rows:
                logit, h = net(row[None, None, :-1], h)
                target = int(row[-1])
                if int(row[0]) == GAP:
                    need(target < 0, "gap scored")
                    continue
                prob = float(logit[0, 0].double().softmax(-1)[target])
                if int(row[0]) == BOS:
                    need(float(logit[0, 0, EOS]) == -math.inf, "empty word allowed")
                sums[int(target == EOS)] -= math.log2(prob)
            saved = scores[p["id"]]
            for a, col in zip(sums, ("symbol_bits", "end_bits")):
                need(abs(a - float(saved[col])) < 2e-6 * len(rows), "stepwise scoring mismatch")
            # Modify future symbols after the index of a known target.
            x = rows[:, None, :-1].clone()
            center = len(rows) // 2
            old = net(x)[0]
            x[center+1:, 0, 0] = (x[center+1:, 0, 0] + 1) % len(ABC)
            new = net(x)[0]
            need(torch.equal(old[:center+1], new[:center+1]), "future input changed earlier logits")
        print(ed, letters, len(train), "train pages", len(test), "test pages OK", flush=True)
    need(len(seen) == len(original), "missing test page")


if __name__ == "__main__":
    for edition in EDITIONS:
        audit(edition)
    print("OK")
