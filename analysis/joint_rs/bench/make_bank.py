"""Rebuild samples and sealed key with Python 3. Run only after freezing predictions."""
import csv
import hashlib
import json
from pathlib import Path
import random
from string import ascii_lowercase as ABC

HERE = Path(__file__).resolve().parent
CORPUS = HERE.parents[1] / "delta63"
FAMILIES = ["west.", "recipe.", "heb.", "herb."]
RULES = ["plain", "line", "position", "parity"]
RNG = random.Random(0x6f1f3db9ffb36bea5f8e297e)
N, CUT = 96, 60


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_corpus():
    with (CORPUS / "out/catalog.tsv").open(encoding="utf8") as f:
        meta = list(csv.DictReader(f, delimiter="\t"))
    lines = (CORPUS / "corpus/book.txt").read_text("ascii").splitlines()
    books = {}
    for row, line in zip(meta, lines, strict=True):
        assert row["source"] not in books and set(line) <= set(ABC)
        assert int(row["letters"]) == len(line) and row["sha256"] == digest(line.encode())
        books[row["source"]] = line
    return books


def coord(i, rule):
    return {"plain": 0, "line": i // 12, "position": i, "parity": i % 2}[rule]


def consistent(tokens, text, rule, step):
    code = {}
    for i, token in enumerate(tokens):
        base = (ABC.index(text[i]) - step * coord(i, rule)) % 26
        if code.setdefault(token, base) != base:
            return False
    return True


def encode(text, rule, step):
    # Each base letter independently chooses among 1 to 3 opaque code words.
    # Reassign the codebook for each sample. No lexical ordering leaks the base.
    labels = RNG.sample(range(26**3), 26 * 3)
    codes = {v: [ABC[k // 676] + ABC[k // 26 % 26] + ABC[k % 26]
                 for k in labels[3*v:3*v+RNG.randint(1, 3)]] for v in range(26)}
    return [RNG.choice(codes[(ABC.index(c) - step * coord(i, rule)) % 26])
            for i, c in enumerate(text)]


def main():
    books = read_corpus()
    joined = "\n".join(books.values())
    pools = []
    for family in FAMILIES:
        long_books = sorted((name for name in books if name.startswith(family)),
                            key=lambda name: -len(books[name]))[:12]
        pools.append(RNG.sample(long_books, len(long_books)))
    # Balanced rotation. Every main rule occurs in both directions.
    jobs = [("source", (r + j) % 4, RULES[r], (-1)**j)
            for r in range(4) for j in range(3)]
    jobs += [("splice60", 0, "line", -1), ("splice60", 1, "position", 1),
             ("splice60", 3, "plain", 1), ("shuffle", 2, "parity", -1),
             ("blocks", 1, "position", -1)]
    RNG.shuffle(jobs)
    samples, answers = {}, {}
    for kind, family, rule, direction in jobs:
        book = pools[family].pop()
        s = books[book]
        step = 0 if rule == "plain" else RNG.choice([k for k in range(1, 26) if k != 13])
        donor = pools[(family + 1) % 4].pop() if kind == "splice60" else None
        for _ in range(500):
            offset = RNG.randrange(len(s)-N+1)
            original = s[offset:offset+N][::direction]
            if sum(joined.count(x) for x in [original[:CUT], original[:CUT][::-1]]) != 1:
                continue
            text = original
            extra = {}
            if kind == "splice60":
                # Record full-window anchor for the authentic prefix, also in reverse.
                k = RNG.randrange(len(books[donor])-(N-CUT)+1)
                text = original[:CUT] + books[donor][k:k+N-CUT]
                extra = {"suffix_book": donor, "suffix_offset0": k, "cut": CUT}
            elif kind == "shuffle":
                text = "".join(RNG.sample(original, N))
            elif kind == "blocks":
                blocks = [original[j:j+12] for j in range(0, N, 12)]
                RNG.shuffle(blocks)
                text = "".join(blocks)
            if kind != "source" and (text in joined or text[::-1] in joined):
                continue
            tokens = encode(text, rule, step)
            seen = set(tokens[:CUT])
            if CUT - len(seen) < 14 or len(seen.intersection(tokens[CUT:])) < 8:
                continue
            assert consistent(tokens, text, rule, step)
            fits = [(r, k) for r in RULES for k in (range(1) if r == "plain" else range(1, 26))
                    if consistent(tokens[:CUT], text, r, k)]
            if fits != [(rule, step)]:
                continue
            if kind != "source" and consistent(tokens, original, rule, step):
                continue
            sid = "s%08x" % RNG.getrandbits(32)
            assert sid not in samples
            samples[sid] = [tokens[i:i+12] for i in range(0, N, 12)]
            answers[sid] = dict(kind=kind, book=book, offset0=offset, direction=direction,
                                rule=rule, step=step, text=text, **extra)
            break
        else:
            raise RuntimeError("Sampling failed")
    for name, obj in [("samples.json", samples), ("answers.json", answers)]:
        data = (json.dumps(obj, sort_keys=True, indent=2) + "\n").encode()
        (HERE / name).write_bytes(data)
        print(digest(data), name)


if __name__ == "__main__":
    main()
