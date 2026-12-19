"""Generate all six controls without reading results or fitting a detector."""
import csv
from itertools import combinations
import json
from pathlib import Path
import sys

import numpy as np
import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "reverse" / "neural"))
from model import ABC, BOS, EOS, locations, restore

SEED = 73140821
MODES = ("chain", "iid", "plain")
SPLITS = (("train", 100), ("test", 50))
PARAS, LINES, WORDS = 6, 4, 10
SLOTS = LINES * WORDS


def rng(*parts):
    return np.random.Generator(np.random.PCG64([SEED, *parts]))


def shifts():
    """Four state rows plus a final all-zero row for plain (index -1)."""
    stream = rng(0)
    pairs = list(combinations(range(4), 2))
    columns = pairs * 3 + [pairs[stream.integers(len(pairs))]]
    stream.shuffle(columns)
    assert len(columns) == len(ABC)
    bias = torch.zeros((5, EOS + 1))
    bias[:4, :EOS] = -0.75
    for i, (a, b) in enumerate(columns):
        bias[[a, b], i] = 0.75
    return bias


def regimes(split, mode, n):
    stream = rng(2, split, mode)
    if MODES[mode] == "plain":
        return np.full((n, PARAS), -1)
    if MODES[mode] == "iid":
        return stream.integers(4, size=(n, PARAS))
    first = stream.integers(4, size=(n, 1))
    steps = stream.random((n, PARAS - 1)) < 0.78
    return np.column_stack((first, first + steps.cumsum(axis=1))) % 4


def page(pid, lang):
    lines = [dict(id=f"{pid}.{i + 1}", head=i % LINES == 0,
                  end=i % LINES == LINES - 1, words=[""] * WORDS)
             for i in range(PARAS * LINES)]
    return dict(id=pid, q="T", lang=lang, lines=lines)


@torch.inference_mode()
def generate(writer, bias, pages, states, stream):
    # Each stream carries one paragraph only, even when languages coincide.
    flags = torch.tensor([[f for _, _, _, f in locations(p)] for p in pages])
    flags = flags.reshape(-1, SLOTS, 8)
    offsets = bias[torch.from_numpy(states.ravel())]
    active = torch.arange(states.size)
    slot = torch.zeros_like(active)
    token = torch.full_like(active, BOS)
    memory = None
    words = [[""] * SLOTS for _ in active]
    while active.numel():
        x = torch.cat((token[:, None], flags[active, slot]), dim=1)
        y, memory = writer(x.unsqueeze(0), memory)
        probs = torch.softmax((y[0] + offsets[active]).double(), dim=-1)
        cdf = probs.cumsum(dim=1)
        cdf[:, -1] = 1.0
        u = torch.from_numpy(stream.random((active.numel(), 1)))
        token = (cdf <= u).sum(dim=1)
        for a, s, t in zip(active.tolist(), slot.tolist(), token.tolist()):
            if t != EOS:
                words[a][s] += ABC[t]
        slot += token == EOS
        # EOS and BOS share a number but belong to separate alphabets.
        # Completed words use BOS as the next input with the next slot flags.
        keep = slot < SLOTS
        if not keep.all():
            active, slot, token = active[keep], slot[keep], token[keep]
            memory = tuple(v[:, keep].contiguous() for v in memory)

    for a, paragraph in enumerate(words):
        p, para = divmod(a, PARAS)
        for line in range(LINES):
            pages[p]["lines"][para * LINES + line]["words"] = paragraph[line * WORDS:(line + 1) * WORDS]


def main():
    assert BOS == EOS and torch.get_num_threads() == torch.get_num_interop_threads() == 1
    writer = restore("ZL", 0).eval()
    bias = shifts()
    with (HERE / "truth.tsv").open("w", newline="") as truth:
        table = csv.writer(truth, delimiter="\t", lineterminator="\n")
        table.writerow(["mode", "split", "page", "para", "state"])
        for split, (part, n) in enumerate(SPLITS):
            langs = rng(1, split).permutation(list("AB" * (n // 2))).tolist()
            for mode, name in enumerate(MODES):
                tag = f"{name}_{part}"
                pages = [page(f"{tag}_{i:03d}", lang) for i, lang in enumerate(langs, 1)]
                states = regimes(split, mode, n)
                generate(writer, bias, pages, states, rng(3, split, mode))
                with (HERE / f"{tag}.jsonl").open("w") as out:
                    for p, row in zip(pages, states):
                        out.write(json.dumps(p, separators=(",", ":")) + "\n")
                        for para, state in enumerate(row, 1):
                            table.writerow([name, part, p["id"], para, state])
                print(tag, n, flush=True)


if __name__ == "__main__":
    main()
