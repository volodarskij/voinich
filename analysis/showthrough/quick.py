"""Screen for identical ZL words opposite one another through the parchment.

Run python3 quick.py from any directory. Requires NumPy and the local
Voynich Explorer 1.3.1 archive from stage 30. No scan registration or tuning.
"""

import json
import re
import zipfile
from collections import defaultdict
from pathlib import Path

import numpy as np


SOURCE = Path(__file__).resolve().parents[1] / "stage30/refs/explorer.zip"
DX, DY = 0.05, 0.025
SEED, TRIALS = 152034, 9999


def page(archive, number, side):
    try:
        data = json.loads(archive.read(f"data/v1/folio/f{number}{side}.json"))
    except KeyError:
        return {}
    if data["shares_image_with"] or data["panel"] is not None:
        return {}

    lines = defaultdict(list)
    for word in data["words"]:
        if data["lines"][word[1]][1] == "P":
            lines[word[1]].append(word)

    # Remove physical line edges before filtering on readability. The unit
    # of length for exchangeability is the number of characters in ZL EVA.
    groups = defaultdict(list)
    for line, row in lines.items():
        for word in row[1:-1]:
            box, eva = word[8], word[3]
            if box is None or not eva or not re.fullmatch("[a-z]+", eva):
                continue
            left, top, right, bottom = box
            x = (left + right) / (2 * data["width"])
            y = (top + bottom) / (2 * data["height"])
            groups[line, len(eva)].append((x if side == "r" else 1 - x, y, eva, word[0]))
    return groups


def main():
    rng = np.random.default_rng(SEED)
    null = np.zeros(TRIALS, dtype=np.int32)
    leaves = positions = movable = fixed = observed = 0
    examples = []

    with zipfile.ZipFile(SOURCE) as archive:
        for number in range(1, 117):
            recto = page(archive, number, "r")
            verso = page(archive, number, "v")
            if not recto or not verso:
                continue
            leaves += 1
            by_word = defaultdict(list)
            for group in recto.values():
                for token in group:
                    by_word[token[2]].append(token)

            for group in verso.values():
                size = len(group)
                positions += size
                if size > 1:
                    movable += size
                # score[i,j] counts every recto match if verso word j is
                # placed at verso position i. Actual assignments are diagonal.
                score = np.zeros((size, size), dtype=np.int32)
                for i, (x, y, _, vid) in enumerate(group):
                    for j, (_, _, eva, _) in enumerate(group):
                        for xr, yr, _, rid in by_word[eva]:
                            dx, dy = abs(x - xr), abs(y - yr)
                            if dx <= DX and dy <= DY:
                                score[i, j] += 1
                                if i == j:
                                    examples.append((dx * dx + dy * dy, rid, vid, eva, dx, dy))
                total = int(np.trace(score))
                observed += total
                # Equal rows or equal columns give the same total for every
                # permutation. Skip them without consuming random numbers.
                if (score == score[0]).all() or (score == score[:, :1]).all():
                    null += total
                    fixed += total
                    continue
                permutations = rng.random((TRIALS, size)).argsort(axis=1)
                null += score[np.arange(size), permutations].sum(axis=1, dtype=np.int32)

    q99 = float(np.quantile(null, 0.99))
    p = (1 + int((null >= observed).sum())) / (1 + TRIALS)
    print("Точные зеркальные пары слов ZL. Нормировка по размерам снимков без совмещения.")
    print(f"Окно ±{DX:.1%} ширины и ±{DY:.1%} высоты. Учитываются все пары в окне.")
    print("Только внутренние слова строк P, читаемые как [a-z]+, с рамками T1/TA.")
    print("Перестановки на обороте внутри строки при равной длине в символах EVA.")
    print(f"Число перестановок {TRIALS}, seed {SEED}. Критерий «да» — строго выше 99-го перцентиля.")
    print(f"Листов {leaves}, слов на оборотах {positions}, из них с партнёром для обмена {movable}.")
    print(f"Наблюдалось {observed}, среднее в контроле {null.mean():.3f}, медиана {np.median(null):.0f}.")
    print(f"Из них {fixed} пар в группах с заведомо постоянным числом совпадений.")
    print(f"99-й перцентиль {q99:g}, порог «да» {int(q99) + 1}, одностороннее p = {p:.4f}.")
    print("Результат — ДА." if observed > q99 else "Результат — НЕТ.")
    print("Ближайшие примеры выбраны после подсчёта и служат только иллюстрациями.")
    print("recto\tverso\tEVA\t|dx|/width\t|dy|/height")
    for _, rid, vid, eva, dx, dy in sorted(examples)[:5]:
        print(f"{rid}\t{vid}\t{eva}\t{dx:.6f}\t{dy:.6f}")


if __name__ == "__main__":
    main()
