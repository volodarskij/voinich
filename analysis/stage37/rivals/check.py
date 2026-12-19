"""Enumerate perfect matchings within quire/language/hand blocks."""
import math
import sys
from collections import Counter
from functools import lru_cache
from pathlib import Path

OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(OUT.parent))
from fold import prep
from source import FILES, load, write, fol

UNIT = 2 * math.lcm(*range(1, 13))
EPS = 1e-10
MODES = ('sided', 'free', 'no_center', 'no_deepest', 'nonadjacent', 'vs_neighbors')
SECTIONS = ('all', 'ABCDEFG', 'T', 'no115', 'minus', 'minus_no115')


def features(rows, k):
    """Build within-line character windows independently of fold.get."""
    if k == 0:
        return {word for row in rows for word in row.words if word}
    result = set()
    for row in rows:
        tail = ''
        for i, word in enumerate(row.words):
            if not word or (i and row.cuts[i - 1] not in ('.', ',')):
                tail = ''
            text = tail + word
            result.update(text[j:j+k] for j in range(len(text) - k + 1))
            tail = text[-(k-1):]
    return result


def cosine(a, b):
    return len(a & b) / math.sqrt(max(1, len(a) * len(b)))


@lru_cache(None)
def matchings(remaining, allowed):
    if not remaining:
        return ((),)
    i = remaining[0]
    return tuple(((i, j),) + rest for j in remaining[1:] if allowed[i][j]
                 for rest in matchings(tuple(t for t in remaining[1:] if t != j), allowed))


def convolve(x, y):
    result = Counter()
    for a, n in x.items():
        for b, m in y.items():
            result[a + b] += n * m
    assert sum(result.values()) == sum(x.values()) * sum(y.values())
    return result


