"""Слепое чтение набора книг. Достаточно стандартной библиотеки Python 3."""
import json
import math
from collections import Counter
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent


def matrices(book):
    # Строка матрицы — индекс подписи B. Столбец — индекс статьи A.
    columns = [[line.split() for line in article] for article in book["A"]]
    words = [{w for line in lines for w in line} for lines in columns]
    literal = [[int(label in ws) for ws in words] for label in book["B"]]
    boundary = [
        [int(any(line[0].startswith(label[:2]) and line[-1].endswith(label[2:])
                 for line in lines)) for lines in columns]
        for label in book["B"]
    ]
    return literal, boundary


def assignment(scores):
    """Точный максимум суммы по перестановкам. Число оптимумов и первый из них."""
    n = len(scores)

    @lru_cache(None)
    def visit(unused):
        if not unused:
            return 0, 1, ()
        i = n - bin(unused).count("1")
        best = -1
        count = 0
        remaining = unused
        while remaining:
            bit = remaining & -remaining
            remaining -= bit
            j = bit.bit_length() - 1
            rest, ways, tail = visit(unused ^ bit)
            value = scores[i][j] + rest
            if value > best:
                best = value
                count = ways
                winner = (j,) + tail
            elif value == best:
                count += ways
        return best, count, winner

    result = visit((1 << n) - 1)
    visit.cache_clear()
    return result


def analysis(book):
    literal, boundary = matrices(book)
    n = len(literal)
    union = [[max(x, y) for x, y in zip(l, b)] for l, b in zip(literal, boundary)]
    diagnostics = {}
    choices = []
    full = []
    for name, matrix in zip(("literal", "boundary", "union"), (literal, boundary, union)):
        score, count, first = assignment(matrix)
        diagnostics[name] = dict(edges=sum(map(sum, matrix)), matched=score, optima=count)
        if name != "union":
            choices.append((score, -count, name, first))
            if score == n:
                full.append((name, first, count))
    # Полным решением считаем только единственную перестановку по одному правилу.
    if len(full) == 1 and full[0][2] == 1:
        name, answer, _ = full[0]
        candidate = answer
    else:
        name, answer = None, None
        # Вспомогательный кандидат. Максимум числа совпадений, минимум числа
        # равных оптимумов, при равенстве — literal, затем лексикографически.
        candidate = max(choices)[-1]
    diagnostics["accepted"] = name
    return answer, candidate, diagnostics


def null_example():
    """Одно правило. Равномерный простой граф с шестью степенями 1 и 2 на каждой стороне."""
    @lru_cache(None)
    def count(row, ones, twos):
        if row == 12:
            return int(ones == twos == 0)
        degree = 2 if row < 6 else 1
        total = 0
        for b in range(degree + 1):
            a = degree - b
            if a <= ones and b <= twos:
                total += (math.comb(ones, a) * math.comb(twos, b)
                          * count(row + 1, ones - a + b, twos - b))
        return total

    all_graphs = count(0, 6, 6)
    # При наличии единственного полного паросочетания граф распадается на 6 путей.
    # Их начала нумеруются шестью левыми вершинами степени 1, концы переставляются.
    # Промежуточные пары вершин степени 2 упорядочены внутри путей.
    unique = math.factorial(6) ** 3 * math.comb(11, 5)
    return dict(graphs=all_graphs, unique=unique, fraction=unique / all_graphs)


def write(name, obj):
    (HERE / name).write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n",
                             encoding="utf-8")


def main():
    books = json.loads((HERE / "../trial/books.json").read_text(encoding="utf-8"))
    guesses, best, report = {}, {}, {}
    for book in books:
        key = book["id"]
        assert key not in guesses and len(book["A"]) == len(book["B"]) == 12
        guesses[key], best[key], report[key] = analysis(book)
        assert sorted(best[key]) == list(range(12))
        assert guesses[key] is None or guesses[key] == best[key]
    write("guess.json", guesses)
    write("best.json", best)
    write("diagnostics.json", report)
    print("Решения", Counter(d["accepted"] for d in report.values()))
    for rule in ("literal", "boundary", "union"):
        print(rule, Counter((d[rule]["matched"], d[rule]["optima"] == 1)
                            for d in report.values()))
    print("Контроль для одного графа", null_example())


if __name__ == "__main__":
    main()
