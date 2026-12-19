"""Recompute the primary statistic by a separate path from the archived TSVs."""
from collections import defaultdict
from pathlib import Path
import csv
import math
from statistics import mean

D = Path(__file__).resolve().parent


def read(name):
    with (D / name).open(encoding='utf8') as fp:
        yield from csv.DictReader(fp, delimiter='\t')


def check():
    words = {r['id']: r['words'].split() for r in read('../data/ZL_gold.tsv')}
    masks = {}
    for r in read('../out/ZL.tsv'):
        m = ''.join('01'[float(p) >= 0.5] for p in r['prob'].split())
        assert m == r['mask']
        masks[r['id']] = m
    inside = {}
    for key, tokens in words.items():
        offset = 0
        for word in tokens:
            for j in range(len(word)-1):
                inside[key, offset+j+1] = word[j:j+2]
            offset += len(word)
        assert offset-1 == len(masks[key])
    sides = defaultdict(lambda: defaultdict(list))
    counts = defaultdict(lambda: [0, 0])
    for r in read('measurements.tsv'):
        key, k = r['id'], int(r['k'])
        side = key.split('.')[0]
        counts[side][0] += 1
        counts[side][1] += bool(r['ink'])
        if r['ink'] and (key, k) in inside:
            flag = int(masks[key][k-1])
            gap = int(r['ink']) / float(r['h'])
            sides[side][inside[key, k]].append((flag, gap))
    for r in read('sources.tsv'):
        assert counts[r['page']] == [int(r['box']), int(r['ink'])]
    # Fixed effects estimator as a within-pair covariance divided by within-pair variance.
    slopes = {}
    for page, data in sides.items():
        num, den = [], []
        for vals in data.values():
            center = mean(x for x, _ in vals)
            num.extend((x-center)*y for x, y in vals)
            den.extend((x-center)**2 for x, _ in vals)
        if sum(den):
            slopes[page] = math.fsum(num)/math.fsum(den)
    def primary(r):
        return (r['metric'], r['test'], r['match']) == ('ink', 'mask', 'pair')
    report = {r['page']: float(r['diff']) for r in read('sides.tsv') if primary(r)}
    assert set(report) == set(slopes)
    assert all(abs(report[p]-s) <= 5.1e-8 for p, s in slopes.items())
    overall, = [r for r in read('effects.tsv') if primary(r)]
    assert abs(float(overall['diff']) - mean(slopes.values())) <= 5.1e-8
    print('Verified', len(slopes), 'sides, mean', mean(slopes.values()))


if __name__ == '__main__':
    check()
