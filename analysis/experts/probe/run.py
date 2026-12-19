"""Проверка положения скрытого знака. Параметры зафиксированы в PLAN.md."""
import argparse
import csv
from dataclasses import dataclass
import hashlib
import itertools
import os
from pathlib import Path
import re

os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
os.environ["MKL_NUM_THREADS"] = "1"
import numpy as np


HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "data"
OUT = HERE.parent / "out"
SEEDS = (173, 521, 937)
ROLES = ("start", "inside", "end")
SIDES = ("fwd", "rev", "both")
WINDOWS = [(0, 0)] + [(l, r) for k in range(1, 4) for l, r in ((k, 0), (0, k), (k, k))]
LN2 = np.log(2.0)
RIDGE = 0.001
SMOOTH = 12
NFOLDS = 5


@dataclass
class Sample:
    lines: int
    length: int
    indices: np.ndarray
    y: np.ndarray
    folio: np.ndarray
    window: np.ndarray


def select(rows):
    """Нулевой байт обозначает край строки. Каждый столбец идёт от центра к краю."""
    indices, y, folios, windows = [], [], [], []
    offset = 0
    for row in rows:
        folio = re.fullmatch(r"(f\d+)[rv]\d*", row["id"].split(".")[0]).group(1)
        words = row["words"].split()
        assert len(words) == len(row["cuts"]) + 1 and set(row["cuts"]) <= set(".,")
        text = "".join(words).encode("ascii")
        padded = bytes(3) + text + bytes(3)
        pos = 0
        for j, word in enumerate(words):
            n = len(word)
            if 0 < j < len(words) - 1 and n >= 3:
                for i in range(pos, pos+n):
                    indices.append(offset + i)
                    y.append(0 if i == pos else 2 if i == pos+n-1 else 1)
                    folios.append(folio)
                    windows.append(padded[i:i+3][::-1] + padded[i+4:i+7])
            pos += n
        offset += len(text)
    window = np.frombuffer(b"".join(windows), dtype=np.uint8).reshape(-1, 2, 3)
    return Sample(len(rows), offset, np.array(indices), np.array(y), np.array(folios), window)


def read_rows(path):
    with path.open(encoding="utf8", newline="") as stream:
        return list(csv.DictReader(stream, delimiter="\t"))


def sample(name):
    rows = read_rows(DATA / (name + "_gold.tsv"))
    plain = read_rows(DATA / (name + ".tsv"))
    assert len(set(r["id"] for r in rows)) == len(rows)
    assert [(r["id"], r["words"].replace(" ", "")) for r in rows] == [
        (r["id"], r["text"]) for r in plain]
    return select(rows)


def features(gate):
    logg = np.log(np.maximum(gate, 1e-8))
    return np.column_stack((gate, logg - logg.mean(axis=1, keepdims=True)))


def gates(name, rows):
    banks = []
    text = [r["text"] for r in read_rows(DATA / (name + ".tsv"))]
    lengths = np.array(list(map(len, text)))
    starts = lengths.cumsum() - lengths
    for side in SIDES[:2]:
        for seed in SEEDS:
            path = OUT / f"{name}_{side}_{seed}.npz"
            with np.load(path) as z:
                g = np.asarray(z["gate"], dtype=float)
                assert np.array_equal(z["lengths"], lengths), path
            # В исходном порядке у rev одинаковы позиции в конце строки.
            # Проверяем равенство весов при совпадении всего прочитанного начала.
            for i in range(4):
                context = [s[:i] if side == "fwd" else s[len(s)-i:] for s in text]
                _, first, inv = np.unique(context, return_index=True, return_inverse=True)
                take = starts + i if side == "fwd" else starts + lengths - 1 - i
                use = lengths > i
                assert np.allclose(g[take[use]], g[take[first[inv[use]]]], atol=2e-5), path
            assert g.shape == (rows.length, 4), (path, g.shape, rows.length)
            assert np.all(np.isfinite(g)) and np.min(g) >= 0 and np.max(g) <= 1
            assert np.allclose(g.sum(1), 1, atol=1e-3), path
            banks.append(features(g[rows.indices]))
    return np.column_stack(banks)


def folds(folios):
    return np.array([int(hashlib.sha256(f.encode()).hexdigest(), 16) % NFOLDS for f in folios])


