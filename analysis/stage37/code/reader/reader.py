"""Читатель. Запуск python3 reader.py. Импорт reader.choose(book, query, A, B)."""
import csv
from collections import Counter, defaultdict
from functools import lru_cache
from itertools import combinations, groupby
from pathlib import Path
from statistics import mean

HERE = Path(__file__).resolve().parent
INPUT = HERE.parent / 'hide' / 'text.tsv'


def words(field):
    w = field.split() if isinstance(field, str) else list(field)
    if len(w) != 6:
        raise ValueError('Ожидалось 6 групп')
    return w


def read(path):
    rows = defaultdict(list)
    with path.open(encoding='utf-8', newline='') as f:
        for d in csv.DictReader(f, delimiter='\t'):
            rows[d['book']].append((d['item'], [words(d[k]) for k in ('query', 'A', 'B')]))
    return dict(rows)


def aliases(rows):
    """Попарные эквиваленты букв из вариантов начального слова. Выбор A/B здесь неизвестен."""
    counts = Counter()
    for _, (q, a, b) in rows:
        x, y = sorted((a[0], b[0]), key=len)
        if len(x) + 1 != len(y) or len(y) != len(q[0]):
            continue
        for letters in zip(q[0][1:], x, y[1:]):
            for u, v in combinations(letters, 2):
                if u != v:
                    counts[tuple(sorted((u, v)))] += 1
    result = {}
    for (u, v), _ in counts.most_common():
        if u not in result and v not in result:
            result[u] = result[v] = u
    return str.maketrans(result)


def tails(row, mapping):
    return [[t.translate(mapping) for t in words(field)[1:]] for field in row]


@lru_cache(maxsize=120000)
def similarity(x, y):
    """Удвоенная длина наибольшей общей подпоследовательности, делённая на сумму длин."""
    if x == y:
        return 1.0
    last = [0] * (len(y) + 1)
    for c in x:
        curr = [0]
        for j, v in enumerate(y):
            curr.append(last[j] + 1 if c == v else max(last[j+1], curr[-1]))
        last = curr
    return 2 * last[-1] / (len(x) + len(y))


def evidence(rows):
    """Средние совпадения с лучшим вариантом. Контроль — все попарные сдвиги строк."""
    first, late = ([], []), ([], [])
    for i, (q, _, _) in enumerate(rows):
        for j, (_, a, b) in enumerate(rows):
            early_score = max(similarity(q[0], c[0]) for c in (a, b))
            late_score = max(sum(similarity(x,y) for x,y in zip(q[1:], c[1:])) / 4 for c in (a, b))
            first[int(i != j)].append(early_score)
            late[int(i != j)].append(late_score)
    return [mean(g) for g in (*first, *late)]


def pattern(w):
    """Шаблон равенства букв во всей тройке с сохранением пробелов."""
    subst = {' ': 0}
    return tuple(subst.setdefault(x, len(subst)) for x in ' '.join(w))


def trigrams(rows, reverse=False):
    return {pattern(w[i:i+3][::-1] if reverse else w[i:i+3])
            for row in rows for w in row for i in range(len(w)-2)}


def squeezed(t):
    return ''.join(c for c, _ in groupby(t))


def pair(x, y):
    return .65 * similarity(x, y) + .35 * similarity(squeezed(x), squeezed(y))


def score(q, a):
    """Общие знаки, слова со сдвигом и упорядоченное частичное выравнивание."""
    n = len(q)
    matrix = [[pair(x, y) ** 2 for y in a] for x in q]
    bag = (sum(map(max, matrix)) + sum(map(max, zip(*matrix)))) / (2*n)
    last = [0.] * (n+1)
    for row in matrix:
        curr = [0.]
        for i, v in enumerate(row):
            curr.append(max(last[i]+v, last[i+1], curr[-1]))
        last = curr
    ordered = last[-1] / n
    joined = similarity(''.join(q), ''.join(a))
    return .40 * ordered + .30 * bag + .30 * joined


class Reader:
    def __init__(self, data):
        self.maps = {b: aliases(rows) for b, rows in data.items()}
        tail = {b: [tails(row, self.maps[b]) for _, row in rows] for b, rows in data.items()}
        self.patterns = {b: trigrams(rows) for b, rows in tail.items()}
        self.counts = Counter(z for g in self.patterns.values() for z in g)
        self.tests = {}
        for b, rows in tail.items():
            first, first_bg, late, late_bg = evidence(rows)
            direct = sum(self.others(b, z) for z in self.patterns[b])
            reversed_hits = sum(self.others(b, z) for z in trigrams(rows, reverse=True))
            early_signal = first - first_bg > .25
            long_signal = late - late_bg > .15
            order = direct - reversed_hits > 5 * (len(data)-1)
            self.tests[b] = dict(valid=int(early_signal or long_signal), meaning=int(long_signal and order),
                                 long_signal=int(long_signal), pairs=len(self.maps[b])//2,
                                 first=first, first_bg=first_bg, late=late, late_bg=late_bg,
                                 direct=direct, reversed=reversed_hits)

    def others(self, book, z):
        return self.counts[z] - int(z in self.patterns[book])

    def scores(self, book, query, A, B):
        q, a, b = tails((query, A, B), self.maps[book])
        t = self.tests[book]
        def f(c):
            base = score(q, c)
            if t['valid'] and not t['long_signal']:
                # При переносе одной группы она может образовать разрыв с двумя соседними.
                absent = self.others(book, pattern(c[:3])) == 0
                return pair(q[0], c[0]) + .62 * absent + .09 * base
            return base
        return f(a), f(b)

    def choose(self, book, query, A, B):
        a, b = self.scores(book, query, A, B)
        return 'A' if a >= b else 'B'


@lru_cache(maxsize=1)
def trained():
    return Reader(read(INPUT))


def choose(book, query, A, B):
    """Замороженный метод для новых троек из той же книги. На входе строки или списки групп."""
    return trained().choose(book, query, A, B)


def save(name, header, rows):
    with (HERE / name).open('w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, delimiter='\t', lineterminator='\n')
        w.writerow(header)
        w.writerows(rows)


def main():
    data = read(INPUT)
    reader = Reader(data)
    output = []
    diagnostics = []
    for book, rows in data.items():
        t = reader.tests[book]
        for item, row in rows:
            target = reader.choose(book, *row)
            output.append((book, item, target, t['valid'], t['meaning']))
        diagnostics.append([book] + [round(x, 5) if isinstance(x, float) else x for x in t.values()])
    save('guesses.tsv', ['book','item','target','valid','meaning'], output)
    save('diagnostics.tsv', ['book', *next(iter(reader.tests.values())).keys()], diagnostics)
    print('Строк', len(output), 'Книг', len(data))
    print('Книги по (valid, meaning, long_signal)', Counter(tuple(r[1:4]) for r in diagnostics))


if __name__ == '__main__':
    main()
