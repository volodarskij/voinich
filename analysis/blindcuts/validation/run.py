"""Estimate paired spacing contrasts from the compact local measurement table."""
from collections import defaultdict
import csv
from pathlib import Path
import numpy as np

D = Path(__file__).resolve().parent
TRIALS = 20_000
SEED = 68531


def read(path):
    with (D / path).open(encoding='utf8') as fp:
        yield from csv.DictReader(fp, delimiter='\t')


def save(name, rows):
    with (D / name).open('w', encoding='utf8', newline='') as fp:
        w = csv.DictWriter(fp, fieldnames=rows[0].keys(), delimiter='\t', lineterminator='\n')
        w.writeheader()
        for row in rows:
            w.writerow({k: f'{v:.7f}' if isinstance(v, (float, np.floating)) else v
                        for k, v in row.items()})


def indexed(path):
    rows = list(read(path))
    index = {r['id']: r for r in rows}
    assert len(index) == len(rows)
    return index


def label(text, gold):
    words, cuts = gold['words'].split(), gold['cuts']
    assert ''.join(words) == text and len(words)-1 == len(cuts) and set(cuts) <= set('.,')
    ans = []
    for j, word in enumerate(words):
        if j:
            ans.append(('dot' if cuts[j-1] == '.' else 'comma', ()))
        size = len(word)
        for k in range(1, size):
            ans.append(('inside', (k == 1, k == size-1, 0 if size <= 4 else 1 if size <= 6 else 2)))
    assert len(ans) == len(text)-1
    return ans


def observations():
    texts = indexed('../data/ZL_test.tsv')
    gold = indexed('../data/ZL_gold.tsv')
    scores = indexed('../out/ZL.tsv')
    assert set(texts) == set(gold) == set(scores)
    tags = {}
    for key, t in texts.items():
        tags[key] = label(t['text'], gold[key])
        mask = scores[key]['mask']
        assert len(mask) == len(tags[key]) and set(mask) <= {'0', '1'}
    seen = set()
    for r in read('measurements.tsv'):
        key, k = r['id'], int(r['k'])
        assert (key, k) not in seen and 0 < k < len(texts[key]['text'])
        seen.add((key, k))
        pair = texts[key]['text'][k-1:k+1]
        tag, pos = tags[key][k-1]
        page = key.split('.')[0]
        mask = int(scores[key]['mask'][k-1])
        values = {a: int(r[a])/float(r['h']) for a in ('box', 'ink', 'ink45', 'ink75') if r[a]}
        if 'ink' in values:
            values['box_same'] = values['box']
        yield page, key, pair, tag, pos, mask, values


def cluster_stats(pages):
    # A sampled physical leaf contributes all its available sides, with multiplicity.
    leaves = defaultdict(list)
    for page, d in pages.items():
        assert page[-1] in 'rv'
        leaves[page[:-1]].append(d)
    m = len(leaves)
    if m < 2:
        return dict(leaves=m, low='', high='', omit_min='', omit_max='')
    total = np.array([sum(v) for v in leaves.values()])
    count = np.array([len(v) for v in leaves.values()])
    picks = np.random.default_rng(SEED).integers(m, size=(TRIALS, m))
    samples = total[picks].sum(axis=1)/count[picks].sum(axis=1)
    lo, hi = np.quantile(samples, [.025, .975])
    leave_out = (total.sum()-total)/(count.sum()-count)
    return dict(leaves=m, low=lo, high=hi, omit_min=leave_out.min(), omit_max=leave_out.max())


def contrast(rows, metric, test, match):
    cells = defaultdict(lambda: [[], []])
    for page, key, pair, tag, pos, mask, values in rows:
        if metric not in values or tag not in ('inside', test):
            continue
        flag = mask if test == 'mask' else int(tag == test)
        base = {'side': (), 'pair': (pair,), 'line': (pair, key), 'position': (pair, pos)}[match]
        cells[page, base][flag].append(values[metric])

    by_page = defaultdict(list)
    matched = []
    totals = [0, 0]
    for (page, base), (a, b) in cells.items():
        totals[0] += len(a)
        totals[1] += len(b)
        if not (a and b):
            continue
        weight = len(a)*len(b)/(len(a)+len(b))
        avg0, avg1 = sum(a)/len(a), sum(b)/len(b)
        by_page[page].append((len(a), len(b), weight, avg0, avg1))
        if (metric, test, match) == ('ink', 'mask', 'pair'):
            matched.append(dict(page=page, pair=base[0], n0=len(a), n1=len(b),
                                weight=weight, mean0=avg0, mean1=avg1, diff=avg1-avg0))
    info = dict(metric=metric, test=test, match=match)
    details = []
    for page, data in by_page.items():
        n0, n1, w, a, b = np.array(data).T
        avg0, avg1 = np.average(a, weights=w), np.average(b, weights=w)
        details.append(dict(**info, page=page, groups=len(w), n0=int(n0.sum()), n1=int(n1.sum()),
                            mean0=avg0, mean1=avg1, diff=avg1-avg0))
    effects = {r['page']: r['diff'] for r in details}
    mean = lambda k: np.mean([r[k] for r in details]) if details else ''
    result = dict(**info, before0=totals[0], before1=totals[1],
                  n0=sum(r['n0'] for r in details), n1=sum(r['n1'] for r in details),
                  mean0=mean('mean0'), mean1=mean('mean1'), diff=mean('diff'),
                  positive=sum(d > 1e-12 for d in effects.values()), sides=len(details),
                  **cluster_stats(effects))
    return result, details, matched


def main():
    rows = list(observations())
    effects, details, matched = [], [], []
    for metric in ('ink', 'box', 'box_same', 'ink45', 'ink75'):
        for test, match in [('mask', m) for m in ('pair', 'side', 'line', 'position')] + [
                ('dot', 'pair'), ('comma', 'pair')]:
            effect, sides, cells = contrast(rows, metric, test, match)
            effects.append(effect)
            details.extend(sides)
            matched.extend(cells)
    save('effects.tsv', effects)
    save('sides.tsv', details)
    save('matched.tsv', matched)
    for r in effects[:6]:
        print(r['metric'], r['test'], r['match'], 'n1', r['n1'], 'n0', r['n0'],
              'diff', round(r['diff'], 5) if r['sides'] else 'NA', 'sides', r['sides'])


if __name__ == '__main__':
    main()
