"""Within-page randomization of whole P0 paragraphs. See PLAN.md."""
import os
import sys
from pathlib import Path
from collections import Counter, defaultdict
from itertools import combinations, pairwise
from math import sqrt

for lib in ('OPENBLAS', 'OMP', 'MKL'):
    os.environ[lib + '_NUM_THREADS'] = '1'
sys.dont_write_bytecode = True
import numpy as np

DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(DIR.parents[1] / 'reverse'))
from corpus import pages, write

B, SEED, SCALE = 49_999, 20261213, 10**9
METRICS = ('word', 'trigram')
SCHEMES = ('free', 'length', 'ends')


def paragraphs(lines):
    blocks = []
    for j, line in enumerate(lines):
        if j == 0 or line['head'] or lines[j - 1]['end']:
            blocks.append([])
        blocks[-1].extend(filter(bool, line['words']))
    return blocks


def similarities(blocks):
    """Quantized pair scores. The diagonal is unused."""
    n = len(blocks)
    scores = np.zeros((n, n, 2), dtype=np.int64)
    profiles = [(Counter(words), Counter(('^' + w + '$')[i:i + 3]
                 for w in words for i in range(len(w)))) for words in blocks]
    for k in range(2):
        vectors = [p[k] for p in profiles]
        norm2 = [sum(x*x for x in v.values()) for v in vectors]
        for i, j in combinations(range(n), 2):
            dot = sum(v * vectors[j][x] for x, v in vectors[i].items())
            if dot:
                cosine = dot / sqrt(norm2[i] * norm2[j])
                scores[i, j, k] = scores[j, i, k] = round(SCALE * cosine)
    return scores


def groups(lengths, scheme):
    n = len(lengths)
    if scheme == 'free':
        return [list(range(n))]
    if scheme == 'ends':
        return [[0], list(range(1, n - 1)), [n - 1]]
    assert scheme == 'length'
    bins = defaultdict(list)
    for i, m in enumerate(lengths):
        bins[m.bit_length()].append(i)
    return list(bins.values())


def informative(n, strata):
    # Only the identity and reversal preserve the undirected path.
    return n >= 3 and any(len(g) >= 2 and (n > 3 or 1 in g) for g in strata)


def expectation(scores, strata):
    # Neighbors in one group are sampled without replacement.
    pool = {i: g for g in strata for i in g}
    result = np.zeros(2)
    for i in range(len(scores) - 1):
        a, b = pool[i], pool[i + 1]
        result += np.mean([scores[x, y] for x in a for y in b if x != y], axis=0)
    return result


def random_sums(scores, strata, rng):
    order = np.empty((B, len(scores)), dtype=np.int32)
    for g in strata:
        order[:, g] = rng.permuted(np.broadcast_to(g, (B, len(g))), axis=1)
    return scores[order[:, :-1], order[:, 1:]].sum(axis=1)


def evaluate(ed, scheme, data, rng, by_page):
    # Keep sums for all pages and, separately, for pages outside quire T.
    counts = np.zeros((2, 3), dtype=np.int64)
    actual = np.zeros((2, 2), dtype=np.int64)
    expected = np.zeros((2, 2))
    simulated = np.zeros((2, B, 2), dtype=np.int64)
    for page, sizes, scores in data:
        n = len(sizes)
        if n < 3:
            continue
        strata = groups(sizes, scheme)
        if not informative(n, strata):
            continue
        obs = sum(scores[i, j] for i, j in pairwise(range(n)))
        exp = expectation(scores, strata)
        draws = random_sums(scores, strata, rng)
        s = 1 if page['q'] == 'T' else 2
        counts[:s] += (1, n, n - 1)
        actual[:s] += obs
        expected[:s] += exp
        simulated[:s] += draws
        for k, metric in enumerate(METRICS):
            by_page.append(dict(ed=ed, scheme=scheme, page=page['id'], quire=page['q'],
                sizes=','.join(map(str, sizes)), edges=n - 1, metric=metric,
                observed_sum=obs[k] / SCALE, null_sum=round(exp[k] / SCALE, 12)))

    for h, scope in enumerate(('all', 'noT')):
        n_pages, n_pars, edges = counts[h]
        divisor = SCALE * edges
        for k, metric in enumerate(METRICS):
            x, mu = actual[h, k], expected[h, k]
            null = simulated[h, :, k]
            sd = null.std(ddof=1)
            assert abs(null.mean() - mu) < 6 * sd / sqrt(B)
            ge = int(np.sum(null >= x))
            yield dict(ed=ed, scheme=scheme, scope=scope, metric=metric,
                       pages=n_pages, paragraphs=n_pars, edges=edges,
                       observed=round(x / divisor, 9), expected=round(mu / divisor, 9),
                       delta=round((x - mu) / divisor, 9), null_sd=round(sd / divisor, 9),
                       ge=ge, p=(ge + 1) / (B + 1))


def main():
    rng = np.random.default_rng(SEED)
    results, by_page = [], []
    for ed, n in (('ZL', 701), ('IT', 710)):
        data = []
        for page in pages(ed):
            blocks = paragraphs(page['lines'])
            data.append((page, list(map(len, blocks)), similarities(blocks)))
        assert sum(len(sizes) for _, sizes, _ in data) == n
        for scheme in SCHEMES:
            results.extend(evaluate(ed, scheme, data, rng, by_page))
    assert len(results) == 24
    adjusted = 0
    for rank, row in enumerate(sorted(results, key=lambda r: r['p'])):
        adjusted = max(adjusted, min(1, (len(results) - rank) * row['p']))
        row['holm'] = round(adjusted, 8)
    write(DIR / 'results.tsv', results)
    write(DIR / 'by_page.tsv', by_page)


if __name__ == '__main__':
    main()
