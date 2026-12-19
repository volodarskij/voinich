"""Blind space-recovery controls. See README.md for the fixed experiment design."""
import argparse
import csv
import math
from collections import Counter
from itertools import groupby
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "data"
SOURCES = ("ZL", "IT")
VOCAB = 512
MIN_FREQ = 5


def read_tsv(path):
    with path.open(encoding="utf-8", newline="") as src:
        rows = list(csv.DictReader(src, delimiter="\t"))
    assert rows and len({row["id"] for row in rows}) == len(rows), path
    return rows


def write_tsv(path, fields, rows):
    tmp = path.with_suffix(".tsv.tmp")
    with tmp.open("w", encoding="utf-8", newline="") as dest:
        writer = csv.writer(dest, delimiter="\t", lineterminator="\n")
        writer.writerow(fields)
        writer.writerows(rows)
    tmp.replace(path)


def context_model(lines):
    model = {}
    for a in range(1, 4):
        for b in range(1, 4):
            joint = Counter((s[i-a:i], s[i:i+b]) for s in lines
                            for i in range(a, len(s) - b + 1))
            left, right = Counter(), Counter()
            for (u, v), count in joint.items():
                left[u] += count
                right[v] += count
            model[a, b] = left, right, joint, joint.total()
    return model


def scores(text, model):
    pmi, ctx = [], []
    for i in range(1, len(text)):
        values = []
        for (a, b), (left, right, joint, n) in model.items():
            if a <= i and i + b <= len(text):
                u, v = text[i-a:i], text[i:i+b]
                expected = left[u] * right[v] / n if n else 0
                surprise = math.log((1 + expected) / (1 + joint[u, v]))
                if a == b == 1:
                    pmi.append(f"{surprise:.10f}")
                values.append(surprise)
        ctx.append(f"{math.fsum(values) / len(values):.10f}")
    return " ".join(pmi), " ".join(ctx)


def merge(tokens, pair, removed=None, step=None):
    """Replace non-overlapping pairs, optionally recording the cut lost in each."""
    u, v = pair
    if u not in tokens or v not in tokens:
        return tokens
    out = []
    i = offset = 0
    while i < len(tokens):
        token = tokens[i]
        i += 1
        if token == u and i < len(tokens) and tokens[i] == v:
            if removed is not None:
                removed[offset + len(u) - 1] = step
            token += v
            i += 1
        out.append(token)
        offset += len(token)
    return out


def train_bpe(lines):
    corpus = list(map(list, lines))
    vocab = set("".join(lines))
    rules = []
    while len(vocab) < VOCAB:
        counts = Counter(pair for tokens in corpus for pair in zip(tokens, tokens[1:]))
        freq = max(counts.values(), default=0)
        if freq < MIN_FREQ:
            break
        pair = min(p for p, count in counts.items() if count == freq)
        rules.append(pair)
        vocab.add("".join(pair))
        corpus = [merge(tokens, pair) for tokens in corpus]
    return rules, len(vocab)


def bpe(text, rules):
    tokens = list(text)
    retained = len(rules) + 1
    ranks = [retained] * (len(text) - 1)
    for step, pair in enumerate(rules, 1):
        tokens = merge(tokens, pair, ranks, step)
    mask = "".join("1" if r == retained else "0" for r in ranks)
    assert "".join(tokens) == text and mask.count("1") == len(tokens) - 1
    return mask, " ".join(map(str, ranks))


def predict(source):
    train = read_tsv(DATA / f"{source}_train.tsv")
    test = read_tsv(DATA / f"{source}_test.tsv")
    assert {r["id"] for r in train}.isdisjoint(r["id"] for r in test)
    lines = [r["text"] for r in train]
    model = context_model(lines)
    rules, size = train_bpe(lines)
    rows = []
    for row in test:
        text = row["text"]
        pmi, ctx = scores(text, model)
        mask, rank = bpe(text, rules)
        rows.append((row["id"], pmi, mask, ctx, rank))
    write_tsv(HERE / f"{source}.tsv", ("id", "pmi", "bpe", "ctx", "rank"), rows)
    print(f"{source} train={len(train)} test={len(rows)} bpe_rules={len(rules)} vocab={size}",
          flush=True)


