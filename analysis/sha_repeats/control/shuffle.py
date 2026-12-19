"""Permutation check for repetitions in paragraph lines of each transcription."""
from collections import Counter, defaultdict
from pathlib import Path
import csv
import hashlib
import random
import re
import statistics

HERE = Path(__file__).resolve().parent
SOURCE = HERE / '../../stage61/out/manuscript.tsv'
SEED = 20261215
N = 499
METRICS = ['adjacent_equal', 'pairs_2', 'pairs_3', 'pairs_4', 'max_run_3']


def parse(text):
    """Match stage38/iv.py with commas as separators. Empty strings are gaps."""
    text = re.sub(r'<![^>]*>', '', text).strip()
    text = re.sub(r'<[%$]>|<@H=[^>]+>', '', text)
    text = re.sub(r'\[[^\]]*\]', '?', text).replace('{', '').replace('}', '')
    words = re.split(r'<->|<~>|[.,]|\s+', text.strip('., '))
    return [w if re.fullmatch('[oeaydiklrtnqshcpfmg]+', w) else '' for w in words]


def load(edition):
    with SOURCE.open(encoding='utf-8', newline='') as f:
        return {r['locus']: parse(r[edition]) for r in csv.DictReader(f, delimiter='\t')
                if r[edition + '_type'][1:2] == 'P'}


def permuted(lines, rng):
    for line in lines:
        words = [w for w in line if w]
        rng.shuffle(words)
        it = iter(words)
        yield [next(it) if w else '' for w in line]


def windows(lines, n):
    for line in lines:
        for i in range(len(line) - n + 1):
            t = tuple(line[i:i+n])
            if '' not in t:
                yield t


def runs(lines, counts):
    """Contiguous starts in a row, each sharing a triple with another row."""
    seen_in = defaultdict(set)
    starts = []
    for row, line in enumerate(lines):
        for i in range(len(line) - 2):
            t = tuple(line[i:i+3])
            if counts.get(t, 0) > 1:
                seen_in[t].add(row)
                starts.append((row, i, t))
    lengths = {}
    for row, i, t in starts:
        if len(seen_in[t]) >= 2:
            lengths[row, i] = 1 + lengths.get((row, i - 1), 0)
    best = max(lengths.values(), default=0)
    return best, [(row, end - best + 2) for (row, end), k in lengths.items() if k == best]


def measure(lines):
    pairs = []
    for n in (2, 3, 4):
        counts = Counter(windows(lines, n))
        pairs.append(sum(k * (k - 1) // 2 for k in counts.values() if k > 1))
        if n == 2:
            adjacent = sum(k for (x, y), k in counts.items() if x == y)
        if n == 3:
            best, where = runs(lines, counts)
    return [adjacent, *pairs, best], where


def check():
    assert parse('<%>a.k,[a:k].da?<->a<~>{sh}or<$>') == ['a', 'k', '', '', 'a', 'shor']
    assert measure([['a'] * 5]) == ([4, 6, 3, 1, 0], [])
    assert measure([['a'] * 5, ['a'] * 3]) == ([6, 15, 6, 1, 3], [(0, 1)])
    assert measure([['a', '', 'a'], ['a']]) == ([0] * 5, [])
    assert measure([list('abcdef'), list('abc'), list('bcd'), list('cde'), list('def')])[1] == [(0, 1)]
    for src, out in zip([list('aabb'), ['a', '', 'b']], permuted([list('aabb'), ['a', '', 'b']], random.Random(1))):
        assert sorted(src) == sorted(out)
        assert list(map(bool, src)) == list(map(bool, out))


def write(name, header, rows):
    with (HERE / name).open('w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, delimiter='\t', lineterminator='\n')
        w.writerow(header)
        w.writerows(rows)


def main():
    check()
    print('Input SHA-256', hashlib.sha256(SOURCE.read_bytes()).hexdigest())
    results, summary = [], []
    for edition, seed in [('ZL', SEED), ('IT', SEED + 1)]:
        data = load(edition)
        lines = list(data.values())
        observed, where = measure(lines)
        labels = list(data)
        print(edition, 'seed', seed, 'lines', len(lines), 'readable', sum(bool(w) for line in lines for w in line))
        print(METRICS, observed, 'longest runs, 1-based:', [(labels[row], i) for row, i in where], flush=True)
        results.append([edition, 0, *observed])
        rng = random.Random(seed)
        trials = []
        for i in range(1, N + 1):
            sample, _ = measure(list(permuted(lines, rng)))
            trials.append(sample)
            results.append([edition, i, *sample])
        for metric, real, sims in zip(METRICS, observed, zip(*trials)):
            k = sum(x >= real for x in sims)
            row = [edition, metric, real, N, f'{statistics.mean(sims):.3f}', min(sims),
                   statistics.median(sims), max(sims), k, f'{(k+1)/(N+1):.4f}']
            print(*row, flush=True)
            summary.append(row)
    write('trials.tsv', ['edition', 'trial', *METRICS], results)
    write('summary.tsv', ['edition', 'metric', 'observed', 'N', 'mean', 'min', 'median', 'max',
                          'ge_observed', 'p_upper'], summary)


if __name__ == '__main__':
    main()
