"""Audit the saved text using entire paragraphs as teacher-forced sequences."""
from collections import Counter
import csv
import json

import numpy as np
import torch

from generate import HERE, MODES, SPLITS, regimes, rng, shifts
from model import ABC, encode, restore


@torch.inference_mode()
def replay(writer, paragraphs, offsets, stream):
    # Recreate the order of uniform draws from the *observed* lengths.
    seqs = [encode(p) for p in paragraphs]
    batch = torch.nn.utils.rnn.pad_sequence(seqs, padding_value=0)
    mask = torch.arange(len(batch))[:, None] < torch.tensor(list(map(len, seqs)))
    logits, _ = writer(batch[:, :, :-1])
    values = (logits + offsets)[mask].double()
    cdf = values.softmax(-1).cumsum(-1)
    cdf[:, -1] = 1.0
    u = torch.from_numpy(stream.random((len(values), 1)))
    sampled = torch.searchsorted(cdf, u, right=True).flatten()
    assert torch.equal(sampled, batch[mask][:, -1]), "failed paragraph replay"
    return len(sampled)


def main():
    if not __debug__:
        raise RuntimeError("Run checks without -O")
    writer = restore("ZL", 0).eval()
    bias = shifts()
    assert bias.shape == (5, 20) and not bias[-1].any() and not bias[:, -1].any()
    assert (bias[:4, :-1].abs() == 0.75).all() and not bias.sum(0).any()
    with (HERE / "truth.tsv").open() as f:
        rows = csv.reader(f, delimiter="\t")
        assert next(rows) == ["mode", "split", "page", "para", "state"]
        truth = {(m, s, p, int(i)): int(z) for m, s, p, i, z in rows}
        assert len(truth) == rows.line_num - 1 == 2700
    page_ids, line_ids = set(), set()
    total = 0
    for split, (part, n) in enumerate(SPLITS):
        expected = rng(1, split).permutation(list("AB" * (n // 2))).tolist()
        assert Counter(expected) == {"A": n // 2, "B": n // 2}
        for mode, name in enumerate(MODES):
            path = HERE / f"{name}_{part}.jsonl"
            pages = [json.loads(s) for s in path.read_text().splitlines()]
            assert [p["lang"] for p in pages] == expected
            paragraphs, states = [], []
            for p in pages:
                assert set(p) == {"id", "q", "lang", "lines"}
                assert p["id"] not in page_ids and p["q"] == "T"
                page_ids.add(p["id"])
                assert len(p["lines"]) == 24
                for i, line in enumerate(p["lines"]):
                    assert set(line) == {"id", "head", "end", "words"}
                    assert line["id"] not in line_ids
                    line_ids.add(line["id"])
                    assert line["head"] is (i % 4 == 0)
                    assert line["end"] is (i % 4 == 3)
                    assert len(line["words"]) == 10
                    assert all(isinstance(w, str) and w and set(w) <= set(ABC)
                               for w in line["words"])
                for i in range(6):
                    paragraphs.append(dict(p, lines=p["lines"][4 * i:4 * i + 4]))
                    states.append(truth.pop((name, part, p["id"], i + 1)))
            a = np.array(states).reshape(n, 6)
            assert np.array_equal(a, regimes(split, mode, n))
            if name == "chain":
                assert set((np.diff(a, axis=1) % 4).ravel()) == {0, 1}
            count = replay(writer, paragraphs, bias[states], rng(3, split, mode))
            print(path.name, len(pages), "pages,", count, "symbols including EOS")
            total += count
    assert len(page_ids) == 450 and len(line_ids) == 10800 and not truth
    print("OK, 2700 paragraphs, 108000 words,", total, "symbols including EOS")


if __name__ == "__main__":
    main()
