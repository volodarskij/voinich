"""Независимая проверка арифметического декодирования по таблице наблюдений.

python3 independent.py --self-test
python3 independent.py challenge.tsv > decoded.tsv

Читает только указанный TSV, использует стандартную библиотеку Python.
"""
import argparse
import csv
import io
import re
import sys
import zlib
from pathlib import Path

PRECISION = 4096
SLOTS = 512


def interval(symbols, weights):
    """Вернуть все допустимые целые числа как полуоткрытый интервал."""
    if not re.fullmatch(r"[kt]{512}", symbols):
        raise ValueError("ожидались 512 знаков k или t")
    parts = weights.split(",")
    if len(parts) != SLOTS or any(not re.fullmatch(r"[0-9]+", x) for x in parts):
        raise ValueError("ожидались 512 целых числителей")
    low, high = 0, 1 << PRECISION
    for symbol, raw in zip(symbols, parts):
        pk = int(raw)
        if pk > 64:
            raise ValueError("вероятность вне диапазона")
        cut = low + (high - low) * pk // 64
        if symbol == "k":
            high = cut
        else:
            low = cut
        if low >= high:
            raise ValueError("пустой интервал")
    return low, high


def frame(prefix):
    """Разобрать только полные, надёжно восстановленные байты."""
    if not prefix:
        raise ValueError("нет полного байта длины")
    length = prefix[0]
    if not 1 <= length <= 200:
        raise ValueError("длина вне диапазона 1–200")
    end = length + 1
    if len(prefix) < end + 4:
        raise ValueError("недостаточно битов для данных и CRC32")
    data = prefix[1:end]
    if zlib.crc32(data) != int.from_bytes(prefix[end:end + 4], "big"):
        raise ValueError("ошибка CRC32")
    try:
        return data.decode("utf-8", errors="strict")
    except UnicodeDecodeError:
        raise ValueError("ошибка UTF-8") from None


def decode(symbols, weights):
    reliable = 0
    try:
        low, high = interval(symbols, weights)
        # Последнее возможное число равно high - 1. Ни один младший бит
        # за первым различием двух концов не считаем частью общего начала.
        reliable = PRECISION - (low ^ (high - 1)).bit_length()
        full = low.to_bytes(PRECISION // 8, "big")[:reliable // 8]
        return reliable, frame(full)
    except ValueError as exc:
        return reliable, f"ОТКАЗ ({exc})"


def run(src, dst):
    rows = csv.DictReader(src, delimiter="\t")
    if sorted(rows.fieldnames or []) != ["bits", "id", "pk64"]:
        raise ValueError("требуются ровно три поля id, bits, pk64")
    out = csv.writer(dst, delimiter="\t", lineterminator="\n")
    out.writerow(["id", "reliable_bits", "result"])
    for row in rows:
        if None in row or None in row.values():
            out.writerow([row.get("id") or "", 0, "ОТКАЗ (ошибка полей)"])
            continue
        out.writerow([row["id"], *decode(row["bits"], row["pk64"])])


def self_test():
    """Искусственные примеры. При p=1/2 наблюдения прямо задают биты."""
    if not __debug__:
        raise SystemExit("Для тестов запустите Python без -O")
    def packed(payload):
        return bytes([len(payload)]) + payload + zlib.crc32(payload).to_bytes(4, "big")

    def signs(blob):
        return "".join(f"{n:08b}" for n in blob).translate(str.maketrans("01", "kt"))

    half = ",".join(["32"] * SLOTS)
    text = "Снег 🌨"
    good = packed(text.encode("utf-8"))
    seq = signs(good).ljust(SLOTS, "t")
    assert decode(seq, half) == (512, text)
    assert decode(signs(packed(b"Z")).ljust(SLOTS, "k"), half) == (512, "Z")
    assert decode("k" * SLOTS, half) == (512, "ОТКАЗ (длина вне диапазона 1–200)")
    assert decode("t" * SLOTS, half)[1].startswith("ОТКАЗ")
    assert "CRC32" in decode(signs(good[:-1] + bytes([good[-1] ^ 1])).ljust(SLOTS, "k"), half)[1]
    assert "UTF-8" in decode(signs(packed(b"\xff")).ljust(SLOTS, "k"), half)[1]
    assert "недостаточно" in decode(signs(packed(b"a" * 60))[:SLOTS], half)[1]
    # Вероятность 1/4 с k задаёт сразу 00, 3/4 с t задаёт 11.
    # Чередование даёт независимую проверку направления неравных ветвей.
    payload = packed(b"xx")
    data = signs(payload)
    bits, nums = [], []
    while data:
        if data.startswith("kk") or data.startswith("tt"):
            nums.append("16" if data[0] == "k" else "48")
            bits.append(data[0])
            data = data[2:]
        else:
            nums.append("32")
            bits.append(data[0])
            data = data[1:]
    # Последнее разбиение оставляет 3/4 интервала. Новых общих битов нет.
    varied = ",".join(nums + ["48"] + ["64"] * (SLOTS - len(nums) - 1))
    assert decode("".join(bits).ljust(SLOTS, "k"), varied) == (8 * len(payload), "xx")
    assert decode("k" * SLOTS, ",".join(["64"] * SLOTS))[0] == 0
    assert "пустой" in decode("k" * SLOTS, ",".join(["0"] * SLOTS))[1]
    assert "диапазона" in decode(seq, ",".join(["65"] * SLOTS))[1]
    assert decode(seq[:-1], half)[1].startswith("ОТКАЗ")
    assert decode(seq, half[3:])[1].startswith("ОТКАЗ")
    src = io.StringIO(f"pk64\tbits\tid\n{half}\t{seq}\tb\n{half}\tx\ta\n")
    dst = io.StringIO()
    run(src, dst)
    records = list(csv.DictReader(io.StringIO(dst.getvalue()), delimiter="\t"))
    assert [r["id"] for r in records] == ["b", "a"]
    assert records[0]["result"] == text and records[1]["result"].startswith("ОТКАЗ")
    print("Искусственные проверки пройдены.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", nargs="?", type=Path)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        self_test()
    elif args.input:
        with args.input.open(encoding="utf-8-sig", newline="") as src:
            run(src, sys.stdout)
    else:
        parser.error("укажите входной TSV или --self-test")


if __name__ == "__main__":
    main()
