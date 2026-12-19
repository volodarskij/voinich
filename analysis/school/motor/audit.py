"""Reaggregate cells in plain Python, and inspect F1 on each physical surface."""
from collections import defaultdict
from pathlib import Path
from statistics import mean
import csv

HERE = Path(__file__).resolve().parent
METRICS = ('contour', 'grid', 'contour_adj', 'grid_adj', 'contour_light', 'grid_light')


def rows(name):
    with (HERE / name).open(encoding='utf-8') as f:
        return list(csv.DictReader(f, delimiter='\t'))


def write(name, data):
    with (HERE / name).open('w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=data[0], delimiter='\t', lineterminator='\n')
        w.writeheader()
        w.writerows(data)


def collect(only=None):
    out = defaultdict(lambda: defaultdict(list))
    for r in rows('cells.tsv'):
        if r['sheet'] == 'F1' and only and r['page'] not in only:
            continue
        n = int(r['tokens'])
        assert n*(n-1)//2 == int(r['pairs'])
        out[r['sheet']][r['glyph'],r['pre'],r['post']].append(r)
    return out


def diff(data, a, b, metric, used=None):
    by = defaultdict(list)
    for k in sorted(data[a].keys() & data[b].keys()):
        left, right = data[a][k], data[b][k]
        if used is not None:
            for r in left + right:
                used[r['page'], k] = r
        by[k[0]].append(mean(float(r[metric]) for r in right)
                        - mean(float(r[metric]) for r in left))
    return mean(mean(gr) for gr in by.values()), len(by)


def main():
    all_data = collect()
    hands = {r[w]: r['hand_'+w] for r in rows('comparisons.tsv') for w in ['first', 'second']}
    assert len(hands) == len(all_data) == 16
    used = {}
    for metric in METRICS:
        ds = []
        for q in 'DEFG':
            ab = [(a,b) for a in hands for b in hands if a[0] == b[0] == q
                  and (hands[a], hands[b]) == ('1','2')]
            result = [diff(all_data, a, b, metric, used) for a, b in ab]
            assert all(n == 5 for d, n in result)
            ds.append(mean(d for d, n in result))
        score = mean(ds)
        r, = [r for r in rows('summary.tsv') if r['metric'] == metric and r['glyph'] == 'all']
        assert abs(score - float(r['diff'])) < 1e-9
        tail = sum(abs(float(p[metric])) >= abs(score) - 1e-9 for p in rows('permutations.tsv'))
        assert tail == int(r['tail'])
    coverage = []
    for h in ('1', '2'):
        rr = [r for r in used.values() if hands[r['sheet']] == h]
        coverage.append(dict(hand=h, sheets=len({r['sheet'] for r in rr}),
                             pages=len({r['page'] for r in rr}), groups=len(rr),
                             tokens=sum(int(r['tokens']) for r in rr),
                             pairs=sum(int(r['pairs']) for r in rr)))
    write('coverage.tsv', coverage)
    # Opposite halves of the unfolded sheet share a physical surface.
    sides = [('f41r','f48v'), ('f41v','f48r')]
    output = []
    for side in sides + [(p,) for s in sides for p in s]:
        data = collect(side)
        for other in ['F2','F3','F4']:
            row = dict(F1='+'.join(side), other=other)
            for metric in METRICS:
                value, n = diff(data, other, 'F1', metric)
                row['glyphs'] = n
                row[metric] = f'{value:.8f}'
            output.append(row)
    write('surfaces.tsv', output)
    print('Checks passed')


if __name__ == '__main__':
    main()
