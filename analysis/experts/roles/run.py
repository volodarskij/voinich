"""Generate and score a fixed four-role control for causal character routing."""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import random
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "out"
SPLITS = {"train": (800, 1, 41001, 42001), "test": (250, 81, 41002, 42002)}
SEEDS = (173, 521, 937)
SLOTS = (("qs", "ch"), ("oe", "ai"), ("kt", "pd"), ("yn", "lr"))
NOISE = "fmg"
ALPHABET = "oeaydiklrtnqshcpfmg"


def draw_line(rng):
    length = rng.randint(30, 64)
    text, roles = [], []
    while len(text) < length:
        for i, (extra, final) in enumerate(SLOTS):
            for pair in ((extra, final) if rng.random() < 0.25 else (final,)):
                text.append(rng.choice(NOISE if rng.random() < 0.05 else pair))
                roles.append(str(i))
                if len(text) == length:
                    return "".join(text), "".join(roles)


def generate(split):
    count, first, seed, shift_seed = SPLITS[split]
    rng, offsets = random.Random(seed), random.Random(shift_seed)
    rows = []
    for i in range(count):
        name = f"f{first + i // 10}r.{1 + i % 10}"
        text, true = draw_line(rng)
        offset = offsets.randrange(1, len(text))
        shifted = true[-offset:] + true[:-offset]
        rows.append((name, text, true, shifted, offset))
    return rows


def files(split, rows):
    inputs = ["id\ttext\n"]
    targets = ["id\ttrue\tshifted\toffset\n"]
    for name, text, true, shifted, offset in rows:
        inputs.append(f"{name}\t{text}\n")
        targets.append(f"{name}\t{true}\t{shifted}\t{offset}\n")
    return {
        HERE / f"toy_{split}.tsv": "".join(inputs).encode("ascii"),
        HERE / f"labels_{split}.tsv": "".join(targets).encode("ascii"),
    }


def corpus(prepare=False):
    data = {split: generate(split) for split in SPLITS}
    pages, texts = set(), set()
    for split, rows in data.items():
        new_pages = {r[0].split(".")[0] for r in rows}
        new_texts = {r[1] for r in rows}
        if pages & new_pages or texts & new_texts:
            raise ValueError("Overlapping train and test lines or page IDs")
        pages.update(new_pages)
        texts.update(new_texts)
        for name, text, true, shifted, offset in rows:
            if not (30 <= len(text) == len(true) == len(shifted) <= 64
                    and set(text) <= set(ALPHABET)
                    and set(true) == set("0123") and 0 < offset < len(text)
                    and shifted == true[-offset:] + true[:-offset]
                    and sorted(true) == sorted(shifted)):
                raise ValueError(f"Bad control row {name}")
        for path, content in files(split, rows).items():
            if prepare:
                path.write_bytes(content)
            if path.read_bytes() != content:
                raise ValueError(f"Unexpected data in {path.name}")
            if prepare:
                print(path.name, len(rows), sum(len(r[1]) for r in rows),
                      hashlib.sha256(content).hexdigest())
    return data


def target(rows, column):
    chars = "".join(r[column] for r in rows).encode("ascii")
    return np.frombuffer(chars, dtype=np.uint8).astype(int) - ord("0")


def load_gate(path, rows):
    lengths = [len(r[1]) for r in rows]
    with np.load(path, allow_pickle=False) as arrays:
        gate = arrays["gate"].astype(float)
        if "lengths" in arrays and not np.array_equal(arrays["lengths"], lengths):
            raise ValueError(f"{path.name}: wrong line lengths")
        if "ids" in arrays and not np.array_equal(arrays["ids"].astype(str),
                                                  [r[0] for r in rows]):
            raise ValueError(f"{path.name}: wrong line IDs")
    if (gate.shape != (sum(lengths), 4) or not np.isfinite(gate).all()
            or np.min(gate) < 0 or np.max(gate) > 1
            or not np.allclose(gate.sum(axis=1), 1.0, atol=1e-3, rtol=0)):
        raise ValueError(f"{path.name}: expected one vector of 4 probabilities per character")
    return gate


def assignment(train_gate, labels):
    """Match expert indices to roles by maximum train macro recall."""
    leading = train_gate.argmax(axis=1)
    counts = np.bincount(labels * 4 + leading, minlength=16).reshape(4, 4)
    fractions = counts / counts.sum(axis=1, keepdims=True)
    candidates = np.array(list(itertools.permutations(range(4))))
    score = fractions[candidates, np.arange(4)].mean(axis=1)
    return candidates[score.argmax()]


def log_ratios(gate):
    logs = np.log(np.maximum(gate, 1e-8))
    return logs - logs.mean(axis=1, keepdims=True)


