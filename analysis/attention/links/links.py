"""Distance contrasts of independent paragraph profiles in quire T."""
from pathlib import Path
import csv
import hashlib
from collections import defaultdict
import numpy as np

HERE = Path(__file__).resolve().parent
BASE = HERE / '../../paragraphs'
ED = ('ZL', 'IT')
STATS = ('lag', 'block', 'alternation')
B = 49_999
SCHEMES = {'within_run': 361207, 'local_swap': 361208}


def read(name):
    with (BASE / name).open(encoding='utf-8') as src:
        yield from csv.DictReader(src, delimiter='\t')


def save(name, rows):
    with (HERE / (name + '.tsv')).open('w', encoding='utf-8') as dst:
        table = csv.DictWriter(dst, fieldnames=list(rows[0]), delimiter='\t', lineterminator='\n')
        table.writeheader()
        for row in rows:
            table.writerow({k: format(v, '.12g') if isinstance(v, (float, np.floating)) else v
                            for k, v in row.items()})


def profiles():
    mapping, = [r['mapping'] for r in read('results/agreement.tsv') if r['scope'] == '0']
    order = np.array(list(map(int, mapping))) - 1
    assert sorted(order) == list(range(4))
    state = defaultdict(dict)
    for r in read('results/states.tsv'):
        if r['q'] != 'T' or r['fold'] != '0' or r['ed'] not in ED:
            continue
        x = np.array([float(r['emit' + str(j)]) for j in range(1, 5)])
        p = np.exp(x - x.max())
        p /= p.sum()
        assert np.isfinite(p).all()
        if r['ed'] == 'IT':
            p = p[order.argsort()]
        page = state[r['ed'], r['page']]
        assert int(r['para']) not in page
        page[int(r['para'])] = p
    matched = defaultdict(list)
    for r in read('alignment/pairs.tsv'):
        if r['strict'] == '1' and ('ZL', r['page']) in state:
            matched[r['page']].append((int(r['zl']), int(r['it'])))
    assert set(matched) == {p for e, p in state}
    for page, pairs in sorted(matched.items()):
        size = tuple(len(state[ed, page]) for ed in ED)
        for ed, n in zip(ED, size):
            assert sorted(state[ed, page]) == list(range(1, n + 1))
        idx = np.array(sorted(pairs))
        assert np.all(np.diff(idx, axis=0) > 0)
        runs = np.split(np.arange(len(idx)), np.flatnonzero((np.diff(idx, axis=0) != 1).any(axis=1)) + 1)
        fixed = ((idx == 1) | (idx == size)).any(axis=1)
        x = np.array([[state[ed, page][j] for ed, j in zip(ED, pair)] for pair in idx])
        yield page, size, idx, runs, fixed, x


def edges(runs):
    # Local indices within matched pairs, never across a break.
    return [(np.concatenate([r[:-d] for r in runs]), np.concatenate([r[d:] for r in runs]))
            for d in range(1, 5)]


def permutations(runs, fixed, mode, rng, count):
    p = np.tile(np.arange(len(fixed)), (count, 1))
    for run in runs:
        slots = run[~fixed[run]]
        n = len(slots)
        if n < 2:
            continue
        assert np.all(np.diff(slots) == 1)
        if mode == 'within_run':
            p[:, slots] = slots[rng.random((count, n)).argsort(axis=1)]
        else:
            assert mode == 'local_swap'
            a, b = slots[:n - n % 2:2], slots[1::2]
            swap = rng.integers(2, size=(count, len(a)))
            p[:, a] += swap
            p[:, b] -= swap
    return p


def scores(sim, edges_by_lag, indices):
    return np.stack([sim[indices[:, left], indices[:, right]].mean(axis=1)
                     for left, right in edges_by_lag], axis=-1)


def contrasts(s):
    diff = s - s.mean(axis=-1, keepdims=True)
    s1, s2, s3, s4 = np.moveaxis(s, -1, 0)
    return np.stack([(diff*diff).sum(axis=-1), s1-s3, (-s1+3*s2-3*s3+s4)/4], axis=-1)


