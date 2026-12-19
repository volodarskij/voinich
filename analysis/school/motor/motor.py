"""Measure dispersion of matched glyphs from stage38 ink features. Python + NumPy."""
import csv
import json
from collections import defaultdict
from itertools import combinations, product
from pathlib import Path
from zipfile import ZipFile

import numpy as np

HERE = Path(__file__).resolve().parent
INK = HERE.parents[1] / 'stage38/ink'
EXPLORER = HERE.parents[1] / 'stage30/refs/explorer.zip'
QUIRES = 'DEFG'
GLYPHS = ('o', 'a', 'd', 'y', 'ch')
METRICS = ('contour', 'grid', 'background', 'contour_adj', 'grid_adj', 'contour_light', 'grid_light')


def write(name, rows):
    with (HERE / name).open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], delimiter='\t', lineterminator='\n')
        writer.writeheader()
        for row in rows:
            writer.writerow({k: f'{v:.10f}' if isinstance(v, float) else v for k, v in row.items()})


def load():
    with (INK / 'all.tsv').open(encoding='utf-8') as f:
        keep = {i: r for i, r in enumerate(csv.DictReader(f, delimiter='\t'))
                if r['q'] in 'ABCDEFG'}
    with ZipFile(EXPLORER) as z:
        pages = {}
        for page in sorted({r['p'] for r in keep.values()}):
            data = json.loads(z.read('data/v1/folio/' + page + '.json'))
            if data['section'] == 'H':
                pages[page] = (data['bifolio'], data['hand'], data['language'])
    keep = {i: r for i, r in keep.items() if r['p'] in pages}
    with np.load(INK / 'all.npz') as data:
        x = data['x'][list(keep)].astype(float)
    groups = defaultdict(list)
    hands = {}
    for i, r in enumerate(keep.values()):
        p, s, h = r['p'], r['sheet'], r['hand']
        assert r['tier'] == 'T1' and r['g'] in GLYPHS and s[0] == r['q']
        assert pages[p] == (s, h, {'1': 'A', '2': 'B', '5': 'B'}[h])
        assert hands.setdefault(s, h) == h
        assert tuple(x[i, 127:129]) == (int(r['h']), int(r['w']))
        groups[(s, p, r['g'], r['pre'], r['post'])].append(i)
    for begin, end in [(0, 78), (78, 114)]:
        assert np.allclose((x[:, begin:end]**2).sum(axis=1), 1)
    return x, groups, hands


def measure(x, groups, transfer=None):
    keys = sorted(k for k, ids in groups.items() if len(ids) >= 2)
    pairs = [list(combinations(groups[k], 2)) for k in keys]
    count = np.array([len(p) for p in pairs])
    i, j = np.concatenate(pairs).T
    q = np.repeat([k[0][0] for k in keys], count)
    if transfer:
        q[q == 'H'] = transfer  # H1 excluded along with the comparison quire
    g = np.repeat([k[2] for k in keys], count)
    delta = x[i] - x[j]
    d = np.column_stack([0.5 * (delta[:, :78]**2).sum(axis=1),
                         0.5 * (delta[:, 78:114]**2).sum(axis=1),
                         (delta[:, 122:125]**2).mean(axis=1)])
    # Mean and absolute difference of light RGB, dynamic range, height and width.
    z = x[:, [122, 123, 124, 129, 127, 128]]
    features = np.column_stack([(z[i]+z[j])/2, np.abs(z[i]-z[j])])
    adj = np.full((len(i), 4), np.nan)
    for glyph in GLYPHS:
        for held in QUIRES:
            train = (g == glyph) & (q != held)
            test = (g == glyph) & (q == held)
            a, b = features[train], features[test]
            mu, sd = a.mean(0), a.std(0)
            a, b = (a-mu)/sd, (b-mu)/sd
            y = d[train, :2]
            # Standardized ridge. Preserve overall scale by removing only slopes.
            beta = np.linalg.solve(a.T @ a + 0.01 * len(a) * np.eye(a.shape[1]),
                                   a.T @ (y - y.mean(0)))
            adj[test, :2] = d[test, :2] - b @ beta
            # Added after viewing primary results. Exclude width and height.
            use = [0, 1, 2, 3, 6, 7, 8, 9]
            a, b = a[:, use], b[:, use]
            beta = np.linalg.solve(a.T @ a + 0.01 * len(a) * np.eye(a.shape[1]),
                                   a.T @ (y - y.mean(0)))
            adj[test, 2:] = d[test, :2] - b @ beta
    means = np.add.reduceat(np.column_stack([d, adj]), np.r_[0, count.cumsum()[:-1]],
                            axis=0) / count[:, None]
    rows = []
    summary = defaultdict(lambda: defaultdict(list))
    for k, v, n in zip(keys, means, count):
        s, p, glyph, pre, post = k
        if s[0] not in (QUIRES+'H'):
            continue
        assert np.isfinite(v).all()
        # Equivalent to the mean squared Hellinger distance over all two-draw samples.
        assert np.isclose(v[0], np.var(x[groups[k], :78], axis=0, ddof=1).sum())
        rows.append(dict(sheet=s, page=p, glyph=glyph, pre=pre, post=post,
                         tokens=len(groups[k]), pairs=int(n), **dict(zip(METRICS, v))))
        summary[s][k[2:]].append(v)
    if transfer:
        return [r for r in rows if r['sheet'] == 'H1' or r['sheet'][0] == transfer]
    write('cells.tsv', rows)
    return {s: {k: np.mean(vals, axis=0) for k, vals in by.items()}
            for s, by in summary.items()}