def reference(text, gold):
    words, cuts = gold["words"].split(), gold["cuts"]
    assert "".join(words) == text and len(cuts) == len(words) - 1
    assert set(cuts) <= {".", ","}
    marks = [""] * (len(text) - 1)
    offset = 0
    for word, cut in zip(words, cuts):
        offset += len(word)
        marks[offset - 1] = cut
    return marks


def peaks(scores):
    return [s > 0 and (i == 0 or s > scores[i-1])
            and (i == len(scores) - 1 or s >= scores[i+1])
            for i, s in enumerate(scores)]


def average_precision(scores, truth):
    """Threshold groups are admitted in full, even if they contain mixed labels."""
    ordered = sorted(zip(scores, truth, strict=True), reverse=True)
    total = hits = 0
    areas = []
    for _, group in groupby(ordered, key=lambda pair: pair[0]):
        added = 0
        for _, positive in group:
            total += 1
            added += positive
        hits += added
        areas.append(added * hits / total)
    return math.fsum(areas) / hits if hits else 0.0


def evaluate(source):
    text = {r["id"]: r["text"] for r in read_tsv(DATA / f"{source}_test.tsv")}
    gold = {r["id"]: r for r in read_tsv(DATA / f"{source}_gold.tsv")}
    predictions = read_tsv(HERE / f"{source}.tsv")
    assert set(text) == set(gold) == {row["id"] for row in predictions}
    marks = []
    values = {k: [] for k in ("pmi", "ctx", "bpe", "rank")}
    labels = {"pmi": {}, "ctx": {}, "bpe": {"mask": []}, "rank": {"mask": []}}
    for row in predictions:
        sid = row["id"]
        marks.extend(reference(text[sid], gold[sid]))
        mask = list(map(int, row["bpe"]))
        assert set(mask) <= {0, 1}
        for key in values:
            scores = mask if key == "bpe" else list(map(float, row[key].split()))
            assert len(scores) == len(text[sid]) - 1 and all(map(math.isfinite, scores))
            values[key].extend(scores)
            if key in ("pmi", "ctx"):
                labels[key].setdefault("positive", []).extend(x > 0 for x in scores)
                labels[key].setdefault("peaks", []).extend(peaks(scores))
            else:
                labels[key]["mask"].extend(mask)

    for scope in ("all", "skip_commas"):
        keep = [i for i, m in enumerate(marks) if scope == "all" or m != ","]
        truth = [bool(marks[i]) for i in keep]
        positives = sum(truth)
        for key, scores in values.items():
            ap = average_precision([scores[i] for i in keep], truth)
            for rule, decisions in labels[key].items():
                assert len(decisions) == len(marks)
                guessed = sum(decisions[i] for i in keep)
                hits = sum(decisions[i] for i in keep if marks[i])
                precision = hits / guessed if guessed else 0
                recall = hits / positives if positives else 0
                f1 = 2 * hits / (guessed + positives) if guessed + positives else 0
                yield (source, scope, key, rule, len(keep), positives, guessed, hits,
                       *(f"{m:.10f}" for m in (ap, precision, recall, f1)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", nargs="?", choices=("predict", "evaluate", "all"), default="all")
    step = parser.parse_args().step
    if step in ("predict", "all"):
        for source in SOURCES:
            predict(source)
    if step in ("evaluate", "all"):
        fields = ("source", "scope", "score", "rule", "n", "gold", "predicted", "tp",
                  "ap", "precision", "recall", "f1")
        rows = [row for source in SOURCES for row in evaluate(source)]
        write_tsv(HERE / "metrics.tsv", fields, rows)
        print((HERE / "metrics.tsv").read_text(encoding="utf-8"), end="")


if __name__ == "__main__":
    main()
