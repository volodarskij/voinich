"""Recount by token tuples. SHA-256 is only used to verify the stored digest."""
import csv
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import groupby
from math import comb

from scan import BASE, OUT, read


def direct(lines, n):
    groups = defaultdict(list)
    for locus, (_, words) in lines.items():
        windows = zip(*(words[i:] for i in range(n))) if n else [tuple(words)]
        for start, key in enumerate(windows, 1):
            if key and all(key):
                groups[key].append((locus, start))
    return groups


def compare(name, expected):
    with (OUT / name).open(encoding='utf-8', newline='') as f:
        rows = csv.reader(f, delimiter='\t')
        next(rows)
        actual = Counter(map(tuple, rows))
    wanted = Counter(tuple(map(str, row)) for row in expected)
    assert actual == wanted, (name, (wanted-actual).most_common(1), (actual-wanted).most_common(1))
    print(name, len(expected), 'OK')


def longest_run(groups):
    starts = sorted((locus, pos) for locs in groups.values()
                    if len({l for l, _ in locs}) > 1 for locus, pos in locs)
    # Consecutive starts within one line have the same position minus index.
    runs = groupby(enumerate(starts), key=lambda x: (x[1][0], x[1][1] - x[0]))
    return max((len(list(run)) for _, run in runs), default=0)


def main():
    matches, extended, summary, control = [], [], [], {}
    for mode, extra in [('ZL', False), ('IT', False), ('ZL+', False), ('ZL', True), ('IT', True)]:
        lines = read(mode, extended=extra)
        label = mode + '_extended' if extra else mode
        paragraphs = {l for l, (kind, _) in lines.items() if kind.startswith('P')}
        for n in (range(4, max(len(w) for _, w in lines.values())+2) if extra else range(6)):
            groups = direct(lines, n)
            p = {key: [(l, i) for l, i in locs if l in paragraphs] for key, locs in groups.items()}
            for scope, table in [('all', groups), ('P', p)]:
                counts = [len(v) for v in table.values() if v]
                pairs = sum(comb(k, 2) for k in counts)
                summary.append((label, scope, n or 'line', sum(counts), len(counts),
                                sum(k > 1 for k in counts), sum(k for k in counts if k > 1), pairs))
                if scope == 'P' and label in ('ZL', 'IT') and n in (2, 3, 4):
                    control[mode, f'pairs_{n}'] = pairs
            for key, locs in groups.items():
                if len(locs) < 2:
                    continue
                text = ' '.join(key)
                row = [mode, n or 'line', text, sha256(text.encode()).hexdigest()]
                if not extra:
                    row.extend([len(locs), len(p[key])])
                row.append(' '.join(f'{l}:{i}' for l, i in locs))
                (extended if extra else matches).append(row)
            if extra:
                if max(map(len, groups.values()), default=0) < 2:
                    assert n == (26 if mode == 'ZL' else 10)
                    break
                if n == (25 if mode == 'ZL' else 9):
                    start = 27 if mode == 'ZL' else 35
                    assert [v for v in groups.values() if len(v) > 1] == [
                        [('f57v.3', start), ('f57v.3', start+17)]]
                continue
            if n == 4:
                assert p['ol', 'shedy', 'qokedy', 'qokeedy'] == [('f75v.47', 5), ('f84r.22', 4)]
                assert len(p['shedy', 'qol', 'shedy', 'qokaiin']) == (2 if mode == 'IT' else 1)
            if n == 5:
                assert all(len(v) == 1 for v in groups.values())
            if mode != 'ZL+':
                if n == 2:
                    control[mode, 'adjacent_equal'] = sum(len(v) for (a, b), v in p.items() if a == b)
                if n == 3:
                    control[mode, 'max_run_3'] = longest_run(p)
    compare('matches.tsv', matches)
    compare('extended.tsv', extended)
    compare('summary.tsv', summary)
    path = BASE / 'control/summary.tsv'
    if path.exists():
        with path.open(encoding='utf-8', newline='') as f:
            rows = list(csv.DictReader(f, delimiter='\t'))
        observed = {(r['edition'], r['metric']): int(r['observed']) for r in rows}
        assert len(rows) == len(control) and observed == control, (observed, control)
        print('control/summary.tsv', len(control), 'observations OK')


if __name__ == '__main__':
    main()
