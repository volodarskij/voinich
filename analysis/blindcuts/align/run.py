"""Descriptive cross-transcription alignment. See PLAN.md for the frozen selection."""
import argparse
import csv
import hashlib
import itertools
import math
from collections import defaultdict, Counter
from dataclasses import dataclass
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA, OUT = HERE.parent / 'data', HERE.parent / 'out'
EDITIONS = ('ZL', 'IT')
GROUPS = ('strict', 'shifted', 'edited', 'near_edit', 'all')
GOLD = ('00', '10', '01', '11', '0?', '1?', '?0', '?1', '??')
MODELS = GOLD[:4]


def write_tsv(name, columns, rows):
    with (HERE / name).open('w', encoding='utf8', newline='') as f:
        writer = csv.writer(f, delimiter='\t', lineterminator='\n')
        writer.writerow(columns.split())
        writer.writerows(rows)


def by_id(path):
    out = {}
    with path.open(encoding='utf8', newline='') as f:
        for row in csv.DictReader(f, delimiter='\t'):
            key = row.pop('id')
            if not key or key in out:
                raise ValueError(f'{path}: duplicate or empty id {key}')
            out[key] = row
    if not out:
        raise ValueError(f'{path}: empty file')
    return out


def read_texts(edition):
    records = by_id(DATA / f'{edition}_test.tsv')
    texts = {key: row['text'] for key, row in records.items()}
    for key, x in texts.items():
        page, number = key.rsplit('.', 1)
        if not page or not number.isdigit() or len(x) < 2 or set(x) & set(' .,\t'):
            raise ValueError(f'{edition}: invalid record {key}, {x}')
    return texts


def annotation(edition, texts):
    rows = by_id(DATA / f'{edition}_gold.tsv')
    if rows.keys() != texts.keys():
        raise ValueError(f'{edition}: gold id mismatch')
    labels = {}
    for key, row in rows.items():
        words, cuts = row['words'].split(' '), row['cuts']
        if (not all(words) or ''.join(words) != texts[key] or
                len(words) != len(cuts)+1 or set(cuts) - set('.,')):
            raise ValueError(f'{edition}: bad gold {key}')
        values = ['0'] * (len(texts[key])-1)
        p = 0
        for word, cut in zip(words, cuts):
            p += len(word)
            values[p-1] = '1' if cut == '.' else '?'
        labels[key] = ''.join(values)
    return labels


def predictions(edition, texts):
    rows = by_id(OUT / f'{edition}.tsv')
    if rows.keys() != texts.keys():
        raise ValueError(f'{edition}: prediction id mismatch')
    result = {}
    for key, row in rows.items():
        mask, prob = row['mask'], row['prob'].split()
        if not (len(mask) == len(prob) == len(texts[key])-1):
            raise ValueError(f'{edition}: prediction size mismatch {key}')
        for i, (flag, value) in enumerate(zip(mask, prob), start=1):
            p = float(value)
            if not 0 <= p <= 1 or flag != str(int(p >= 0.5)):
                raise ValueError(f'{edition}: prediction {key} {i}: {flag} {p}')
        result[key] = list(zip(mask, prob))
    return result


def distance(x, y):
    """Bit-vector Levenshtein distance, using one Python integer per bit vector."""
    bits = defaultdict(int)
    for i, c in enumerate(x):
        bits[c] |= 1 << i
    plus, minus = ~0, 0
    score, high = len(x), 1 << (len(x)-1)
    for c in y:
        match = bits[c]
        v = match | minus
        h = (((match & plus) + plus) ^ plus) | match
        hp = minus | ~(h | plus)
        hm = plus & h
        score += bool(hp & high) - bool(hm & high)
        hp = (hp << 1) | 1
        plus = (hm << 1) | ~(v | hp)
        minus = hp & v
    return score


def matrix(x, y):
    rows = [list(range(len(y)+1))]
    for i, a in enumerate(x):
        row = [i+1]
        for j, b in enumerate(y):
            row.append(min(row[-1]+1, rows[i][j+1]+1, rows[i][j]+(a != b)))
        rows.append(row)
    return rows


def forced_letters(x, y):
    # Every path consumes x[i] once, via either deletion or a diagonal edge.
    # An edge belongs to some shortest path iff prefix + cost + suffix = optimum.
    n, m = len(x), len(y)
    front = matrix(x, y)
    back = matrix(x[::-1], y[::-1])
    cost = front[-1][-1]
    matches = {}
    for i, a in enumerate(x):
        pre, post = front[i], back[n-i-1]
        if any(pre[j] + 1 + post[m-j] == cost for j in range(m+1)):
            continue
        choices = [j for j, b in enumerate(y)
                   if pre[j] + (a != b) + post[m-j-1] == cost]
        if len(choices) == 1 and a == y[choices[0]]:
            matches[i] = choices[0]
    return matches