def linear_probe(train_gate, labels, test_gate):
    x, z = log_ratios(train_gate), log_ratios(test_gate)
    mean, scale = x.mean(axis=0), np.maximum(x.std(axis=0), 1e-12)
    x, z = (x - mean) / scale, (z - mean) / scale
    y = np.eye(4)[labels]
    bias = y.mean(axis=0)
    weights = np.linalg.solve(x.T @ x + 0.001 * len(x) * np.eye(4), x.T @ (y - bias))
    return (bias + z @ weights).argmax(axis=1)


def contexts(rows):
    previous = "".join("#" + r[1][:-1] for r in rows)
    return {
        "previous": np.frombuffer(previous.encode("ascii"), dtype=np.uint8).astype(int),
        "position": np.concatenate([np.arange(len(r[1])) for r in rows]),
    }


def lookup(train_context, labels, test_context):
    counts = np.bincount(4 * train_context + labels, minlength=128 * 4).reshape(-1, 4)
    counts[counts.sum(axis=1) == 0] = np.bincount(labels, minlength=4)
    return counts.argmax(axis=1)[test_context]


def by_line(rows, labels, prediction):
    row_index = np.repeat(np.arange(len(rows)), [len(r[1]) for r in rows])
    cells = 16 * row_index + 4 * labels + prediction
    return np.bincount(cells, minlength=len(rows) * 16).reshape(len(rows), 4, 4)


def recall(counts):
    return counts.diagonal(axis1=-2, axis2=-1) / counts.sum(axis=-1)


def details(counts):
    matrix = counts.sum(axis=0)
    return {
        "balanced_accuracy": float(recall(matrix).mean()),
        "accuracy": float(matrix.trace() / matrix.sum()),
        "recall": recall(matrix).tolist(),
        "confusion_true_by_predicted": matrix.tolist(),
    }


def resampling(n):
    rng = np.random.default_rng(43001)
    draws = rng.integers(n, size=(2000, n))
    return np.stack([np.bincount(index, minlength=n) for index in draws]).astype(float)


def paired_summary(stats, weights):
    # The number of examples of each role is independent of the run. Pooling
    # confusion matrices within each line is equivalent to averaging recalls.
    scores, intervals = {}, {}
    for case, runs in stats.items():
        pooled = np.sum(runs, axis=0)
        scores[case] = recall(pooled.sum(axis=0)).mean()
        sample = weights @ pooled.reshape(len(pooled), -1)
        intervals[case] = recall(sample.reshape(-1, 4, 4)).mean(axis=1)
    scores["difference"] = scores["true"] - scores["shifted"]
    intervals["difference"] = intervals["true"] - intervals["shifted"]
    return {
        k: {"balanced_accuracy": float(v),
            "ci95": np.quantile(intervals[k], [0.025, 0.975]).tolist()}
        for k, v in scores.items()
    }


def evaluate(data, out=OUT):
    train, test = data["train"], data["test"]
    x, z = contexts(train), contexts(test)
    labels = {"true": (target(train, 2), target(test, 2)),
              "shifted": (target(train, 3), target(test, 3))}
    stats = {method: {k: [] for k in labels}
             for method in ("leading", "linear", "previous", "position")}
    report = {
        "environment": {"python": sys.version.split()[0], "numpy": np.__version__},
        "sha256": {p.name: hashlib.sha256(b).hexdigest()
                   for split, rows in data.items() for p, b in files(split, rows).items()},
        "corpus": {split: {"lines": len(rows), "symbols": sum(len(r[1]) for r in rows),
                           "counts": np.bincount(target(rows, 2)).tolist(),
                           "true_equal_shifted": float(np.mean(target(rows, 2) == target(rows, 3)))}
                   for split, rows in data.items()},
        "baselines": {}, "runs": {},
    }
    for case, (y, truth) in labels.items():
        report["baselines"][case] = {}
        for method in x:
            counts = by_line(test, truth, lookup(x[method], y, z[method]))
            report["baselines"][case][method] = details(counts)
            stats[method][case].append(counts)

    for seed in SEEDS:
        gates = {}
        for split, rows in data.items():
            path = out / f"toy_{split}_fwd_{seed}.npz"
            gates[split] = load_gate(path, rows)
            report["sha256"][path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
        run = {}
        for case, (y, truth) in labels.items():
            mapping = assignment(gates["train"], y)
            predictions = {
                "leading": mapping[gates["test"].argmax(axis=1)],
                "linear": linear_probe(gates["train"], y, gates["test"]),
            }
            run[case] = {"expert_to_role": mapping.tolist()}
            for method, prediction in predictions.items():
                counts = by_line(test, truth, prediction)
                run[case][method] = details(counts)
                stats[method][case].append(counts)
        report["runs"][str(seed)] = run
    weights = resampling(len(test))
    report["summary"] = {m: paired_summary(runs, weights) for m, runs in stats.items()}
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["prepare", "evaluate"])
    args = parser.parse_args()
    if args.command == "prepare":
        corpus(prepare=True)
    else:
        report = evaluate(corpus())
        (HERE / "results.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
        print(json.dumps(report["summary"], indent=2))


if __name__ == "__main__":
    main()
