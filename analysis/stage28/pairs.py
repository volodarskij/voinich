"""Paired e/o context probe using stage 27's fixed page and template list."""
import csv
from pathlib import Path

TABLE = Path(__file__).resolve().parents[1] / 'stage27/masked/counterexamples.tsv'


def build(lines):
    """Return (quire, page, mask, original1, original2, swapped1, swapped2).

    Choose the first e form and the first o form in that transcription's page
    order, ignoring the table's locus columns. The e line is always first.
    For a shared line the second line in both conditions is the empty tuple.
    Score both lines symmetrically and use only cases in the held-out quires.
    """
    first = {}
    for i, (_, page, words) in enumerate(lines):
        for j, word in enumerate(words):
            first.setdefault((page, word), (i, j))

    cases = []
    with TABLE.open(encoding='utf-8', newline='') as stream:
        for row in csv.DictReader(stream, delimiter='\t'):
            page, mask = row['page'], row['mask']
            try:
                i, u = first[page, row['e']]
                j, v = first[page, row['o']]
            except KeyError as exc:
                raise ValueError(f'Missing page or word {exc} in input corpus') from exc
            quire, _, a = lines[i]
            b = () if i == j else lines[j][2]
            x = list(a)
            y = x if i == j else list(b)
            x[u], y[v] = y[v], x[u]
            cases.append((quire, page, mask, a, b, tuple(x), () if i == j else tuple(y)))
    return cases
