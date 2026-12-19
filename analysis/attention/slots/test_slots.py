"""Cross-folio comparison of chains and paired lines in quire T. See PLAN.md."""
from collections import Counter, defaultdict
from itertools import combinations, product
from pathlib import Path
import csv
import os
import sys
for var in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[var] = '1'
sys.dont_write_bytecode = True
import numpy as np

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]
sys.path.insert(0, str(BASE / 'reverse'))
from corpus import pages, write

N = 4999


def read_paras(ed):
    with (BASE / 'paragraphs/alignment/pairs.tsv').open() as stream:
        strict = {(r['page'], int(r[ed.lower()])) for r in csv.DictReader(stream, delimiter='\t')
                  if r['strict'] == '1'}
    ps = [p for p in pages(ed) if p['q'] == 'T']
    assert len(ps) == 23
    folios = sorted({p['id'][:-1] for p in ps})
    groups = {}
    total = 0
    for p in ps:
        lines = p['lines']
        n = 0
        for j, line in enumerate(lines):
            if j == 0 or line['head'] or lines[j-1]['end']:
                n += 1
                total += 1
            if (p['id'], n) in strict:
                key = folios.index(p['id'][:-1]), p['id'], n
                groups.setdefault(key, []).append(line)
    assert len({k[1] for k in groups}) == 23 and len(folios) == 12
    return groups, total, folios


