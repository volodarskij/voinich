"""Reproduce the two local JSON files with python3 -B make.py."""
from pathlib import Path
from unittest.mock import patch
import json
import random
import string
import sys

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parents[1] / "stage61"))
import corpus61
from stream import source_data

RULES = (
    "initial", "final", "second_if_present", "initial_even_final_odd_column",
    "final_every_other_word", "centre_left", "initial_down_columns",
    "inward_from_line_edges", "initial_in_odd_length_else_final",
)


def positions(lines, rule):
    """Yield zero-based (row, column, character), in the order to read."""
    if rule == "initial_down_columns":
        for j in range(max(map(len, lines))):
            for i, line in enumerate(lines):
                if j < len(line):
                    yield i, j, 0
        return
    step = 0
    for i, line in enumerate(lines):
        if rule == "inward_from_line_edges":
            # Leftmost initial, rightmost final, second initial, penultimate final...
            for k in range(len(line)):
                j = len(line) - 1 - k // 2 if k % 2 else k // 2
                yield i, j, len(line[j]) - 1 if k % 2 else 0
            continue
        for j, word in enumerate(line):
            end = len(word) - 1
            if rule == "initial":
                yield i, j, 0
            elif rule == "final":
                yield i, j, end
            elif rule == "second_if_present":
                if end:
                    yield i, j, 1
            elif rule == "initial_even_final_odd_column":
                yield i, j, end if j % 2 else 0
            elif rule == "final_every_other_word":
                if step % 2 == 0:
                    yield i, j, end
            elif rule == "centre_left":
                yield i, j, end // 2
            elif rule == "initial_in_odd_length_else_final":
                yield i, j, 0 if len(word) % 2 else end
            else:
                raise ValueError(rule)
            step += 1


def build():
    rng = random.Random(0x82DC3726AFF91B30)
    with patch.object(corpus61, "save"):
        bank = source_data()
    alphabet = string.ascii_lowercase
    covers = [(label, words) for page in corpus61.book("ZL").values()
              for label, words in page if 8 <= len(words) <= 12 and all(words)]
    rng.shuffle(covers)
    families = ["macer-", "macer-", "pliny_", "pliny_", "celsus_", "celsus_",
                "isidore_", "isidore_", "Dante@"]
    rng.shuffle(families)
    unused = {name for name, text in bank.items() if len(text) >= 500}
    variants = ["shuffle"] * 5 + ["iid"] * 4
    rng.shuffle(variants)
    records = []
    for rule, family, negative in zip(RULES, families, variants, strict=True):
        for kind in ("quote", negative):
            while True:
                picked = rng.sample(covers, rng.randint(10, 14))
                lines = [words.copy() for label, words in picked]
                cells = list(positions(lines, rule))
                if len(cells) >= 65:
                    break
            used = {label for label, words in picked}
            covers = [(label, w) for label, w in covers if label not in used]
            n = len(cells)
            assert len(set(cells)) == n
            name = rng.choice(sorted(k for k in unused if kind != "quote" or k.startswith(family)))
            if kind == "quote":
                unused.remove(name)
            text = bank[name]
            start = rng.randrange(0, len(text)-n+1)
            fragment = text[start:start+n]
            if kind == "shuffle":
                fragment = ''.join(rng.sample(fragment, n))
            elif kind == "iid":
                fragment = ''.join(rng.choices(text, k=n))
            if kind != "quote":
                assert not any(fragment in block for block in bank.values())
            code = ''.join(rng.sample(alphabet, len(alphabet)))
            encoded = fragment.translate(str.maketrans(alphabet, code))
            for (i, j, k), char in zip(cells, encoded, strict=True):
                w = lines[i][j]
                lines[i][j] = w[:k] + char + w[k + 1:]
            check = ''.join(lines[i][j][k] for i,j,k in positions(lines, rule))
            assert check.translate(str.maketrans(code, alphabet)) == fragment
            assert all(8 <= len(line) <= 12 and all(w and set(w) <= set(alphabet)
                       for w in line) for line in lines)
            truth = dict(source=name if kind == "quote" else None,
                         start=start if kind == "quote" else None,
                         length=n, method=rule, kind=kind, code=code,
                         cover=[label for label, words in picked])
            records.append((lines, truth))
    rng.shuffle(records)
    blind, keys = [], []
    for i, (lines, truth) in enumerate(records, 1):
        key = f"P{i:02}"
        blind.append(dict(id=key, lines=lines))
        keys.append(dict(id=key, **truth))
    assert len(blind) == len(keys) == 18
    assert sum(r["source"] is not None for r in keys) == 9
    for filename, rows in (("blind.json", blind), ("truth.json", keys)):
        (HERE / filename).write_text(json.dumps(rows, indent=2, ensure_ascii=False) + "\n",
                                    encoding="utf-8")


if __name__ == "__main__":
    build()