def consensus_by_intersection(x, y):
    """Independent check using intersections of matched positions at every DP tie."""
    previous = [(j, set()) for j in range(len(y)+1)]
    for i, a in enumerate(x):
        row = [(i+1, set())]
        for j, b in enumerate(y):
            d, pairs = previous[j]
            choices = [(d+(a != b), pairs | ({(i, j)} if a == b else set())),
                       (row[-1][0]+1, row[-1][1]),
                       (previous[j+1][0]+1, previous[j+1][1])]
            cost = min(d for d, _ in choices)
            row.append((cost, set.intersection(*(m for d, m in choices if d == cost))))
        previous = row
    return previous[-1]


def anchors(x, y):
    """Return pairs of 1-based letter counts to the left of the joint."""
    if x == y:
        return [(i, i) for i in range(1, len(x))]
    forced = forced_letters(x, y)
    return [(i, j) for i, j in forced.items()
            if all(forced.get(i+k) == j+k for k in range(-3, 3))]


def page(key):
    return key.rsplit('.', 1)[0]


def number(key):
    return int(key.rsplit('.', 1)[1])


def choose_lines(z, t):
    """Select pairs before reading annotation or predictions. Keep a rejection log."""
    pairs, audit = {}, []
    for side in sorted(set(map(page, z)) | set(map(page, t))):
        zz = sorted((k for k in z if page(k) == side), key=number)
        tt = sorted((k for k in t if page(k) == side), key=number)
        zs, ts = defaultdict(list), defaultdict(list)
        for a in zz:
            for b in tt:
                d = distance(z[a], t[b])
                zs[a].append((d, b))
                ts[b].append((d, a))
        for scores in [*zs.values(), *ts.values()]:
            scores.sort()
        candidates, records = {}, {}
        for a in zz:
            if not zs[a]:
                audit.append([a, '', '', '', '', 'no_page'])
                continue
            d, b = zs[a][0]
            strict = a in t and z[a] == t[a]
            if strict:
                b = a
            zgap = zs[a][1][0]-d if len(zs[a]) > 1 else math.inf
            tgap = ts[b][1][0]-ts[b][0][0] if len(ts[b]) > 1 else math.inf
            if strict:
                reason = 'strict'
            elif ts[b][0][1] != a:
                reason = 'nonmutual'
            elif min(zgap, tgap) < 2:
                reason = 'small_gap'
            elif min(len(z[a]), len(t[b])) < 12:
                reason = 'short'
            elif d * 5 > max(len(z[a]), len(t[b])):
                reason = 'distant'
            else:
                reason = 'edited' if d else 'shifted'
            if reason in GROUPS:
                candidates[a] = b
            records[a] = [a, b, d, zgap, tgap, reason]
        for a, b in candidates.items():
            label = records[a][-1]
            if label != 'strict' and any(
                (number(a)-number(c)) * (number(b)-number(e)) < 0
                for c, e in candidates.items()
            ):
                records[a][-1] = 'crossing'
            else:
                pairs[a] = (b, label, records[a][2])
        audit.extend(records.values())
    assert len({v[0] for v in pairs.values()}) == len(pairs)
    assert {a for a in z if z[a] == t.get(a)} == {
        a for a, (b, g, d) in pairs.items() if g == 'strict'}
    return pairs, audit


def context(x, i):
    return x[max(0, i-10):i] + '|' + x[i:i+10]


@dataclass(frozen=True)
class Joint:
    a: str
    b: str
    i: int
    j: int
    group: str
    near: bool

    def groups(self):
        yield self.group
        if self.near:
            yield 'near_edit'
        yield 'all'


def align(z, t):
    pairs, audit = choose_lines(z, t)
    joints, lines = [], []
    for a, (b, group, d) in pairs.items():
        x, y = z[a], t[b]
        assert distance(x, y) == d
        if x != y:
            assert consensus_by_intersection(x, y) == (d, set(forced_letters(x, y).items()))
        sites = anchors(x, y)
        assert sites == [(v, u) for u, v in anchors(y, x)]
        near_n = 0
        for i, j in sites:
            assert x[i-1:i+1] == y[j-1:j+1]
            near = context(x, i) != context(y, j)
            assert not near or group == 'edited'
            joints.append(Joint(a, b, i, j, group, near))
            near_n += near
        lines.append((a, b, group, number(b)-number(a), len(x), len(y), d, len(sites), near_n))
    assert len(joints) == len({(s.a, s.i) for s in joints}) == len({(s.b, s.j) for s in joints})
    return joints, lines, audit


def ratio(a, b):
    return f'{a / b:.6f}' if b else 'NA'


def agreement(nums):
    a, b, c, d = (nums[k] for k in MODELS)
    return ratio(a + d, a + b + c + d), ratio(2*d, 2*d + b + c)


def scope(sites):
    return len(set(page(s.a) for s in sites)), len(set(s.a for s in sites)), len(sites)


def gold_tables(subsets, truth):
    rows = []
    for group in GROUPS:
        sites = subsets[group]
        count = Counter(truth[s] for s in sites)
        known = sum(count[k] for k in MODELS)
        rows.append((group, *scope(sites), known, len(sites)-known,
                     *(count[k] for k in GOLD), *agreement(count)))
    write_tsv('gold.tsv', 'group sides pairs joints definite uncertain ' +
              ' '.join('g' + k for k in GOLD) + ' agreement dice', rows)
    return rows


