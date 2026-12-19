"""Agreement of four-way gates. See PLAN.md for the fixed analysis."""
import csv
import hashlib
import io
from itertools import combinations, permutations, product
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
BOOKS = ('ZL', 'IT')
SEEDS = (173, 521, 937)
DIRECTIONS = ('fwd', 'rev')
MODELS = tuple(product(BOOKS, SEEDS))
PAIRS = tuple(combinations(MODELS, 2))
METRICS = 'A E excess kappa E1 excess1 soft_corr'.split()


def require(ok, why):
    if not ok:
        raise ValueError(why)


def write(path, rows):
    with path.open('w', encoding='utf8', newline='') as stream:
        writer = csv.DictWriter(stream, rows[0], delimiter='\t', lineterminator='\n')
        writer.writeheader()
        writer.writerows({k: ('' if not np.isfinite(v) else f'{v:.9f}')
                          if isinstance(v, (float, np.floating)) else v
                          for k, v in row.items()} for row in rows)


def read(path, manifest):
    data = path.read_bytes()
    manifest.append(dict(file=path.name, sha256=hashlib.sha256(data).hexdigest()))
    return data


def page(key):
    return key.rsplit('.', 1)[0]


class Lines:
    def __init__(self, data):
        self.text, self.offset, self.n = {}, {}, 0
        for r in csv.DictReader(io.StringIO(data.decode('utf8')), delimiter='\t'):
            key, x = r['id'], r['text']
            require(key and key not in self.text and x and not any(
                c.isspace() or c in '.,\0' for c in x), f'Invalid line {key}')
            self.text[key] = x
            self.offset[key] = self.n
            self.n += len(x)
        require(self.n, 'Empty input')
        self.pages = set(map(page, self.text))

    def previous(self, direction):
        return np.array(list(''.join(
            '\0' + x[:-1] if direction == 'fwd' else x[1:] + '\0'
            for x in self.text.values())), dtype='U1')

    def subset(self, ids):
        return np.array([i for k in ids for i in range(
            self.offset[k], self.offset[k] + len(self.text[k]))], dtype=int)


def common(lines):
    z, t = (lines[b] for b in BOOKS)
    keys = [k for k, x in z.text.items() if x == t.text.get(k)]
    require(keys, 'No exact matches')
    return {b: lines[b].subset(keys) for b in BOOKS}, len(keys), len(set(map(page, keys)))


def changed(lines, addresses, direction):
    # Only six initial columns contain indices and alignment metadata.
    z, t = (lines[b] for b in BOOKS)
    indices = {b: [] for b in BOOKS}
    keys = set()
    data = iter(addresses.decode('utf8').splitlines())
    require(next(data).split('\t')[:6] == 'group near_edit ZL pos_ZL IT pos_IT'.split(),
            'Unexpected alignment fields')
    for row in data:
        if not row.startswith('edited\t'):
            continue
        _, _, a, i, b, j = row.split('\t', 6)[:6]
        x, y, i, j = z.text[a], t.text[b], int(i), int(j)
        require(page(a) == page(b) and x != y and 3 <= i <= len(x)-3 and
                3 <= j <= len(y)-3 and x[i-3:i+3] == y[j-3:j+3],
                f'Bad alignment {a} {i} {b} {j}')
        if direction == 'fwd':
            if x[max(0, i-10):i] == y[max(0, j-10):j]:
                continue
        else:
            if x[i:i+10] == y[j:j+10]:
                continue
            i -= 1
            j -= 1
        keys.add((a, b))
        indices['ZL'].append(z.offset[a] + i)
        indices['IT'].append(t.offset[b] + j)
    require(keys and all(len(v) == len(set(v)) for v in indices.values()),
            'Empty edited subset or duplicate anchor')
    return {b: np.array(v) for b, v in indices.items()}, len(keys), len({page(a) for a, _ in keys})


def gates(root, split, lines, direction, manifest):
    result = {}
    for b, s in MODELS:
        data = read(root / 'out' / f'{b}_{split}_{direction}_{s}.npz', manifest)
        with np.load(io.BytesIO(data), allow_pickle=False) as archive:
            require(np.array_equal(archive['lengths'], list(map(len, lines[b].text.values()))),
                    f'Line length mismatch {b} {s} {direction} {split}')
            g = archive['gate'].astype(float)
        require(g.shape == (lines[b].n, 4) and np.isfinite(g).all()
                and g.min() >= 0 and np.max(abs(g.sum(1) - 1)) < .00001,
                f'Invalid weights {b} {s} {direction} {split}')
        result[b, s] = g
    return result


def matching(a, b):
    n = len(a)
    c = np.bincount(4 * a + b, minlength=16).reshape(4, 4)
    score = n * c - np.outer(c.sum(1), c.sum(0))
    ranked = sorted(((-sum(score[i, j] for i, j in enumerate(p)), p)
                     for p in permutations(range(4))))
    best, second = ranked[:2]
    return best[1], -best[0]/n**2, (second[0]-best[0])/n**2


def fit_prev(prev, choice):
    mode = int(np.bincount(choice).argmax())
    table = {c: int(np.bincount(choice[prev == c]).argmax()) for c in np.unique(prev)}
    return mode, table


