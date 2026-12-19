#!/usr/bin/env python3
"""Чтение искусственной страницы без внешней модели. Python 3, только стандартная библиотека."""
import argparse
import csv
import json
import math
import zlib
from itertools import chain


# Оценено по шаблону UTF-8 и проверено по CRC на смешанной выборке.
ONES = frozenset("ehilmpqty")


def read_packet(bits):
    """Первый байт задаёт длину полезной части в байтах. Остаток после CRC не читается."""
    data = bytes(int("".join(map(str, bits[i:i+8])), 2) for i in range(0, len(bits)-7, 8))
    if not data:
        return ""
    n = data[0]
    if n == 0 or n + 5 > len(data):
        return ""
    payload = data[1:1+n]
    if zlib.crc32(payload) != int.from_bytes(data[1+n:5+n], "big"):
        return ""
    try:
        message = payload.decode("utf-8")
    except UnicodeDecodeError:
        return ""
    return message if message.isprintable() else ""


def positional_weight(i):
    # В пустых данных биты на старте абзаца обычно равны единице.
    if i % 50 == 0:
        return -1.6
    if i % 10 == 0:
        return 0.
    if i % 10 == 9:
        return 1.4
    if i % 10 == 1:
        return 1.25
    return 1.


def first_word_score(lang, words):
    # На части страниц повторяются длинные начала в узком интервале
    # лексикографического порядка. Это лишь статистическая гипотеза.
    head = " ".join(words[:3])
    if lang == "A":
        if head.startswith(("kofsh", "kois ", "kor shey qo", "korc", "korolsh", "koshey qo", "kosol sh")):
            return .88
        if head.startswith(("kod", "koe", "koi", "kol ", "kor", "kosh", "kosol", "ksho ")):
            return .56
        if head.startswith("ko"):
            return .23
    if lang == "B":
        if head.startswith(("kdoolsh", "kedytch", "keedshe", "keeed", "keoch", "keoee", "kochol o")):
            return .88
        if head.startswith(("kas", "kd", "ked", "kee", "keo", "kh", "kk", "koc")):
            return .56
        if head.startswith(("kal", "kc", "ke", "ko")):
            return .23
    return 0.


def predict(page):
    words = list(chain.from_iterable(page["lines"]))
    if len(words) != 300 or not all(words):
        raise ValueError("Ожидается страница с 300 непустыми словами")
    bits = [int(w[0] in ONES) for w in words]
    message = read_packet(bits)
    if message:
        return 1., message, "crc32"
    # Проверяем близость первых 288 битов к равновероятному потоку.
    # Пороги выбраны по распределениям train и dev, score не вероятность.
    residual = sum(positional_weight(i) * (b - .5) for i, b in enumerate(bits[:288]))
    cutoff = -29 if page["lang"] == "A" else -21
    uniform = .98 / (1 + math.exp((cutoff - residual) / 2.8))
    prefix = first_word_score(page["lang"], words)
    if uniform < .025 and prefix == 0:
        return 0., "", "none"
    if prefix >= uniform:
        return prefix, "", "prefix"
    return uniform, "", "balance"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input")
    ap.add_argument("output")
    args = ap.parse_args()
    with open(args.input, encoding="utf-8") as src, open(args.output, "w", encoding="utf-8", newline="") as dst:
        out = csv.writer(dst, delimiter="\t", lineterminator="\n")
        out.writerow(["id", "score", "message", "signal"])
        for line in src:
            if line.strip():
                page = json.loads(line)
                score, message, signal = predict(page)
                out.writerow([page["id"], f"{score:.7f}", message, signal])


if __name__ == "__main__":
    main()