def holm(p):
    p = np.asarray(p)
    rank = np.argsort(p)
    corrected = np.maximum.accumulate(p[rank] * np.arange(len(p), 0, -1))
    return np.minimum(corrected, 1)[rank.argsort()]


def main():
    for line in (HERE / 'design.sha256').read_text(encoding='utf-8').splitlines():
        sha, path = line.split('  ', 1)
        assert hashlib.sha256((HERE / path).read_bytes()).hexdigest() == sha, path
    audit, pages, runs_data = [], [], []
    for page, size, idx, runs, fixed, x in profiles():
        pairs = edges(runs)
        eligible = all(len(i) for i, j in pairs)
        complete = size[0] == size[1] == len(idx)
        moves = [sum(~fixed[r]) for r in runs]
        details = dict(page=page, zl=size[0], it=size[1], strict=len(idx),
                       runs='|'.join(f'{idx[r[0],0]}-{idx[r[-1],0]}/{idx[r[0],1]}-{idx[r[-1],1]}' for r in runs),
                       fixed=sum(fixed), swappable_pairs=sum(n // 2 for n in moves),
                       eligible=int(eligible), complete=int(complete))
        details.update({f'n{d}': len(left) for d, (left, right) in enumerate(pairs, 1)})
        audit.append(details)
        if not eligible:
            continue
        sim = 1 - 0.5 * ((x[:, None] - x[None, :]) ** 2).sum(axis=-1)
        obs = scores(sim, pairs, np.arange(len(idx))[None, :])[0]
        for k, ed in enumerate(ED):
            pages.append(dict(page=page, ed=ed, **{f's{d}': v for d, v in enumerate(obs[k], 1)},
                              **dict(zip(STATS, contrasts(obs[k])))))
        runs_data.append((sim, pairs, runs, fixed, obs, details))
    save('audit', audit)
    save('pages', pages)
    values = np.stack([o for *_, o, meta in runs_data])
    full = np.array([bool(meta['complete']) for *_, meta in runs_data])
    sample = values.mean(axis=0)
    observed = contrasts(sample)
    jack = (values.sum(axis=0) - values) / (len(values)-1)
    summary = []
    for use, name in [(np.ones(len(full), bool), 'all'), (full, 'complete')]:
        av = values[use].mean(axis=0)
        for k, ed in enumerate(ED):
            for d in range(4):
                n = sum(row[-1][f'n{d+1}'] for row, keep in zip(runs_data, use) if keep)
                summary.append(dict(sample=name, ed=ed, pages=use.sum(), lag=d+1, pairs=n, similarity=av[k,d]))
    save('lags', summary)

    tests = []
    for mode, seed in SCHEMES.items():
        rng = np.random.Generator(np.random.PCG64(seed))
        dist = np.zeros((B, len(ED), 4))
        for sim, pairs, runs, fixed, *_ in runs_data:
            order = permutations(runs, fixed, mode, rng, B)
            dist += scores(sim, pairs, order)
        null = contrasts(dist / len(runs_data))
        for k, ed in enumerate(ED):
            for j, stat in enumerate(STATS):
                ref, obs = null[:, k, j], observed[k, j]
                loo = contrasts(jack)[:, k, j]
                hits = int(np.sum(ref >= obs - 1e-12))
                tests.append(dict(mode=mode, seed=seed, draws=B, ed=ed, stat=stat, obs=obs,
                                  null_mean=ref.mean(), delta=obs-ref.mean(),
                                  null_q025=np.quantile(ref, .025), null_q975=np.quantile(ref, .975),
                                  hits=hits, p=(1+hits)/(B+1), loo_min=loo.min(), loo_max=loo.max(),
                                  complete=contrasts(values[full].mean(axis=0))[k,j]))
    for row, adj in zip(tests, holm([row['p'] for row in tests])):
        row['holm12'] = adj
    save('tests', tests)


if __name__ == '__main__':
    main()