def unique_pairs(values):
    """Sum C(d,2) after keying each distinct (chain, folio) as chain*16+folio."""
    if not len(values):
        return 0
    ordered = np.sort(values)
    ids = ordered[np.r_[True, ordered[1:] != ordered[:-1]]] // 16
    runs = np.diff(np.r_[0, np.flatnonzero(ids[1:] != ids[:-1]) + 1, len(ids)])
    return int(runs @ (runs - 1) // 2)


def windows(words, k):
    for i in range(1, len(words)-k):
        chunk = tuple(words[i:i+k])
        if all(chunk) and len(set(chunk)) == k:
            yield i, chunk


def build_index(groups):
    vocab = sorted({w for lines in groups.values() for line in lines for w in line['words'] if w})
    lookup = {w: i+1 for i, w in enumerate(vocab)}
    assert len(vocab) < 2**18
    code, starts, where = [], {2: [], 3: []}, {2: [], 3: []}
    buckets = defaultdict(list)
    refs = {2: defaultdict(dict), 3: defaultdict(dict)}
    for (f, _, n), lines in groups.items():
        for line in lines:
            words = line['words']
            offset = len(code)
            code.extend(lookup.get(w, 0) for w in words)
            lengths = defaultdict(list)
            for i, word in enumerate(words[1:-1], 1):
                if word:
                    lengths[len(word)].append(offset + i)
            for ids in lengths.values():
                if len({code[i] for i in ids}) > 1:
                    buckets[len(ids)].append(ids)
            for k in (2, 3):
                for i in range(1, len(words)-k):
                    if all(words[i:i+k]):
                        starts[k].append(offset+i)
                        where[k].append(f)
                for i, chunk in windows(words, k):
                    refs[k][chunk].setdefault(f, (line['id'], n, i+1))
    slots = {k: (np.array(starts[k]), np.array(where[k])) for k in (2, 3)}
    moves = [np.array(x) for x in buckets.values()]
    return np.array(code), slots, moves, refs


def adjacency(row, slots):
    hits = []
    for k in (2, 3):
        i, f = slots[k]
        x, y = row[i], row[i+1]
        ok = x != y
        chain = (x << 18) + y
        if k == 3:
            z = row[i+2]
            chain = (chain << 18) + z
            ok &= (x != z) & (y != z)
        hits.append(unique_pairs((chain * 16 + f)[ok]))
    return hits


def shuffle(code, moves, rng):
    row = code.copy()
    for ids in moves:
        row[ids] = rng.permuted(code[ids], axis=1)
    return row


def direction(ref):
    effects = defaultdict(Counter)
    for chain, by_f in ref.items():
        canonical = min(chain, chain[::-1])
        for f in by_f:
            effects[canonical][f] += (1 if chain == canonical else -1)
    return effects


def roles(groups, ed):
    effects = {k: defaultdict(Counter) for k in ('early_1', 'early_2', 'across')}
    pairs = []
    for (f, page, n), lines in groups.items():
        valid = [i for i, line in enumerate(lines)
                 if len(line['words']) >= 5 and all(line['words'])]
        feasible = [(j-i, -i, j) for i, j in combinations(valid, 2)
                    if len(lines[i]['words']) == len(lines[j]['words'])]
        if not feasible:
            continue
        _, neg, j = max(feasible)
        a, b = lines[-neg], lines[j]
        pairs.append(dict(ed=ed, page=page, paragraph=n, early=a['id'], late=b['id'],
                          slots=len(a['words'])))
        for k in (1, 2):
            left, right = [{x for _, x in windows(line['words'], k)} for line in (a, b)]
            for chain in left ^ right:
                effects[f'early_{k}'][chain][f] += (1 if chain in left else -1)
        left, right = (set(line['words'][1:-1]) for line in (a, b))
        for x, y in product(left-right, right-left):
            effects['across'][tuple(sorted((x, y)))][f] += (1 if x < y else -1)
    return effects, pairs


def flip(effects, m):
    """Exact randomization under joint reversal of all contrasts of each folio."""
    matrix = np.zeros((m, len(effects)), dtype=np.int64)
    for j, counts in enumerate(effects.values()):
        for f, count in counts.items():
            matrix[f, j] = int(count > 0) - int(count < 0)
    signs = np.ones((2**(m-1), m), dtype=np.int64)
    signs[:, 1:] = np.array(list(product([1, -1], repeat=m-1)))
    shared = np.triu(matrix @ matrix.T, 1)
    products = (signs @ shared * signs).sum(axis=1)
    freq = np.abs(matrix).sum(axis=0)
    comparisons = int(freq @ (freq-1) // 2)
    return products, comparisons, int((freq >= 2).sum())


def report(ed, test, scores, comparisons='', shared=''):
    obs = int(scores[0])
    draws = scores[1:] if test.startswith('adj_') else scores
    q025, q975 = np.quantile(draws, (0.025, 0.975), method='nearest')
    p = int(np.sum(scores >= obs)) / len(scores)
    return dict(ed=ed, test=test, observed=obs, shared_types=shared, comparisons=comparisons,
                null_mean=round(float(draws.mean()), 4), null_sd=round(float(draws.std()), 4),
                q025=int(q025), q975=int(q975), ge=int(np.sum(scores >= obs)),
                denominator=len(scores), p=p)


def holm(rows):
    adj = 0
    for i, r in enumerate(sorted(rows, key=lambda a: a['p'])):
        adj = min(1., max(adj, r['p'] * (len(rows)-i)))
        r['p_holm'] = round(adj, 12)


def analyze(ed, seed):
    groups, total, folios = read_paras(ed)
    code, slots, moves, refs = build_index(groups)
    contrasts, pairs = roles(groups, ed)
    rng = np.random.default_rng(seed)
    scores = np.empty((N+1, 2), dtype=np.int64)
    scores[0] = adjacency(code, slots)
    for i in range(1, N+1):
        row = shuffle(code, moves, rng)
        if i == 1:
            for ids in moves:
                assert np.array_equal(np.sort(row[ids]), np.sort(code[ids]))
            assert np.array_equal(row == 0, code == 0)
        scores[i] = adjacency(row, slots)
    results = []
    for k in (2, 3):
        d = [len(ref) for ref in refs[k].values()]
        assert sum(u*(u-1)//2 for u in d) == scores[0, k-2]
        results.append(report(ed, 'adj_'+str(k), scores[:, k-2], shared=sum(u >= 2 for u in d)))
        contrasts['order_'+str(k)] = direction(refs[k])
    for key, eff in contrasts.items():
        values, count, shared = flip(eff, len(folios))
        results.append(report(ed, key, values, count, shared))
    summary = dict(ed=ed, pages=len({k[1] for k in groups}), folios=len(folios), paragraphs=total,
                   kept=len(groups), lines=sum(map(len, groups.values())), slots=len(code),
                   known=int(np.count_nonzero(code)), movable=sum(ids.size for ids in moves),
                   matched_paras=len(pairs), matched_folios=len({r['page'][:-1] for r in pairs}))
    return results, summary, pairs, refs


def examples(books):
    # First occurrence on each folio, separately by transcription. Sort by joint coverage.
    rows = []
    for k in (2, 3):
        zl, it = (book[k] for book in books)
        for motif in sorted(zl.keys() & it.keys(), key=lambda x: (-len(zl[x].keys() & it[x].keys()), x)):
            overlap = sorted(zl[motif].keys() & it[motif].keys())
            if len(overlap) < 2:
                break
            def refs(by_f):
                return ' '.join(f'{by_f[f][0]}@{by_f[f][1]}/{by_f[f][2]}' for f in overlap)
            rows.append(dict(k=k, words=' '.join(motif), d_zl=len(zl[motif]), d_it=len(it[motif]),
                             d_both=len(overlap), same_first_line=sum(zl[motif][f][0] == it[motif][f][0] for f in overlap),
                             zl=refs(zl[motif]), it=refs(it[motif])))
    return rows


def checks():
    # 12 independent copies of one fixed order give one extreme orientation.
    a = ('a', 'b')
    fixed = {a: {i: True for i in range(12)}}
    scores, n, shared = flip(direction(fixed), 12)
    assert scores[0] == n == 66 and shared == 1 and sum(scores >= 66) == 1
    assert np.all(flip(direction({**fixed, a[::-1]: fixed[a]}), 12)[0] == 0)
    assert list(windows(['s','a','b','','b','b','e'], 2)) == [(1, a)]
    # Equal-sized paired lines in each paragraph with a planted order.
    mock = {(i, f'f{i}r', 1): [dict(id=str(j), words=list(w)) for j,w in
                               enumerate(['sabcte','sxyzue'])] for i in range(12)}
    eff, _ = roles(mock, 'mock')
    for test in eff.values():
        hits, _, _ = flip(test, 12)
        assert np.sum(hits >= hits[0]) == 1
    code, slots, moves, _ = build_index(mock)
    baseline = adjacency(code, slots)
    rng = np.random.default_rng(42)
    trials = np.asarray([adjacency(shuffle(code, moves, rng), slots) for _ in range(99)])
    assert np.all(trials < baseline)


if __name__ == '__main__':
    checks()
    reports, counts, matched, books = [], [], [], []
    for ed, seed in [('ZL', 361771), ('IT', 361772)]:
        results, summary, pairs, refs = analyze(ed, seed)
        reports.extend(results)
        counts.append(summary)
        matched.extend(pairs)
        books.append(refs)
        print(summary, flush=True)
    assert len(reports) == 14
    holm(reports)
    for name, rows in [('tests', reports), ('counts', counts), ('matched', matched),
                       ('examples', examples(books))]:
        write(HERE / (name+'.tsv'), rows)
