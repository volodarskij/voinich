"""Проверка результатов независимым алгоритмом назначения."""
import json
import math
from pathlib import Path


def assignments(S):
    # Венгерский алгоритм. Максимум суммы S[i][perm[i]].
    n = len(S)
    indices = range(1, n+1)
    u, v, p, prev = [[0] * (n + 1) for _ in range(4)]
    for i in indices:
        p[0] = i
        j0 = 0
        minv = [math.inf] * (n + 1)
        used = [False] * (n + 1)
        while True:
            used[j0] = True
            i0 = p[j0]
            delta = math.inf
            row = S[i0-1]
            for j in indices:
                if not used[j]:
                    cur = -row[j-1] - u[i0] - v[j]
                    if cur < minv[j]:
                        minv[j] = cur
                        prev[j] = j0
                    if minv[j] < delta:
                        delta, j1 = minv[j], j
            for j in range(n+1):
                if used[j]:
                    u[p[j]] += delta
                    v[j] -= delta
                else:
                    minv[j] -= delta
            j0 = j1
            if not p[j0]: break
        while j0:
            j1 = prev[j0]
            p[j0] = p[j1]
            j0 = j1
    best = [0] * n
    for j in indices:
        best[p[j]-1] = j-1
    return best, sum(S[i][j] for i, j in enumerate(best))

def margins(S):
    best, total = assignments(S)
    loss = []
    for i,j in enumerate(best):
        alt = [list(row) for row in S]
        alt[i][j] = -1.e20
        loss.append(total - assignments(alt)[1])
    return best,total,loss


def main():
    root = Path(__file__).resolve().parent
    def load(name):
        return json.loads((root / name).read_text(encoding="utf-8"))
    books = load("../trial/books.json")
    guess, best, diag = [load(s + ".json") for s in ("guess", "best", "diagnostics")]
    assert len(guess) == len(best) == len(diag) == len(books)
    for book in books:
        key = book["id"]
        solutions = []
        for rule in ("literal", "boundary"):
            def edge(label, article):
                if rule == "literal":
                    return label in " ".join(article).split()
                return any(line.startswith(label[:2]) and line.endswith(label[2:])
                           for line in article)
            matrix = [[int(edge(q, a)) for a in book["A"]] for q in book["B"]]
            perm, score, loss = margins(matrix)
            assert diag[key][rule]["matched"] == score
            assert (min(loss) > 0) == (diag[key][rule]["optima"] == 1)
            if score == 12 and min(loss) > 0:
                solutions.append(perm)
        assert len(solutions) <= 1
        assert guess[key] == (solutions[0] if solutions else None)
        assert sorted(best[key]) == list(range(12))
    print("Проверены все перестановки и отказы", len(books))


if __name__ == "__main__":
    main()
