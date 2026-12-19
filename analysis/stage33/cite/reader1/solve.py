"""Слепой поиск адресов. Нужен только Python 3."""
import csv
import re
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(name):
    with (HERE.parent / 'packet' / name).open(encoding='utf-8', newline='') as source:
        table = csv.reader(source, delimiter='\t')
        next(table)
        return list(table)


book = dict(read('book.tsv'))
queries = read('query.tsv')
single = defaultdict(set)
double = defaultdict(set)
freq = Counter()
for code, text in book.items():
    for segment in text.split('#'):
        words = re.findall('[a-z]+', segment)
        freq.update(words)
        for word in words:
            single[word].add(code)
        for pair in zip(words, words[1:]):
            double[pair].add(code)

# Рабочая гипотеза по серии ближайших совпадений, в том числе
# по группам, которых по отдельности нет в книге.
pairs = ('ao', 'kt', 'rs', 'yl', 'ed', 'in', 'fp')
swap = {p[j]: p[1-j] for p in pairs for j in (0, 1)}


def variants(word):
    for j, letter in enumerate(word):
        if letter in swap:
            yield word[:j] + swap[letter] + word[j+1:]


def decide(one, two):
    raw = one + two
    cut = len(one)
    for edits, candidates in enumerate(([raw], variants(raw))):
        hits = set()
        joined = set()
        for word in candidates:
            joined.update(single.get(word, ()))
            hits.update(double.get((word[:cut], word[cut:]), ()))
        hits.update(joined)
        if not hits:
            continue
        if len(hits) > 1:
            return '-', 'ambiguous'
        # Случайные соседства чаще у двух распространённых групп.
        limit = (20000, 2500)[edits] * (4 if joined else 1)
        if freq[one] * freq[two] > limit:
            return '-', 'frequent'
        return next(iter(hits)), ('exact', 'changed')[edits] + ('_single' if joined else '_pair')
    return '-', 'absent'


if __name__ == '__main__':
    counts = Counter()
    rows = []
    for key, one, two in queries:
        code, reason = decide(one, two)
        rows.append((key, code))
        counts[reason] += 1
    assert len(set(key for key, code in rows)) == len(queries)
    assert all(code in book or code == '-' for key, code in rows)
    with (HERE / 'answers.tsv').open('w', encoding='utf-8', newline='') as output:
        writer = csv.writer(output, delimiter='\t', lineterminator='\n')
        writer.writerow(('id', 'code'))
        writer.writerows(rows)
    print(len(book), len(queries), sum(code != '-' for key, code in rows), counts)