def contexts(window):
    """Только равенства ключей. Нет частот или меток теста."""
    left, right = np.zeros((2, len(window), 4), dtype=np.int64)
    for side, digits in enumerate((left, right)):
        for i in range(3):
            digits[:, i+1] = digits[:, i] * 256 + window[:, side, i]
    grid = {}
    for l in range(4):
        for r in range(4):
            code = (left[:, l] << 24) + right[:, r]
            _, first, inverse = np.unique(code, return_index=True, return_inverse=True)
            grid[l, r] = (first, inverse)
    return grid


def conditional(grid, values, train):
    """Средние и частоты на обучающих листах с рекурсивным сглаживанием."""
    means = {}
    for (l, r), (first, ids) in grid.items():
        if l + r == 0:
            total = values[train].sum(axis=0)
            mean = total / len(train)
            mean[:3] = (total[:3] + 1) / (len(train) + 3)
            means[l, r] = mean[None]
            continue
        parent = []
        if l:
            parent.append((l-1, r))
        if r:
            parent.append((l, r-1))
        sums = np.zeros((len(first), values.shape[1]))
        for shorter in parent:
            sums += means[shorter][grid[shorter][1][first]]
        sums *= SMOOTH / len(parent)
        labels = ids[train]
        counts = np.bincount(labels, minlength=len(first))
        for j, col in enumerate(values.T):
            sums[:, j] += np.bincount(labels, col[train], minlength=len(first))
        means[l, r] = sums / (counts[:, None] + SMOOTH)
    return means


def crossfit(grid, x, y_train, folios_train):
    """Прибавляем поправку к прогнозу, полученному без меток данного листа."""
    values = np.column_stack((np.eye(3)[y_train], x[:len(y_train)]))
    fold = folds(folios_train)
    result = {k: np.empty((len(x), values.shape[1])) for k in WINDOWS}
    for b in range(NFOLDS+1):
        ix = np.flatnonzero(fold != b)
        holdout = (np.flatnonzero(fold == b) if b < NFOLDS else
                   np.arange(len(y_train), len(x)))
        assert len(ix) > 0 and len(holdout) > 0
        means = conditional(grid, values, ix)
        for k, array in result.items():
            array[holdout] = means[k][grid[k][1][holdout]]
        del means
    for array in result.values():
        assert np.allclose(array[:, :3].sum(1), 1) and np.all(array[:, :3] > 0)
        array[:, :3] = np.log(array[:, :3])
        array[:, 3:] = x - array[:, 3:]
    return result


def logprob(logits):
    z = logits - logits.max(axis=1, keepdims=True)
    return z - np.log(np.exp(z).sum(axis=1, keepdims=True))


def fit(x, y, offset):
    """L-BFGS с поиском шага Армихо. Последний столбец x — константа."""
    row = np.arange(len(y))

    def fg(w):
        beta = w.reshape(x.shape[1], 3)
        z = logprob(offset + x @ beta)
        objective = -z[row, y].mean() + (RIDGE/2) * np.square(beta[:-1]).sum()
        grad = np.exp(z)
        grad[row, y] -= 1
        g = x.T @ grad / len(y)
        g[:-1] += RIDGE * beta[:-1]
        return objective, g.ravel()

    w = np.zeros(x.shape[1] * 3)
    value, grad = fg(w)
    history = []
    iteration = 0
    while iteration < 100 and np.max(np.abs(grad)) > 1e-7:
        direction = grad.copy()
        factors = []
        for s, t, rho in reversed(history):
            alpha = rho * (s @ direction)
            factors.append(alpha)
            direction -= alpha * t
        if history:
            s, t, _ = history[-1]
            direction *= (s @ t) / (t @ t)
        for (s, t, rho), alpha in zip(history, reversed(factors)):
            direction += s * (alpha - rho * (t @ direction))
        slope = direction @ grad
        assert slope > 0
        step = 1.0
        while True:
            trial = w - step * direction
            loss, g = fg(trial)
            if loss <= value - 1e-4 * step * slope:
                break
            step *= 0.5
            assert step > 1e-12
        s, t = trial - w, g - grad
        if s @ t > 1e-16:
            history.append((s, t, 1.0 / (s @ t)))
            history = history[-12:]
        iteration += 1
        value, grad, w = loss, g, trial
    return w.reshape(x.shape[1], 3), iteration, np.max(np.abs(grad))


def predict(array, cols, y_train):
    n = len(y_train)
    raw = array[:, 3:][:, cols]
    sd = np.maximum(raw[:n].std(axis=0), 1e-4)
    x = np.column_stack((np.clip(raw / sd, -8, 8), np.ones(len(raw))))
    base = array[:, :3]
    beta, steps, gradient = fit(x[:n], y_train, base[:n])
    return base[n:], logprob(base[n:] + x[n:] @ beta), steps, gradient


