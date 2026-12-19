"""Blind guesses from adjacent words. Run with python3 read.py (NumPy)."""
import csv
from collections import defaultdict
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / 'packet'
REPS = 4999
SEED = 351212


def load(name):
    groups = defaultdict(list)
    with (DATA / name).open(encoding='utf-8', newline='') as stream:
        table = csv.reader(stream, delimiter='\t')
        assert next(table) == ['batch', 'set', 'item', 'left', 'form', 'right']
        for batch, package, item, left, form, right in table:
            groups[batch].append((left, right, form, package))
    return groups


def features(word):
    # All comparisons are case sensitive. Type and length distinguish features.
    yield ('word', word), 0.50
    for length in range(1, 4):
        yield ('start', length, word[:length]), 0.175 / 3
        yield ('end', length, word[-length:]), 0.175 / 3
    for i in range(len(word) - 1):
        yield ('pair', word[i:i + 2]), 0.10 / (len(word) - 1)
    yield ('length', len(word)), 0.05


def index_words(strings):
    unique = {}
    ids = np.array([unique.setdefault(w, len(unique)) for w in strings])
    index = {}
    source, feature, weight = [], [], []
    for word, idx in unique.items():
        for key, w in features(word):
            source.append(idx)
            feature.append(index.setdefault(key, len(index)))
            weight.append(w)
    return ids, np.asarray(source), np.asarray(feature), np.asarray(weight)


def score_side(words, y, folds, nfolds, rng):
    n, m = len(y), len(words) - len(y)
    if nfolds < 2:
        return np.zeros(4), 0.0
    x, src, feat, wt = index_words(words)
    dim = 1 + x.max()
    oof = np.empty((n, 4))
    test = np.zeros((m, 4))
    for fold in range(nfolds):
        held = folds == fold
        fit = ~held
        word_class = np.bincount(4 * x[:n][fit] + y[fit],
                                 minlength=dim * 4).reshape(-1, 4)
        prior = word_class.sum(axis=0) / fit.sum()
        counts = np.stack([np.bincount(feat, weights=col[src])
                           for col in word_class.T], axis=1)
        ratio = (counts / prior + 4) / (counts.sum(axis=1, keepdims=True) + 4)
        values = np.log(ratio).clip(-2, 2)
        predicted = np.stack([np.bincount(src, weights=wt * col[feat])
                              for col in values.T], axis=1)
        oof[held] = predicted[x[:n][held]]
        test += predicted[x[n:]] / nfolds
    center = oof.mean(axis=0)
    se = oof.std(axis=0, ddof=1) / np.sqrt(m)
    se[se < 1e-14] = np.inf
    z = (test.mean(axis=0) - center) / se
    null = oof[rng.integers(0, n, size=(REPS, m))].mean(axis=1)
    null_max = ((null - center) / se).max(axis=1)
    confidence = 1 - (1 + np.sum(null_max >= z.max())) / (1 + REPS)
    return z, confidence


def evaluate(batch, train, test):
    assert {row[3] for row in train} == {'-'}
    assert {row[2] for row in test} == {'?'}
    package, = {row[3] for row in test}
    forms = sorted({row[2] for row in train})
    assert len(forms) == 4
    y = np.array([forms.index(row[2]) for row in train])
    nfolds = min(5, np.bincount(y).min())
    rng = np.random.default_rng(SEED)
    folds = np.empty_like(y)
    for cls in range(4):
        members = np.flatnonzero(y == cls)
        folds[rng.permutation(members)] = np.arange(len(members)) % nfolds
    results = []
    for side in range(2):
        words = [row[side] for row in train + test]
        z, conf = score_side(words, y, folds, nfolds, rng)
        best = forms[z.argmax()]
        guess = best if conf >= 0.95 else '-'
        results.append((guess, best, f'{conf:.4f}', f'{z.max():.4f}',
                        f'{np.sort(z)[-2]:.4f}'))
    return (batch, package, *results[0], *results[1], len(train), len(test))


def main():
    train, test = load('train.tsv'), load('test.tsv')
    assert train.keys() == test.keys()
    with (HERE / 'guesses.tsv').open('w', encoding='utf-8', newline='') as stream:
        table = csv.writer(stream, delimiter='\t', lineterminator='\n')
        table.writerow(['batch', 'set', 'guess', 'best', 'confidence', 'z', 'z2',
                        'right_guess', 'right_best', 'right_confidence', 'right_z',
                        'right_z2', 'n_train', 'n_test'])
        for batch in sorted(test):
            table.writerow(evaluate(batch, train[batch], test[batch]))


if __name__ == '__main__':
    main()
