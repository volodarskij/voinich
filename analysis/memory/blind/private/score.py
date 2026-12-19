#!/usr/bin/env python3
"""Проверить фиксированный прогноз после открытия ключа. Нужен только Python 3."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path

PRIVATE = Path(__file__).resolve().parent
PUBLIC = PRIVATE.parent / "public"
LABELS = ("line", "paragraph", "page", "topic", "iid")
BOOKS_HASH = "cafc9ba17d5a34d7718458414738fa9b72ab3e13396e580801d81f8e857f307d"
KEY_HASH = "a24c73f41b8e067d8d7596f7aab5d064ccebd8f5640c323eaaab6c590352c6a8"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def require(test, msg):
    if not test:
        raise ValueError(msg)


def rows(blob, needed):
    reader = csv.DictReader(io.StringIO(blob.decode("utf-8-sig")), delimiter="\t", strict=True)
    names = reader.fieldnames or []
    require(set(needed) <= set(names) and len(set(names)) == len(names),
            "Обязательные столбцы TSV — " + ", ".join(needed) + ". Проверьте заголовок.")
    index = {}
    for row in reader:
        bid = row["id"]
        require(bid and None not in row and None not in row.values(), f"Повреждена строка {reader.line_num}")
        require(bid not in index, f"Повтор id {bid}")
        index[bid] = row
    return index


def compare(books, key, commitment, prediction):
    require(sha(books) == BOOKS_HASH, "SHA-256 книг расходится с исходным")
    items = {json.loads(s)["id"]: sha(s) for s in books.splitlines(keepends=True)}
    require(len(items) == len(books.splitlines()), "Повтор id в книгах")
    pred = rows(prediction, ("id", "prediction"))
    require(items.keys() == pred.keys(),
            f"Нет прогнозов для {len(items.keys() - pred.keys())} книг, лишних {len(pred.keys() - items.keys())}")
    for bid in items:
        require(pred[bid]["prediction"] in LABELS, f"Неизвестный класс в прогнозе для {bid}")
    require(sha(key) == KEY_HASH and commitment == (KEY_HASH + "  key.tsv\n").encode("ascii"),
            "SHA-256 ключа расходится с исходным")
    answers = rows(key, ("id", "truth", "signal", "book_sha256"))
    require(items.keys() == answers.keys(), "Набор id в ключе отличается от набора книг")
    matrix = {y: {x: 0 for x in LABELS} for y in LABELS}
    counts = {"all": {}, "by_truth": {}, "by_signal": {}, "by_truth_and_signal": {}}
    for bid, checksum in items.items():
        row = answers[bid]
        require(row["book_sha256"] == checksum, f"Хеш книги {bid} расходится с ключом")
        y, strength = row["truth"], row["signal"]
        x = pred[bid]["prediction"]
        matrix[y][x] += 1
        for heading, name in (("all", "all"), ("by_truth", y), ("by_signal", strength),
                              ("by_truth_and_signal", y + "/" + strength)):
            group = counts[heading].setdefault(name, {"correct": 0, "n": 0})
            group["correct"] += int(y == x)
            group["n"] += 1
    for section in counts.values():
        for line in section.values():
            line["accuracy"] = line["correct"] / line["n"]
    counts["all"] = counts["all"]["all"]
    return {"books_sha256": BOOKS_HASH, "key_sha256": KEY_HASH, "predictions_sha256": sha(prediction),
            **counts, "confusion_true_rows": matrix}


def show(report):
    for label in ("books_sha256", "key_sha256", "predictions_sha256"):
        print(label, report[label])
    print("\nМатрица ошибок. В строках истина, в столбцах прогноз.")
    print("\t".join(["truth"] + list(LABELS)))
    for y, row in report["confusion_true_rows"].items():
        print("\t".join([y] + [str(row[x]) for x in LABELS]))
    print("\nГруппа\tВерно\tВсего\tДоля")
    def show_count(name, stat):
        print(f'{name}\t{stat["correct"]}\t{stat["n"]}\t{stat["accuracy"]:.2%}')
    show_count("all", report["all"])
    for field in ("by_truth", "by_signal", "by_truth_and_signal"):
        for name in sorted(report[field]):
            show_count(name, report[field][name])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="выдать отчёт в JSON")
    opt = parser.parse_args()
    try:
        prediction = (PUBLIC / "predictions.tsv").read_bytes()
        report = compare((PUBLIC / "books.jsonl").read_bytes(), (PRIVATE / "key.tsv").read_bytes(),
                         (PUBLIC / "key.sha256").read_bytes(), prediction)
    except (ValueError, csv.Error, OSError) as e:
        raise SystemExit(f"Оценка остановлена. {e}")
    if opt.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        show(report)


if __name__ == "__main__":
    main()
