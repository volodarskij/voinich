"""A frozen feedback model acts as a two-sided page discriminator. No fitting."""
import argparse
import csv
import itertools
from pathlib import Path
import sys
import numpy as np

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D.parent / "neural"))
from model import ABC, EOS, GAP, FOLDS, encode, restore, need, torch
from corpus import pages, layout, validate, read_book, write

TYPES = ("kt", "pf", "oyq", "other", "end")
RULES = ("surprise", *TYPES, "sum_sq")
CONTROLS = [(0, 1), (2, 3), (4, 5)]
SEEDS = range(6)
MAP = np.zeros((EOS + 1, len(TYPES)))
for j, letter in enumerate(ABC):
    MAP[j, next((i for i in range(3) if letter in TYPES[i]), 3)] = 1.
MAP[EOS, 4] = 1.
EYE = np.eye(EOS + 1)


def feedback(c, y, base):
    """Exclusive prefix sums for each preceding symbol. Reimplement run.py independently."""
    p = np.empty_like(base)
    for symbol in np.unique(c):
        ii = np.flatnonzero(c == symbol)
        observed = EYE[y[ii]]
        expected = base[ii]
        before = np.zeros_like(expected)
        prior = np.zeros_like(expected)
        np.cumsum(observed[:-1], axis=0, out=before[1:])
        np.cumsum(expected[:-1], axis=0, out=prior[1:])
        p[ii] = expected * (4 + before) / (4 + prior)
    p /= p.sum(axis=1, keepdims=True)
    need(np.allclose(p.sum(1), 1.) and (p >= 0).all(), "invalid distribution")
    return p


def stats(p, y):
    at = np.arange(len(y))
    need((p[at, y] > 0).all(), "impossible outcome")
    info = -np.log2(p, out=np.zeros_like(p), where=p > 0)
    cost = info[at, y]
    h = (p * info).sum(1)
    var = (p * (info - h[:, None]) ** 2).sum()
    delta = (cost - h).sum()
    z = delta / np.sqrt(var) if var > 0 else 0.
    row = dict(n=int((y == EOS).sum()), steps=len(y), bits=cost.sum(),
               entropy=h.sum(), variance=var, surprise=z)
    pg = p @ MAP
    diff = (MAP[y] - pg).sum(0)
    denom = np.sqrt(np.maximum(0., (pg * (1. - pg)).sum(0)))
    u = np.divide(diff, denom, out=np.zeros_like(diff), where=denom > 0)
    row.update(zip(TYPES, u))
    row["sum_sq"] = u @ u
    return row


@torch.inference_mode()
def measure(ed):
    original = pages(ed)
    template = layout(original)
    books = [read_book(ed, "feedback", s) for s in SEEDS]
    for book in books:
        validate(template, book)
    with (D.parent / "feedback" / (ed + "_pages.tsv")).open() as f:
        reference = {r["page"]: r for r in csv.DictReader(f, delimiter="\t")
                     if r["model"] == "feedback" and r["ed"] == ed}
    need(set(reference) == {p["id"] for p in original}, "missing reference")
    records, errors = [], []
    for fold, letters in enumerate(FOLDS):
        net = restore(ed, fold)
        for page in original:
            if page["q"] not in letters:
                continue
            pid = page["id"]
            for s in (-1, *SEEDS):
                candidate = page
                if s >= 0:
                    candidate = dict(page, lines=[dict(line, words=words)
                        for line, words in zip(page["lines"], books[s][pid], strict=True)])
                x = encode(candidate)
                raw = net(x[:, None, :-1])[0][:, 0].double().softmax(-1).numpy()
                data = x.numpy()
                keep = data[:, 0] != GAP
                c, y = data[keep, 0], data[keep, -1]
                p = feedback(c, y, raw[keep])
                row = dict(ed=ed, q=page["q"], page=pid, seed=s, **stats(p, y))
                records.append(row)
                if s == -1:
                    ref = reference[pid]
                    need(int(ref["n"]) == row["n"] and ref["q"] == page["q"], "page mismatch")
                    errors.append(abs(row["bits"] - float(ref["bits"])))
                    need(errors[-1] < 1e-6, "wrong sequential probability for " + pid)
            need(len({r["n"] for r in records[-7:]}) == 1, "word count changed")
        print(ed, letters, "done", flush=True)
    need(len(errors) == len(reference) == 203, "coverage")
    print(ed, "maximum absolute error vs feedback", max(errors), flush=True)
    return records


