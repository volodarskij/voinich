"""Повторяемость цепочек абзацных состояний на разных физических листах T."""
import csv
import hashlib
import itertools
import os
import re
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

for variable in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[variable] = '1'
import numpy as np

HERE = Path(__file__).resolve().parent
SOURCE = HERE / '../../paragraphs/results'
B = 19_999
SEED = 361703
LENGTHS = range(3, 9)
VIEWS = ('номера', 'форма')
NULLS = ('перестановка', 'переходы', 'фильтр')
METRICS = ('максимум', 'пары')
TESTS = list(itertools.product(LENGTHS, VIEWS, (1, 2), METRICS))
EDITIONS = ('ZL', 'IT_aligned')
ALL_TESTS = len(TESTS) * len(EDITIONS) * len(NULLS)


def checksum(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def read(name):
    with (SOURCE / (name + '.tsv')).open(encoding='utf-8', newline='') as stream:
        return list(csv.DictReader(stream, delimiter='\t'))


def write(name, header, rows):
    with (HERE / (name + '.tsv')).open('w', encoding='utf-8', newline='') as stream:
        out = csv.writer(stream, delimiter='\t', lineterminator='\n')
        out.writerow(header.split())
        out.writerows(rows)


def folio(page):
    return re.fullmatch(r'(f[0-9]+)[rv]', page).group(1)


def edges(x):
    return tuple(int(k) for k in np.bincount(4 * x[:-1] + x[1:], minlength=16))


def paths(x, rng, n):
    """Точное число путей, выбор ранга, затем восстановление строки этого ранга."""
    @lru_cache(None)
    def branches(prev, left):
        result = []
        for state in range(4):
            i = 4 * prev + state
            if left[i]:
                rest = left[:i] + (left[i] - 1,) + left[i + 1:]
                count = sum(b[2] for b in branches(state, rest)) if any(rest) else 1
                if count:
                    result.append((state, rest, count))
        return result

    start, table = int(x[0]), edges(x)
    count = sum(b[2] for b in branches(start, table)) if len(x) > 1 else 1
    assert 0 < count < 2**63
    ranks = np.arange(count) if n is None else rng.integers(count, size=n)
    unique, restore = np.unique(ranks, return_inverse=True)
    found = np.empty((len(unique), len(x)), dtype=np.int32)
    found[:, 0] = start
    for i, rank in enumerate(unique.tolist()):
        state, rest = start, table
        for j in range(1, len(x)):
            for nxt, after, ways in branches(state, rest):
                if rank < ways:
                    state, rest = nxt, after
                    found[i, j] = state
                    break
                rank -= ways
        assert rank == 0 and not any(rest) and state == x[-1]
        assert edges(found[i]) == table
    branches.cache_clear()
    return count, found[restore]


def refilter(rows, transition, mapping, rng):
    """Первая строка — исходный порядок. Первый абзац страницы неподвижен."""
    emit = np.array([[float(r[f'emit{k}']) for k in '1234'] for r in rows])
    evidence = np.exp(emit - emit.max(axis=1, keepdims=True))
    prior = np.array([float(rows[0][f'prior{k}']) for k in '1234'])
    order = np.tile(np.arange(len(rows)), (B + 1, 1))
    order[1:, 1:] = rng.permuted(order[1:, 1:], axis=1)
    result = np.empty_like(order, dtype=np.int32)
    for j, r in enumerate(rows):
        z = prior * evidence[order[:, j]]
        posterior = z / z.sum(axis=1, keepdims=True)
        reference = [float(r[f'post{k}']) for k in '1234']
        np.testing.assert_allclose(posterior[0], reference, rtol=1e-12, atol=1e-13)
        result[:, j] = mapping[posterior.argmax(axis=1)]
        prior = posterior @ transition
    return result


def source(edition):
    ed = edition.split('_')[0]
    seq = {r['page']: np.array(r[edition].split(), dtype=np.int32) - 1
           for r in read('sequences') if r['q'] == 'T'}
    records = defaultdict(list)
    for r in read('states'):
        if r['ed'] == ed and r['q'] == 'T':
            assert r['fold'] == '0'
            records[r['page']].append(r)
    assert seq.keys() == records.keys()
    for page, x in seq.items():
        assert [int(r['para']) for r in records[page]] == list(range(1, len(x) + 1))
        assert np.all((x >= 0) & (x < 4))
    profile = sorted([r for r in read('profiles') if r['ed'] == ed and r['fold'] == '0'],
                     key=lambda r: int(r['state']))
    transition = np.array([[float(r[f'next{k}']) for k in '1234'] for r in profile])
    np.testing.assert_allclose(transition.sum(1), np.ones(4))
    names = '1234' if ed == 'ZL' else next(r['mapping'] for r in read('agreement') if r['scope'] == '0')
    assert sorted(names) == list('1234')
    return seq, records, transition, np.array(list(names), dtype=np.int32) - 1


def samples(edition, pages):
    seq, records, transition, mapping = source(edition)
    bank = {name: [] for name in NULLS}
    generators = [np.random.default_rng([SEED, EDITIONS.index(edition), j])
                  for j in range(len(NULLS))]
    for page, x in seq.items():
        loose = generators[0].permuted(np.tile(x, (B, 1)), axis=1)
        count, conditional = paths(x, generators[1], B)
        filtered = refilter(records[page], transition, mapping, generators[2])
        np.testing.assert_array_equal(filtered[0], x)
        bank[NULLS[0]].append(np.vstack((x, loose)))
        bank[NULLS[1]].append(np.vstack((x, conditional)))
        bank[NULLS[2]].append(filtered)
        pages.append([edition, page, folio(page), len(x), digits(x), changes(x), count,
                      f'{np.mean(conditional != x):.6f}'])
    return seq, records, {name: np.hstack(parts) for name, parts in bank.items()}


def digits(x):
    return ''.join(str(v + 1) for v in x)


def shape(s):
    lookup = dict(zip(dict.fromkeys(s), 'ABCD'))
    return ''.join(lookup[v] for v in s)


def changes(x):
    return sum(int(a != b) for a, b in zip(x, x[1:]))


def catalogue(edition, seq, records, hits, summary):
    """Медленная проверка исходных статистик и все адреса повторяющихся мотивов."""
    values = []
    for length in LENGTHS:
        for view in VIEWS:
            by_motif = defaultdict(list)
            for page, x in seq.items():
                for j in range(len(x) - length + 1):
                    s = digits(x[j:j + length])
                    if changes(s):
                        m = s if view == VIEWS[0] else shape(s)
                        by_motif[m].append((page, j, s))
            support = {m: len({folio(p) for p, _, _ in items}) for m, items in by_motif.items()}
            for threshold in (1, 2):
                counts = [d for m, d in support.items() if changes(m) >= threshold]
                values.extend((max(counts, default=0), sum(d * (d - 1) // 2 for d in counts)))
            for m in sorted(by_motif, key=lambda a: (-support[a], a)):
                d = support[m]
                if d < 2:
                    continue
                addresses = []
                meta = [edition, length, view, m, changes(m), d]
                for page, j, s in by_motif[m]:
                    rows = records[page]
                    addresses.append(f'{page} §{j+1}–{j+length} ({s})')
                    hits.append(meta + [page, j + 1, j + length,
                                        rows[j]['start'], rows[j + length - 1]['end'], s])
                summary.append(meta + [len(addresses), ' | '.join(addresses)])
    return np.array(values)


@lru_cache(None)
def tables(length):
    # Код окна — число с цифрами 0…3. Ведущие нули соответствуют состоянию 1.
    size = 4**length
    shape_codes = np.empty(size, dtype=np.int32)
    jumps = np.empty(size, dtype=np.int8)
    for code, s in enumerate(itertools.product(range(4), repeat=length)):
        ranks = dict(zip(dict.fromkeys(s), range(4)))
        shape_codes[code] = sum(ranks[a] * 4**j for j, a in enumerate(reversed(s)))
        jumps[code] = changes(s)
    assert np.array_equal(jumps[shape_codes], jumps)
    return shape_codes, jumps


def scores(batch, ids, n, length):
    """Пары (окно, лист) сворачиваются один раз, независимо от числа вхождений."""
    shape_codes, jumps = tables(length)
    rows = len(batch)
    size = len(jumps)
    base = np.arange(rows, dtype=np.int32)[:, None] * size
    assert rows * size * n < 2**31
    columns = []
    for codes in (batch, shape_codes[batch]):
        keys = ((base + codes) * n + ids).ravel()
        keys.sort()
        motifs = keys[np.r_[True, keys[1:] != keys[:-1]]] // n
        first = np.flatnonzero(np.r_[True, motifs[1:] != motifs[:-1]])
        d = np.diff(np.r_[first, len(motifs)])
        groups, names = np.divmod(motifs[first], size)
        for threshold in (1, 2):
            use = jumps[names] >= threshold
            support, group = d[use], groups[use]
            maxima = np.zeros(rows, dtype=np.int32)
            np.maximum.at(maxima, group, support)
            pairs = np.bincount(group, weights=support * (support - 1) // 2, minlength=rows)
            columns.extend([maxima, pairs])
    return np.column_stack(columns).astype(np.int32)


def measure(seq, bank):
    sheets = sorted(set(map(folio, seq)))
    result = []
    for length in LENGTHS:
        start, ids = [], []
        offset = 0
        for p, x in seq.items():
            for j in range(len(x) - length + 1):
                start.append(offset + j)
                ids.append(sheets.index(folio(p)))
            offset += len(x)
        indices = np.array(start)
        ids = np.array(ids, dtype=np.int32)
        parts = []
        for j in range(0, len(bank), 1024):
            chunk = bank[j:j+1024]
            codes = chunk[:, indices].copy(order='C')
            for k in range(1, length):
                codes *= 4
                codes += chunk[:, indices + k]
            parts.append(scores(codes, ids, len(sheets), length))
        result.append(np.vstack(parts))
    return np.hstack(result)


def compare(edition, null, stats, details):
    # Обе ступени ранжирования включают исходную строку. Связки консервативны.
    assert stats.shape == (B + 1, len(TESTS))
    ranks = np.empty_like(stats)
    for j, column in enumerate(stats.T):
        ranks[:, j] = B + 1 - np.searchsorted(np.sort(column), column, side='left')
    best = ranks.min(axis=1)
    overall = np.mean(best <= best[0])
    for key, column, r in zip(TESTS, stats.T, ranks[0]):
        value, simulated = column[0], column[1:]
        p = r / (B + 1)
        low, high = np.quantile(simulated, [.025, .975], method='inverted_cdf')
        details.append([edition, null, *key, value, f'{simulated.mean():.5f}', low, high,
                        f'{p:.5f}', f'{min(1.0, p * ALL_TESTS):.5f}'])
    return [edition, null, f'{best[0] / (B + 1):.5f}', f'{overall:.5f}']


def holm(rows):
    previous = 0
    for j, r in enumerate(sorted(rows, key=lambda a: float(a[3]))):
        previous = max(previous, min(1.0, (len(rows) - j) * float(r[3])))
        r.append(f'{previous:.5f}')


def self_test():
    # Контроль динамической программы полным перебором коротких цепочек.
    for length, symbols in [(1, (0, 3)), (6, range(4)), (8, (0, 3))]:
        groups = defaultdict(list)
        for s in itertools.product(symbols, repeat=length):
            x = np.array(s, dtype=np.int32)
            groups[(s[0], edges(x))].append(s)
        for group in groups.values():
            k, draws = paths(np.array(group[0]), None, None)
            assert k == len(group) and draws.tolist() == [list(s) for s in group]
    # Перекрытия и обе стороны одного листа считаются вместе.
    ids = np.array([0, 0, 0, 1, 2], dtype=np.int32)
    batch = np.array([[0, 1, 1, 1, 2], [4, 4, 4, 4, 8]], dtype=np.int32)
    assert scores(batch, ids, 3, 3).tolist() == [
        [2, 1, 0, 0, 3, 3, 0, 0], [2, 1, 2, 1, 3, 3, 3, 3]]


def main():
    for line in (HERE / 'design.sha256').read_text(encoding='utf-8').splitlines():
        target, path = line.split('  ')
        assert checksum(HERE / path) == target, path
    self_test()
    pages, hits, summary, details, omnibus = [], [], [], [], []
    for edition in EDITIONS:
        seq, records, bank = samples(edition, pages)
        # Два способа подсчёта должны совпасть и на произвольных последовательностях.
        rng = np.random.default_rng([SEED, 7, EDITIONS.index(edition)])
        synthetic = [{p: rng.integers(4, size=len(x), dtype=np.int32) for p, x in seq.items()}
                     for _ in range(23)]
        rows = np.stack([np.concatenate(list(s.values())) for s in synthetic])
        checks = np.stack([catalogue(edition, s, records, [], []) for s in synthetic])
        np.testing.assert_array_equal(measure(seq, rows), checks)
        expected = catalogue(edition, seq, records, hits, summary)
        for null in NULLS:
            statistics = measure(seq, bank[null])
            np.testing.assert_array_equal(statistics[0], expected)
            omnibus.append(compare(edition, null, statistics, details))
            print(*omnibus[-1], flush=True)
    holm(omnibus)
    meta = 'редакция длина запись мотив смены листов '
    write('pages', 'редакция страница лист абзацев метки смены путей доля_изменённых_позиций', pages)
    write('hits', meta + 'страница с_абзаца до_абзаца начало конец метки', hits)
    write('map', meta + 'вхождений адреса', summary)
    write('tests', 'редакция контроль длина запись минимум_смен показатель факт среднее_нуля '
          'нижние_2.5% верхние_97.5% p p_Бонферрони_288', details)
    write('omnibus', 'редакция контроль минимум_p p_поиск_48 p_Холм_6', omnibus)


if __name__ == '__main__':
    main()
