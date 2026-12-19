"""Blind catalogue benchmark. Python 3 standard library only. Run with python3 -B generate.py."""
import hashlib
import json
import random
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parents[1]))
import iv

SEED = 270198734022
R = random.Random(SEED)
N = 12
SOURCE = [x for x in iv.read('ZL') if x.lang == 'A']
P = [x for x in SOURCE if x.ill in ('H', 'P') and x.kind == 'P0']
L = sorted({x.words[0] for x in SOURCE if x.kind in ('Lf', 'Lc')
            and len(x.words) == 1 and 4 <= len(x.words[0]) <= 6})
LENGTHS = [len(x.words) for x in P if 8 <= len(x.words) <= 12]
HEADS = [x.words[0] for x in P if x.words and len(x.words[0]) >= 3]
TAILS = [x.words[-1] for x in P if x.words and x.words[-1]]
START = {b: [w for w in HEADS if w.startswith(b[:2])] for b in L}
END = {b: [w for w in TAILS if w.endswith(b[2:]) and len(w) > len(b)-2] for b in L}
LABELS = [b for b in L if len(set(START[b])) >= 3 and len(set(END[b])) >= 3]
VOCAB = {w for x in P for w in x.words if w} | set(L)


def choose_labels():
    """Never give a line two edge readings within one book."""
    while True:
        names = R.sample(LABELS, N)
        if any(a != b and a[:2] == b[:2] and a.endswith(b[2:])
               for a in names for b in names):
            continue
        if all(set(START[b]).difference(names) and set(END[b]).difference(names)
               for b in names):
            return names


def order(graph):
    """All solutions, stopped at two. Each row is a list of A addresses for one B."""
    indices = sorted(range(N), key=lambda i: len(graph[i]))
    found = []
    path = [None] * N
    def visit(k, used):
        if k == N:
            found.append(path.copy())
            return
        j = indices[k]
        for a in graph[j]:
            if a not in used and len(found) < 2:
                path[j] = a
                visit(k+1, used | {a})
    visit(0, set())
    return found


def graph_design(positive):
    """Unlabelled template first. Actual permutation independent of graph construction."""
    while True:
        addresses = list(range(N)) + list(range(6))
        R.shuffle(addresses)
        g = [[addresses[2*j], addresses[2*j+1]] if j < 6 else [addresses[j+6]]
             for j in range(N)]
        if any(len(set(row)) != len(row) for row in g):
            continue
        solutions = order(g)
        if len(solutions) != int(positive):
            continue
        R.shuffle(g)
        if positive:
            base, = order(g)
            sequence = R.sample(range(N), N)
            rename = dict(zip(base, sequence))
        else:
            sequence = None
            rename = dict(enumerate(R.sample(range(N), N)))
        labelled = [[rename[i] for i in row] for row in g]
        by_article = [[j for j in range(N) if i in labelled[j]] for i in range(N)]
        return by_article, sequence


def segment(k, start, left):
    while True:
        x = R.choice(P)
        if len(x.words) < k or (left and x.start != start):
            continue
        chunk = x.words[:k] if left else x.words[-k:]
        if all(chunk):
            return chunk


def make_line(labels, opening, name, edge):
    while True:
        n = R.choice(LENGTHS)
        k = R.randint(3, n-3)
        words = segment(k, opening, True) + segment(n-k, False, False)
        if edge:
            words[0] = R.choice(START[edge])
            words[-1] = R.choice(END[edge])
        if name:
            words[R.randrange(1, n-1)] = name
        if any(words.count(b) != int(b == name) for b in labels):
            continue
        if any((words[0][:2] == b[:2] and len(words[0]) > 2 and
                words[-1].endswith(b[2:]) and len(words[-1]) > len(b)-2)
               != (b == edge) for b in labels):
            continue
        return ' '.join(words)


def assignments(labels, items, n):
    return dict(zip(R.sample(range(n), len(items)), (labels[i] for i in items)))


def make_book(key):
    labels = choose_labels()
    echoes, direct = graph_design(key == 'repeat')
    borders, coded = graph_design(key == 'edges')
    articles = []
    for a in range(N):
        n = R.randint(3, 5)
        names = assignments(labels, echoes[a], n)
        edges = assignments(labels, borders[a], n)
        articles.append([make_line(labels, j == 0, names.get(j), edges.get(j))
                         for j in range(n)])
    book = {'id': '%012x' % R.getrandbits(48), 'A': articles, 'B': labels}
    answer = {'mechanism': key, 'message': key != 'none', 'B_to_A': direct or coded}
    return book, answer


def audit(book, answer):
    """Reconstruct both relations from exported words alone."""
    assert set(book) == {'id','A','B'}
    labels, articles = book['B'], book['A']
    assert len(set(labels)) == len(labels) == len(articles) == N
    assert all(3 <= len(a) <= 5 for a in articles)
    rows = [[line.split(' ') for line in a] for a in articles]
    assert all(8 <= len(x) <= 12 and set(x) <= VOCAB for a in rows for x in a)
    for key in ('repeat', 'edges'):
        rel = [[] for _ in labels]
        for i, a in enumerate(rows):
            for x in a:
                for j, b in enumerate(labels):
                    if key == 'repeat':
                        match = b in x
                    else:
                        match = (len(x[0]) >= 3 and len(x[-1]) >= len(b)-1
                                 and x[0][:2] + x[-1][2-len(b):] == b)
                    if match:
                        rel[j].append(i)
        assert all(len(set(z)) == len(z) for z in rel)
        target = [1]*6 + [2]*6
        assert sorted(map(len,rel)) == target
        assert sorted(Counter(i for z in rel for i in z).values()) == target
        expected = [answer['B_to_A']] if answer['mechanism'] == key else []
        assert order(rel) == expected


def main():
    jobs = ['repeat']*15 + ['edges']*15 + ['none']*30
    R.shuffle(jobs)
    books, truth = [], {}
    for key in jobs:
        b, t = make_book(key)
        audit(b, t)
        books.append(b)
        truth[b['id']] = t
    assert len(truth) == len(books)
    for target, value in [('truth.json', truth), ('../trial/books.json', books)]:
        path = HERE / target
        path.parent.mkdir(exist_ok=True)
        data = (json.dumps(value, indent=2, ensure_ascii=False) + '\n').encode()
        pending = HERE / (path.name + '.part')
        pending.write_bytes(data)
        pending.replace(path)
        print(target, hashlib.sha256(data).hexdigest())
    print('ZL',hashlib.sha256(iv.FILES['ZL'].read_bytes()).hexdigest())
    counts = [sum(len(x.split()) for a in b['A'] for x in a) + N for b in books]
    print('labels',len(LABELS),'words',min(counts),sum(counts)/len(counts),max(counts))
    print('lines',sum(len(a) for b in books for a in b['A'])/len(books))


if __name__ == '__main__':
    main()
