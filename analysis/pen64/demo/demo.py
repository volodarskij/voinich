"""Два бумажных кода. Карточки слепой пробы выдаются без ответа по умолчанию."""
from argparse import ArgumentParser
from collections import Counter
from random import Random

ROWS = "ktpfds"
COLS = "oaeyir"
ALPHABET = "абвгдеёжзийклмнопрстуфхцчшщъыьэюя .,"
KEY = {c: ROWS[i // 6] + COLS[i % 6] for i, c in enumerate(ALPHABET)}
INVERSE = {v: k for k, v in KEY.items()}


def position(word):
    """Координаты на двух кругах, остальные знаки не значимы."""
    return tuple(sum(circle.index(c) for c in word if c in circle) % 6
                 for circle in (ROWS, COLS))


def read_short(word):
    if not word or any(c.isspace() for c in word):
        raise ValueError("Требуется одно непустое слово")
    i, j = position(word)
    return INVERSE[ROWS[i] + COLS[j]]


def finish(prefix, target):
    """Дописываем до двух знаков, уже нанесённые не трогаем."""
    if any(c.isspace() for c in prefix):
        raise ValueError("Нельзя вернуться за границу слова")
    i, j = position(prefix)
    x, y = position(KEY[target])
    suffix = (ROWS[(x-i) % 6] if x != i else "") + (COLS[(y-j) % 6] if y != j else "")
    return prefix + suffix or "ko"


def read_triple(words):
    if len(words) != 3:
        raise ValueError("Неполная тройка")
    pair, votes = Counter(w[:2] for w in words).most_common(1)[0]
    if votes < 2 or pair not in INVERSE:
        raise ValueError("Нет большинства с допустимой парой")
    return INVERSE[pair]


def read_card(card):
    words = card.split()
    return "".join(read_triple(words[i:i+3]) for i in range(0, len(words), 3))


def specimens():
    rng = Random(6415)
    tails = ("in", "dy", "ol", "ey", "al", "or", "ar")
    long_tails = ("ody", "edy", "chy", "iin", "dal")
    blocks = []
    for c in "жди у моста":
        endings = rng.sample(tails, 2) + [rng.choice(long_tails)]
        blocks.append([KEY[c] + t for t in endings])
    assert blocks[2][1] == "tyor"
    blocks[2][1] = "kaor"
    order = [6, 7, 1, 3, 9, 5, 10, 2, 0, 8, 4]

    def render(groups):
        return "\n".join("  ".join(" ".join(t) for t in groups[j:j+4])
                         for j in range(0, len(groups), 4))

    return {"A": render([blocks[i] for i in order]), "B": render(blocks)}


def check():
    if not __debug__:
        raise RuntimeError("Для проверок запустите Python без -O")
    assert len(INVERSE) == len(ALPHABET) == 36
    short_n = triple_n = 0
    for target, right in KEY.items():
        for state in INVERSE:
            prefix = state + "ln"
            word = finish(prefix, target)
            assert word.startswith(prefix) and len(word)-len(prefix) <= 2
            assert read_short(word) == target
            short_n += 1
        for i in range(3):
            # 35 ложных пар и один представитель всех неразборчивых начал.
            for bad in (set(INVERSE) - {right}) | {"?"}:
                triple = [right + tail for tail in ("in", "al", "edy")]
                triple[i] = bad
                assert read_triple(triple) == target
                triple_n += 1
    assert short_n == 1296 and triple_n == 3888
    assert finish("ka", "и") == "kate" and finish("katal", "и") == "katala"
    assert read_short("kata") == "з"
    assert read_triple(["tyal", "kaor", "kadal"]) == "б"
    a, b = specimens().values()
    assert Counter(a.split()) == Counter(b.split())
    lengths = [len(w) for w in a.split()]
    assert lengths == [len(w) for w in b.split()] == [4, 4, 5] * 11
    assert read_card(a) == "мод т аижсу" and read_card(b) == "жди у моста"
    print(f"Проверено {short_n} продолжений, {triple_n} замен, две карточки и два контрпримера.")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Проверить гарантии и карточки")
    parser.add_argument("--reveal", action="store_true", help="Открыть ответы")
    args = parser.parse_args()
    if args.check:
        check()
    if not args.check or args.reveal:
        for label, card in specimens().items():
            print(label)
            print(card)
            if args.reveal:
                print(read_card(card))
