#!/usr/bin/env python3
"""Дополнительная диагностика после генерации. Использует ключ, хранить в private."""
import json

import numpy as np

from score import BOOKS_HASH, KEY_HASH, LABELS, PRIVATE, PUBLIC, require, rows, sha


def main():
    data = (PUBLIC / "books.jsonl").read_bytes()
    key = (PRIVATE / "key.tsv").read_bytes()
    require(sha(data) == BOOKS_HASH and sha(key) == KEY_HASH, "Изменены книги или ключ")
    truth = rows(key, ("id", "truth"))
    freq, classes, fold = [], [], []
    n = np.zeros(len(LABELS), dtype=int)
    for record in data.splitlines():
        b = json.loads(record)
        tokens = "".join(line for p in b["pages"] for par in p["paragraphs"] for line in par)
        freq.append([tokens.count(str(i)) / len(tokens) for i in range(4)])
        y = LABELS.index(truth[b["id"]]["truth"])
        classes.append(y)
        fold.append(n[y] % 6)
        n[y] += 1
    X, y, fold = map(np.asarray, (freq, classes, fold))
    # Для каждой из шести частей средние по классу считаем на остальных пяти.
    pred = np.full_like(y, -1)
    for f in range(6):
        train, test = fold != f, fold == f
        centers = np.array([X[train & (y == i)].mean(axis=0) for i in range(len(LABELS))])
        pred[test] = ((X[test, None] - centers) ** 2).sum(axis=2).argmin(axis=1)
    print(f'Частоты без порядка, ближайший центр, 6 частей — {(pred == y).sum()}/{len(y)}')


if __name__ == "__main__":
    main()