def win(a, b):
    return (a > b).astype(float) + .5 * (a == b)


def signs(d, q, orientations):
    totals = [d[q == unit].sum() for unit in np.unique(q)]
    return np.mean(np.abs(orientations @ totals) >= abs(sum(totals)) - 1e-9)


def report(ed, records):
    grid = [[r for r in records if r["seed"] == s] for s in (-1, *SEEDS)]
    need(all([r["page"] for r in stream] == [r["page"] for r in grid[0]]
             for stream in grid), "page alignment")
    q = np.array([r["q"] for r in grid[0]])
    units = np.unique(q)
    need(len(units) == 16, "quire count")
    flips = np.array(list(itertools.product([-1, 1], repeat=16)), dtype=np.int8)
    summary, by_quire, by_seed, pairs = [], [], [], []
    for rule in RULES:
        values = np.array([[r[rule] for r in stream] for stream in grid])
        x = abs(values)
        true = win(x[:1], x[1:])
        fake = np.array([win(x[a+1], x[b+1]) for a, b in CONTROLS])
        a, b = true.mean(0), fake.mean(0)
        diff = a - b
        for i, stream in enumerate(grid[0]):
            pairs.append(dict(ed=ed, rule=rule, q=q[i], page=stream["page"],
                              original=a[i], control=b[i], difference=diff[i]))
        for u in units:
            keep = q == u
            by_quire.append(dict(ed=ed, rule=rule, q=u, n=keep.sum(), original=a[keep].mean(),
                                 control=b[keep].mean(), difference=diff[keep].mean()))
        for s in SEEDS:
            by_seed.append(dict(ed=ed, rule=rule, first="original", second=s,
                                accuracy=true[s].mean()))
        for k, (s, t) in enumerate(CONTROLS):
            by_seed.append(dict(ed=ed, rule=rule, first=s, second=t, accuracy=fake[k].mean()))
        primary = rule == "surprise"
        row = dict(ed=ed, rule=rule, pages=len(q), original_wins=true.sum(), original_pairs=true.size,
                   original=a.mean(), control_wins=fake.sum(), control_pairs=fake.size,
                   control=b.mean(), difference=diff.mean(), quire_wins=sum(a[q==u].mean()>.5 for u in units),
                   quire_diff_wins=sum(diff[q==u].sum()>1e-10 for u in units),
                   signed_real=values[0].mean(), signed_machine=values[1:].mean(),
                   abs_real=x[0].mean(), abs_machine=x[1:].mean(),
                   p_vs_half=signs(a-.5, q, flips) if primary else "",
                   p_vs_control=signs(diff, q, flips) if primary else "")
        print(ed, rule, *(round(row[key], 5) for key in ("original", "control", "difference")))
        summary.append(row)
    return dict(summary=summary, quires=by_quire, seeds=by_seed, pairs=pairs, pages=records)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare without writing")
    check = parser.parse_args().check
    all_rows = {}
    for ed in ("ZL", "IT"):
        for name, rows in report(ed, measure(ed)).items():
            all_rows.setdefault(name, []).extend(rows)
    for name, rows in all_rows.items():
        path = D / (name + ".tsv")
        if not check:
            write(path, rows)
            continue
        with path.open() as f:
            saved = csv.DictReader(f, delimiter="\t")
            for r, old in zip(rows, saved, strict=True):
                for key, value in r.items():
                    if isinstance(value, (float, np.floating)):
                        need(abs(value - float(old[key])) < 1e-6, f"mismatch {name} {key}")
                    else:
                        need(str(value) == old[key], f"mismatch {name} {key}")
    print("OK")


if __name__ == "__main__":
    main()
