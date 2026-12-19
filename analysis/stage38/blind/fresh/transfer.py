"""Run the frozen single-book reader on six paired conditions."""
from __future__ import annotations

import csv
import hashlib
from pathlib import Path
import random
import sys
from statistics import mean

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parent / "reader"))
import solo
import numpy as np

EXPECTED = "af6cf54754c299d4e6ec40e5daf96ef18336c3ee1a9a29e2280d590d4d6473ff"
N, HOLD = 106, 19
MODES = ("null", "direct", "order", "xor", "style", "shift")
CODES = ("direct", "order", "xor")


def labels(rng, n, ones, flips):
    shop = [0] * (n - ones) + [1] * ones
    rng.shuffle(shop)
    y = shop.copy()
    for j in (0, 1):
        for i in rng.sample([i for i, s in enumerate(shop) if s == j], flips):
            y[i] ^= 1
    assert sum(y) == ones
    return shop, y


def make(index):
    rng = random.Random(380061000 + index)
    shop, y = labels(rng, N, 72, 4)
    h, t = labels(rng, HOLD, 13, 1)
    shop += h
    y += t
    reverse = [1-s for s in h]
    for i in rng.sample([i for i, s in enumerate(h) if s], 7):
        reverse[i] = 1
    assert sum(reverse) == 13 and sum(a != b for a,b in zip(h,reverse)) == 12
    shifted = y[:N] + reverse

    syllables = [c+v for c in "bdfgklmnprstvz" for v in "aeiou"]
    vocab = rng.sample([a+b for a in syllables for b in syllables], 300)
    # Private alternatives for first/last positions and for the connector.
    begin, end, link = vocab[:2], vocab[2:4], vocab[4:6]
    common = vocab[6:20]
    blocks = [vocab[j:j+35] for j in range(20,300,35)]
    flip = rng.randrange(2)
    views = {name: [] for name in MODES}
    for i, (s, bit) in enumerate(zip(shop, y)):
        theme = rng.choice(blocks)
        lines = []
        for _ in range(rng.randint(5, 10)):
            words = [rng.choice(common if rng.random()<.30 else theme)
                     for _ in range(rng.randint(5, 9))]
            words[2] = link[0]
            lines.append(words)
        u = rng.randrange(2)
        lines[0][0] = begin[u]
        lines[-1][-1] = rng.choice(end)
        assert lines[0][0] != lines[0][1]
        group = f"A{i//4:02}" if i<N else f"B{(i-N)//4:02}"
        for mode in MODES:
            page = [line.copy() for line in lines]
            if mode == "direct":
                page[0][0] = begin[bit ^ flip]
            elif mode == "order":
                page[0][:2] = sorted(page[0][:2], reverse=bool(bit ^ flip))
            elif mode == "xor":
                page[-1][-1] = end[bit ^ flip ^ u]
            elif mode in ("style", "shift"):
                # No use of bit or shifted[i] in the text of either workshop.
                for line in page:
                    line[2] = link[s]
            text = " | ".join(" ".join(line) for line in page)
            views[mode].append(dict(book=f"F{index:02}", page=f"P{i+1:03}", group=group,
                                    label=str(bit) if i<N else "?", text=text))
    assert views["style"] == views["shift"]
    return views, shop, y, shifted


def structure_aware(mode, rows):
    """Known relevant locations and operation. Infer lexicon and polarity on train."""
    words = [r["text"].split() for r in rows]
    starts = sorted({w[0] for w in words[:N]})
    ends = sorted({w[-1] for w in words[:N]})
    def bit(w):
        if mode == "order":
            return int(w[0] > w[1])
        if mode == "direct":
            return starts.index(w[0])
        return starts.index(w[0]) ^ ends.index(w[-1])
    polarity = {bit(w)^int(r["label"]) for w,r in zip(words[:N],rows[:N])}
    assert len(polarity) == 1
    return [bit(w)^next(iter(polarity)) for w in words[N:]]


def write(name, rows):
    with (HERE/name).open("w", encoding="utf-8", newline="") as f:
        out = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter="\t", lineterminator="\n")
        out.writeheader()
        out.writerows(rows)


def run():
    assert hashlib.sha256(Path(solo.__file__).read_bytes()).hexdigest() == EXPECTED
    all_books, pages, endpoints = [], [], []
    for index in range(1,31):
        views, shop, y, shifted = make(index)
        features = [solo.features([r["text"] for r in views[m]]) for m in ("null", "order")]
        assert all(np.array_equal(a,b) for a,b in zip(*features))
        answers = {}
        for mode, rows in views.items():
            output, audit = answers[mode] = solo.predict(rows)
            assert [r[1] for r in output] == [r["page"] for r in rows[N:]]
            target = (shifted if mode == "shift" else y)[N:]
            oracle = structure_aware(mode, rows) if mode in CODES else [""]*HOLD
            assert mode not in CODES or target == oracle
            scores = np.array([float(r[3]) for r in output])
            guesses = np.array([r[2] for r in output])
            truth = np.array(target)
            ok = guesses == truth
            ba = mean(float(ok[truth==k].mean()) for k in (0,1))
            book = rows[0]["book"]
            all_books.append(dict(mode=mode, book=book, valid=audit[0], code=audit[1],
                                  hit=int(ok.sum()), accuracy=float(ok.mean()), balanced=ba,
                                  auc=float(solo.auc(truth,scores)), markers=audit[-1]))
            if mode == "xor":
                words = [r["text"].split() for r in rows[:N]]
                endpoints.append(dict(book=book, code=audit[1], markers=audit[-1],
                                      first=",".join(sorted({w[0] for w in words})),
                                      last=",".join(sorted({w[-1] for w in words}))))
            for j,row in enumerate(output):
                pages.append(dict(mode=mode, book=book, page=row[1], shop=shop[N+j],
                                  truth=target[j], guess=row[2], score=row[3], informed=oracle[j]))
        assert answers["null"] == answers["order"]
        assert answers["style"] == answers["shift"]
    summary = []
    for mode in MODES:
        books = [r for r in all_books if r["mode"]==mode]
        sums = {k:sum(r[k] for r in books) for k in ("valid", "code", "hit")}
        means = {k:f"{mean(r[k] for r in books):.6f}" for k in ("accuracy","balanced","auc")}
        summary.append(dict(mode=mode, books=len(books), pages=len(books)*HOLD, **sums, **means,
                            informed_hits=len(books)*HOLD if mode in CODES else ""))
    write("xor_words.tsv", endpoints)
    write("books.tsv", all_books)
    write("pages.tsv", pages)
    write("summary.tsv", summary)
    print((HERE/"summary.tsv").read_text(),end="")


if __name__ == "__main__":
    run()