def model_tables(subsets, truth, guess):
    summary, joint = [], []
    for group in GROUPS:
        sites = subsets[group]
        known = [s for s in sites if '?' not in truth[s]]
        votes = Counter(guess[s] for s in known)
        cases = defaultdict(list)
        for s in sites:
            cases[truth[s]].append(s)
        for key in GOLD:
            group_votes = Counter(guess[s] for s in cases[key])
            joint.append((group, key, *scope(cases[key]), *(group_votes[v] for v in MODELS)))
        count = Counter((truth[s], guess[s]) for s in known)
        summary.append((group, *scope(known), *(votes[k] for k in MODELS), *agreement(votes),
                        count['00', '11'], ratio(count['00', '11'], len(cases['00'])),
                        count['11', '00'], ratio(count['11', '00'], len(cases['11']))))
    write_tsv('joint.tsv', 'group gold sides pairs joints m00 m10 m01 m11', joint)
    write_tsv('models.tsv', 'group sides pairs definite m00 m10 m01 m11 agreement dice '
              'g00_m11 rate_g00_m11 g11_m00 rate_g11_m00', summary)
    return summary


def evaluate(models):
    z, t = map(read_texts, EDITIONS)
    sites, lines, audit = align(z, t)
    subsets = defaultdict(list)
    for s in sites:
        for group in s.groups():
            subsets[group].append(s)

    # No spaces or predictions have been loaded above this point.
    gz, gt = map(annotation, EDITIONS, (z, t))
    truth = {s: gz[s.a][s.i-1] + gt[s.b][s.j-1] for s in sites}
    write_tsv('selection.tsv', 'ZL IT distance gap_ZL gap_IT result', audit)
    write_tsv('pairs.tsv', 'ZL IT group delta len_ZL len_IT distance joints near_edit', lines)
    summary = gold_tables(subsets, truth)
    print('Gold', *summary, sep='\n')
    names = [DATA / f'{e}_{k}.tsv' for e in EDITIONS for k in ('test', 'gold')]
    if models:
        pz, pt = map(predictions, EDITIONS, (z, t))
        names.extend(OUT / f'{e}.tsv' for e in EDITIONS)
        guess = {s: pz[s.a][s.i-1][0] + pt[s.b][s.j-1][0] for s in sites}
        print('Models', *model_tables(subsets, truth, guess), sep='\n')
        write_tsv('addresses.tsv', 'group near_edit ZL pos_ZL IT pos_IT gold models '
                  'prob_ZL prob_IT context_ZL context_IT',
                  ((s.group, int(s.near), s.a, s.i, s.b, s.j, truth[s], guess[s],
                    pz[s.a][s.i-1][1], pt[s.b][s.j-1][1], context(z[s.a], s.i), context(t[s.b], s.j))
                   for s in sites))
    write_tsv('inputs_models.tsv' if models else 'inputs_text.tsv', 'path sha256',
              ((p.relative_to(HERE.parent), hashlib.sha256(p.read_bytes()).hexdigest())
               for p in (HERE / 'PLAN.md', *names)))


def self_test():
    # Intersection of matching letters over all optimal paths by direct enumeration.
    def enumerate_paths(x, y, i=0, j=0):
        if i == len(x) or j == len(y):
            yield len(x) + len(y) - i - j, set()
            return
        for d, p in enumerate_paths(x, y, i+1, j):
            yield d+1, p
        for d, p in enumerate_paths(x, y, i, j+1):
            yield d+1, p
        for d, p in enumerate_paths(x, y, i+1, j+1):
            same = x[i] == y[j]
            yield d + int(not same), p | ({(i, j)} if same else set())

    words = [''.join(w) for k in range(1, 4) for w in itertools.product('ab', repeat=k)]
    for x, y in itertools.product(words, repeat=2):
        paths = list(enumerate_paths(x, y))
        optimum = min(d for d, _ in paths)
        assert distance(x, y) == matrix(x, y)[-1][-1] == optimum
        assert set(forced_letters(x, y).items()) == set.intersection(
            *(s for d, s in paths if d == optimum))
    assert anchors('tabcdef', 'xabcdef') == [(4, 4)]
    assert anchors('aabcdef', 'abcdef') == []
    assert anchors('tabcdef', 'abcdef') == [(4, 3)]
    a, b = 'a' * 12, 'b' * 12
    assert choose_lines({'f.1': a}, {'f.2': a})[0] == {'f.1': ('f.2', 'shifted', 0)}
    assert not choose_lines({'f.1': a}, {'f.2': a, 'f.3': a})[0]
    assert not choose_lines({'f.1': a, 'f.2': b}, {'f.1': b, 'f.2': a})[0]
    assert agreement({'00': 4, '10': 2, '01': 2, '11': 2}) == ('0.600000', '0.500000')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=('text', 'models'))
    args = parser.parse_args()
    self_test()
    evaluate(args.stage == 'models')
