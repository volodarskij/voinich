"""Determine word order using the adjacent-word rule in ../RULE.md."""

import csv
import hashlib
import json
from decimal import Decimal
from pathlib import Path


HERE = Path(__file__).resolve().parent
TOLERANCE = Decimal("1e-7")


def vote(body, table):
    words = body.split()
    forward = swapped = Decimal(0)
    for left, right in zip(words, words[1:]):
        if left == "-" or right == "-":
            continue
        forward += table[left[-1]][right[0]]
        swapped += table[right[-1]][left[0]]
    difference = forward - swapped
    if abs(difference) < TOLERANCE:
        return 0
    return 1 if difference > 0 else -1


def main():
    weights = json.loads((HERE / "weights.json").read_text(encoding="utf-8"),
                         parse_float=Decimal)
    with (HERE / "sample.tsv").open(encoding="utf-8", newline="") as source:
        rows = csv.DictReader(source, delimiter="\t")
        answers = [(row["id"], vote(row["body"], weights[row["code"]]))
                   for row in rows]

    output = HERE / "answer.tsv"
    with output.open("w", encoding="utf-8", newline="") as target:
        writer = csv.writer(target, delimiter="\t", lineterminator="\n")
        writer.writerow(("id", "vote"))
        writer.writerows(answers)
    print("SHA-256", hashlib.sha256(output.read_bytes()).hexdigest())
    print("Decisions", len(answers))
    print("Ties", sum(v == 0 for _, v in answers))


if __name__ == "__main__":
    main()
