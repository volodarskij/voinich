"""Reproduce the CoReMA transfer control. Requires Python 3 and NumPy."""
import gzip
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from itertools import groupby
from pathlib import Path

import numpy as np

OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(OUT.parent))
from extract import H, readrows
from cross import train
from source import load, write

N_BOOT = 9999
N_PERM = 1999


def segment_edges(book, rows):
    """Align the segment labels of first/last alphabetic text to extract.py's lb rows."""
    with gzip.open(H / 'raw' / (book + '.xml.gz')) as f:
        root = ET.parse(f).find('.//{*}body')
    edges = []

    def mark(text, seg):
        if text and edges and any(c.isalpha() for c in text):
            if len(edges[-1]) == 1:
                edges[-1].extend([seg, seg])
            edges[-1][2] = seg

    def visit(elem, seg=None):
        tag = elem.tag.split('}')[-1]
        if tag in ('del', 'note', 'fw', 'listTranspose', 'supplied', 'gap', 'unclear', 'expan'):
            return
        if tag == 'lb':
            edges.append([elem.get('n', '')])
        if tag == 'seg':
            seg = elem
        mark(elem.text, seg)
        for child in elem:
            visit(child, seg)
            mark(child.tail, seg)

    visit(root)
    assert [r[3] for r in rows] == [e[0] for e in edges]
    result = {}
    for i, (left, right) in enumerate(zip(edges, edges[1:])):
        if len(left) == len(right) == 3 and left[2] is not None and right[1] is not None:
            result[i] = 'same_seg' if left[2] is right[1] else 'new_seg'
    return result


def events(records, form):
    for rows, labels in records:
        for i, (book, key, page, line, words) in enumerate(rows):
            for j, token in enumerate(words):
                x = token[form]
                if not x:
                    continue
                if j + 1 < len(words):
                    role, target, k, label = 'in', words, j + 1, ''
                elif i + 1 < len(rows) and rows[i+1][2] == page:
                    role, target, k, label = 'wrap', rows[i+1][4], 0, labels.get(i, '')
                else:
                    continue
                if not target or not target[k][form]:
                    continue
                z = target[k+1][form] if k + 1 < len(target) else ''
                yield book, page, label, role, x, target[k][form], z


def history(records, form):
    data = list(events(records, form))
    vocab, models = train(data)
    by = defaultdict(list)
    for book, page, label, role, x, y, z in data:
        a, b = vocab[x[-1]], vocab[y[0]]
        by[book, page, role].append((a, b, b))
        if role == 'wrap':
            if label:
                by[book, page, label].append((a, b, b))
            if z:
                by[book, page, 'matched'].append((a, b, vocab[z[0]]))
    sums = defaultdict(lambda: defaultdict(lambda: np.zeros(3)))
    null = defaultdict(lambda: np.zeros(N_PERM))
    rng = np.random.default_rng(35864)
    for (book, page, role), pairs in by.items():
        n = len(pairs)
        if n < 2:
            continue
        a, b, c = np.array(pairs).T
        model = models[book]

        def record(kind, right, order=None):
            # The exact null sum is the sum over all n^2 products, divided by n.
            expected = model[np.ix_(a, right)].sum() / n
            delta = model[a, right].sum() - expected
            sums[kind][book] += (1, n, delta)
            if order is not None:
                null[kind] += model[a, right[order]].sum(axis=1) - expected

        if role in ('wrap', 'matched'):
            order = rng.permuted(np.broadcast_to(np.arange(n), (N_PERM, n)), axis=1)
            record(role, b, order)
            if role == 'matched':
                record('second', c, order)
        else:
            record(role, b)
    for book, (pages, n, d) in sums['matched'].items():
        sums['first_minus_second'][book] = np.array([pages, n, d - sums['second'][book][2]])
    null['first_minus_second'] = null['matched'] - null['second']
    return sums, null


def voynich(book):
    sums = defaultdict(lambda: defaultdict(lambda: np.zeros(3)))
    for row in load(OUT.parent / 'cross' / (book + '-pages.tsv')):
        role = row['role']
        if role not in ('in', 'wrap') or (role == 'in' and row['shift'] == '1'):
            continue
        if row['shift'] == '1':
            role = 'second'
        delta = float(row['actual']) - float(row['expected'])
        sums[role][row['q']] += (1, int(row['n']), delta)
    return sums


def rounded(x):
    return round(float(x), 6)


