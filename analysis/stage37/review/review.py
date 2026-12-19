"""Post hoc sensitivity analysis for prefix/all. Uses only iv.py and its two inputs."""
import csv
import hashlib
import re
import sys
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parent))
from iv import read

LEVEL = Fraction(1, 160)  # Use the original 0.05 / 8 as a comparison threshold.
MATCH = (("lang_length", True, True), ("length", False, True),
         ("lang", True, False), ("any", False, False))


def leaf(row):
    return int(re.match(r"f(\d+)", row.p)[1])


def held_out(n, experiment):
    key = f"pr37-f{n}" if experiment == "prefix" else f"switch37/{n}"
    return int(hashlib.sha256(key.encode("ascii")).hexdigest(), 16) % 3 != 0


def marked(x):
    return int(any(c in "ktpf" for c in x))


def index(rows):
    """Count every ordinary token occurrence, including line-final tokens."""
    bank = defaultdict(Counter)
    for row in rows:
        if row.kind != "P0" or held_out(leaf(row), "prefix"):
            continue
        for w in row.words[1:]:
            if not w:
                continue
            for head in (None, w[0]):
                for _, same_lang, same_size in MATCH:
                    key = (head, row.lang if same_lang else None,
                           min(5, len(w)) if same_size else None)
                    bank[key][marked(w)] += 1
    return bank


def eligible(rows):
    for row in rows:
        if row.kind == "P0" and row.start and held_out(leaf(row), "prefix"):
            w = row.words[0]
            if len(w) >= 2 and w[0] in "pf":
                yield row, w[1:]


def lookup(bank, row, x, keep_first):
    for tier, same_lang, same_size in MATCH:
        key = (x[0] if keep_first else None, row.lang if same_lang else None,
               min(5, len(x)) if same_size else None)
        counts = bank[key]
        n = counts[0] + counts[1]
        if n >= 10:
            break
    if n == 0:
        raise ValueError(f"No candidate for {row.name} {x}")
    return Fraction(counts[1], n), tier, n


def lower_tails(probabilities, y):
    # Exact integer coefficients of the generating polynomial for 0..y hits.
    # At fixed m, the lower tail is largest on the m smallest probabilities.
    coeff = [1] + [0] * y
    denominator = 1
    tails = [Fraction(1)]
    for p in sorted(probabilities):
        a, b = p.numerator, p.denominator
        for j in range(y, 0, -1):
            coeff[j] = (b - a) * coeff[j] + a * coeff[j - 1]
        coeff[0] *= b - a
        denominator *= b
        tails.append(Fraction(sum(coeff), denominator))
    return tails


def write(name, rows):
    with (HERE / name).open("w", encoding="utf-8", newline="") as fp:
        out = csv.DictWriter(fp, list(rows[0]), delimiter="\t", lineterminator="\n")
        out.writeheader()
        out.writerows(rows)


def summarize(book, targets, bank, keep_first, details):
    n = len(targets)
    half = (n + 1) // 2
    y = sum(marked(x) for row, x in targets)
    pools = [lookup(bank, row, x, keep_first) for row, x in targets]
    probs = [p for p, tier, count in pools]
    order = sorted(range(n), key=probs.__getitem__)
    smallest = set(order[:half])  # Ties in manuscript order, for display only.
    tiers = Counter(t for p, t, count in pools)
    tails = lower_tails(probs, y)
    model = "A_first" if keep_first else "A"
    if book == "ZL":
        for i, ((row, x), (p, tier, count)) in enumerate(zip(targets, pools)):
            details.append(dict(model=model, locus=row.name, word=row.words[0],
                                X=x, lang=row.lang, marked=marked(x), tier=tier,
                                pool=count, pool_marked=int(count*p),
                                prob=f"{float(p):.9f}", in_half=int(i in smallest)))
    return dict(book=book, model=model, N=n, Y=y, half=half,
                E_all=f"{float(sum(probs)):.6f}",
                E_half=f"{float(sum(probs[i] for i in smallest)):.6f}",
                p_all=f"{float(tails[n]):.9g}", p_half=f"{float(tails[half]):.9g}",
                upper=max(i for i, p in enumerate(tails) if p >= LEVEL),
                **{t: tiers[t] for t, _, _ in MATCH})


def main():
    zl = read("ZL", False)
    bank = index(zl)
    summary, details = [], []
    for book, rows in (("ZL", zl), ("ZL_join", read("ZL", True)), ("IT", read("IT", False))):
        targets = list(eligible(rows))
        for keep in (False, True):
            summary.append(summarize(book, targets, bank, keep, details))
    write("summary.tsv", summary)
    write("cases.tsv", details)
    counts = Counter(leaf(row) for row, x in eligible(zl))
    splits = [dict(leaf=f"f{n}", prefix_test=int(held_out(n, "prefix")),
                   switch_test=int(held_out(n, "switch")), prefix_targets=counts[n])
              for n in sorted({leaf(row) for row in zl if row.kind == "P0"})]
    write("splits.tsv", splits)
    for r in summary:
        print(r["book"], r["model"], f'N={r["N"]} Y={r["Y"]} E={r["E_all"]}',
              f'p_half={r["p_half"]} upper={r["upper"]}')
    print("Leaf counts (prefix_test, switch_test)",
          dict(sorted(Counter((r["prefix_test"], r["switch_test"]) for r in splits).items())))


if __name__ == "__main__":
    main()
