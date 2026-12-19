"""Check the exported counts and balance against a direct reading without NumPy."""
from collections import Counter, defaultdict
import csv
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent))
from iv import read


def table(name):
    with open(root / name) as f:
        return list(csv.DictReader(f, delimiter='\t'))


def verify():
    inner = defaultdict(Counter)
    final = {}
    for r in read('ZL'):
        if r.kind not in {'P0','P1'} or r.end or len(r.words) < 5:
            continue
        for j in range(1, len(r.words)):
            if not r.words[j] or set(r.cuts[j-1:j+1]) - {'.',','}:
                continue
            word = r.words[j]
            stem = word[:-1].rstrip('i')
            suffix = word[len(stem):]
            key = (r.hand, r.lang, r.ill, stem)
            if j == len(r.words)-1:
                assert r.name not in final
                final[r.name] = key, suffix
            else:
                inner[key][suffix] += 1
    audit = table('finals.tsv')
    assert len(audit) == len(final)
    total = Counter()
    expected = Counter()
    n = 0
    for row in audit:
        key, suffix = final[row['name']]
        assert row['t'] == suffix and row['s'] == key[-1]
        counts = inner[key]
        denominator = sum(counts.values())
        assert int(row['n_ref']) == denominator
        if denominator == 0:
            continue
        n += 1
        for label in ('M','R','L','N','iin','in','r','m','l'):
            def member(s):
                return s.endswith(label.lower()) if label.isupper() else label == s
            total[label] += int(member(suffix))
            count = sum(z for s,z in counts.items() if member(s))
            if label.isupper():
                assert count == int(row[label])
            expected[label] += count / denominator

    rows = table('debit.tsv')
    results = {r['outcome']:r for r in rows if r['sample']=='ZL' and r['match']=='hand lang ill s'}
    for label in total:
        r = results[label]
        assert n == int(r['nt']) and total[label] == int(r['seen'])
        assert abs(float(r['expected']) - expected[label]) <= .00501
        assert abs(float(r['delta']) - 100*(total[label]-expected[label])/n) <= .000501
    for r in rows + table('after_a.tsv'):
        assert float(r['lo']) <= float(r['delta']) <= float(r['hi'])
    print(f'{len(final)} targets, {n} matched, {len(total)} suffix checks passed.')


if __name__ == '__main__':
    verify()