def matching(logp, y, group):
    """Средний выигрыш против всех перестановок в группе. Одиночки дают ноль."""
    _, ix, counts = np.unique(group, return_inverse=True, return_counts=True)
    avg = np.column_stack([np.bincount(ix, col) / counts for col in logp.T])
    benefit = (logp[np.arange(len(y)), y] - avg[ix, y]) / LN2
    return benefit, counts[ix] > 1


def bootstrap(folio):
    _, group, counts = np.unique(folio, return_inverse=True, return_counts=True)
    m = len(counts)
    draws = np.random.default_rng(1701).multinomial(m, [1 / m] * m, size=5000)
    denom = draws @ counts

    def interval(delta):
        sums = np.bincount(group, delta)
        return np.quantile((draws @ sums) / denom, [0.025, 0.975])
    return group, interval


def scores(y, logp):
    pred = np.argmax(logp, axis=1)
    confusion = np.bincount(y * 3 + pred, minlength=9).reshape(3, 3)
    actual, forecast = confusion.sum(1), confusion.sum(0)
    hit = confusion.diagonal()
    f1 = 2 * hit / np.maximum(actual + forecast, 1)
    precision = hit / np.maximum(forecast, 1)
    recall = hit / np.maximum(actual, 1)
    role_scores = list(zip(ROLES, actual, forecast, precision, recall, f1))
    return (y == pred).mean(), f1.mean(), role_scores


def write(name, header, rows):
    with (HERE / (name + ".tsv")).open("w", encoding="utf8", newline="") as stream:
        writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
        writer.writerow(header.split())
        for row in rows:
            writer.writerow([f"{v:.9g}" if isinstance(v, (float, np.floating)) else v for v in row])


def evaluate(edition, tables):
    train = sample(edition + "_train")
    test = sample(edition + "_test")
    assert set(train.folio).isdisjoint(test.folio)
    for name, rows in (("train", train), ("test", test)):
        tables["sample"].append([edition, name, rows.lines, len(set(rows.folio)), rows.length,
                                 len(rows.y), *np.bincount(rows.y, minlength=3)])
    x = np.vstack((gates(edition + "_train", train), gates(edition + "_test", test)))
    grid = contexts(np.vstack((train.window, test.window)))
    arrays = crossfit(grid, x, train.y, train.folio)
    group, interval = bootstrap(test.folio)
    y = test.y
    row = np.arange(len(y))
    bank = np.arange(x.shape[1]).reshape(2, len(SEEDS), 8)
    for k in range(4):
        for side, key, banks in zip(SIDES, ((k, 0), (0, k), (k, k)),
                                    (bank[:1], bank[1:], bank)):
            ids = grid[key][1][len(train.y):]
            groups = (("folio", ids * (group.max()+1) + group), ("all_T", ids))
            for seed in (("all",) + SEEDS if k == 3 else ("all",)):
                cols = banks if seed == "all" else banks[:, SEEDS.index(seed)]
                index = [edition, side, k, seed]
                baseline, fitted, steps, gradient = predict(arrays[key], cols.ravel(), train.y)
                loss0, loss = -baseline[row, y] / LN2, -fitted[row, y] / LN2
                diff = loss0 - loss
                acc0, f10, stats0 = scores(y, baseline)
                acc, f1, stats = scores(y, fitted)
                for method, stats_group in (("local", stats0), ("gate", stats)):
                    for one in stats_group:
                        tables["roles"].append([*index, method, *one])
                tables["metrics"].append([*index, len(y), loss0.mean(), loss.mean(), diff.mean(),
                                          *interval(diff), acc0, acc, f10, f1, steps, gradient])
                for label, matching_ids in groups:
                    delta, mask = matching(fitted, y, matching_ids)
                    ci = interval(delta) if label == "folio" else ("", "")
                    tables["permutation"].append([*index, label, mask.sum(), mask.mean(),
                                                  delta.mean(), *ci, delta[mask].mean()])
                print(*index, f"gain={diff.mean():.6f}, steps={steps}, grad={gradient:.3g}",
                      flush=True)


