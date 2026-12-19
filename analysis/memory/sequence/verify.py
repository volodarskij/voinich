"""Read-only audit of the five principal architectures. Run python -B verify.py."""
import csv
import itertools
import sys

sys.dont_write_bytecode = True
import numpy as np
import torch
from inputs import D, LIMITS, load, read
from train import Reader, tensors, batches, groups

FOLDS = ("T", "MA", "GFDON", "CEBHSQIJ")
MODES = ("base", "count", "rnn", "lstm", "mamba")
SEEDS = (34, 97)
SCOPES = ("line", "paragraph", "page", "section", "hand")


def check(ok, message):
    if not ok:
        raise ValueError(message)


def boundaries(ed, raw):
    """Reconstruct all limits directly on P0 rows, including those with no events."""
    rows = [r for r in read(ed) if r.kind == "P0"]
    lookup = {r.name: j for j, r in enumerate(rows)}
    check(len(lookup) == len(rows), "duplicate source row")
    source = np.array([lookup[w.rsplit(".w", 1)[0]] for w in raw["id"]])
    check(tuple(LIMITS) == SCOPES, "unexpected scope order")
    for fold, letters in enumerate(FOLDS):
        check(set(raw["q"][raw["fold"] == fold]) == set(letters), "wrong quire split")
    for col, field in [("q", "q"), ("ill", "ill"), ("page_id", "p"),
                       ("hand_id", "hand"), ("lang", "lang")]:
        expected = np.array([getattr(r, field) for r in rows])[source]
        check(np.array_equal(expected, raw[col]), "wrong metadata " + col)
    starts = [[True] * len(SCOPES)]
    for prev, cur in zip(rows, rows[1:]):
        hand = (cur.q, cur.hand, cur.lang) != (prev.q, prev.hand, prev.lang)
        starts.append([True, prev.end or cur.start or cur.p != prev.p, cur.p != prev.p,
                       hand or cur.ill != prev.ill, hand])
    ids = np.cumsum(starts, axis=0)[source]
    for j, scope in enumerate(SCOPES):
        expected = ids[:, j] + raw["task"] * 100000
        check(np.array_equal(raw[scope], expected), "wrong boundary " + scope)
        check(np.all(np.diff(expected) >= 0), "nonmonotone group " + scope)


def plans(raw):
    """Include warm-up and padding in isolation checks, exclude both from coverage."""
    test = {}
    for fold in range(len(FOLDS)):
        for scope in SCOPES:
            for train in (False, True):
                mask = (raw["fold"] != fold) if train else (raw["fold"] == fold)
                blocks = batches(groups(raw, mask, scope), train=train)
                covered = []
                for idx, valid in blocks:
                    ix = idx.numpy()
                    check(mask[ix].all(), "wrong fold")
                    for key in (scope, "q", "task"):
                        check((raw[key][ix] == raw[key][ix[:, :1]]).all(), "mixed " + key)
                    check(np.isin(np.diff(ix, axis=1), [0, 1]).all(), "bad event order")
                    covered.append(ix[valid.numpy()])
                check(np.array_equal(np.sort(np.concatenate(covered)), np.flatnonzero(mask)),
                      "missing or repeated supervised event")
                if not train:
                    test[fold, scope] = blocks
    return test


