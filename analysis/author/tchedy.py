"""Exploratory count following an observation on f115r, using two readings of MS 408."""
import csv
import re
from collections import defaultdict
from pathlib import Path


SOURCE = Path(__file__).resolve().parents[1] / "stage61/out/manuscript.tsv"
Q20 = re.compile(r"f(?:10[3-8][vr]|11[1-5][rv]|116r)")


def scan(rows, edition):
    """Keep only clear dots between groups. Do not bridge discarded paragraphs."""
    starts = defaultdict(list)
    prefixes = {}
    examples = {}
    for row in rows:
        page, line = row["page"], row["locus"]
        kind, raw = row[edition + "_type"], row[edition]
        if "P" not in kind or "<%>" not in raw:
            continue
        text = re.sub(r"<[^>]*>", "", raw.replace("<->", "!"))
        first, _, tail = text.partition(".")
        if not re.fullmatch("[a-z]+", first):
            first = None
        if first == "tchedy":
            examples[line] = tail.partition(".")[0]
        if not Q20.fullmatch(page) or not kind.endswith("P0"):
            continue
        starts[page].append((line, first))
        if first and re.match("[a-z]{2}", tail):
            prefixes[line] = (first, tail[:2])
    pairs = {}
    for seq in starts.values():
        for (x, a), (y, b) in zip(seq, seq[1:]):
            if a and b:
                pairs[x, y] = (a, b)
    return examples, pairs, prefixes


def agree(a, b):
    return {key: value for key, value in a.items() if b.get(key) == value}


if __name__ == "__main__":
    with SOURCE.open(encoding="utf-8") as file:
        data = list(csv.DictReader(file, delimiter="\t"))
    zl, it = (scan(data, name) for name in ("ZL", "IT"))
    print("Начала tchedy в абзацных строках книги и следующая группа (ZL, IT)")
    for address in dict.fromkeys([*zl[0], *it[0]]):
        print(address, zl[0].get(address), it[0].get(address), sep="\t")
    pairs = agree(zl[1], it[1])
    print("Согласованные пары соседних абзацев P0 на одной стороне в тетради 20", len(pairs))
    for pos, (a, b) in pairs.items():
        if a == b:
            print(*pos, a, sep="\t")
    starts = agree(zl[2], it[2])
    print("Согласованные начала P0 с двумя известными знаками следующей группы", len(starts))
    for name, test in [
        ("tchedy", lambda w: w == "tchedy"),
        ("прочие на -edy", lambda w: w.endswith("edy") and w != "tchedy"),
        ("все прочие", lambda w: w != "tchedy"),
    ]:
        sample = [prefix for word, prefix in starts.values() if test(word)]
        print(name, "→ qo…", sample.count("qo"), "из", len(sample))