def agreement(g, h, p, prev):
    # Resolve tied maxima in original column order, before applying the mapping.
    a = g.argmax(1)
    b = np.argsort(p)[h.argmax(1)]
    h = h[:, p]
    n = len(a)
    actual = (a == b).mean()
    random = np.bincount(a, minlength=4) @ np.bincount(b, minlength=4) / n**2
    _, ids, sizes = np.unique(prev, return_inverse=True, return_counts=True)
    frequencies = [np.bincount(4*ids + y, minlength=4*len(sizes)).reshape(-1, 4)
                   for y in (a, b)]
    conditional = ((frequencies[0]*frequencies[1]).sum(1)/sizes).sum()/n
    x, y = g - g.mean(0), h - h.mean(0)
    scale = np.sqrt((x*x).sum() * (y*y).sum())
    return dict(A=actual, E=random, excess=actual-random,
                kappa=(actual-random)/(1-random) if random < 1 else np.nan,
                E1=conditional, excess1=actual-conditional,
                soft_corr=(x*y).sum()/scale if scale else np.nan)


def labels(d, m, n):
    return dict(direction=d, book_A=m[0], seed_A=m[1], book_B=n[0], seed_B=n[1])


def whole(book, lines):
    x = lines[book]
    return {book: slice(None)}, len(x.text), len(x.pages)


def train(root, dest, manifest):
    lines = {b: Lines(read(root / 'data' / f'{b}_train.tsv', manifest)) for b in BOOKS}
    shared = common(lines)
    mappings, predictors, rows = {}, {}, []
    for d in DIRECTIONS:
        choices = {k: g.argmax(1) for k, g in gates(root, 'train', lines, d, manifest).items()}
        for m in MODELS:
            predictors[d, m] = fit_prev(lines[m[0]].previous(d), choices[m])
        for m, n in PAIRS:
            a, b = m[0], n[0]
            ids, count, pages = shared if a != b else whole(a, lines)
            x, y = choices[m][ids[a]], choices[n][ids[b]]
            p, best, gap = matching(x, y)
            mappings[d, m, n] = p
            rows.append(dict(**labels(d, m, n), N=len(x), lines=count, pages=pages,
                             mapping_0based=','.join(map(str, p)), excess=best, gap=gap))
    write(dest/'train_maps.tsv', rows)
    return mappings, predictors, set.union(*(x.pages for x in lines.values()))


def evaluate(root, dest, addresses):
    manifest = []
    mappings, predictors, train_pages = train(root, dest, manifest)
    lines = {b: Lines(read(root / 'data' / f'{b}_test.tsv', manifest)) for b in BOOKS}
    require(all(x.pages.isdisjoint(train_pages) for x in lines.values()), 'Train/test page overlap')
    shared = common(lines)
    align = read(addresses, manifest)
    scores, baseline, groups = [], [], {}
    for d in DIRECTIONS:
        edited = changed(lines, align, d)
        gg = gates(root, 'test', lines, d, manifest)
        prev = {b: lines[b].previous(d) for b in BOOKS}
        for m in MODELS:
            b, s = m
            mode, table = predictors[d, m]
            a = gg[m].argmax(1)
            pred = np.array([table.get(c, mode) for c in prev[b]])
            baseline.append(dict(direction=d, book=b, seed=s, N=len(a), mode=mode,
                                 unseen=sum(c not in table for c in prev[b]),
                                 constant=(mode == a).mean(), previous=(pred == a).mean(),
                                 gain=(pred == a).mean() - (mode == a).mean()))
        for m, n in PAIRS:
            a, b = m[0], n[0]
            p = mappings[d, m, n]
            sets = [('strict', shared), ('edited_seen10', edited)] if a != b else [
                ('all', whole(a, lines)), ('strict', shared)]
            for group, (ids, count, pages) in sets:
                i, j = ids[a], ids[b]
                require(np.array_equal(prev[a][i], prev[b][j]), 'Previous signs differ')
                metrics = agreement(gg[m][i], gg[n][j], p, prev[a][i])
                scores.append(dict(**labels(d, m, n), group=group, N=len(prev[a][i]),
                                   lines=count, pages=pages, **metrics))
                key = d, a, b, group, len(prev[a][i]), count, pages
                groups.setdefault(key, []).append(metrics)
    summary = []
    for (d, a, b, group, size, count, pages), rows in groups.items():
        row = dict(direction=d, book_A=a, book_B=b, group=group, N=size, lines=count,
                   pages=pages, pairs=len(rows))
        for name in METRICS:
            values = [r[name] for r in rows if np.isfinite(r[name])]
            row[name] = np.mean(values) if values else np.nan
            row[name + '_min'] = min(values, default=np.nan)
            row[name + '_max'] = max(values, default=np.nan)
            row[name + '_n'] = len(values)
        summary.append(row)
    # Additional descriptive breakdown after observing the main results.
    seeds = []
    for d, subset, same in product(DIRECTIONS, ('strict', 'edited_seen10'), (True, False)):
        rows = [r for r in scores if r['book_A'] != r['book_B'] and r['direction'] == d
                and r['group'] == subset and (r['seed_A'] == r['seed_B']) == same]
        seeds.append(dict(direction=d, group=subset, same_seed=int(same), pairs=len(rows),
                          N=rows[0]['N'], lines=rows[0]['lines'], pages=rows[0]['pages'],
                          **{key: np.mean([r[key] for r in rows]) for key in METRICS}))
    for name, rows in [('pairs', scores), ('summary', summary), ('previous', baseline),
                       ('seed_breakdown', seeds),
                       ('inputs', manifest)]:
        write(dest/f'{name}.tsv', rows)


if __name__ == '__main__':
    evaluate(HERE.parent, HERE, HERE.parents[1] / 'blindcuts' / 'align' / 'addresses.tsv')
