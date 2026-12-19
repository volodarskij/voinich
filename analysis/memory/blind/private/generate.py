#!/usr/bin/env python3
"""Воспроизведение закрытой части испытания. Для сверки достаточно --check."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
PUBLIC = HERE.parent / "public"
BOOKS = PUBLIC / "books.jsonl"
KEY = HERE / "key.tsv"
COMMIT = PUBLIC / "key.sha256"
SEED = 0xd2a1601af9f06925e362f5db4c5b2f41
CLASSES = ("line", "paragraph", "page", "topic", "iid")
REPS = 12


def sha(blob):
    return hashlib.sha256(blob).hexdigest()


def stream(index, purpose):
    return np.random.Generator(np.random.PCG64([SEED, index, purpose]))


def book(index, truth, mode):
    # Структура, склонности автора, сами слова и ID используют разные потоки.
    bid = stream(index, 1).bytes(10).hex()
    layout = stream(index, 2)
    style = stream(index, 3)
    words = stream(index, 4)
    center = np.array([.31, .30, .11, .28])
    pi = .2 * center + .8 * style.dirichlet(12 * center)
    k = style.integers(12, 22) if mode == "strong" else style.integers(56, 97)
    eta = style.uniform(.84, .96)
    # Равномерные числа для выбора формы и веса, с запасом на максимум книги.
    draws = iter(words.random((8 * 6 * 6 * 6 * 9, 2)))
    pages = []
    memory = np.zeros(4, dtype=int)
    for topic in range(layout.integers(4, 9)):
        if truth == "topic":
            memory.fill(0)
        for _ in range(layout.integers(3, 7)):
            if truth == "page":
                memory.fill(0)
            paragraphs = []
            for _ in range(layout.integers(3, 7)):
                if truth == "paragraph":
                    memory.fill(0)
                lines = []
                for _ in range(layout.integers(3, 7)):
                    if truth == "line":
                        memory.fill(0)
                    labels = []
                    for _ in range(layout.integers(4, 10)):
                        u, importance = next(draws)
                        total = memory.sum()
                        p = pi + eta * (memory - total * pi) / (k + total)
                        token = min(3, int(np.searchsorted(p.cumsum(), u, side="right")))
                        labels.append(str(token))
                        if truth != "iid":
                            memory[token] += 1 + int(importance < .4) + int(importance < .2)
                    lines.append("".join(labels))
                paragraphs.append(lines)
            pages.append({"topic": topic, "paragraphs": paragraphs})
    data = {"id": bid, "pages": pages}
    record = (json.dumps(data, separators=(",", ":")) + "\n").encode("ascii")
    params = [bid, truth, "none" if truth == "iid" else mode,
              "-" if truth == "iid" else str(k), "-" if truth == "iid" else f"{eta:.12f}",
              *(f"{x:.12f}" for x in pi), sha(record)]
    return record, "\t".join(params) + "\n"


def generate():
    labels = [(t, m) for t in CLASSES for m in ("weak", "strong") for _ in range(REPS)]
    stream(0, 0).shuffle(labels)
    corpus, key = [], ["id\ttruth\tsignal\tk\teta\tpi0\tpi1\tpi2\tpi3\tbook_sha256\n"]
    for i, (truth, mode) in enumerate(labels):
        row, answer = book(i, truth, mode)
        corpus.append(row)
        key.append(answer)
    if len({r.split("\t", 1)[0] for r in key}) != len(key):
        raise ValueError("ID повторён")
    key = "".join(key).encode("ascii")
    return {BOOKS: b"".join(corpus), KEY: key, COMMIT: (sha(key) + "  key.tsv\n").encode("ascii")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--check", action="store_true", help="сверить байт в байт")
    action.add_argument("--write", action="store_true", help="создать данные в пустом комплекте")
    opt = parser.parse_args()
    blobs = generate()
    if opt.write:
        if any(p.exists() for p in blobs):
            raise SystemExit("Для генерации нужен пустой комплект. Для сверки выберите --check.")
        PUBLIC.mkdir(exist_ok=True)
        for p, blob in blobs.items():
            with p.open("xb") as f:
                f.write(blob)
    for p, blob in blobs.items():
        if p.read_bytes() != blob:
            raise SystemExit("Расхождение с генератором в " + p.name)
        print(sha(blob), p.name)


if __name__ == "__main__":
    main()
