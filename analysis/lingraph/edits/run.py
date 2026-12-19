"""Descriptive single-letter edits and k/t × e squares, selected after viewing the graph."""
from collections import defaultdict
import csv
from itertools import combinations
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent / 'out'


def graph(name):
    with np.load(ROOT / (name + '.npz'), allow_pickle=False) as archive:
        words, sim = archive['words'].tolist(), archive['sim']
    assert words == sorted(set(words)) and sim.shape == (len(words),)*2
    assert np.isfinite(sim).all() and np.allclose(sim, sim.T)
    np.fill_diagonal(sim, -np.inf)
    order = np.argsort(-sim, axis=1, kind='stable')
    ranks = np.argsort(order, axis=1) + 1
    edges = {(a,b) for i,a in enumerate(words) for j,b in enumerate(words)
             if i < j and max(ranks[i,j], ranks[j,i]) <= 5}
    return words, edges


def edit(a, b):
    if len(a) == len(b):
        diff = [(x, y) for x, y in zip(a, b) if x != y]
        if len(diff) == 1:
            return '/'.join(diff[0])
    if abs(len(a) - len(b)) == 1:
        s, t = sorted((a,b), key=len)
        for i, c in enumerate(t):
            if s == t[:i] + t[i+1:]:
                return '+' + c
    return None


def save(name, rows):
    with (HERE / (name + '.tsv')).open('w', encoding='utf8', newline='') as stream:
        writer = csv.DictWriter(stream, rows[0].keys(), delimiter='\t', lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def main():
    words, _ = graph('ZL')
    graphs = {}
    for mode, tags in [('moe', ('ZL','IT')), ('dense', ('ZL_dense','IT_dense')),
                       ('init', ('ZL_init',))]:
        pieces = []
        for tag in tags:
            w, edges = graph(tag)
            assert w == words
            pieces.append(edges)
        graphs[mode] = set.intersection(*pieces)
    groups = defaultdict(list)
    pairs = []
    for a,b in combinations(words, 2):
        label = edit(a,b)
        if label:
            groups[label].append((a,b))
            pairs.append(dict(edit=label, a=a, b=b, **{
                key: int((a,b) in links) for key, links in graphs.items()}))
    save('pairs', pairs)
    summary = []
    for key, eligible in sorted(groups.items(), key=lambda r: (-len(r[1]), r[0])):
        hits = {k:len(set(eligible) & v) for k,v in graphs.items()}
        summary.append(dict(edit=key, available=len(eligible), **hits,
                            moe_minus_init=hits['moe']-hits['init'],
                            moe_minus_dense=hits['moe']-hits['dense']))
    save('edits', summary)
    squares = []
    for (a,b),(c,d) in combinations(sorted(groups['k/t'],key=lambda p:len(p[0])), 2):
        if edit(a,c) == edit(b,d) == '+e':
            sides = {tuple(sorted(p)) for p in [(a,b),(c,d),(a,c),(b,d)]}
            assert len(sides) == 4
            squares.append(dict(k=a, t=b, k_plus_e=c, t_plus_e=d,
                                **{k:len(sides & v) for k,v in graphs.items()}))
    save('squares', squares)
    print('Edges', {k:len(v) for k,v in graphs.items()})
    print('Complete squares', {k:sum(r[k]==4 for r in squares) for k in graphs})


if __name__ == '__main__':
    main()