def rank(s, others):
    if not others:
        return UNIT // 2, UNIT
    wins = sum(s > t + EPS for t in others)
    ties = sum(abs(s - t) <= EPS for t in others)
    top = UNIT // (1 + ties) if wins + ties == len(others) else 0
    return (2 * wins + ties) * (UNIT // (2 * len(others))), top


def stats(block, retained, scores, pos, mode):
    leaves = [p for _, a, b in retained for p in (a, b)]
    universe = [p for _, a, b in block for p in (a, b)]
    n = len(leaves)
    assert n <= 12  # UNIT covers all possible denominators in these blocks
    ids = tuple(range(n))
    direct = mode == 'vs_neighbors'
    restricted = mode == 'nonadjacent' or direct
    near = [[q for q in universe if abs(pos[p] - pos[q]) == 1] for p in leaves]

    def edge(i, j):
        if mode == 'sided':
            return i % 2 != j % 2
        return i != j and (not restricted or leaves[j] not in near[i])

    allowed = tuple(tuple(edge(i, j) for j in ids) for i in ids)
    options = matchings(ids, allowed)
    actual = tuple((i, i + 1) for i in range(0, n, 2))
    assert actual in options
    if not restricted:
        assert len(options) == (math.factorial(n // 2) if mode == 'sided'
                                else math.prod(range(1, n, 2)))
    points = {}
    detail = []
    for i, p in enumerate(leaves):
        candidates = [j for j in ids if edge(i, j)]
        for j in candidates:
            rivals = near[i] if direct else [leaves[t] for t in candidates if t != j]
            pts = rank(scores[p, leaves[j]], [scores[p, q] for q in rivals])
            points[i, j] = pts if rivals or not direct else (0, 0)
            if j == (i ^ 1) and (rivals or not direct):
                detail.append(dict(sheet=retained[i // 2][0], folio=p, mate=leaves[j],
                                   center=int(leaves[j] in near[i]), rivals=','.join(rivals),
                                   rank=pts[0] / UNIT, top=pts[1] / UNIT))
    dist = Counter()
    top_sum = 0
    for pairs in options:
        value = top = 0
        for a, b in pairs:
            value += points[a, b][0] + points[b, a][0]
            top += points[a, b][1] + points[b, a][1]
        dist[value] += 1
        top_sum += top
        if pairs == actual:
            observed = value
            observed_top = top
    if not restricted:
        assert sum(t * count for t, count in dist.items()) == len(options) * n * UNIT // 2
    return dist, observed, observed_top, top_sum / len(options), detail


def run(ed):
    rows, blocks, _ = prep(ed)
    surviving = [f'f{i}' for i in [*range(1, 57), *range(103, 117)]
                 if fol(f'f{i}r') or fol(f'f{i}v')]
    assert set(surviving) == {p for p, rr in rows.items() if rr[0].q != 'M'}
    pos = {p: i for i, p in enumerate(surviving)}
    deepest = {max((s for b in blocks.values() for s, _, _ in b if s[0] == q),
                   key=lambda s: int(s[1:])) for q in 'ABCDEFGT'}
    centers = {s for block in blocks.values() for s, a, b in block
               if s[0] != 'M' and pos[b] - pos[a] == 1}
    assert centers == {'A4', 'C4', 'D4', 'E4', 'F4', 'G4', 'T6'}
    assert deepest == centers | {'B3'}
    summary, leaves = [], []
    for method, k in [('small', 3), ('six', 6), ('main', 10), ('word', 0), ('adjacent', None)]:
        vals = {p: features(rr, k) for p, rr in rows.items()} if k is not None else {}
        scores = {(p, q): (cosine(vals[p], vals[q]) if k is not None
                           else -abs(int(p[1:]) - int(q[1:])))
                  for block in blocks.values() for _, a, b in block for p in (a, b)
                  for _, c, d in block for q in (c, d) if p != q}
        for mode in MODES:
            cache = {}
            for section in SECTIONS:
                dropped = set()
                if mode not in ('sided', 'free'):
                    dropped.update(deepest if mode == 'no_deepest' else centers)
                if 'no115' in section:
                    dropped.add('T2')
                if 'minus' in section:
                    dropped.update(('C2', 'T3'))
                meta = dict(book=ed, method=method, mode=mode, section=section)
                distribution = Counter({0: 1})
                total = top = top_mean = sheets = anchors = 0
                for (q, lang, hand), block in blocks.items():
                    if q == 'M' or (section in ('ABCDEFG', 'T') and q not in section):
                        continue
                    retained = tuple(v for v in block if v[0] not in dropped)
                    if len(retained) < 2:
                        continue
                    if retained not in cache:
                        # Centers may serve as fixed neighbors, never as assigned mates here.
                        reference = [v for v in block if v in retained or v[0] in centers]
                        cache[retained] = stats(reference, retained, scores, pos, mode)
                    hist, value, best, expected, detail = cache[retained]
                    distribution = convolve(distribution, hist)
                    sheets += len(retained)
                    anchors += len(detail)
                    total += value
                    top += best
                    top_mean += expected
                    if section == 'all' and method == 'small':
                        leaves.extend(dict(**meta, lang=lang, hand=hand, **r) for r in detail)
                upper = sum(n for t, n in distribution.items() if t >= total)
                ways = sum(distribution.values())
                scale = UNIT * anchors
                expected = sum(t * n for t, n in distribution.items()) / (scale * ways)
                summary.append(dict(**meta, sheets=sheets, anchors=anchors,
                                    score=round(total / scale, 8), null=round(expected, 8),
                                    top=round(top / scale, 8), top_null=round(top_mean / scale, 8),
                                    upper=upper, ways=ways, p=f'{upper / ways:.10g}'))
    return summary, leaves


if __name__ == '__main__':
    data = [run(ed) for ed in FILES]
    summary, leaves = [sum(parts, []) for parts in zip(*data)]
    baseline = {(r['book'], r['method'], r['set']): float(r['score'])
                for r in load(OUT.parent / 'fold/summary.tsv')}
    for r in summary:
        if r['mode'] == 'sided' and r['section'] != 'minus_no115':
            key = r['book'], r['method'], ('main' if r['section'] == 'all' else r['section'])
            assert abs(r['score'] - baseline[key]) < 0.00000051, key
    write(OUT / 'summary.tsv', summary)
    write(OUT / 'leaves.tsv', leaves)
