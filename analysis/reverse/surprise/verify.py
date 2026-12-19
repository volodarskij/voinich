"""Recompute pair outcomes, quire tests and reference loss checks using only Python."""
from collections import defaultdict
import csv
import itertools
import math
from pathlib import Path

D = Path(__file__).resolve().parent


def read(name, ed):
    with (D / (name + ".tsv")).open() as f:
        return [r for r in csv.DictReader(f, delimiter="\t") if r["ed"] == ed]


def equal(a, b):
    if not math.isclose(float(a), float(b), abs_tol=1e-8, rel_tol=0.):
        raise ValueError(f"{a} differs from {b}")


def test(scores):
    count = 0
    observed = abs(sum(scores))
    for signs in itertools.product((-1, 1), repeat=len(scores)):
        count += abs(sum(s * v for s, v in zip(signs, scores))) >= observed
    return count / (2 ** len(scores))


def audit(ed):
    original = {r["page"]: r for r in read("../feedback/" + ed + "_pages", ed)
                if r["model"] == "feedback"}
    columns = ("kt", "pf", "oyq", "other", "end")
    pages = defaultdict(dict)
    for r in read("pages", ed):
        pid = r["page"]
        s = int(r["seed"])
        if s in pages[pid]:
            raise ValueError("duplicate seed")
        equal(r["n"], original[pid]["n"])
        if s == -1:
            equal(r["bits"], original[pid]["bits"])
        z = (float(r["bits"]) - float(r["entropy"])) / math.sqrt(float(r["variance"]))
        equal(z, r["surprise"])
        equal(sum(float(r[g]) ** 2 for g in columns), r["sum_sq"])
        pages[pid][s] = r
    equal(len(pages), 203)
    if any(set(versions) != set(range(-1, 6)) for versions in pages.values()):
        raise ValueError("missing version")
    summary = read("summary", ed)
    equal(len(summary), 7)
    for row in summary:
        rule = row["rule"]
        scores = defaultdict(list)
        for pid, versions in pages.items():
            def win(i, j):
                a, b = [abs(float(versions[k][rule])) for k in (i, j)]
                return 2 if a > b else int(a == b)
            # Integer numerators with denominator 12 per page.
            hit = sum(win(-1, j) for j in range(6))
            control = 2 * sum(win(j, j+1) for j in (0, 2, 4))
            scores[original[pid]["q"]].append((hit, control))
        equal(len(scores), 16)
        real = [sum(a - 6 for a, _ in vals) for vals in scores.values()]
        gap = [sum(a - b for a, b in vals) for vals in scores.values()]
        n = len(pages) * 12
        equal(row["original"], .5 + sum(real) / n)
        equal(row["control"], .5 + (sum(real) - sum(gap)) / n)
        equal(row["difference"], sum(gap) / n)
        equal(row["quire_wins"], sum(t > 0 for t in real))
        equal(row["quire_diff_wins"], sum(t > 0 for t in gap))
        if rule == "surprise":
            equal(row["p_vs_half"], test(real))
            equal(row["p_vs_control"], test(gap))
    print(ed, "203 pages, 7 rules, 2 exact quire checks OK")


if __name__ == "__main__":
    for edition in ("ZL", "IT"):
        audit(edition)