def selftest():
    rows = [{"id": "f2r2.1", "words": "a bcd xy efgh i", "cuts": ".,.."},
            {"id": "f2v.1", "words": "k lmn p", "cuts": ".."}]
    ex = select(rows)
    assert ex.indices.tolist() == [1, 2, 3, 6, 7, 8, 9, 12, 13, 14]
    assert ex.y.tolist() == [0, 1, 2, 0, 1, 1, 2, 0, 1, 2]
    assert set(ex.folio) == {"f2"}
    assert ex.window[0].tobytes() == b"a\0\0cdx"
    assert ex.window[3].tobytes() == b"yxdfgh"
    assert ex.window[-1].tobytes() == b"mlkp\0\0"
    altered = select([dict(rows[0], words="a bcd xy zfgh i"), rows[1]])
    assert np.array_equal(altered.window[3], ex.window[3])
    grid = contexts(np.vstack((ex.window, altered.window)))
    for key, (_, ids) in grid.items():
        assert ids[3] == ids[3+len(ex.y)]
        if key[0] >= 1:
            assert ids[4] != ids[4+len(ex.y)]
        if key[1] >= 3:
            assert ids[2] != ids[2+len(ex.y)]
    y = np.array([0, 1, 1, 2])
    rng = np.random.default_rng(173)
    logp = logprob(rng.normal(size=(4, 3)))
    delta, mask = matching(logp, y, np.array([1, 1, 1, 2]))
    brute = [np.mean(logp[np.arange(4), y] - logp[list(perm)+[3], y]) / LN2
             for perm in itertools.permutations(range(3))]
    assert np.isclose(delta.mean(), np.mean(brute)) and mask.tolist() == [True]*3 + [False]
    # Признаки содержат специально подставленную роль либо полностью постоянны.
    n = 1200
    fake = np.zeros((n*2, 2, 3), dtype=np.uint8)
    fake[:, 0, 0] = rng.integers(1, 4, n*2)
    folio = [f"f{i//12}" for i in range(n)]
    classes = np.tile(np.arange(3), 2*n//3)
    x = features(np.eye(4)[classes] * 0.8 + 0.05)
    task = contexts(fake)
    for signal in (True, False):
        data = x if signal else np.zeros_like(x)
        forecasts = crossfit(task, data, classes[:n], folio)
        base, fitted, _, _ = predict(forecasts[3, 3], np.arange(8), classes[:n])
        gain = (fitted - base)[np.arange(n), classes[n:]].mean() / LN2
        if signal:
            assert gain > 1.4 and np.all(fitted.argmax(1) == classes[n:])
        else:
            assert abs(gain) < 0.01
    print("selftest OK", flush=True)


def write_coverage():
    """Дополнительная описательная сводка после основного опыта. Без подбора."""
    table = []
    for edition in ("ZL", "IT"):
        train = sample(edition + "_train")
        test = sample(edition + "_test")
        n = len(train.y)
        grid = contexts(np.vstack((train.window, test.window)))
        _, folio = np.unique(test.folio, return_inverse=True)
        for k in range(1, 4):
            for side, key in zip(SIDES, ((k, 0), (0, k), (k, k))):
                first, ids = grid[key]
                count = np.bincount(ids[:n], minlength=len(first))[ids[n:]]
                for scope, group in (("folio", ids[n:] * (folio.max()+1) + folio),
                                     ("all_T", ids[n:])):
                    _, ix, sizes = np.unique(group, return_inverse=True, return_counts=True)
                    low = np.full(len(sizes), 3)
                    high = np.full(len(sizes), -1)
                    np.minimum.at(low, ix, test.y)
                    np.maximum.at(high, ix, test.y)
                    table.append([edition, side, k, scope, len(test.y), (count == 0).mean(),
                                  (sizes[ix] > 1).mean(), (low[ix] != high[ix]).mean()])
    write("coverage", "edition side k scope n unseen_train share_matched share_mixed_roles", table)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args()
    selftest()
    if args.selftest:
        return
    header = {
        "sample": "edition split lines folios n_chars n_scored start inside end",
        "metrics": "edition side k seed n bits_local bits_gate gain_bits lo95 hi95 "
                   "acc_local acc_gate macro_f1_local macro_f1_gate steps grad_inf",
        "roles": "edition side k seed model role actual predicted precision recall f1",
        "permutation": "edition side k seed scope n_matched share_matched gain_bits lo95 hi95 "
                       "gain_bits_matched",
    }
    tables = {name: [] for name in header}
    for ed in ("ZL", "IT"):
        evaluate(ed, tables)
    for name, rows in tables.items():
        write(name, header[name], rows)
    write_coverage()


if __name__ == "__main__":
    main()
