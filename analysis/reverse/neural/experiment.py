"""Generate from masked layouts, then score held-out pages in a separate pass."""
import argparse
from collections import defaultdict
import hashlib
import json
import math

import numpy as np
import torch

from model import ABC, BOS, EOS, GAP, D, FOLDS, encode, locations, need, restore
from corpus import pages, layout, save, validate, read_book, write, OUT

SEEDS = range(6)
CHUNK = 128
EDITIONS = ("ZL", "IT")


@torch.inference_mode()
def simulate(net, blank, ed, fold):
    # No original words, lengths or held-out sequence encodings enter this function.
    paths = [list(locations(p)) for p in blank]
    for p, path in zip(blank, paths):
        need(p["q"] in FOLDS[fold], "wrong generation fold")
        need(all(w in ("", "*") for _, _, w, _ in path), "unmasked word in generator")
    lengths = np.array(list(map(len, paths)))
    n = len(paths)
    slots = np.zeros((n, lengths.max(), 9), dtype=np.int64)
    for j, path in enumerate(paths):
        for k, (_, _, w, flags) in enumerate(path):
            slots[j, k] = [BOS if w else GAP, *flags]

    # Every active row is one (seed, page) pair. All states start from zero.
    total = n * len(SEEDS)
    active = np.arange(total)
    current = np.zeros(total, dtype=np.int64)
    incoming = np.full(total, BOS, dtype=np.int64)
    rng = [np.random.default_rng([s, fold, EDITIONS.index(ed), 351]) for s in SEEDS]
    chunks = []
    state = None
    t = 0
    while active.size:
        if t % CHUNK == 0:
            draws = np.vstack([r.random((n, CHUNK)) for r in rng])
            output = np.full((total, CHUNK), GAP, dtype=np.uint8)
            chunks.append(output)
        page = active % n
        inputs = slots[page, current]
        gap = inputs[:, 0] == GAP
        inputs[~gap, 0] = incoming[~gap]
        x = torch.from_numpy(inputs).unsqueeze(0)
        logits, state = net(x, state)
        cdf = logits[0].double().softmax(-1).cumsum(-1).numpy()
        cdf[:, -1] = 1.
        chosen = (draws[active, t % CHUNK, None] >= cdf).sum(axis=1)
        need(not ((inputs[:, 0] == BOS) & (chosen == EOS)).any(), "empty generated word")
        chosen[gap] = GAP
        output[active, t % CHUNK] = chosen
        done = gap | (chosen == EOS)
        current += done
        incoming = np.where(done, BOS, chosen)
        keep = current < lengths[page]
        if not keep.all():
            active, current, incoming = active[keep], current[keep], incoming[keep]
            surviving = torch.from_numpy(np.flatnonzero(keep))
            state = tuple(a.index_select(1, surviving) for a in state)
        t += 1
        need(t < 100000, "generation stalled")

    results = [dict() for _ in SEEDS]
    for stream, seq in enumerate(np.hstack(chunks)):
        s, j = divmod(stream, n)
        p = blank[j]
        lines = [[""] * len(line["words"]) for line in p["lines"]]
        tokens = iter(seq.tolist())
        for row, col, w, _ in paths[j]:
            if w:
                letters = []
                for token in tokens:
                    if token == EOS:
                        break
                    letters.append(ABC[token])
                need(bool(letters), "missing generated word")
                lines[row][col] = "".join(letters)
            else:
                need(next(tokens) == GAP, "gap alignment error")
        results[s][p["id"]] = lines
    for book in results:
        validate(blank, book)
    return results


def generate(ed, check):
    template = layout(pages(ed))
    books = [dict() for _ in SEEDS]
    for k, letters in enumerate(FOLDS):
        blank = [p for p in template if p["q"] in letters]
        partial = simulate(restore(ed, k), blank, ed, k)
        for s in SEEDS:
            need(books[s].keys().isdisjoint(partial[s]), "duplicate page")
            books[s].update(partial[s])
        print(ed, letters, len(blank), "pages x 6", flush=True)
    records = []
    for s, book in enumerate(books):
        validate(template, book)
        if check:
            need(book == read_book(ed, "neural", s), "regeneration mismatch")
        else:
            save(ed, "neural", s, book)
        data = (OUT / ed / "neural" / f"{s:02}.json").read_bytes()
        ordered = {p["id"]: book[p["id"]] for p in template}
        raw = json.dumps(ordered, ensure_ascii=False, separators=(",", ":")) + "\n"
        need(data == raw.encode(), "book byte mismatch")
        records.append(dict(ed=ed, model="neural", seed=s, sha256=hashlib.sha256(data).hexdigest()))
    need(len({r["sha256"] for r in records}) == len(SEEDS), "duplicate simulated books")
    return records


@torch.inference_mode()
def score(ed):
    """Teacher-forced word likelihood on real pages. No state shared with simulation."""
    records = []
    for k, letters in enumerate(FOLDS):
        net = restore(ed, k)
        for p in pages(ed):
            if p["q"] not in letters:
                continue
            data = encode(p)
            x, y = data[:, :-1], data[:, -1]
            logits = net(x[:, None])[0][:, 0]
            is_letter = (y >= 0) & (y < EOS)
            is_end = y == EOS
            actual = [w for line in p["lines"] for w in line["words"] if w]
            need(is_end.sum() == len(actual), "word count")
            need(is_letter.sum() == sum(map(len, actual)), "letter count")
            need(not ((x[:, 0] == BOS) & is_end).any(), "empty training word")
            need(((x[:, 0] == GAP) == (y < 0)).all(), "misaligned gap")
            bits = -logits.double().log_softmax(-1) / math.log(2)
            def value(mask):
                return bits[mask, y[mask]].sum().item()
            a, b = value(is_letter), value(is_end)
            need(math.isfinite(a + b), "nonfinite loss")
            records.append(dict(ed=ed, model="neural", q=p["q"], page=p["id"], n=len(actual),
                                bits=a+b, letters=int(is_letter.sum()), symbol_bits=a, end_bits=b))
    need(len({r["page"] for r in records}) == len(records) == 203, "score coverage")
    return records


def aggregate(records):
    groups = defaultdict(list)
    for r in records:
        groups[r["ed"], r["q"]].append(r)
    results = []
    for (ed, q), subset in sorted(groups.items()):
        row = dict(ed=ed, model="neural", q=q)
        for name in ("n", "bits", "letters", "symbol_bits", "end_bits"):
            row[name] = sum(r[name] for r in subset)
        row["bits_per_word"] = row["bits"] / row["n"]
        results.append(row)
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare without rewriting data")
    check = parser.parse_args().check
    checksums = [r for ed in EDITIONS for r in generate(ed, check)]
    records = [r for ed in EDITIONS for r in score(ed)]
    for name, rows in [("loss", aggregate(records)), ("pages", records), ("books", checksums)]:
        path = D / (name + ".tsv")
        if check:
            import csv
            with path.open() as f:
                saved = list(csv.DictReader(f, delimiter="\t"))
            need(len(rows) == len(saved), "table length")
            for r, old in zip(rows, saved):
                for key, value in r.items():
                    if isinstance(value, float):
                        need(abs(value - float(old[key])) < 1e-6, "score mismatch")
                    else:
                        need(str(value) == old[key], "table mismatch " + key)
        else:
            write(path, rows)
    for ed in EDITIONS:
        subset = [r for r in records if r["ed"] == ed]
        total = sum(r["bits"] for r in subset)
        n = sum(r["n"] for r in subset)
        print(ed, n, "words", total, "bits", total / n, "bits per word")
    print("OK")


if __name__ == "__main__":
    main()