def summarize(name, sums, null, stats, details, ratios):
    books = sorted(sums['in'])
    idx = np.random.default_rng(35865).integers(len(books), size=(N_BOOT, len(books)))
    averaged, resampled = {}, {}
    for role, counts in sums.items():
        assert counts.keys() <= set(books)
        arr = np.array([counts.get(b, (0, 0, 0)) for b in books])
        pages, n, gain = arr.sum(axis=0)
        averaged[role] = gain / n
        totals = arr[idx].sum(axis=1)
        resampled[role] = totals[:, 2] / totals[:, 1]
        lo, hi = np.quantile(resampled[role], [.025, .975])
        p = ''
        if role in null:
            p = rounded((1 + np.sum(null[role] >= gain - 1e-9)) / (N_PERM + 1))
        for b, (m, k, d) in sorted(counts.items()):
            details.append(dict(corpus=name, role=role, cluster=b, pages=int(m), n=int(k),
                                bits=rounded(d/k)))
        stats.append(dict(corpus=name, role=role, clusters=len(counts), pages=int(pages), n=int(n),
                          bits=rounded(gain/n), lo=rounded(lo), hi=rounded(hi), p=p,
                          positive=int(sum(arr[:, 2] > 1e-10))))
    for role in ('wrap', 'same_seg'):
        if role not in averaged:
            continue
        assert np.all(resampled['in'] > 0)
        lo, hi = np.quantile(resampled[role] / resampled['in'], [.025, .975])
        ratios.append(dict(corpus=name, numerator=role, denominator='in',
                           ratio=rounded(averaged[role]/averaged['in']), lo=rounded(lo), hi=rounded(hi)))


def sensitivity(records):
    """Refit on random pages with sample size close to the Voynich corpus."""
    rng = np.random.default_rng(35866)
    groups = defaultdict(lambda: defaultdict(list))
    for event in events(records, 0):
        book, page, label, role, *_ = event
        groups[book, page][role].append(event)
    pages = [g for g in groups.values() if len(g['in']) >= 2]
    special = [e for (b, p), g in groups.items() if b == 'w4'
               for e in g['wrap'] if e[2] == 'new_seg']
    print('w4 new_seg:', len(special), 'etc:', sum(e[4] == 'etc' for e in special),
          'wildu:', sum(e[5] == 'wildu' for e in special),
          'c → w:', sum(e[4][-1] == 'c' and e[5][0] == 'w' for e in special))

    results = []
    for rep in range(199):
        selected = []
        for i in rng.choice(len(pages), 204, replace=False):
            g = pages[i]
            selected.append(g['in'])
            w = g['wrap']
            k = round(.75 * len(w))
            if k >= 2:
                selected.append([w[j] for j in rng.choice(len(w), k, replace=False)])
        vocab, models = train([event for group in selected for event in group])
        sums = defaultdict(lambda: np.zeros(2))
        for group in selected:
            model = models[group[0][0]]
            left = [vocab[e[4][-1]] for e in group]
            right = [vocab[e[5][0]] for e in group]
            n = len(group)
            expected = model[np.ix_(left, right)].sum() / n
            sums[group[0][3]] += n, model[left, right].sum() - expected
        ni, a = sums['in']
        nw, b = sums['wrap']
        results.append(dict(sample=rep+1, in_n=int(ni), wrap_n=int(nw),
                            in_bits=rounded(a/ni), wrap_bits=rounded(b/nw),
                            ratio=rounded((b/nw)/(a/ni))))
    write(OUT / 'volume.tsv', results)
    for k in ('in_n', 'wrap_n', 'in_bits', 'wrap_bits', 'ratio'):
        print(k, np.quantile([r[k] for r in results], [0, .025, .5, .975, 1]))


if __name__ == '__main__':
    records = []
    for book, rows in groupby(readrows(), key=lambda r: r[0]):
        rows = list(rows)
        records.append((rows, segment_edges(book, rows)))
    assert len(records) == 59
    stats, details, ratios = [], [], []
    for form, name in enumerate(('expanded', 'written')):
        summarize(name, *history(records, form), stats, details, ratios)
    for book in ('ZL', 'IT'):
        summarize(book, voynich(book), {}, stats, details, ratios)
    write(OUT / 'stats.tsv', stats)
    write(OUT / 'clusters.tsv', details)
    write(OUT / 'ratio.tsv', ratios)
    sensitivity(records)
