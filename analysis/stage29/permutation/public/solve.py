from collections import Counter
from itertools import combinations
import json
from pathlib import Path

folder = Path(__file__).parent


def bit(line):
    words = line.split()
    counts = Counter(words)
    for x, y in combinations(words[1:-1], 2):
        if (x != y and "-" not in (x, y) and counts[x] == counts[y] == 1
                and len(x) == len(y) and x[:2] == y[:2] and x[-2:] == y[-2:]):
            return "0" if x < y else "1"
    return ""


def solve(path):
    bits = "".join(map(bit, path.read_text(encoding="utf-8").splitlines()))
    alphabet = " ABCDEFGHIJKLMNOPQRSTUVWXYZ?????"
    text = "".join(alphabet[int(bits[i:i+5], 2)] for i in range(0, len(bits)-4, 5))
    return {"bits": bits, "text": text}


if __name__ == "__main__":
    answers = {k: solve(folder / f"{k}.tsv") for k in "abc"}
    (folder / "answers.json").write_text(json.dumps(answers, indent=2) + "\n", encoding="utf-8")
