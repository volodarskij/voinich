"""Поиск совпадающих цепочек между руками. Достаточно Python 3.10+."""
import csv
import hashlib
import random
import re
import statistics
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path
from typing import NamedTuple

BASE = Path(__file__).resolve().parent
PROJECT = BASE.parents[2]
MS = PROJECT / "analysis/stage61/out/manuscript.tsv"
ZL = PROJECT / "data/ZL3b-n.txt"
SEED = 711923
N = 199


class Row(NamedTuple):
    leaf: int
    hand: str
    lang: str
    locus: str
    words: tuple


def read(version):
    meta = {}
    for line in ZL.read_text().splitlines():
        if m := re.match(r'^<(f(\d+)[rv]\d*)>', line):
            fields = dict(re.findall(r'\$([A-Z])=(\w)', line))
            if fields.get('H') in set('12345'):
                meta[m[1]] = (int(m[2]), fields['H'], fields.get('L', '-'))
    with MS.open() as f:
        for record in csv.DictReader(f, delimiter='\t'):
            if record["page"] not in meta or record[version+"_type"][1:2] != 'P':
                continue
            t = re.sub(r'<![^>]*>|<[%$]>', '', record[version])
            t = re.sub(r'\[[^\]]*\]', '?', t).replace('{', '').replace('}', '')
            tokens = re.split(r'<->|<~>|[.,]|\s+', t.strip('., '))
            words = tuple(w if re.fullmatch('[oeaydiklrtnqshcpfmg]+', w) else '' for w in tokens)
            yield Row(*meta[record["page"]], record['locus'], words)


def leaf_counts(rows):
    leaves = defaultdict(set)
    for r in rows:
        leaves[r.leaf].update(r.words)
    return Counter(w for words in leaves.values() for w in words if w)


# Смещения четырёх последующих слов относительно первого, размах 5–7.
OFFSETS = {n: list(combinations(range(1, n), 4)) for n in range(5, 8)}


def chains(w):
    n = len(w)
    for i in range(n-4):
        if w[i]:
            for a,b,c,d in OFFSETS[min(7,n-i)]:
                key = (w[i], w[i+a], w[i+b], w[i+c], w[i+d])
                if '' not in key:
                    yield key


def exact(w, k):
    for i in range(len(w)-k+1):
        key = w[i:i+k]
        if '' not in key:
            yield key


def matches(rows, freq, extract=chains, log=None):
    seen = {}
    pairs, rare = set(), set()
    for i, current in enumerate(rows):
        for key in extract(current.words):
            first = seen.setdefault(key, i)
            if first == i:
                continue
            if type(first) is int:
                first = seen[key] = [first]
            if first[-1] == i:
                continue
            for j in first:
                prior = rows[j]
                if prior.leaf == current.leaf or prior.hand == current.hand:
                    continue
                pair = tuple(sorted((prior.leaf, current.leaf)))
                pairs.add(pair)
                df = min(freq[w] for w in key)
                if df <= 10:
                    rare.add(pair)
                if log is not None:
                    log.append((prior.locus, current.locus, prior.hand, current.hand, df,
                                ' '.join(key), ' '.join(w or '?' for w in prior.words),
                                ' '.join(w or '?' for w in current.words)))
            first.append(i)
    return len(rare), len(pairs)


def shuffle(row, rng):
    w = row.words
    pairs = [w[i:i+2] for i in range(0,len(w),2)]
    rng.shuffle(pairs)
    return row._replace(words=sum(pairs, ()))


def save(name, header, values):
    with (BASE / name).open('w', newline='') as f:
        writer = csv.writer(f, delimiter='\t', lineterminator='\n')
        writer.writerow(header)
        writer.writerows(values)


def run():
    for path in (ZL, MS, BASE/'FORECAST.md'):
        print(path.name, hashlib.sha256(path.read_bytes()).hexdigest())
    logs = {}
    for version in ('ZL','IT'):
        rows = list(read(version))
        freq = leaf_counts(rows)
        print(version, 'строк', len(rows), 'листов', len(set(r.leaf for r in rows)),
              'читаемых слов по рукам', sorted(Counter(r.hand for r in rows for w in r.words if w).items()))
        hits = []
        observed = matches(rows, freq, log=hits)
        print('5 из 7, пары листов (редкие, все)', observed, 'совпадений',len(hits))
        logs[version] = hits
        header = ['locus1','locus2','hand1','hand2','min_df','chain','line1','line2']
        save(version+'_chains.tsv', header, hits)
        k = 3
        while True:
            exact_hits = []
            counts = matches(rows, freq, lambda w: exact(w, k), exact_hits)
            print(k, 'подряд', counts, 'совпадений', len(exact_hits))
            if not counts[1]:
                break
            save(version+'_longest.tsv', header, exact_hits)
            k += 1
        if version == 'ZL':
            rng = random.Random(SEED)
            nulls = [matches([shuffle(row, rng) for row in rows], freq) for _ in range(N)]
            save('null.tsv', ['rare_leaf_pairs','all_leaf_pairs'], nulls)
            for x, values in zip(observed, zip(*nulls)):
                print('Фон', statistics.mean(values), 'q025–975', sorted(values)[4],sorted(values)[194],
                      'p+', (1+sum(y>=x for y in values))/(1+N))
    for strict in (True, False):
        joint = set.intersection(*[{(x[0],x[1],x[5]) for x in h if x[4]<=10 or not strict}
                                   for h in logs.values()])
        print('Подтверждено в обеих при тех же локусах и цепочке', strict, len(joint))


if __name__ == '__main__':
    run()