def perturb(net, raw, d, mode):
    """Change valid labels from t onward, checking all logits through t inclusive."""
    checks = 0
    for task, offset, size in ((0, 0, 2), (1, 2, 4)):
        mask = (raw["fold"] == 0) & (raw["task"] == task)
        seq = max(groups(raw, mask, "hand"), key=len)
        idx = torch.from_numpy(seq[None, :])
        good = torch.ones_like(idx, dtype=torch.bool)
        original = net(d, idx, good)
        reacts = False
        for t in sorted({0, 1, 16, 31, 32, 63, 64, len(seq) // 2, len(seq) - 1}):
            if t >= len(seq):
                continue
            changed = dict(d, events=d["events"].clone(), y=d["y"].clone())
            suffix = idx[0, t:]
            changed["y"][suffix] = offset + (d["y"][suffix] - offset + 1) % size
            changed["events"][suffix] = torch.nn.functional.one_hot(changed["y"][suffix], 6).float()
            other = net(changed, idx, good)
            check(torch.equal(original[:t+1], other[:t+1]), f"{mode} target/future leak at {t}")
            reacts |= not torch.equal(original[t+1:], other[t+1:])
            checks += 1
        check(reacts == (mode != "base"), f"unexpected response to past labels for {mode}")
    return checks


def contrasts(ed, raw, probs):
    """Independent calculation using probability ratios and all 2^16 sign patterns."""
    q = raw["q"][raw["task"] == 1]
    with (D / ed / "contrasts.tsv").open() as f:
        saved = [r for r in csv.DictReader(f, delimiter="\t") if r["primary"] == "1"]
    check(len(saved) == 4 and all(r["task"] == "prefix" for r in saved), "wrong primary tests")
    ensemble = np.mean([probs[m] for m in ("rnn", "lstm", "mamba")], axis=0)
    levels = {"ensemble_" + name: ensemble[j] for j, name in enumerate(SCOPES)}
    levels["count_page"] = probs["count"][2]
    pairs = [("ensemble_" + SCOPES[j], "ensemble_" + SCOPES[j + 1]) for j in range(3)]
    pairs.append(("count_page", "ensemble_page"))
    units = np.unique(q)
    signs = np.array(list(itertools.product((-1, 1), repeat=len(units))), dtype=np.int8)
    for first, second in pairs:
        r = next(x for x in saved if (x["first"], x["second"]) == (first, second))
        delta = np.log2(np.maximum(levels[second], 1e-12) / np.maximum(levels[first], 1e-12))
        totals = np.array([delta[q == u].sum() for u in units])
        omit = [delta[q != u].mean() for u in units]
        extreme = np.count_nonzero(abs(signs @ totals) >= abs(delta.sum()) - 1e-8)
        facts = dict(n=len(q), gain=delta.mean(), wins=(totals > 1e-7).sum(), quires=len(units),
                     omit_min=min(omit), omit_max=max(omit), p=extreme / len(signs))
        for key, value in facts.items():
            check(abs(float(r[key]) - value) < 5.01e-8, f"{ed} {first} {second} {key}")
        print(ed, first, "->", second, f"gain={delta.mean():+.9f}",
              f"wins={facts['wins']}/{len(units)} p={extreme}/{len(signs)}={facts['p']:.9f}")


@torch.inference_mode()
def audit(ed):
    raw = load(ed)
    boundaries(ed, raw)
    blocks = plans(raw)
    d = tensors(raw)
    prefix = np.flatnonzero(raw["task"] == 1)
    probs = {}
    tests = 0
    for mode in MODES:
        with np.load(D / ed / (mode + ".npz")) as f:
            saved = f["p"]
        check(saved.shape == (2, 5, len(raw["y"]), 6), "wrong shape")
        rebuilt = np.full_like(saved, np.nan)
        for i, seed in enumerate(SEEDS):
            for fold in range(len(FOLDS)):
                net = Reader(mode, d)
                path = D / ed / "weights" / f"{mode}_{seed}_{fold}.pt"
                net.load_state_dict(torch.load(path, map_location="cpu", weights_only=True))
                net.eval()
                if i == fold == 0:
                    tests += perturb(net, raw, d, mode)
                for j, scope in enumerate(SCOPES):
                    for idx, good in blocks[fold, scope]:
                        p = net(d, idx, good).softmax(-1).numpy()
                        rebuilt[i, j, idx[good].numpy()] = p
        err = np.max(np.abs(rebuilt - saved))
        check(err <= 2e-6, f"{ed} {mode} max absolute difference {err}")
        check(np.allclose(rebuilt.sum(axis=-1), 1), "invalid probabilities")
        check(not rebuilt[:, :, ~d["valid"].numpy()].any(), "invalid labels")
        # Use the recomputed probabilities, not rounded TSV or reported losses.
        probs[mode] = rebuilt.astype(float).mean(0)[:, prefix, raw["y"][prefix]]
        print(ed, mode, "8 checkpoints, 5 scopes, max abs diff", float(err), flush=True)
    print(ed, len(raw["y"]), "events,", tests, "causality checks")
    contrasts(ed, raw, probs)


if __name__ == "__main__":
    for edition in ("ZL", "IT"):
        audit(edition)
    print("OK")