def compare(cells, hands):
    values, rows = {}, []
    for q in QUIRES:
        for s, t in combinations(sorted(s for s in cells if s[0] == q), 2):
            common = sorted(cells[s].keys() & cells[t].keys())
            by = []
            for glyph in GLYPHS:
                sub = [k for k in common if k[0] == glyph]
                if not sub:
                    continue
                v = np.mean([[cells[u][k] for u in (s, t)] for k in sub], axis=0)
                values[s, t, glyph] = v
                values[t, s, glyph] = v[::-1]
                by.append(v)
                row = dict(first=s, second=t, hand_first=hands[s], hand_second=hands[t],
                           glyph=glyph, shared=len(sub))
                for idx, metric in enumerate(METRICS):
                    row[metric+'_first'], row[metric+'_second'] = v[:, idx]
                rows.append(row)
            values[s, t, 'all'] = np.mean(by, axis=0)
            values[t, s, 'all'] = values[s, t, 'all'][::-1]
    write('comparisons.tsv', rows)
    return values


def run():
    x, groups, hands = load()
    cells = measure(x, groups)
    v = compare(cells, hands)
    lines = []
    exact = []
    for glyph in ('all', *GLYPHS):
        observed, perms, n_pairs = {}, [], 0
        for q in QUIRES:
            sheets = sorted(s for s in cells if s[0] == q and hands[s] in ('1', '2'))
            actual = tuple(s for s in sheets if hands[s] == '2')
            choices = []
            for assigned in combinations(sheets, len(actual)):
                edges = [v[a, b, glyph] for a in sheets if a not in assigned
                         for b in assigned if (a, b, glyph) in v]
                if not edges:
                    continue
                scores = np.mean(edges, axis=0)
                if assigned == actual:
                    observed[q] = scores
                    n_pairs += len(edges)
                    for metric, (left, right) in zip(METRICS, scores.T):
                        lines.append(dict(glyph=glyph, metric=metric, quire=q, comparisons=len(edges),
                                          hand1=left, hand2=right, diff=right-left))
                choices.append(scores[1]-scores[0])
            if q in observed:
                perms.append(choices)
        stat = np.mean(list(observed.values()), axis=0)
        null = np.mean(list(product(*perms)), axis=1)
        if glyph == 'all':
            assert len(null) == 288 and len(observed) == 4 and n_pairs == 12
            write('permutations.tsv', [dict(draw=k, **dict(zip(METRICS, d)))
                                       for k, d in enumerate(null)])
        for ix, (metric, (left, right)) in enumerate(zip(METRICS, stat.T)):
            diff = right-left
            ds = [r[1, ix] - r[0, ix] for r in observed.values()]
            loo = [np.mean(ds[:i] + ds[i+1:]) for i in range(len(ds))]
            tail = int(np.sum(np.abs(null[:, ix]) >= abs(diff)-1e-12))
            exact.append(dict(glyph=glyph, metric=metric, quires=''.join(observed),
                              comparisons=n_pairs, hand1=left, hand2=right, diff=diff,
                              positive=sum(d > 0 for d in ds), loo_min=min(loo), loo_max=max(loo),
                              tail=tail, total=len(null), p_two=tail/len(null)))
    write('summary.tsv', exact)
    write('quires.tsv', lines)
    assert hands['F1'] == '5'
    write('f1_sheet.tsv', [dict(sheet=s, hand=hands[s], metric=metric, other=left,
                                F1=right, diff=right-left)
                           for s in ['F2', 'F3', 'F4']
                           for metric, (left, right) in zip(METRICS, v[s, 'F1', 'all'].T)])
    for a in exact:
        if a['glyph'] == 'all' or a['metric'] == 'contour':
            print(a['glyph'], a['metric'], *(f"{a[k]:.6g}" for k in ('hand1', 'hand2', 'diff', 'p_two')))


if __name__ == '__main__':
    run()
