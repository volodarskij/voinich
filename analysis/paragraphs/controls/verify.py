"""Independent checks by enumeration on short pages and reaggregation."""
import csv
from itertools import pairwise, permutations, product

from adjacency import (B, DIR, SCALE, SCHEMES, expectation, groups, informative,
                       np, pages, paragraphs, similarities)


def enumerate_pages():
    count = 0
    for ed in ('ZL', 'IT'):
        for page in pages(ed):
            blocks = paragraphs(page['lines'])
            n = len(blocks)
            if not 3 <= n <= 6:
                continue
            scores = similarities(blocks)
            for scheme in SCHEMES:
                strata = groups(list(map(len, blocks)), scheme)
                paths, samples = set(), []
                for prod in product(*(permutations(g) for g in strata)):
                    order = list(range(n))
                    for g, perm in zip(strata, prod):
                        for i, j in zip(g, perm):
                            order[i] = j
                    edges = frozenset(tuple(sorted(e)) for e in pairwise(order))
                    paths.add(edges)
                    samples.append(sum(scores[i, j] for i, j in edges))
                assert informative(n, strata) == (len(paths) > 1)
                np.testing.assert_allclose(expectation(scores, strata), np.mean(samples, axis=0),
                                           rtol=0, atol=2e-6)
                count += 1
    print('Exact enumeration checks:', count)


def aggregates():
    with (DIR / 'by_page.tsv').open() as f:
        rows = list(csv.DictReader(f, delimiter='\t'))
    with (DIR / 'results.tsv').open() as f:
        results = list(csv.DictReader(f, delimiter='\t'))
    assert len(results) == 24
    for r in results:
        selected = [x for x in rows if all(r[k] == x[k] for k in ('ed', 'scheme', 'metric'))
                    and (r['scope'] == 'all' or x['quire'] != 'T')]
        edges = sum(int(x['edges']) for x in selected)
        assert edges == int(r['edges']) and len(selected) == int(r['pages'])
        obs = sum(float(x['observed_sum']) for x in selected) / edges
        mu = sum(float(x['null_sum']) for x in selected) / edges
        np.testing.assert_allclose([float(r[k]) for k in ('observed', 'expected', 'delta')],
                                   [obs, mu, obs - mu], rtol=0, atol=1 / SCALE)
        assert float(r['p']) == (int(r['ge']) + 1) / (B + 1)
        adj = max(float(t['p']) * sum(float(u['p']) >= float(t['p']) for u in results)
                  for t in results if float(t['p']) <= float(r['p']))
        assert abs(float(r['holm']) - min(1, adj)) < 1e-12
    print('Reaggregated tests:', len(results))


if __name__ == '__main__':
    enumerate_pages()
    aggregates()
